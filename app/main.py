from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from . import config
from .pipeline import make_sketch

app = FastAPI(title="Sketchify", docs_url="/api/docs")

STATIC = Path(__file__).resolve().parent.parent / "static"


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "clean_line_backend": config.CLEAN_LINE_BACKEND}


@app.post("/api/sketch")
async def sketch(
    image: UploadFile = File(...),
    style: str = Form("clean_line"),
    shade: bool = Form(False),
    detail: int = Form(55),
    isolate: bool = Form(False),
    weight: str = Form("medium"),
):
    raw = await image.read()
    if not raw:
        raise HTTPException(400, "No image received.")
    if len(raw) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Image is larger than {config.MAX_UPLOAD_MB:.0f} MB.")

    try:
        png = make_sketch(raw, style, shade, detail, isolate, weight)
    except ValueError as e:
        raise HTTPException(400, str(e))

    return Response(content=png, media_type="image/png")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
