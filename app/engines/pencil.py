import cv2
import numpy as np

from .base import detail_to_unit, to_gray


def _dodge(gray, sigma):
    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (0, 0), sigmaX=sigma)
    return cv2.divide(gray, 255 - blur, scale=256)


def _drop_shading(sketch, amount):
    x = sketch.astype(np.float32) / 255.0
    x = np.clip(x / (0.62 + 0.22 * amount), 0.0, 1.0)
    x = np.power(x, 1.0 + 0.5 * amount)
    return np.clip(x * 255, 0, 255).astype(np.uint8)


def render(img, shade=True, detail=55):
    gray = to_gray(img)
    d = detail_to_unit(detail)
    longest = max(gray.shape)

    if shade:
        sigma = np.interp(d, [0, 1], [longest / 45, longest / 130])
    else:
        sigma = np.interp(d, [0, 1], [longest / 120, longest / 260])
    sigma = max(1.2, sigma)

    sketch = _dodge(gray, sigma)
    if not shade:
        sketch = _drop_shading(sketch, 0.85)
    return sketch
