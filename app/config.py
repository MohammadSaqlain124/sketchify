import os

# clean-line backend: "xdog" (classical, default), "replicate", or "local"
CLEAN_LINE_BACKEND = os.getenv("CLEAN_LINE_BACKEND", "xdog").strip().lower()

REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "")
REPLICATE_MODEL_VERSION = os.getenv("REPLICATE_MODEL_VERSION", "")

LOCAL_MODEL_DIR = os.getenv("LOCAL_MODEL_DIR", "models/informative_drawings")
LOCAL_MODEL_STYLE = os.getenv("LOCAL_MODEL_STYLE", "contour_style")

MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "12"))
MAX_SIDE = int(os.getenv("MAX_SIDE", "1600"))
