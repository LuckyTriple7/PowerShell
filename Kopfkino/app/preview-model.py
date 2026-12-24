"""Converts the small preview model to float32; ComfyUI would scale a float16 file wrongly for Krea 2."""
import sys

from safetensors.torch import load_file, save_file

source, target = sys.argv[1:]
save_file({name: x.float().contiguous() for name, x in load_file(source).items()}, target)
