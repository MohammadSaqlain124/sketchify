import cv2
import numpy as np

from .base import to_gray


def tonal(img, strength=0.55, levels=5):
    gray = to_gray(img)
    gray = cv2.bilateralFilter(gray, 9, 75, 75).astype(np.float32) / 255.0
    bands = np.round(gray * (levels - 1)) / (levels - 1)
    shaded = 1.0 - strength * (1.0 - bands)
    return np.clip(shaded * 255, 0, 255).astype(np.uint8)


def darken(a, b):
    return np.minimum(a, b)
