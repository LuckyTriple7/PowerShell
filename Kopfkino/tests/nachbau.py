"""Kopfkino in a browser with a ComfyUI that only pretends: it stores the node graph of every job in a small PNG."""
import json
import re
import struct
import zlib
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1] / "app" / "einfache-seite"
CODE = "ABCD-EFGH-JKMN-PQRS-TVWX-YZ01-2345"
SITE = "http://127.0.0.1:8999"
KREA, FLUX, ZIMAGE, CHROMA, SDXL = ("krea2_turbo_nvfp4.safetensors", "flux3_klein_fp8_scaled.safetensors", "z_image_turbo_nvfp4.safetensors",
                                    "Chroma1-HD-fp8mixed.safetensors", "sd_xl_base_1.0.safetensors")
KLEIN, ANIMA = "flux-2-klein-4b-fp8.safetensors", "anima-turbo-v1.2.safetensors"
QWEN, REBUILT = "umbau_qwen.safetensors", "umbau_krea.safetensors"
FAMILIES = {KREA: "krea2", FLUX: "flux3", KLEIN: "flux2klein", ANIMA: "anima", ZIMAGE: "zimage", CHROMA: "chroma", SDXL: "SDXL", QWEN: "qwen21", REBUILT: "krea2"}
POSE_LORA = "krea2_turbo_openpose_controlnet.safetensors"
LORAS = {"stil.safetensors": "krea2", "zweite.safetensors": "krea2", "alt.safetensors": "SDXL", "krea2_identity_edit_v2_r128.safetensors": "krea2", "krea2_general_edit_v2_r128.safetensors": "krea2", POSE_LORA: "krea2"}
# node: (field, files)
OPTIONS = {
    "LoraLoaderModelOnly": ("lora_name", list(LORAS)),
    "UNETLoader": ("unet_name", [KREA, FLUX, KLEIN, ANIMA, ZIMAGE, CHROMA, "seedvr2_3b_int8_convrot.safetensors", "rt_detr_v4-x-hgnet_fp16.safetensors"]),
    "VAELoader": ("vae_name", ["seedvr2_ema_vae_fp16.safetensors"]),
    "CheckpointLoaderSimple": ("ckpt_name", [SDXL, "sam3.1_multiplex_fp16.safetensors", "sdpose_wholebody_fp16.safetensors"]),
    "LoadBackgroundRemovalModel": ("bg_removal_name", ["birefnet.safetensors"]),
}


def png(width=64, height=64, graph=None, white=False, spot=None):
    """spot: a white rectangle on black as x, y, width, height"""
    def part(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    text = part(b"tEXt", b"prompt\0" + json.dumps(graph).encode()) if graph else b""
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + text
            + part(b"IDAT", zlib.compress(b"".join(b"\0" + (b"\0\0\0" * spot[0] + b"\xff\xff\xff" * spot[2] + b"\0\0\0" * (width - spot[0] - spot[2]) if y in range(spot[1], spot[1] + spot[3]) else b"\0\0\0" * width) for y in range(height)) if spot
                   else (b"\0" + (b"\xff\xff\xff" if white else b"\x50\x80\xb0") * width) * height)) + part(b"IEND", b""))


def file(name, content):
    return {"name": name, "mimeType": "image/png", "buffer": content}


# What ComfyUI sends with --offline: the page may not ask any other address
OFFLINE = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self'; connect-src 'self' data: blob:; frame-src 'self'; object-src 'self';"


class Kopfkino:
    def __init__(self, page, missing):
        self.page, self.missing = page, missing
        self.jobs, self.pictures, self.stored, self.uploads, self.errors = [], {}, {}, {}, []
        self.deleted, self.posts = [], []
        self.file_status = 200  # answer when a model or LoRA is deleted
        self.failure = None  # what the next job reports instead of a picture
        self.settings = {"Bilder": "D:\\Bilder", "Modelle": "D:\\Modelle", "SkySend": "", "Branch": ""}
        self.vault = {"on": False, "ready": False, "has_key": False, "encrypted": 0, "total": 3, "missing": False, "password": False,
                      "job": {"running": False, "encrypt": True, "done": 0, "total": 0, "failed": 0, "error": ""}}
        self.password = ""
        self.pages = {}  # what a model page says: address -> its texts, or a status
        self.source = {}  # what Civitai says about a file: (answer, status)
        self.found = png(white=True)  # what searching a picture or a preview gives
        self.running = False  # jobs never finish while this is set

    def answer(self, route):
        request, url = route.request, urlsplit(route.request.url)
        path, query = unquote(url.path), {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()}

        def reply(data, status=200):
            route.fulfill(status=status, json=data)
        if url.scheme == "blob":
            return route.continue_()
        if path.startswith("/api/"):
            path = path.removeprefix("/api")
        elif not path.startswith(("/extensions/", "/internal/")) and path != "/favicon.ico":
            self.errors.append(f"address without /api: {request.method} {path}")  # ComfyUI is going to remove these
        if path == "/extensions/einfache-seite/index.html":
            return route.fulfill(path=APP / "web" / "index.html", headers={"content-type": "text/html; charset=utf-8", "content-security-policy": OFFLINE})
        if path == "/extensions/einfache-seite/editor.html":
            return route.fulfill(path=APP / "web" / "editor.html", headers={"content-type": "text/html; charset=utf-8", "content-security-policy": OFFLINE})
        if path == "/extensions/einfache-seite/listen.js":
            return route.fulfill(path=APP / "web" / "listen.js", content_type="text/javascript; charset=utf-8")
        if path in ("/extensions/einfache-seite/szenen.json", "/extensions/einfache-seite/charaktere.json"):
            return route.fulfill(path=APP / "web" / path.rsplit("/", 1)[1], content_type="application/json")
        if path == "/einfache-seite/families":
            return reply({"loras": {k: [v, True, "dat1" if k == "zweite.safetensors" else ""] for k, v in LORAS.items() if k not in self.missing},
                          "models": {k: [v, False, ""] for k, v in FAMILIES.items() if k not in self.missing}})
        if path == "/einfache-seite/load":
            return reply({"cpu": 5, "cpu_temp": 40, "ram": [1, 2]})
        if path == "/einfache-seite/version":
            return reply({"comfy": "0.50.0", "branch": "dev"})
        if path == "/einfache-seite/share":
            return reply({"server": ""})
        if path in ("/einfache-seite/settings", "/einfache-seite/vault", "/einfache-seite/password", "/einfache-seite/restart"):
            return self.behind_the_cog(path.rsplit("/", 1)[1], request, query, reply)
        if path == "/einfache-seite/key":
            return reply({"on": self.vault["on"], "key": "ab" * 32 if self.vault["ready"] else ""})
        if path == "/einfache-seite/page":
            page = self.pages.get(request.post_data_json["url"], 404)
            return reply({}, page) if isinstance(page, int) else reply({"texts": page})
        if path == "/einfache-seite/source":
            self.posts.append(("source", request.post_data_json))
            return reply(*self.source.get(request.post_data_json["name"], ({"sha256": "00"}, 404)))
        if path == "/einfache-seite/training":
            self.posts.append(("training", request.post_data_json))
            return reply({"folder": "D:\\Bilder\\Training\\x"})
        if path == "/einfache-seite/delete":
            name = request.post_data_json["name"]
            self.deleted.append(name)
            return reply({}, 200 if self.pictures.pop(name, None) else 404)
        if path == "/einfache-seite/closed":
            return reply({})
        if path == "/einfache-seite/import":
            self.pictures[query["name"]] = request.post_data_buffer
            return reply({"name": query["name"]})
        if path == "/einfache-seite/comment":
            sent = request.post_data_json
            self.posts.append(("comment", sent))
            if self.file_status == 200:
                chunk = b"iTXtComment\0\0\0\0\0" + sent["text"].encode()
                old = self.pictures[sent["name"]]
                self.pictures[sent["name"]] = old[:33] + struct.pack(">I", len(chunk) - 4) + chunk + struct.pack(">I", zlib.crc32(chunk)) + old[33:]
            return reply({}, self.file_status)
        if path == "/einfache-seite/drop-loras":
            self.posts.append(("drop-loras", request.post_data_json))
            if self.file_status == 200:
                self.pictures[request.post_data_json["name"]] = self.found
            return reply({}, self.file_status)
        if path == "/einfache-seite/delete-file":
            self.posts.append(("delete-file", request.post_data_json))
            return reply({}, self.file_status)
        if path == "/object_info/ConditioningKrea2Rebalance":
            return reply({"ConditioningKrea2Rebalance": {}})
        if path == "/object_info/KSampler":
            lists = {"sampler_name": [["euler", "er_sde", "res_multistep", "dpmpp_2m"]], "scheduler": [["simple", "karras", "beta"]]}
            return reply({"KSampler": {"input": {"required": lists}}})
        if path.startswith("/object_info/"):
            node = path.rsplit("/", 1)[1]
            field, names = OPTIONS[node]
            return reply({node: {"input": {"required": {field: [[x for x in names if x not in self.missing]]}}}})
        if path.startswith("/userdata/"):
            if request.method == "POST":
                self.stored[path] = request.post_data_json
                return reply({})
            if request.method == "DELETE":
                return route.fulfill(status=204 if self.stored.pop(path, None) else 404)
            return reply(self.stored.get(path, {}), 200 if path in self.stored else 404)
        if path == "/upload/image":
            body = request.post_data_buffer
            name = re.search(rb'filename="([^"]+)"', body)[1].decode()
            self.uploads[name] = body[body.index(b"\r\n\r\n") + 4:]
            return reply({"name": name})
        if path == "/prompt":
            self.jobs.append(request.post_data_json["prompt"])
            return reply({"prompt_id": str(len(self.jobs) - 1)})
        if path.startswith("/history/"):
            return reply(self.history(path.rsplit("/", 1)[1]))
        if path == "/queue" and request.method == "GET":
            return reply({"queue_running": [[0, str(len(self.jobs) - 1)]] if self.running else [], "queue_pending": []})
        if path in ("/queue", "/interrupt", "/free"):
            self.posts.append((path, request.post_data_json))
            return route.fulfill(body="")
        if path == "/internal/files/output":
            return reply([f"{x} [output]" for x in reversed(self.pictures)])
        if path == "/view":
            found = self.pictures.get(query["filename"]) if query.get("type") == "output" else self.found
            return route.fulfill(body=found, content_type="image/png") if found else route.fulfill(status=404)
        if path.endswith((".json", ".js", ".ico")):
            return route.fulfill(status=404)
        self.errors.append(f"unknown address: {request.method} {path}")
        route.fulfill(status=404)

    def behind_the_cog(self, what, request, query, reply):
        """Like schutz.py, which echt.py tests with the real program."""
        vault, job = self.vault, self.vault["job"]
        if request.method == "GET":
            if what == "settings":
                return reply(self.settings)
            if "job" in query and job["running"]:
                job["done"] += 1
                if job["done"] >= job["total"]:
                    job["running"], vault["encrypted"] = False, vault["total"] if job["encrypt"] else 0
            return reply(job if "job" in query else vault)
        data = request.post_data_json
        self.posts.append((what, data))
        if what == "settings":
            if data["Bilder"] == "falsch":
                return reply({"error": "Diesen Ordner gibt es nicht."}, 400)
            self.settings = data
        elif what == "password":
            if data["old"] != self.password:
                return reply({"error": "Das bisherige Passwort stimmt nicht."}, 400)
            self.password, vault["password"] = data["new"], bool(data["new"])
        elif what == "vault":
            action = data["action"]
            if action in ("create", "code"):
                if action == "code" and data.get("password", "") != self.password:
                    return reply({"error": "Das Passwort stimmt nicht."}, 400)
                vault["has_key"] = vault["ready"] = True
                return reply({"code": CODE})
            if action == "recover":
                if data["code"] != CODE:
                    return reply({"error": "Da ist ein Tippfehler im Schlüssel."}, 400)
                vault["missing"] = False
            if action in ("on", "off", "encrypt", "decrypt"):
                vault["on"] = action in ("on", "encrypt")
            if action in ("encrypt", "decrypt"):
                job.update(running=True, encrypt=action == "encrypt", done=0, total=vault["total"])
            if action == "stop":
                job["running"], vault["encrypted"] = False, 1
        return reply({})

    def history(self, number):
        if self.running or self.failure == "gone":
            return {}
        if self.failure:
            return {number: {"outputs": {}, "status": {"messages": [["execution_error", {"exception_message": self.failure, "exception_type": "torch.OutOfMemoryError"}]]}}}
        graph = self.jobs[int(number)]
        save = graph["save"]
        if save["class_type"] == "PreviewImage":
            return {number: {"outputs": {"save": {"images": [{"filename": f"probe{number}.png", "subfolder": "", "type": "temp"}]}}}}
        name = f"{save['inputs']['filename_prefix']}_{int(number):05}_.png"
        size = graph.get("latent", {}).get("inputs", {})
        self.pictures.setdefault(name, png(size.get("width", 64), size.get("height", 64), graph))
        return {number: {"outputs": {"save": {"images": [{"filename": name, "subfolder": "", "type": "output"}]}}}}

    def open(self):
        self.page.goto(f"{SITE}/extensions/einfache-seite/index.html")
        self.ready()

    def ready(self):
        self.page.wait_for_function("document.querySelectorAll('.lora').length")
        self.page.evaluate("lorasReady")
        self.page.evaluate("samplersReady")

    def clear(self):
        self.page.click("#clear")
        self.ready()

    def create(self, text=None, button="#go", jobs=1):
        """Starts the form and returns the graphs of the jobs it made."""
        before = len(self.jobs)
        if text:
            self.page.fill("#scene", text)
        self.page.evaluate("document.querySelector('#status').textContent = ''")
        self.page.click(button)
        self.page.wait_for_function("!working && document.querySelector('#status').textContent")
        made = self.jobs[before:]
        assert len(made) == jobs, f"{len(made)} jobs instead of {jobs}: {self.text('#status')}"
        return made

    def gallery(self, picture=None):
        """Opens "Meine Bilder" again, so it reads the folder; with a name also the large view."""
        self.page.evaluate("document.querySelector('#gallery').open = false")
        self.page.wait_for_function("!document.querySelector('#thumbs').children.length")
        self.page.evaluate("document.querySelector('#gallery').open = true")
        self.page.wait_for_function(f"document.querySelectorAll('#thumbs > div').length === {len(self.pictures)}")
        if picture:
            self.page.click(f'#thumbs > div[data-name="{picture}"] .open')
            self.page.wait_for_selector("#reuseBox:not([hidden])")

    def text(self, where):
        return self.page.text_content(where)

    def value(self, where):
        return self.page.input_value(where)

    def wait_text(self, where, words):
        self.page.wait_for_function("([where, words]) => document.querySelector(where).textContent.includes(words)", arg=[where, words])

    def shown(self):
        return [x.get_attribute("data-name") for x in self.page.query_selector_all("#thumbs > div") if x.is_visible()]


@contextmanager
def kopfkino(missing=(), width=1500):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
        page.set_default_timeout(8000)
        k = Kopfkino(page, missing)
        # The page asks every 1.5 s for the result; here it is there at once
        page.add_init_script("const realTimeout = setTimeout; window.setTimeout = (f, ms, ...x) => realTimeout(f, ms === 1500 ? 50 : ms, ...x);")
        page.on("pageerror", lambda e: k.errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.route("**/*", k.answer)
        page.route_web_socket("**/ws*", lambda ws: None)
        k.open()
        yield k
        assert not k.errors, k.errors
        browser.close()
