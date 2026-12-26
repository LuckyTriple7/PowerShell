"""Makes a Krea 2 LoRA from fal.ai usable in ComfyUI. Started by "LoRA umwandeln.cmd", only the names of the parts in the file header change."""
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # -I leaves it out
from family import detect

OLD, NEW = "base_model.model.", "diffusion_model."


class Problem(Exception):
    """Carries a text for people."""


def convert(source, target):
    """Writes a renamed copy; the source stays and nothing is ever overwritten."""
    if target.exists():
        raise Problem(f"„{target.name}“ gibt es im Ordner loras schon. Nimm bitte einen anderen Namen.")
    with open(source, "rb") as f:
        try:
            size = int.from_bytes(f.read(8), "little")
            if size > 50_000_000:
                raise ValueError
            header = json.loads(f.read(size))
            parts = [name for name in header if name != "__metadata__"]
            end = 8 + size + max(header[name]["data_offsets"][1] for name in parts)
        except (ValueError, TypeError, KeyError, IndexError):
            raise Problem("Das ist keine lesbare .safetensors-Datei. Von fal.ai brauchst du die Datei mit dieser Endung, nicht die .json.") from None
        if source.stat().st_size != end:
            raise Problem("Die Datei ist unvollständig. Lade sie bitte noch einmal herunter.")
        if all(name.startswith(NEW) for name in parts):
            raise Problem("Diese Datei passt schon. Kopiere sie einfach in den Ordner loras.")
        if detect(header) != ("krea2", True) or not all(name.startswith(OLD) for name in parts):
            raise Problem("Das ist keine Krea-2-LoRA von fal.ai. Andere Dateien kann dieses Programm nicht umwandeln.")
        text = json.dumps({name.replace(OLD, NEW, 1) if name != "__metadata__" else name: x for name, x in header.items()}, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 8)
        part = target.with_name(target.name + ".part")
        try:
            with open(part, "wb") as out:
                out.write(len(text).to_bytes(8, "little") + text)
                shutil.copyfileobj(f, out, 1 << 20)
            os.rename(part, target)  # on Windows this fails if the name was taken meanwhile
        finally:
            part.unlink(missing_ok=True)


def lora_folder(root):
    ini, models = root / "kopfkino.ini", None
    if ini.exists():
        models = re.findall(r"(?m)^[ \t]*Modelle[ \t]*=[ \t]*(\S.*)$", ini.read_text(encoding="utf-8-sig"))
    return Path(os.path.expandvars(models[-1].strip().strip('"')) if models else root / "ComfyUI" / "models") / "loras"


def main(root, file=""):
    print("Macht eine Krea-2-LoRA von fal.ai für Kopfkino passend. Das Original bleibt unverändert.\n")
    source = Path(file or input("Zieh die .safetensors-Datei in dieses Fenster und drück Enter: ").strip().strip('"'))
    folder = lora_folder(Path(root))
    if not source.is_file():
        raise Problem(f"Diese Datei gibt es nicht: {source}")
    if not folder.is_dir():
        raise Problem(f"Der Ordner für LoRAs fehlt: {folder}")
    print(f"Datei: {source}")
    name = re.sub(r'[\\/:*?"<>|]', "", input(f"Name für die LoRA (nur Enter: {source.stem}): ")).strip(" .") or source.stem
    target = folder / (name.removesuffix(".safetensors") + ".safetensors")
    convert(source, target)
    print(f"\nFertig: {target}\nKlick in Kopfkino auf „Zurücksetzen“, dann steht sie in der Liste der LoRAs.")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:3])
    except (Problem, OSError) as e:
        sys.exit(f"\nNicht umgewandelt. {e}")
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nAbgebrochen.")
