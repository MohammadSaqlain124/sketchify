import cv2
import numpy as np

_session = None
_failed = False


def _session_or_none():
    global _session, _failed
    if _session is not None or _failed:
        return _session
    try:
        from rembg import new_session
        _session = new_session("u2net")
    except Exception:
        _failed = True
    return _session


def subject_mask(img):
    session = _session_or_none()
    if session is None:
        return None
    try:
        from rembg import remove
        rgba = remove(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), session=session)
        mask = (rgba[:, :, 3] > 30).astype(np.uint8)
        return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    except Exception:
        return None
