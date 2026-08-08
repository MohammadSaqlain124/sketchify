import base64
import time

import cv2
import numpy as np

from .. import config
from .base import encode_png


def _with_shade(img, lines, shade):
    if not shade:
        return lines
    from .shading import darken, tonal
    return darken(lines, tonal(img, strength=0.5, levels=5))


def _replicate(img, shade):
    if not (config.REPLICATE_API_TOKEN and config.REPLICATE_MODEL_VERSION):
        return None
    try:
        import requests
    except ImportError:
        return None

    try:
        data_uri = "data:image/png;base64," + base64.b64encode(encode_png(img)).decode()
        headers = {"Authorization": f"Token {config.REPLICATE_API_TOKEN}", "Content-Type": "application/json"}
        r = requests.post("https://api.replicate.com/v1/predictions", headers=headers,
                          json={"version": config.REPLICATE_MODEL_VERSION, "input": {"image": data_uri}}, timeout=30)
        r.raise_for_status()
        pred = r.json()

        for _ in range(60):
            pred = requests.get(pred["urls"]["get"], headers=headers, timeout=30).json()
            if pred["status"] in ("succeeded", "failed", "canceled"):
                break
            time.sleep(1.0)
        if pred.get("status") != "succeeded":
            return None

        out = pred["output"]
        blob = requests.get(out[0] if isinstance(out, list) else out, timeout=30).content
        arr = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_GRAYSCALE)
        if arr is None:
            return None
        arr = cv2.resize(arr, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA)
        return _with_shade(img, arr, shade)
    except Exception:
        return None


_local = None


def _load_local():
    global _local
    if _local is not None:
        return _local

    import importlib.util
    import os
    import torch

    model_py = os.path.join(config.LOCAL_MODEL_DIR, "model.py")
    weights = os.path.join(config.LOCAL_MODEL_DIR, config.LOCAL_MODEL_STYLE, "netG_A_latest.pth")
    if not (os.path.exists(model_py) and os.path.exists(weights)):
        return None

    spec = importlib.util.spec_from_file_location("id_model", model_py)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    net = mod.Generator(3, 1, 3)
    net.load_state_dict(torch.load(weights, map_location="cpu"))
    net.eval()
    _local = (net, torch)
    return _local


def _local_run(img, shade):
    try:
        loaded = _load_local()
    except Exception:
        return None
    if loaded is None:
        return None
    try:
        net, torch = loaded
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        t = torch.from_numpy(rgb).permute(2, 0, 1).unsqueeze(0)
        with torch.no_grad():
            arr = (net(t)[0, 0].clamp(0, 1).numpy() * 255).astype(np.uint8)
        return _with_shade(img, arr, shade)
    except Exception:
        return None


def render_neural(img, shade, detail):
    if config.CLEAN_LINE_BACKEND == "replicate":
        return _replicate(img, shade)
    if config.CLEAN_LINE_BACKEND == "local":
        return _local_run(img, shade)
    return None
