"""Settings (kopfkino.ini), encrypted pictures and the start password, all behind the cog of the page."""
import asyncio
import itertools
import json
import mimetypes
import os
import re
import threading
import time
from io import BytesIO

import folder_paths
import nodes
import numpy as np
import torch
from aiohttp import web
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from server import PromptServer

from .tresor import Tresor, TresorError, derive, key_id

HOME = os.path.dirname(os.path.abspath(folder_paths.base_path))
INI = os.path.join(HOME, "kopfkino.ini")
SWITCH = "Verschlüsselung"
NAMES = ("Bilder", "Modelle", "SkySend", "Branch")
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
UPLOADS = ("eingabe.png", "eingabe2.png", "maske.png", "haltung.png", "werkzeug.png")  # what this page sends; each overwrites the one before
AGAIN = 76  # start.ps1 reads the settings again and starts the program again
tresor = Tresor(os.path.join(HOME, "kopfkino-tresor.json"))
routes = PromptServer.instance.routes


# kopfkino.ini
def read_ini():
    try:
        with open(INI, encoding="utf-8-sig") as file:
            return file.read().splitlines()
    except FileNotFoundError:
        return []


def entry(name):
    found = [re.match(rf"\s*{name}\s*=\s*(.*)", line, re.I) for line in read_ini()]
    return next((x[1].strip().strip('"') for x in reversed(found) if x), "")


def write_ini(values):
    """Changes only these entries; comments and everything else stay. The last one of a name counts, as in einstellungen.ps1."""
    lines = read_ini()
    for name, value in values.items():
        at = [i for i, line in enumerate(lines) if re.match(rf"\s*{name}\s*=", line, re.I)]
        if at:
            lines[at[-1]] = f"{name}={value}"
        else:
            lines.append(f"{name}={value}")
    new = INI + ".neu"
    with open(new, "w", encoding="utf-8-sig", newline="\r\n") as file:
        file.write("\n".join(lines) + "\n")
    os.replace(new, INI)


switched_on = entry(SWITCH).lower() in ("an", "ein", "ja")


def wrong(values):
    """What is wrong with new settings, or "". A mistake here would keep Kopfkino from starting."""
    if set(values) != set(NAMES) or not all(isinstance(x, str) and len(x) < 1000 and x.isprintable() and '"' not in x for x in values.values()):
        return "Die Angaben sind unvollständig oder enthalten verbotene Zeichen."
    for name in ("Bilder", "Modelle"):
        path = os.path.expandvars(values[name])
        if not re.match(r"([A-Za-z]:\\.|\\\\[^\\]+\\[^\\]+)", path):
            return f"{name} braucht einen vollständigen Ordner, zum Beispiel D:\\Kopfkino\\{name}"
        try:
            if name == "Bilder":
                os.makedirs(path, exist_ok=True)
        except OSError:
            return f"Der Ordner für die Bilder lässt sich nicht anlegen: {path}"
        if not os.path.isdir(path):
            return f"Diesen Ordner gibt es nicht: {path}"
    if values["SkySend"] and not re.fullmatch(r"https://[^\s\"/?#]+(/[^\s\"?#]*)?", values["SkySend"]):
        return "SkySend braucht eine Adresse, die mit https:// beginnt."
    return "" if values["Branch"] in ("main", "dev") else "Der Zweig kann nur main oder dev sein."


@routes.get("/einfache-seite/settings")
async def get_settings(request):
    return web.json_response({name: entry(name) for name in NAMES})


@routes.post("/einfache-seite/settings")
async def post_settings(request):
    values = await request.json()
    problem = await asyncio.to_thread(wrong, values)
    if problem:
        return web.json_response({"error": problem}, status=400)
    await asyncio.to_thread(write_ini, values)
    return web.json_response({})


@routes.post("/einfache-seite/restart")
async def restart(request):
    running, waiting = PromptServer.instance.prompt_queue.get_current_queue_volatile()
    if running or waiting or job["running"]:
        return web.json_response({"error": "Es läuft noch ein Auftrag. Versuche es danach noch einmal."}, status=409)
    threading.Timer(.5, os._exit, [AGAIN]).start()  # after the answer
    return web.json_response({})


# Ends the program after the last page was closed, but only if start.ps1 started it
STARTED_HERE = "KOPFKINO_BRANCH" in os.environ
opened, ending = 0., None  # when the page was last asked for; the running end_soon()


async def end_soon():
    while True:
        await asyncio.sleep(10)  # a page that is only loaded again is back by then
        if PromptServer.instance.sockets or tresor.locked:  # every open page keeps a connection, except the one that asks for the password
            return
        running, waiting = PromptServer.instance.prompt_queue.get_current_queue_volatile()
        if not (running or waiting or job["running"] or time.monotonic() - opened < 10):
            os._exit(0)


@routes.post("/einfache-seite/closed")
async def closed(request):
    global ending
    if STARTED_HERE and (not ending or ending.done()):
        ending = asyncio.create_task(end_soon())
    return web.json_response({})


# Encrypting and decrypting everything
job = {"running": False, "encrypt": False, "done": 0, "total": 0, "failed": 0, "error": ""}
stop = threading.Event()


def all_pictures():
    """Pictures of the page, its uploads and its previews. Training pictures stay readable, other programs need them."""
    found = []
    for folder in (folder_paths.get_output_directory(), folder_paths.get_temp_directory()):
        if os.path.isdir(folder):
            found += [x.path for x in os.scandir(folder) if x.is_file() and x.name.lower().endswith(PICTURES)]
    return found + [x for x in (os.path.join(folder_paths.get_input_directory(), name) for name in UPLOADS) if os.path.isfile(x)]


def keys_of(paths):
    found = []
    for path in paths:
        try:
            found.append(key_id(path))
        except OSError:
            pass  # deleted meanwhile
    return found


def convert_all(encrypt):
    try:
        paths = all_pictures()
        job["total"] = len(paths)
        for path in paths:
            if stop.is_set():
                break
            try:
                tresor.convert(path, encrypt)
            except FileNotFoundError:
                pass  # deleted meanwhile
            except (OSError, TresorError) as err:
                job["failed"] += 1
                job["error"] = str(err) if isinstance(err, TresorError) else "Eine Datei ließ sich nicht schreiben. Ist die Platte voll oder das Bild in einem anderen Programm offen?"
            job["done"] += 1
    finally:
        job["running"] = False


def state():
    keys = keys_of(all_pictures())
    needed = {x.hex() for x in keys if x}
    return {"on": switched_on, "ready": tresor.ready, "has_key": bool(tresor.saved["current"]), "encrypted": sum(map(bool, keys)), "total": len(keys),
            "missing": bool(needed - set(tresor.secrets)) or bool(tresor.saved["current"] and not tresor.ready), "password": bool(tresor.saved["password"]), "job": dict(job)}


def act(data):
    global switched_on
    action, password = data.get("action"), data.get("password")
    if action == "create":
        if not tresor.saved["current"] and any(keys_of(all_pictures())):
            raise TresorError("Es gibt schon verschlüsselte Bilder. Gib zuerst ihren Wiederherstellungsschlüssel ein.")
        return {"code": tresor.create()}
    if action == "code":
        if tresor.saved["password"] and not (isinstance(password, str) and tresor.check(password)):
            raise TresorError("Das Passwort stimmt nicht.")
        return {"code": tresor.code()}
    if action == "recover":
        tresor.recover(str(data.get("code")), {x.hex() for x in keys_of(all_pictures()) if x})
    elif action in ("on", "encrypt"):
        if not tresor.ready:
            raise TresorError("Der Schlüssel fehlt.")
    elif action not in ("off", "decrypt", "stop"):
        raise TresorError("Unbekannte Aktion.")
    if action in ("encrypt", "decrypt") and job["running"]:
        raise TresorError("Es läuft schon.")
    if action in ("on", "off", "encrypt", "decrypt"):  # a picture made meanwhile must not end up differently
        wanted = action in ("on", "encrypt")
        write_ini({SWITCH: "an" if wanted else "aus"})
        switched_on = wanted
    if action == "stop":
        stop.set()
    if action in ("encrypt", "decrypt"):
        stop.clear()
        job.update(running=True, encrypt=action == "encrypt", done=0, total=0, failed=0, error="")
        threading.Thread(target=convert_all, args=[action == "encrypt"]).start()  # no daemon: a file being written is finished
    return {}


@routes.get("/einfache-seite/vault")
async def get_vault(request):
    return web.json_response(await asyncio.to_thread(state) if "job" not in request.query else dict(job))


@routes.post("/einfache-seite/vault")
async def post_vault(request):
    data = await request.json()
    try:
        return web.json_response(await asyncio.to_thread(act, data))
    except TresorError as err:
        return web.json_response({"error": str(err)}, status=400)
    except OSError:
        return web.json_response({"error": "kopfkino.ini oder der Schlüssel ließ sich nicht speichern."}, status=500)


@routes.get("/einfache-seite/key")
async def get_key(request):
    """A key of its own for the waiting orders, which the browser keeps: they hold prompts and photos too."""
    return web.json_response({"on": switched_on, "key": derive(tresor.secrets[tresor.saved["current"]], b"orders").hex() if tresor.ready else ""})


@routes.post("/einfache-seite/password")
async def post_password(request):
    data = await request.json()
    old, new = data.get("old"), data.get("new")
    if not isinstance(old, str) or not isinstance(new, str) or len(new) > 200 or 0 < len(new) < 4:
        return web.json_response({"error": "Das Passwort braucht mindestens 4 Zeichen."}, status=400)
    if tresor.saved["password"] and not await asyncio.to_thread(tresor.check, old):
        await asyncio.sleep(1)
        return web.json_response({"error": "Das bisherige Passwort stimmt nicht."}, status=400)
    try:
        await asyncio.to_thread(tresor.set_password, new)
    except (TresorError, OSError):
        return web.json_response({"error": "Das Passwort ließ sich nicht speichern."}, status=500)
    return web.json_response({})


def keep_import(name, data):
    """Stores a picture from elsewhere in the output folder, never over another one, and returns its new name."""
    data = tresor.decrypt(data)  # an encrypted copy comes back
    try:
        with Image.open(BytesIO(data)) as image:
            ending = {"PNG": ".png", "JPEG": ".jpg", "MPO": ".jpg", "WEBP": ".webp"}[image.format]
    except (OSError, KeyError, Image.DecompressionBombError):
        raise ValueError
    if switched_on:
        data = tresor.encrypt(data)
    stem = re.sub(r"[^\w ()+-]", "_", os.path.splitext(name)[0]).strip()[:100]
    if not stem or os.path.isreserved(stem):
        stem = "bild"
    for number in itertools.count(1):
        file = f"{stem} ({number}){ending}" if number > 1 else stem + ending
        try:
            with open(os.path.join(folder_paths.get_output_directory(), file), "xb") as target:
                target.write(data)
            return file
        except FileExistsError:
            pass


@routes.post("/einfache-seite/import")
async def post_import(request):
    try:
        return web.json_response({"name": await asyncio.to_thread(keep_import, request.query.get("name", ""), await request.read())})
    except ValueError:
        problem = "Das ist kein Bild als PNG, JPG oder WebP."
    except TresorError as err:
        problem = str(err)
    except web.HTTPRequestEntityTooLarge:
        problem = "Die Datei ist zu groß."
    except OSError:
        problem = "Das Bild ließ sich nicht speichern. Ist der Datenträger voll?"
    return web.json_response({"error": problem}, status=400)


one_try = asyncio.Lock()


@routes.post("/einfache-seite/unlock")
async def unlock(request):
    data = await request.json()
    async with one_try:  # guesses wait for each other
        try:
            if data.get("code"):
                await asyncio.to_thread(tresor.unlock_with_code, str(data["code"]))
                return web.json_response({})
            if not tresor.locked or await asyncio.to_thread(tresor.unlock, str(data.get("password"))):
                return web.json_response({})
            problem = "Das Passwort stimmt nicht."
        except TresorError as err:
            problem = str(err)
        await asyncio.sleep(1)
    return web.json_response({"error": problem}, status=400)


# What ComfyUI itself reads and writes
def sealed_path(request):
    """The picture a /view request means, if it is an encrypted one."""
    name, folder = folder_paths.annotated_filepath(request.query.get("filename", ""))
    folder = folder or folder_paths.get_directory_by_type(request.query.get("type", "output"))
    if not name or not folder:
        return None
    path = os.path.abspath(os.path.join(folder, request.query.get("subfolder", ""), os.path.basename(name)))
    return path if os.path.commonpath((os.path.abspath(folder), path)) == os.path.abspath(folder) and os.path.isfile(path) and key_id(path) else None


def shown(request):
    try:
        path = sealed_path(request)
    except (OSError, ValueError):
        return None  # ComfyUI answers
    if not path:
        return None
    # The browser must not keep a readable copy on the disk
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Content-Type": mimetypes.guess_type(path)[0] or "application/octet-stream"}
    try:
        data = tresor.read(path)
    except TresorError as err:
        return web.Response(status=409, text=str(err))
    part = re.fullmatch(r"bytes=(\d+)-(\d+)", request.headers.get("Range", ""))
    if not part or int(part[1]) >= len(data) or int(part[1]) > int(part[2]):
        return web.Response(body=data, headers=headers)
    piece = data[int(part[1]):int(part[2]) + 1]
    return web.Response(status=206, body=piece, headers={**headers, "Content-Range": f"bytes {part[1]}-{int(part[1]) + len(piece) - 1}/{len(data)}"})


async def keep_upload(request):
    """Stores a picture sent by this page encrypted, without a readable file in between."""
    post = await request.post()  # ComfyUI gets the same one if this returns None
    image = post.get("image")
    name = next((x for x in UPLOADS if x == getattr(image, "filename", "")), None)
    if not name or post.get("type", "input") != "input" or post.get("subfolder"):
        return None

    def keep():
        with open(os.path.join(folder_paths.get_input_directory(), name), "wb") as file:
            file.write(tresor.encrypt(image.file.read()))
    await asyncio.to_thread(keep)
    return web.json_response({"name": name, "subfolder": "", "type": "input"})


@web.middleware
async def protect(request, handler):
    global opened
    path = request.path.removeprefix("/api")
    if path == "/extensions/einfache-seite/index.html":
        opened = time.monotonic()
    if tresor.locked and path != "/einfache-seite/unlock":
        if path in ("/extensions/einfache-seite/index.html", "/extensions/einfache-seite/editor.html"):
            return web.FileResponse(os.path.join(os.path.dirname(__file__), "web", "gesperrt.html"))
        return web.Response(status=423, text="Kopfkino ist gesperrt. Lade die Seite neu und gib dein Passwort ein.")
    answer = None
    if request.method == "GET" and path == "/view":
        answer = await asyncio.to_thread(shown, request)
    elif request.method == "POST" and switched_on and path in ("/prompt", "/upload/image"):
        if not tresor.ready:  # better no picture than a readable one nobody expects
            return web.Response(status=409, text="Die Verschlüsselung ist an, aber der Schlüssel fehlt. Klick auf das Zahnrad oben rechts.")
        if path == "/upload/image":
            answer = await keep_upload(request)
    return await handler(request) if answer is None else answer  # an answer without extras counts as false

PromptServer.instance.app.middlewares.append(protect)

plain_save, plain_load = nodes.SaveImage.save_images, nodes.LoadImage.load_image


def save_images(self, images, filename_prefix="ComfyUI", prompt=None, extra_pnginfo=None):
    """Like SaveImage of ComfyUI, but the picture is encrypted before it reaches the disk. PreviewImage uses it too."""
    if not switched_on:
        return plain_save(self, images, filename_prefix, prompt, extra_pnginfo)
    folder, name, counter, subfolder, _ = folder_paths.get_save_image_path(filename_prefix + self.prefix_append, self.output_dir, images[0].shape[1], images[0].shape[0])
    info, results = PngInfo(), []
    for key, value in {**({"prompt": prompt} if prompt is not None else {}), **(extra_pnginfo or {})}.items():
        info.add_text(key, json.dumps(value))
    for number, image in enumerate(images, counter):
        file, memory = f"{name.replace('%batch_num%', str(number - counter))}_{number:05}_.png", BytesIO()
        Image.fromarray(np.clip(255. * image.cpu().numpy(), 0, 255).astype(np.uint8)).save(memory, "PNG", pnginfo=info, compress_level=self.compress_level)
        with open(os.path.join(folder, file), "wb") as target:
            target.write(tresor.encrypt(memory.getvalue()))
        results.append({"filename": file, "subfolder": subfolder, "type": self.type})
    return {"ui": {"images": results}, "result": (images,)}


def load_image(self, image):
    path = folder_paths.get_annotated_filepath(image)
    if not key_id(path):
        return plain_load(self, image)
    with Image.open(BytesIO(tresor.read(path))) as found:
        pixels = torch.from_numpy(np.array(found.convert("RGBA")).astype(np.float32) / 255.)[None]
        clear = "A" in found.getbands() or "transparency" in found.info
    return pixels[..., :3], 1. - pixels[..., 3] if clear else torch.zeros((1, 64, 64))

nodes.SaveImage.save_images, nodes.LoadImage.load_image = save_images, load_image
