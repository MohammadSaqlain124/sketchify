import cv2
import numpy as np

from . import flow
from .base import detail_to_unit, to_gray


def _despeckle(line, min_area):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(line.astype(np.uint8), connectivity=8)
    keep = np.zeros_like(line)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            keep[labels == i] = 1
    return keep


def _set_weight(line, weight):
    if weight == "fine":
        try:
            from skimage.morphology import skeletonize
            line = skeletonize(line > 0).astype(np.uint8)
        except Exception:
            return line
    if weight in ("fine", "bold"):
        line = cv2.dilate(line, np.ones((2, 2), np.uint8), iterations=1)
    return line


def render(img, shade=False, detail=55, isolate=False, weight="medium"):
    d = detail_to_unit(detail)

    mask, work = None, img
    if isolate:
        from .isolate import subject_mask
        mask = subject_mask(img)
        if mask is not None:
            work = img.copy()
            work[mask == 0] = 255

    gray = to_gray(work)
    sigma_c = float(np.interp(d, [0, 1], [1.3, 0.75]))
    sigma_m = float(np.interp(d, [0, 1], [3.6, 2.2]))
    ink = float(np.interp(d, [0, 1], [0.05, 0.18]))
    speck = float(np.interp(d, [0, 1], [0.00012, 0.00002]))

    resp = flow.coherent_response(gray, sigma_c=sigma_c, sigma_m=sigma_m, tau=0.985)
    line = (resp < float(np.quantile(resp, ink))).astype(np.uint8)

    if mask is not None:
        line *= cv2.erode(mask, np.ones((3, 3), np.uint8), iterations=1)
        outline = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
        line = np.clip(line + outline, 0, 1)

    line = _despeckle(line, max(5, int(speck * gray.size)))
    line = _set_weight(line, weight)

    out = ((1 - line) * 255).astype(np.uint8)
    if shade:
        from .shading import darken, tonal
        out = darken(out, tonal(work, strength=0.5, levels=5))
    return out
