from . import config
from .engines import STYLES, clean_line
from .engines.base import decode_image, encode_png


def make_sketch(raw, style, shade, detail, isolate=False, weight="medium"):
    if style not in STYLES:
        raise ValueError(f"Unknown style '{style}'. Choose one of: {', '.join(STYLES)}")

    img = decode_image(raw, max_side=config.MAX_SIDE)

    if style == "clean_line":
        out = None
        if config.CLEAN_LINE_BACKEND != "xdog":
            from .engines.neural import render_neural
            out = render_neural(img, shade=shade, detail=detail)
        if out is None:
            out = clean_line.render(img, shade=shade, detail=detail, isolate=isolate, weight=weight)
    else:
        out = STYLES[style](img, shade=shade, detail=detail)

    return encode_png(out)
