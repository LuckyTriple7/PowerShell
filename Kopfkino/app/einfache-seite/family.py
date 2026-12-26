"""Tells which image model a .safetensors file (LoRA or full model) was made for."""
import json
import re

# Structure is checked before metadata: every file has it, and it decides whether ComfyUI can use the file at all
STRUCTURE = [
    ("Chroma Radiance", r"nerf_(blocks|image_embedder|final_layer)"),  # works on pixels and needs another setup
    ("chroma", r"distilled_guidance_layer"),
    ("krea2", r"txt_?fusion|text_?fusion|(^|_)blocks_\d+_attn_(w[qkvo]|gate|to_gate)(_|$)"),
    # Diffusers names: ComfyUI has no mapping for them and would silently ignore the LoRA
    ("FLUX 3, aber in einem Format, das ComfyUI nicht liest", r"mode_blocks_(\w+_)?\d+_(attn_to|ff_linear)"),
    ("qwen21", r"txt_in_text_norm|img_mlp_(gate_layer|gate_up|proj)(_|$)"),
    ("SDXL", r"^conditioner_embedders_1_|^lora_te2_|(input_blocks_[78]|down_blocks_2|middle_block|mid_block)_.*transformer_blocks_9_"),
    ("flux3", r"mode_blocks_|(^|_)single_blocks_\d+_(q_proj|k_proj|v_proj|qkv|mlp_in|mlp_out|attn_out)(_|$)"),
    ("zimage", r"noise_refiner_|context_refiner_|(^|_)layers_\d+_(attention|feed_forward|adaLN)"),
    ("anima", r"llm_adapter|(^|_)blocks_\d+_((self|cross)_attn_(q|k|v|output)_proj|mlp_layer[12]|adaln_modulation)(_|$)"),
]
NAMES = [("krea", "krea2"), ("chroma", "chroma"), ("flux3", "flux3"), ("zimage", "zimage"), ("sdxl|stablediffusionxl", "SDXL"), ("flux2klein(base)?4b", "flux2klein"), ("flux2", "FLUX 2"), ("flux1", "FLUX 1"),
         ("minimaxh3", "MiniMax H3"), ("qwen", "Qwen-Image"), ("wan", "Wan"), ("sdv1|sd1|stablediffusionv1", "SD 1.5")]
LORA = re.compile(r"lora|lokr|hada|dora|\.diff(_b)?$|\.alpha$")


def is_klein_4b(header):
    """All FLUX models name their parts alike, only the sizes of FLUX.2 Klein 4B differ. 18432 also occurs in FLUX 1, but not in these parts."""
    return any(27648 in (size := part.get("shape", [])) or 18432 in size and re.search(r"_mlp[._]0[._]|ff(_context)?[._]linear_in", name)
               for name, part in header.items() if name != "__metadata__" and re.search(r"(single|double|transformer)_blocks", name))


def detect(header):
    """Returns (family or readable name, is_lora)."""
    meta = header.get("__metadata__") or {}
    keys = [k for k in header if k != "__metadata__"]
    is_lora = any(LORA.search(k) for k in keys)
    flat = [k.replace(".", "_") for k in keys]
    for name, pattern in STRUCTURE:
        if any(re.search(pattern, k) for k in flat):
            return name, is_lora
    if is_klein_4b(header):
        return "flux2klein", is_lora
    said = re.sub(r"[^a-z0-9]", "", f"{meta.get('ss_base_model_version', '')} {meta.get('modelspec.architecture', '')}".lower())
    for pattern, name in NAMES:
        if re.search(pattern, said):
            return name, is_lora
    if any("double_blocks_" in k for k in flat):
        return "FLUX 1 oder 2", is_lora
    return "unbekannt", is_lora


def trigger(header):
    """The word a LoRA listens to, or "". Lists of several tags describe the training pictures, so they do not tell."""
    meta = header.get("__metadata__") or {}
    said = meta.get("modelspec.trigger_phrase")
    try:
        tags = {tag for found in json.loads(meta.get("ss_tag_frequency", "{}")).values() for tag in found}
    except (ValueError, AttributeError, TypeError):
        tags = set()
    word = said if isinstance(said, str) and said.strip() else tags.pop() if len(tags) == 1 else ""
    return " ".join(word.split())[:200]


def detect_file(path):
    """Returns (family or readable name, is_lora, trigger word)."""
    try:
        with open(path, "rb") as f:
            size = int.from_bytes(f.read(8), "little")
            if size > 50_000_000:
                return "unbekannt", True, ""
            header = json.loads(f.read(size))
            return *detect(header), trigger(header)
    except (OSError, ValueError, AttributeError):
        return "unlesbar", True, ""
