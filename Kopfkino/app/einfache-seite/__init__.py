"""Serves web/index.html as a simple page at /extensions/einfache-seite/index.html."""
import asyncio
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import zlib
from ctypes import wintypes
from io import BytesIO
from urllib.parse import parse_qs, urlsplit

import folder_paths
import psutil
from comfyui_version import __version__ as COMFY
from aiohttp import ClientError, ClientSession, ClientTimeout, web
from PIL import Image
from server import PromptServer

from .family import detect_file
from .schutz import tresor
from .tresor import TresorError, key_id

NODE_CLASS_MAPPINGS = {}
WEB_DIRECTORY = "./web"

# Download pages call every full model a "checkpoint", so newer models are also found in that folder
for path in folder_paths.get_folder_paths("checkpoints"):
    folder_paths.add_model_folder_path("diffusion_models", path)
# Only this page reads this folder: uncensored models that could also edit photos, offered here only for text and for pictures proven to be made from text
folder_paths.add_model_folder_path("diffusion_models", os.path.join(folder_paths.base_path, "models_nur_text"))


def scan(folder):
    return {name: detect_file(folder_paths.get_full_path(folder, name) or "") for name in folder_paths.get_filename_list(folder)}


def families():
    # SDXL loads from checkpoints, the newer models from diffusion_models; a file in the wrong one of the two could not be loaded
    models = {name: found for name, found in scan("checkpoints").items() if found[0] == "SDXL"}
    models.update({name: found for name, found in scan("diffusion_models").items() if found[0] != "SDXL"})
    return {"loras": scan("loras"), "models": models}


@PromptServer.instance.routes.get("/einfache-seite/families")
async def get_families(request):
    return web.json_response(await asyncio.to_thread(families))


class CounterValue(ctypes.Structure):
    """PDH_FMT_COUNTERVALUE of the Windows API, read as a double."""
    _fields_ = [("status", wintypes.DWORD), ("value", ctypes.c_double)]


class CounterItem(ctypes.Structure):
    """PDH_FMT_COUNTERVALUE_ITEM_W of the Windows API."""
    _fields_ = [("name", wintypes.LPWSTR), ("counter", CounterValue)]


sensors, sensor_query = wintypes.HANDLE(), wintypes.HANDLE()
try:
    ctypes.windll.pdh.PdhOpenQueryW(None, None, ctypes.byref(sensor_query))
    ctypes.windll.pdh.PdhAddEnglishCounterW(sensor_query, r"\Thermal Zone Information(*)\High Precision Temperature", None, ctypes.byref(sensors))
except (AttributeError, OSError):
    pass  # the page leaves the temperature out


def board_temperature():
    """Warmest sensor Windows offers without admin rights, in Celsius, or None. It sits near the CPU, the core itself is hotter."""
    if not sensors:
        return None
    pdh, size, count = ctypes.windll.pdh, wintypes.DWORD(0), wintypes.DWORD(0)
    pdh.PdhCollectQueryData(sensor_query)
    pdh.PdhGetFormattedCounterArrayW(sensors, 0x200, ctypes.byref(size), ctypes.byref(count), None)
    data = ctypes.create_string_buffer(size.value)
    if not size.value or pdh.PdhGetFormattedCounterArrayW(sensors, 0x200, ctypes.byref(size), ctypes.byref(count), data):
        return None
    items = ctypes.cast(data, ctypes.POINTER(CounterItem))
    found = [items[i].counter.value / 10 - 273.15 for i in range(count.value) if not items[i].counter.status]
    return max((x for x in found if 0 < x < 130), default=None)  # tenths of Kelvin; 0 means no sensor


def load():
    """Usage of the whole computer, not only of this program; memory in bytes."""
    ram = psutil.virtual_memory()
    found = {"ram": [ram.total - ram.available, ram.total]}
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        *numbers, heat = out.splitlines()[0].split(",")
        gpu, used, total = (float(x) for x in numbers)
        found.update(gpu=gpu, vram=[used * 2**20, total * 2**20])
        found["gpu_temp"] = float(heat)  # last: some cards answer "[N/A]"
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        pass  # no NVIDIA card or no answer: the page leaves these two out
    return found


class FileOperation(ctypes.Structure):
    """SHFILEOPSTRUCTW of the Windows API."""
    _fields_ = [("hwnd", ctypes.c_void_p), ("func", ctypes.c_uint), ("source", ctypes.c_wchar_p), ("target", ctypes.c_wchar_p), ("flags", ctypes.c_ushort),
                ("aborted", ctypes.c_int), ("mappings", ctypes.c_void_p), ("title", ctypes.c_wchar_p)]


def recycle(path, warn=0):
    """Moves a file to the Windows recycle bin."""
    # 3 = delete; undo, no confirmation, silent, no error window. The list of files ends with a double zero
    job = FileOperation(func=3, source=path + "\0", flags=0x40 | 0x10 | 0x4 | 0x400 | warn)
    if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(job)) or job.aborted or os.path.exists(path):
        raise OSError("recycle bin refused the file")


def picture_path(name):
    """Where a picture of the output folder lies, or None. Only names the folder really contains, so no path can lead elsewhere."""
    folder = os.path.abspath(folder_paths.get_output_directory())
    return os.path.join(folder, name) if name in os.listdir(folder) and name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) else None


def recycle_picture(name):
    """Recycles one picture of the output folder; False if there is no such picture."""
    path = picture_path(name)
    if path:
        recycle(path)
    return bool(path)


def without_loras(data, names):
    """The same PNG without these LoRAs in its stored graph, every other byte unchanged; None if it does not name them."""
    at = 8
    while data.startswith(b"\x89PNG") and at < len(data):
        end = at + 12 + int.from_bytes(data[at:at + 4])
        if data[at + 4:at + 8] == b"tEXt" and data.startswith(b"prompt\0", at + 8):
            graph = json.loads(data[at + 15:end - 4])
            gone = [key for key, x in graph.items() if x["class_type"] in ("LoraLoader", "LoraLoaderModelOnly") and x["inputs"]["lora_name"] in names]
            for key in gone:
                before = graph.pop(key)["inputs"]
                # What came out of the LoRA now comes from where the LoRA got it
                for x in graph.values():
                    x["inputs"] = {field: before[("model", "clip")[value[1]]] if isinstance(value, list) and value[:1] == [key] else value for field, value in x["inputs"].items()}
            chunk = b"tEXtprompt\0" + json.dumps(graph).encode()
            return data[:at] + (len(chunk) - 4).to_bytes(4) + chunk + zlib.crc32(chunk).to_bytes(4) + data[end:] if gone else None
        at = end
    return None


COMMENT = b"iTXtComment\0"


def with_comment(data, text):
    """The same PNG with this comment instead of the old one, every other byte unchanged; None if it is no PNG."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    parts, at = [data[:8]], 8
    while at < len(data):
        end = at + 12 + int.from_bytes(data[at:at + 4])
        if not data.startswith(COMMENT, at + 4):
            parts.append(data[at:end])
        at = end
    if text:
        # Not compressed, no language, no translated keyword. In front, so the page finds it without loading the picture
        chunk = COMMENT + b"\0\0\0\0" + text.encode()
        parts.insert(2, (len(chunk) - 4).to_bytes(4) + chunk + zlib.crc32(chunk).to_bytes(4))
    return b"".join(parts)


def set_comment(name, text):
    path = picture_path(name)
    new = path and with_comment(tresor.read(path), text.replace("\0", "").strip()[:2000])
    if new:
        tresor.replace(path, tresor.encrypt(new) if key_id(path) else new, new)
    return bool(new)


@PromptServer.instance.routes.post("/einfache-seite/comment")
async def post_comment(request):
    data = await request.json()
    try:
        found = await asyncio.to_thread(set_comment, data.get("name"), data.get("text"))
    except (TypeError, AttributeError, ValueError):
        found = False
    except TresorError as err:
        return web.json_response({"error": str(err)}, status=400)
    except OSError:
        return web.json_response({"error": "Die Datei ließ sich nicht speichern."}, status=500)
    return web.json_response({}, status=200 if found else 410)


def drop_loras(name, loras):
    path = picture_path(name)
    new = path and without_loras(tresor.read(path), loras)
    if new:
        tresor.replace(path, tresor.encrypt(new) if key_id(path) else new, new)
    return bool(new)


@PromptServer.instance.routes.post("/einfache-seite/drop-loras")
async def post_drop_loras(request):
    data = await request.json()
    try:
        found = await asyncio.to_thread(drop_loras, data.get("name"), data.get("loras") or [])
    except (KeyError, IndexError, TypeError, AttributeError, ValueError):  # not written by this page
        found = False
    except TresorError as err:
        return web.json_response({"error": str(err)}, status=400)
    except OSError:
        return web.json_response({"error": "Die Datei ließ sich nicht speichern."}, status=500)
    return web.json_response({}, status=200 if found else 410)


@PromptServer.instance.routes.post("/einfache-seite/delete")
async def delete_picture(request):
    name = (await request.json()).get("name")
    try:
        found = isinstance(name, str) and await asyncio.to_thread(recycle_picture, name)
    except OSError:
        return web.json_response({}, status=500)
    return web.json_response({}, status=200 if found else 404)


def file_path(name, model):
    """Where a model or LoRA of the page lies, or None. Only names from ComfyUI's own lists, so no path can lead elsewhere."""
    def find(folder):
        return folder_paths.get_full_path(folder, name) if name in folder_paths.get_filename_list(folder) else None
    if not model:
        return find("loras")
    path = find("checkpoints")
    return path if path and detect_file(path)[0] == "SDXL" else find("diffusion_models")  # as in families()


@PromptServer.instance.routes.post("/einfache-seite/delete-file")
async def delete_file(request):
    data = await request.json()
    path = await asyncio.to_thread(file_path, data.get("name"), data.get("model"))
    if not path:
        return web.json_response({}, status=410)
    try:
        await asyncio.to_thread(recycle, path, 0x4000)  # Windows asks if the file is too big for the bin and would be gone for good
    except OSError:
        return web.json_response({}, status=500)
    return web.json_response({})


def clean_copy(source, target):
    """Saves the picture again without the stored prompt."""
    with Image.open(BytesIO(tresor.read(source))) as image:
        copy = image.convert("RGB")
    copy.info = {}
    copy.save(target)


def save_training(name, pictures):
    """Copies pictures as 001.png, 002.png, ... with a text file each into Training/<name> of the output folder, packs them also as <name>.zip and returns that folder."""
    source = os.path.abspath(folder_paths.get_output_directory())
    known = set(os.listdir(source))
    # Only names the folder really contains, so no path can lead elsewhere
    if not all(picture["name"] in known for picture in pictures):
        raise LookupError
    target = os.path.join(source, "Training", name)
    if os.path.exists(target + ".zip"):
        raise FileExistsError
    os.makedirs(target)  # fails if it exists, so nothing is ever overwritten
    try:
        for number, picture in enumerate(pictures, 1):
            path = os.path.join(target, f"{number:03}")
            clean_copy(os.path.join(source, picture["name"]), path + ".png")
            with open(path + ".txt", "w", encoding="utf-8") as file:
                file.write(" ".join(picture["text"].split()))
        shutil.make_archive(target, "zip", target)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        if os.path.exists(target + ".zip"):
            os.remove(target + ".zip")
        raise
    return target


@PromptServer.instance.routes.post("/einfache-seite/training")
async def post_training(request):
    data = await request.json()
    name, pictures = data.get("name"), data.get("pictures")
    if not isinstance(name, str) or not re.fullmatch(r"[\w-]([\w -]{0,58}[\w-])?", name) or os.path.isreserved(name) or not pictures:
        return web.json_response({}, status=400)
    try:
        return web.json_response({"folder": await asyncio.to_thread(save_training, name, pictures)})
    except LookupError:
        return web.json_response({}, status=404)
    except FileExistsError:
        return web.json_response({}, status=409)
    except (OSError, TresorError):
        return web.json_response({}, status=500)


CIVITAI = "https://civitai.com"


def checksum(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


@PromptServer.instance.routes.post("/einfache-seite/source")
async def find_source(request):
    """Asks Civitai for the page of a model or LoRA. Only the checksum of the file is sent, and only when someone clicks."""
    data = await request.json()
    path = await asyncio.to_thread(file_path, data.get("name"), data.get("model"))
    if not path:
        return web.json_response({}, status=410)
    try:
        digest = await asyncio.to_thread(checksum, path)
    except OSError:
        return web.json_response({}, status=410)
    try:
        async with ClientSession(timeout=ClientTimeout(total=30)) as session, session.get(f"{CIVITAI}/api/v1/model-versions/by-hash/{digest}") as answer:
            if answer.status == 404:
                return web.json_response({"sha256": digest}, status=404)
            answer.raise_for_status()
            found = await answer.json()
        url = f"{CIVITAI}/models/{int(found['modelId'])}?modelVersionId={int(found['id'])}"
        said = found.get("trainedWords")
        words = [" ".join(x.split()).strip(" ,")[:500] for x in said if isinstance(x, str)] if isinstance(said, list) else []
        return web.json_response({"url": url, "title": str(found["model"]["name"]), "sha256": digest, "words": [x for x in words if x],
                                  "base": str(found.get("baseModel") or "")[:60]})
    except (ClientError, OSError, ValueError, KeyError, TypeError):  # a timeout is an OSError too
        return web.json_response({"sha256": digest}, status=502)


@PromptServer.instance.routes.post("/einfache-seite/page")
async def read_page(request):
    """The description of a model at Civitai or Hugging Face, only when someone clicks. ComfyUI's --offline keeps the page itself from asking."""
    try:
        url = urlsplit(str((await request.json()).get("url")))
        host = (url.hostname or "").removeprefix("www.")
    except (ValueError, AttributeError):
        return web.json_response({}, status=400)
    civitai = host in ("civitai.com", "civitai.red", "civitai.green") and re.match(r"/models/(\d+)", url.path)
    face = host == "huggingface.co" and re.match(r"/([\w.-]+/[\w.-]+)", url.path)
    if not civitai and not face:
        return web.json_response({}, status=400)
    source = f"{CIVITAI}/api/v1/models/{civitai[1]}" if civitai else f"https://huggingface.co/{face[1]}/raw/main/README.md"
    try:
        async with ClientSession(timeout=ClientTimeout(total=30)) as session, session.get(source) as answer:
            if answer.status in (401, 403, 404):
                return web.json_response({}, status=404)
            answer.raise_for_status()
            if face:
                return web.json_response({"texts": [await answer.text()]})
            found = await answer.json()
        versions, wanted = found.get("modelVersions") or [{}], parse_qs(url.query).get("modelVersionId")
        version = next((x for x in versions if [str(x.get("id"))] == wanted), versions[0])
        return web.json_response({"texts": [str(x.get("description") or "") for x in (version, found)]})
    except (ClientError, OSError, ValueError, AttributeError, TypeError):  # a timeout is an OSError too
        return web.json_response({}, status=502)


BRANCH = "dev" if os.environ.get("KOPFKINO_BRANCH") == "dev" else "main"
NEWEST = {
    "kopfkino": (f"https://raw.githubusercontent.com/LuckyTriple7/PowerShell/{BRANCH}/Kopfkino/Install-Kopfkino.ps1", r"(?m)^\$version = '([\d.]+)'"),
    "comfy": ("https://api.github.com/repos/Comfy-Org/ComfyUI/releases/latest", r'"tag_name":\s*"v([\d.]+)"'),
}


async def newest(session, url, pattern):
    """The version number at this address, "" if there is none, None if it could not be read."""
    try:
        async with session.get(url) as answer:
            if answer.status == 404:
                return ""
            answer.raise_for_status()
            found = re.search(pattern, await answer.text())
        return found and found[1]
    except (ClientError, OSError, ValueError):  # a timeout is an OSError too
        return None


@PromptServer.instance.routes.get("/einfache-seite/version")
async def get_version(request):
    """What is installed; GitHub is only asked for newer versions when someone clicks."""
    found = {"comfy": COMFY, "branch": BRANCH}
    if "check" in request.query:
        async with ClientSession(timeout=ClientTimeout(total=15)) as session:
            found["newest"] = dict(zip(NEWEST, await asyncio.gather(*(newest(session, *x) for x in NEWEST.values()))))
    return web.json_response(found)


# Sharing over a SkySend server is optional: without an address in kopfkino.ini the page does not offer it
SKYSEND = os.environ.get("KOPFKINO_SKYSEND", "")
sharing = None  # the running upload


def skysend():
    """The SkySend program, which encrypts and uploads, or None. Its installer uses this folder."""
    path = os.path.expanduser(r"~\.skysend\bin\skysend.exe")
    return path if os.path.isfile(path) else shutil.which("skysend")


def stop_sharing():
    if sharing and sharing.poll() is None:
        sharing.kill()


def share(names, password, expires, downloads, keep):
    """Uploads pictures and returns what SkySend prints: its result, or its error. Without a valid login it opens the browser and waits."""
    global sharing
    source = os.path.abspath(folder_paths.get_output_directory())
    known = set(os.listdir(source))
    # Only names the folder really contains, so no path can lead elsewhere
    if not all(name in known and name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) for name in names):
        raise LookupError
    with tempfile.TemporaryDirectory(prefix="kopfkino-") as folder:
        files = [os.path.join(source, name) for name in names]
        for number, path in enumerate(files):
            if not keep or key_id(path):
                os.mkdir(os.path.join(folder, str(number)))  # a.png and a.jpg would both become a.png
                if keep:
                    files[number] = os.path.join(folder, str(number), os.path.basename(path))
                    with open(files[number], "wb") as file:
                        file.write(tresor.read(path))
                else:
                    files[number] = os.path.join(folder, str(number), os.path.splitext(os.path.basename(path))[0] + ".png")
                    clean_copy(path, files[number])
        stop_sharing()  # one that still waits for a login nobody finished
        # shortcut: other programs of this Windows user can read the password while the upload runs, until SkySend takes it another way
        job = sharing = subprocess.Popen([skysend(), "upload", *files, "--json", "--server", SKYSEND, f"--password={password}", "--expires", f"{expires}s", "--downloads", str(downloads)],
                                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            out, err = job.communicate(timeout=1800)
        except subprocess.TimeoutExpired:
            job.kill()
            job.communicate()
            return {"error": "timeout"}
    for line in reversed((err if job.returncode else out).splitlines()):
        try:
            found = json.loads(line)
        except ValueError:
            continue  # the login writes plain text
        if isinstance(found, dict):
            return {"url": found["url"]} if "url" in found else {"error": str(found.get("error", ""))}
    return {"error": ""}


@PromptServer.instance.routes.get("/einfache-seite/share")
async def get_share(request):
    if "options" not in request.query:
        return web.json_response({"server": SKYSEND})
    try:
        async with ClientSession(timeout=ClientTimeout(total=15)) as session, session.get(f"{SKYSEND}/api/config") as answer:
            answer.raise_for_status()
            found = await answer.json()
        return web.json_response({"installed": bool(skysend()), "expires": [int(x) for x in found["fileExpireOptions"]], "expire": int(found["fileDefaultExpire"]),
                                  "downloads": [int(x) for x in found["fileDownloadOptions"]], "download": int(found["fileDefaultDownload"])})
    except (ClientError, OSError, ValueError, KeyError, TypeError):
        return web.json_response({}, status=502)


@PromptServer.instance.routes.post("/einfache-seite/share")
async def post_share(request):
    data = await request.json()
    names, password, expires, downloads = (data.get(x) for x in ("names", "password", "expires", "downloads"))
    if not (SKYSEND and isinstance(names, list) and 0 < len(names) <= 100 and isinstance(password, str) and 8 <= len(password) <= 200 and password.isprintable()
            and type(expires) is int and type(downloads) is int):
        return web.json_response({}, status=400)
    if not skysend():
        return web.json_response({}, status=410)
    try:
        found = await asyncio.to_thread(share, names, password, expires, downloads, data.get("keep") is True)
    except LookupError:
        return web.json_response({}, status=404)
    except (OSError, TresorError):
        return web.json_response({}, status=500)
    return web.json_response(found, status=502 if "error" in found else 200)


@PromptServer.instance.routes.delete("/einfache-seite/share")
async def delete_share(request):
    stop_sharing()
    return web.json_response({})


psutil.cpu_percent()  # the first call only starts the measurement


@PromptServer.instance.routes.get("/einfache-seite/load")
async def get_load(request):
    # psutil measures per thread since that thread's last call, so not in the changing worker threads
    return web.json_response({"cpu": psutil.cpu_percent(), "cpu_temp": board_temperature(), **await asyncio.to_thread(load)})


# When the graphics memory runs out, ComfyUI's only working thread can die while its server lives on: the job then
# "runs" forever and nothing can be started any more. The driver error sticks to the process, so only a new one helps;
# start.ps1 starts it on this exit code.
RESTART = 75
report_thread = threading.excepthook


def end_without_worker(crash):
    report_thread(crash)
    if crash.thread and "prompt_worker" in crash.thread.name:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(RESTART)


threading.excepthook = end_without_worker


async def always_fresh(request, response):
    # Without this a browser may show an old page after an update
    if request.path.startswith("/extensions/einfache-seite/"):
        response.headers["Cache-Control"] = "no-cache"

PromptServer.instance.app.on_response_prepare.append(always_fresh)
