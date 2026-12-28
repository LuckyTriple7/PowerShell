"""Encryption, settings and password with the real ComfyUI, on the processor and in a folder of its own.

python echt.py C:\\ComfyUI     Nothing in that folder is changed, and no picture model is loaded.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from nachbau import APP, png

PORT = 8197
COMFY = Path(sys.argv[1] if len(sys.argv) > 1 else r"C:\ComfyUI")
MAGIC = b"KOPFKINO1\0"


def ask(path, data=None, **headers):
    """Status and body; JSON is read."""
    if isinstance(data, (dict, list)):
        data = json.dumps(data).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data, headers), timeout=30) as r:
            status, body, kind = r.status, r.read(), r.headers.get("Content-Type", "")
            ask.headers = r.headers
    except urllib.error.HTTPError as err:
        status, body, kind = err.code, err.read(), err.headers.get("Content-Type", "")
    return status, json.loads(body) if "json" in kind else body


def good(path, data=None, **headers):
    status, body = ask(path, data, **headers)
    assert status in (200, 206), (path, status, body)
    return body


def upload(name, content):
    edge = "xxTRENNERxx"
    parts = f'--{edge}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: image/png\r\n\r\n'.encode() + content
    parts += f'\r\n--{edge}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{edge}--\r\n'.encode()
    return ask("/api/upload/image", parts, **{"Content-Type": f"multipart/form-data; boundary={edge}"})


def run(graph):
    number = good("/api/prompt", {"prompt": graph}, **{"Content-Type": "application/json"})["prompt_id"]
    for _ in range(300):
        found = good(f"/api/history/{number}").get(number)
        if found:
            assert found["status"]["status_str"] == "success", found["status"]
            return found["outputs"]["save"]["images"][0]["filename"]
        time.sleep(.1)
    raise AssertionError("no result")


def node(kind, **inputs):
    return {"class_type": kind, "inputs": inputs}


def main():
    home = Path(tempfile.mkdtemp(prefix="kopfkino-echt-"))
    base, server = home / "ComfyUI", None
    try:
        for name in ("custom_nodes", "input", "output", "temp", "user", "models/checkpoints", "models/loras"):
            (base / name).mkdir(parents=True)
        shutil.copytree(APP, base / "custom_nodes" / "einfache-seite", ignore=shutil.ignore_patterns("__pycache__"))
        ini, bilder = home / "kopfkino.ini", base / "output"
        ini.write_text(f"\ufeff; Kommentar\nBilder={bilder}\nModelle={base / 'models'}\nSkySend=\nBranch=main\n", encoding="utf-8")

        # Stands in for the SkySend program: keeps what it would upload
        (home / "skysend.py").write_text("import shutil, sys, pathlib\nfor x in sys.argv[2:]:\n    if x == '--json': break\n    shutil.copy(x, pathlib.Path(__file__).with_name('gesendet.png'))\nprint('{\"url\": \"https://share.example.com/x\"}')\n", encoding="utf-8")
        (home / "skysend.cmd").write_text(f'@"{COMFY / "python_embeded" / "python.exe"}" "%~dp0skysend.py" %*\n')
        env = {**os.environ, "USERPROFILE": str(home), "PATH": f"{home};{os.environ['PATH']}", "KOPFKINO_SKYSEND": "https://share.example.com"}

        def start():
            nonlocal server
            log = open(home / "log.txt", "ab")
            server = subprocess.Popen([COMFY / "python_embeded" / "python.exe", "-s", "-B", COMFY / "ComfyUI" / "main.py", "--cpu", "--disable-auto-launch", "--offline", "--port", str(PORT),
                                       "--base-directory", base, "--windows-standalone-build"], stdout=log, stderr=log, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(240):
                assert server.poll() is None, (home / "log.txt").read_text(encoding="utf-8", errors="replace")[-3000:]
                try:
                    ask("/extensions/einfache-seite/index.html")
                    return
                except OSError:
                    time.sleep(.5)
            raise AssertionError("does not start")

        def again():
            server.kill()
            server.wait()
            start()

        def wait_job():
            for _ in range(200):
                job = good("/api/einfache-seite/vault?job")
                if not job["running"]:
                    return job
                time.sleep(.05)
            raise AssertionError("does not end")

        def vault(**data):
            return ask("/api/einfache-seite/vault", data)

        start()
        make = {"image": node("EmptyImage", width=64, height=48, batch_size=1, color=0x336699), "save": node("SaveImage", images=["image", 0], filename_prefix="alt")}
        old = run(make)
        plain = (bilder / old).read_bytes()
        assert plain.startswith(b"\x89PNG") and good("/api/view?type=output&filename=" + old) == plain
        state = good("/api/einfache-seite/vault")
        assert (state["on"], state["encrypted"], state["total"], state["missing"]) == (False, 0, 1, False), state
        assert vault(action="on")[0] == 400, "without a key"

        # Switching on
        code = vault(action="create")[1]["code"]
        assert vault(action="on")[0] == 200 and "Verschlüsselung=an" in ini.read_text(encoding="utf-8-sig") and "; Kommentar" in ini.read_text(encoding="utf-8-sig")
        new = run({**make, "save": node("SaveImage", images=["image", 0], filename_prefix="neu"), "image": node("EmptyImage", width=64, height=48, batch_size=1, color=0x112233)})
        assert (bilder / new).read_bytes().startswith(MAGIC)
        seen = good("/api/view?type=output&filename=" + new)
        assert seen.startswith(b"\x89PNG") and b"EmptyImage" in seen and ask.headers["Cache-Control"] == "no-store"
        assert good("/api/view?type=output&filename=" + new, Range="bytes=8-107") == seen[8:108] and ask.headers["Content-Range"] == f"bytes 8-107/{len(seen)}"
        for bad in ("../kopfkino.ini", "..\\..\\kopfkino.ini", "fehlt.png", ""):
            assert ask("/api/view?type=output&filename=" + bad)[0] in (400, 403, 404), bad

        # ComfyUI works with the encrypted picture, also as an upload and as a mask
        copy = run({"photo": node("LoadImage", image=f"{new} [output]"), "save": node("SaveImage", images=["photo", 0], filename_prefix="kopie")})
        assert upload("eingabe.png", seen)[1] == {"name": "eingabe.png", "subfolder": "", "type": "input"}
        assert (base / "input" / "eingabe.png").read_bytes().startswith(MAGIC)
        assert upload("fremd.png", plain)[0] == 200 and (base / "input" / "fremd.png").read_bytes() == plain, "only what the page sends"
        assert upload("maske.png", png(64, 48, white=True))[0] == 200
        mixed = run({"photo": node("LoadImage", image="eingabe.png"), "mask": node("LoadImageMask", image="maske.png", channel="red"), "ground": node("EmptyImage", width=64, height=48, batch_size=1, color=0),
                     "both": node("ImageCompositeMasked", destination=["ground", 0], source=["photo", 0], x=0, y=0, resize_source=False, mask=["mask", 0]), "save": node("SaveImage", images=["both", 0], filename_prefix="misch")})
        from io import BytesIO
        from PIL import Image
        # Cutting out a face: exactly these pixels, nothing scaled or moved
        colors, stream = Image.merge("RGB", [Image.linear_gradient("L"), Image.linear_gradient("L").rotate(90), Image.radial_gradient("L")]), BytesIO()
        colors.save(stream, "PNG")
        assert upload("gesicht.png", stream.getvalue())[0] == 200
        face = run({"photo": node("LoadImage", image="gesicht.png"), "crop": node("ImageCropV2", image=["photo", 0], crop_region={"x": 40, "y": 24, "width": 96, "height": 96}), "mask": node("SolidMask", value=1.0, width=96, height=96),
                    "ground": node("EmptyImage", width=96, height=96, batch_size=1, color=0xd3d3d3), "whole": node("ImageCompositeMasked", destination=["ground", 0], source=["crop", 0], x=0, y=0, resize_source=False, mask=["mask", 0]),
                    "save": node("SaveImage", images=["whole", 0], filename_prefix="gesicht")})
        with Image.open(BytesIO(good("/api/view?type=output&filename=" + face))) as cut:
            assert cut.convert("RGB").tobytes() == colors.crop((40, 24, 136, 120)).tobytes()
        # A changed face back in its photo: new inside, untouched outside, soft in between
        back = run({"base": node("LoadImage", image="gesicht.png"), "new": node("EmptyImage", width=64, height=64, batch_size=1, color=0xff0000), "back": node("ImageScale", image=["new", 0], upscale_method="lanczos", width=96, height=96, crop="disabled"),
                    "full": node("SolidMask", value=1.0, width=96, height=96), "mask": node("FeatherMask", mask=["full", 0], left=8, top=0, right=8, bottom=8),
                    "whole": node("ImageCompositeMasked", destination=["base", 0], source=["back", 0], x=40, y=0, resize_source=False, mask=["mask", 0]), "save": node("SaveImage", images=["whole", 0], filename_prefix="verschoenert")})
        with Image.open(BytesIO(good("/api/view?type=output&filename=" + back))) as whole:
            whole = whole.convert("RGB")
            assert whole.getpixel((88, 48)) == whole.getpixel((88, 0)) == (255, 0, 0) and 0 < whole.getpixel((42, 48))[1] < 255
            for box in ((0, 0, 40, 256), (136, 0, 256, 256), (0, 96, 256, 256)):
                assert whole.crop(box).tobytes() == colors.crop(box).tobytes(), box
        assert upload("werkzeug.png", seen)[0] == 200 and (base / "input" / "werkzeug.png").read_bytes().startswith(MAGIC)
        clear = run({"photo": node("LoadImage", image="werkzeug.png"), "mask": node("SolidMask", value=0.0, width=64, height=48), "outside": node("InvertMask", mask=["mask", 0]), "solid": node("ThresholdMask", mask=["mask", 0], value=0.01),
                     "ground": node("EmptyImage", width=64, height=48, batch_size=1, color=0xd3d3d3), "kept": node("ImageCompositeMasked", destination=["ground", 0], source=["photo", 0], x=0, y=0, resize_source=False, mask=["solid", 0]),
                     "whole": node("JoinImageWithAlpha", image=["kept", 0], alpha=["outside", 0]), "save": node("PreviewImage", images=["whole", 0])})
        clear = good("/api/view?type=temp&filename=" + clear)
        assert clear[25] == 6 and Image.open(BytesIO(clear)).getextrema() == ((0xd3, 0xd3),) * 3 + ((0, 0),), "a mask of nothing leaves nothing, also not hidden in the file"
        test = run({**make, "save": node("PreviewImage", images=["image", 0])})
        assert (base / "temp" / test).read_bytes().startswith(MAGIC) and good("/api/view?type=temp&filename=" + test).startswith(b"\x89PNG")
        for name in (copy, mixed):
            assert Image.open(BytesIO(good("/api/view?type=output&filename=" + name))).convert("RGB").getpixel((5, 5)) == (0x11, 0x22, 0x33), name

        # Models: only what ComfyUI lists; nothing is really deleted here, it would land in the recycle bin of this computer
        for bad in ("../../kopfkino.ini", str(ini), "fehlt.safetensors", "", None):
            for model in (True, False):
                assert ask("/api/einfache-seite/delete-file", {"name": bad, "model": model})[0] == 410, (bad, model)
        assert ini.exists() and ask("/api/einfache-seite/source", {"name": "../../kopfkino.ini", "model": True})[0] == 410

        # Model pages: only the two known sites, never an address of this network
        for bad in ("http://127.0.0.1:8188/models/1", "https://civitai.com.example.com/models/1", "https://civitai.com/user/x", "https://huggingface.co@example.com/a/b", "file:///C:/models/1", "http://[", None):
            assert ask("/api/einfache-seite/page", {"url": bad})[0] == 400, bad

        # A comment in the picture, once encrypted and once not
        bare = png(300, 200, {"text": node("CLIPTextEncode", text="Bär")})
        for on in (True, False):
            assert vault(action="on" if on else "off")[0] == 200
            name = good("/api/einfache-seite/import?name=mit-notiz.png", bare)["name"]
            os.utime(bilder / name, (10**9, 10**9))
            for text in ("Erste Notiz", "  Schöne Äste 🌳\nzweite Zeile "):
                good("/api/einfache-seite/comment", {"name": name, "text": text})
                with Image.open(BytesIO(good("/api/view?type=output&filename=" + name))) as image:
                    assert image.info["Comment"] == text.strip() and image.info["prompt"] == Image.open(BytesIO(bare)).info["prompt"]
                    assert image.tobytes() == Image.open(BytesIO(bare)).tobytes()
            assert (bilder / name).read_bytes().startswith(MAGIC) == on and (bilder / name).stat().st_mtime == 10**9
            folder = Path(good("/api/einfache-seite/training", {"name": f"notiz{on}", "pictures": [{"name": name, "text": "x"}]})["folder"])
            assert b"Erste" not in (folder / "001.png").read_bytes() and b"Comment" not in (folder / "001.png").read_bytes()
            good("/api/einfache-seite/comment", {"name": name, "text": ""})
            assert good("/api/view?type=output&filename=" + name) == bare, "without a comment it is the old file again"
            for wrong in ({"name": name}, {"name": "../../kopfkino.ini", "text": "x"}, {"text": "x"}, {"name": name, "text": "\ud800"}):
                assert ask("/api/einfache-seite/comment", wrong)[0] == 410, wrong
            (bilder / name).unlink()

        # Taking LoRAs out of the settings of a picture, once encrypted and once not
        def lora(source, name):
            return node("LoraLoader", model=[source, 0], clip=[source, 1], lora_name=name, strength_model=1, strength_clip=1)
        seed = 2**63 + 1
        g = {"base": node("CheckpointLoaderSimple", ckpt_name="x"), "lora0": lora("base", "a"), "lora1": lora("lora0", "b"), "lora2": lora("lora1", "c"),
             "sample": node("KSampler", model=["lora2", 0], seed=seed), "text": node("CLIPTextEncode", clip=["lora2", 1], text="Bär")}
        picture = png(300, 200, g)
        for on in (True, False):
            assert vault(action="on" if on else "off")[0] == 200
            name = good("/api/einfache-seite/import?name=mit-lora.png", picture)["name"]
            os.utime(bilder / name, (10**9, 10**9))
            good("/api/einfache-seite/drop-loras", {"name": name, "loras": ["b", "c"]})
            kept = good("/api/view?type=output&filename=" + name)
            with Image.open(BytesIO(kept)) as image:
                now = json.loads(image.info["prompt"])
                assert image.tobytes() == Image.open(BytesIO(picture)).tobytes()
            assert now == {"base": g["base"], "lora0": g["lora0"], "sample": node("KSampler", model=["lora0", 0], seed=seed), "text": node("CLIPTextEncode", clip=["lora0", 1], text="Bär")}, now
            assert (bilder / name).read_bytes().startswith(MAGIC) == on and (bilder / name).stat().st_mtime == 10**9 and not list(bilder.glob("*.neu"))
            before = (bilder / name).read_bytes()
            for wrong in ({"name": name, "loras": ["b"]}, {"name": name}, {"name": "../../kopfkino.ini", "loras": ["b"]}, {"name": old, "loras": ["b"]}, {"loras": ["b"]}):
                assert ask("/api/einfache-seite/drop-loras", wrong)[0] == 410, wrong
            assert (bilder / name).read_bytes() == before
            (bilder / name).unlink()
        assert vault(action="on")[0] == 200

        # Training pictures are readable
        folder = Path(good("/api/einfache-seite/training", {"name": "t", "pictures": [{"name": new, "text": "x"}]})["folder"])
        assert (folder / "001.png").read_bytes().startswith(b"\x89PNG") and b"EmptyImage" not in (folder / "001.png").read_bytes()

        import zipfile
        with zipfile.ZipFile(str(folder) + ".zip") as packed:
            assert sorted(packed.namelist()) == ["001.png", "001.txt"] and packed.read("001.png") == (folder / "001.png").read_bytes()
        assert ask("/api/einfache-seite/training", {"name": "t", "pictures": [{"name": new, "text": "x"}]})[0] == 409

        # Links get the readable picture, with or without its prompt
        for keep in (True, False):
            assert good("/api/einfache-seite/share", {"names": [new], "password": "geheim12", "expires": 3600, "downloads": 1, "keep": keep})["url"]
            sent = (home / "gesendet.png").read_bytes()
            assert sent == seen if keep else sent.startswith(b"\x89PNG") and b"EmptyImage" not in sent, keep

        # Everything, there and back
        assert vault(action="encrypt")[0] == 200
        job = wait_job()
        state = good("/api/einfache-seite/vault")
        assert job["done"] == job["total"] == state["encrypted"] == state["total"] and not job["failed"], (job, state)
        assert (bilder / old).read_bytes().startswith(MAGIC) and good("/api/view?type=output&filename=" + old) == plain
        assert not [x for x in base.rglob("*.neu")] and (folder / "001.png").read_bytes().startswith(b"\x89PNG")

        # Password, after a new start
        assert ask("/api/einfache-seite/password", {"old": "", "new": "abc"})[0] == 400
        assert ask("/api/einfache-seite/password", {"old": "", "new": "geheim1"})[0] == 200
        assert vault(action="code")[0] == 400 and vault(action="code", password="geheim1")[1]["code"] == code
        again()
        assert all(b"Kopfkino ist gesperrt" in good(f"/extensions/einfache-seite/{x}.html") for x in ("index", "editor"))
        for path in ("/", "/view?type=output&filename=" + old, "/api/view?type=output&filename=" + old, "/internal/files/output", "/api/internal/files/output", "/history", "/queue", "/einfache-seite/key", "/einfache-seite/vault",
                     "/einfache-seite/settings", "/api/einfache-seite/settings", "/userdata/favorites.json", "/object_info/KSampler", "/ws", "/extensions/einfache-seite/../../view", "/einfache-seite/unlock/"):
            assert ask(path)[0] == 423, path
        assert ask("/api/prompt", {"prompt": make})[0] == ask("/api/einfache-seite/password", {"old": "", "new": ""})[0] == ask("/api/einfache-seite/vault", {"action": "decrypt"})[0] == 423
        assert ask("/api/einfache-seite/unlock", {"password": "falsch"})[0] == 400 and ask("/api/queue")[0] == 423
        assert ask("/api/einfache-seite/unlock", {"password": "geheim1"})[0] == 200 and good("/api/view?type=output&filename=" + old) == plain
        assert b"Kopfkino ist gesperrt" not in good("/extensions/einfache-seite/index.html")
        assert good("/extensions/einfache-seite/szenen.json")["Hinweis"] and ask.headers["Cache-Control"] == "no-cache"
        # A list of the user is kept as it was written, and can be removed again
        assert ask("/api/userdata/eigene-szenen.json")[0] == 404 and good("/api/userdata/eigene-szenen.json?overwrite=true", '{ "ä":\n 1 }'.encode())
        assert good("/api/userdata/eigene-szenen.json") == {"ä": 1}
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/userdata/eigene-szenen.json", method="DELETE"), timeout=30) as r:
            assert r.status == 204
        assert ask("/api/userdata/eigene-szenen.json")[0] == 404

        # The key for the waiting orders is one of its own, and comes only with an unlocked program
        answer = good("/api/einfache-seite/key")
        assert answer["on"] and len(answer["key"]) == 64 and answer == good("/api/einfache-seite/key")

        # A backup without the small key file: nothing readable, nothing overwritten, until the key is typed in
        (home / "kopfkino-tresor.json").unlink()
        again()
        state = good("/api/einfache-seite/vault")
        assert state["missing"] and not state["ready"] and state["on"], state
        assert ask("/api/view?type=output&filename=" + old)[0] == 409 and ask("/api/prompt", {"prompt": make})[0] == 409 and upload("eingabe.png", plain)[0] == 409
        assert good("/api/einfache-seite/key") == {"on": True, "key": ""}
        assert vault(action="create")[0] == 400, "a new key would hide that the old one is missing"
        assert vault(action="recover", code=code[:-1] + ("A" if code[-1] != "A" else "B"))[0] == 400
        assert vault(action="recover", code=code)[0] == 200 and good("/api/view?type=output&filename=" + old) == plain
        assert not good("/api/einfache-seite/vault")["missing"]

        assert vault(action="decrypt")[0] == 200
        assert not wait_job()["failed"] and (bilder / old).read_bytes() == plain and "Verschlüsselung=aus" in ini.read_text(encoding="utf-8-sig")
        assert good("/api/einfache-seite/vault")["encrypted"] == 0

        # Settings
        values = good("/api/einfache-seite/settings")
        assert values == {"Bilder": str(bilder), "Modelle": str(base / "models"), "SkySend": "", "Branch": "main"}, values
        for name, value in (("Bilder", "Bilder"), ("Modelle", r"C:\gibt\es\nicht"), ("SkySend", "http://x.de"), ("Branch", "test"), ("Bilder", f"{bilder}\nBranch=dev")):
            assert ask("/api/einfache-seite/settings", {**values, name: value})[0] == 400, (name, value)
        assert ask("/api/einfache-seite/settings", {**values, "Bilder": str(home / "Neuer Ördner"), "Branch": "dev"})[0] == 200
        text = ini.read_text(encoding="utf-8-sig")
        assert f"Bilder={home / 'Neuer Ördner'}\n" in text and "Branch=dev" in text and "; Kommentar" in text and (home / "Neuer Ördner").is_dir() and text.count("Bilder=") == 1
        read = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f"[Console]::OutputEncoding = [Text.Encoding]::UTF8; . '{APP.parent / 'einstellungen.ps1'}'; Get-Setting '{ini}' 'Bilder'; "
                               f"Set-Setting '{ini}' @{{}}; Get-Entry '{ini}' 'Verschlüsselung'"], capture_output=True, encoding="utf-8", check=True).stdout.split("\n")
        assert read[0].strip() == str(home / "Neuer Ördner") and read[1].strip() == "aus", read
        assert ini.read_text(encoding="utf-8-sig").count("Verschlüsselung=") == 1
        assert ask("/api/einfache-seite/restart", {})[0] == 200 and server.wait(10) == 76

        # The program ends with its last page, but only if start.ps1 started it; test_schliessen has the page's part
        env["KOPFKINO_BRANCH"] = "main"
        start()
        status = ask("/api/einfache-seite/closed", {})
        code = server.wait(25)
        assert (status[0], code) == (200, 0), (status, code, (home / "log.txt").read_text(encoding="utf-8", errors="replace")[-1500:])
        print("ok")
    finally:
        if server:
            server.kill()
            server.wait()
        shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    main()
