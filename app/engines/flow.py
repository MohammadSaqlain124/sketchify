import cv2
import numpy as np


def _flow_field(gray, sst_sigma):
    # smoothed structure tensor -> tangent (along edges) and gradient directions
    g = gray.astype(np.float32) / 255.0
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)

    e = cv2.GaussianBlur(gx * gx, (0, 0), sst_sigma)
    f = cv2.GaussianBlur(gx * gy, (0, 0), sst_sigma)
    h = cv2.GaussianBlur(gy * gy, (0, 0), sst_sigma)

    theta = 0.5 * np.arctan2(2 * f, e - h)
    grad = (np.cos(theta).astype(np.float32), np.sin(theta).astype(np.float32))
    tan = ((-np.sin(theta)).astype(np.float32), np.cos(theta).astype(np.float32))
    return tan, grad


def _blur_along(src, dx, dy, sigma, cutoff=2.0):
    # 1D gaussian along a per-pixel direction field
    h, w = src.shape
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    half = max(1, int(round(sigma * cutoff)))
    acc, total = np.zeros_like(src), 0.0
    for t in range(-half, half + 1):
        wt = float(np.exp(-(t * t) / (2 * sigma * sigma)))
        acc += wt * cv2.remap(src, xs + t * dx, ys + t * dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        total += wt
    return acc / total


def coherent_response(gray, sigma_c=1.0, k=1.6, tau=0.99, sigma_m=3.0, phi=6.0, iterations=2, sst_sigma=2.0):
    (tx, ty), (gx, gy) = _flow_field(gray, sst_sigma)
    g = gray.astype(np.float32) / 255.0

    out, dog = g.copy(), None
    for _ in range(max(1, iterations)):
        center = _blur_along(out, gx, gy, sigma_c)
        surround = _blur_along(out, gx, gy, sigma_c * k)
        dog = _blur_along(center - tau * surround, tx, ty, sigma_m)  # DoG across flow, smoothed along it
        soft = np.where(dog >= 0, 1.0, 1.0 + np.tanh(phi * dog))
        out = np.minimum(g, np.clip(soft, 0, 1))
    return dog
