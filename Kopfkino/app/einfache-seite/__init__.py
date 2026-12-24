"""Serves web/index.html as a simple page at /extensions/einfache-seite/index.html."""
import asyncio
import ctypes
import hashlib
import os
import re
import shutil
import subprocess
from ctypes import wintypes

import folder_paths
import psutil
from aiohttp import ClientError, ClientSession, ClientTimeout, web
from PIL import Image
from server import PromptServer

from .family import detect_file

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


def recycle(name):
    """Moves one picture of the output folder to the Windows recycle bin; False if there is no such picture."""
    folder = os.path.abspath(folder_paths.get_output_directory())
    # Only names the folder really contains, so no path can lead elsewhere
    if name not in os.listdir(folder) or not name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        return False
    path = os.path.join(folder, name)
    # 3 = delete; undo, no confirmation, silent, no error window. The list of files ends with a double zero
    job = FileOperation(func=3, source=path + "\0", flags=0x40 | 0x10 | 0x4 | 0x400)
    if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(job)) or job.aborted or os.path.exists(path):
        raise OSError("recycle bin refused the file")
    return True


@PromptServer.instance.routes.post("/einfache-seite/delete")
async def delete_picture(request):
    name = (await request.json()).get("name")
    try:
        found = isinstance(name, str) and await asyncio.to_thread(recycle, name)
    except OSError:
        return web.json_response({}, status=500)
    return web.json_response({}, status=200 if found else 404)


def save_training(name, pictures):
    """Copies pictures as 001.png, 002.png, ... with a text file each into Training/<name> of the output folder and returns that folder."""
    source = os.path.abspath(folder_paths.get_output_directory())
    known = set(os.listdir(source))
    # Only names the folder really contains, so no path can lead elsewhere
    if not all(picture["name"] in known for picture in pictures):
        raise LookupError
    target = os.path.join(source, "Training", name)
    os.makedirs(target)  # fails if it exists, so nothing is ever overwritten
    try:
        for number, picture in enumerate(pictures, 1):
            path = os.path.join(target, f"{number:03}")
            with Image.open(os.path.join(source, picture["name"])) as image:
                copy = image.convert("RGB")
            copy.info = {}  # without the stored prompt
            copy.save(path + ".png")
            with open(path + ".txt", "w", encoding="utf-8") as file:
                file.write(" ".join(picture["text"].split()))
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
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
    except OSError:
        return web.json_response({}, status=500)


CIVITAI = "https://civitai.com"


def checksum(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


@PromptServer.instance.routes.post("/einfache-seite/source")
async def find_source(request):
    """Asks Civitai for the page of a model or LoRA. Only the checksum of the file is sent, and only when someone clicks."""
    data = await request.json()
    name, folders = data.get("name"), ("checkpoints", "diffusion_models") if data.get("model") else ("loras",)
    # Only names from ComfyUI's own lists, so no path can lead elsewhere
    folder = next((x for x in folders if name in folder_paths.get_filename_list(x)), None)
    path = folder and folder_paths.get_full_path(folder, name)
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
        return web.json_response({"url": url, "title": str(found["model"]["name"]), "sha256": digest})
    except (ClientError, OSError, ValueError, KeyError, TypeError):  # a timeout is an OSError too
        return web.json_response({"sha256": digest}, status=502)


psutil.cpu_percent()  # the first call only starts the measurement


@PromptServer.instance.routes.get("/einfache-seite/load")
async def get_load(request):
    # psutil measures per thread since that thread's last call, so not in the changing worker threads
    return web.json_response({"cpu": psutil.cpu_percent(), "cpu_temp": board_temperature(), **await asyncio.to_thread(load)})


async def always_fresh(request, response):
    # Without this a browser may show an old page after an update
    if request.path.startswith("/extensions/einfache-seite/"):
        response.headers["Cache-Control"] = "no-cache"

PromptServer.instance.app.on_response_prepare.append(always_fresh)
