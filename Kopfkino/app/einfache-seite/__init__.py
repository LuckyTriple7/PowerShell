"""Serves web/index.html as a simple page at /extensions/einfache-seite/index.html."""
import asyncio
import ctypes
import os
import subprocess

import folder_paths
import psutil
from aiohttp import web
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


def load():
    """Usage of the whole computer, not only of this program; memory in bytes."""
    ram = psutil.virtual_memory()
    found = {"ram": [ram.total - ram.available, ram.total]}
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        gpu, used, total = (float(x) for x in out.splitlines()[0].split(","))
        found.update(gpu=gpu, vram=[used * 2**20, total * 2**20])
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


psutil.cpu_percent()  # the first call only starts the measurement


@PromptServer.instance.routes.get("/einfache-seite/load")
async def get_load(request):
    # psutil measures per thread since that thread's last call, so not in the changing worker threads
    return web.json_response({"cpu": psutil.cpu_percent(), **await asyncio.to_thread(load)})
