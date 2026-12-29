# Sketchify

A web app that turns a photo into a line drawing or a pencil sketch. The backend is
FastAPI and OpenCV, the page is plain HTML, CSS and JavaScript, and it all runs as a
single service.

Two styles, each with a shade toggle, plus a minimal↔detailed slider. The
clean-line style adds two more controls for a coloring-book-clean result:
**Isolate subject** (removes the background so only the subject is drawn) and
**Line weight** (Fine / Medium / Bold — Fine gives a uniform thin stroke).

|              | **No shade**                         | **Shade**                                  |
|--------------|--------------------------------------|--------------------------------------------|
| **Clean line** | crisp black contour lines on white   | those lines + a soft tonal wash            |
| **Pencil**     | light, linear H-pencil strokes       | full graphite B-pencil shading             |

## How the conversion works

The default "clean line" engine is **Coherent Line Drawing** (flow-based DoG,
in `app/engines/flow.py`) — a classical, CPU-only line renderer. It estimates
the image's edge-flow and draws *along* it, so strokes come out continuous and
follow real structure instead of fragmenting into dashes; a connected-component
pass removes floating specks without breaking lines. No model download, so the
app runs on a free hosting tier.

"Clean line" can also use a neural **Informative Drawings** backend for
higher fidelity, without touching any other code — see *Neural backend* below.
Pencil and shading are classical (fast, deterministic).

Minimalism is treated as a *subtraction* problem: the detail slider controls
what fraction of the image becomes ink, so lower = fewer, bolder lines.

## Project structure

```
sketchify/
├── app/
│   ├── __init__.py
│   ├── main.py                   FastAPI app: GET / and POST /api/sketch
│   ├── config.py                 env-driven settings + backend switch
│   ├── pipeline.py               bytes in -> PNG out (all the branching)
│   └── engines/
│       ├── __init__.py           style registry
│       ├── base.py               decode/encode/util
│       ├── clean_line.py         clean-line engine (default)
│       ├── flow.py               edge flow and coherent line response
│       ├── isolate.py            optional background removal
│       ├── pencil.py             dodge-blend pencil engine
│       ├── shading.py            tonal wash used by the shade toggle
│       └── neural.py             optional Informative Drawings backends
├── static/
│   ├── index.html                the single-page UI
│   ├── style.css
│   └── app.js                    upload, controls, drag-to-reveal compare
├── models/
│   └── informative_drawings/     (only if you enable the local neural backend)
│       └── README.md
├── Dockerfile                    container image
├── uploads/  outputs/            runtime scratch (gitignored)
├── requirements.txt              core deps (deployable as-is)
├── requirements-isolate.txt      optional, for subject isolation
├── requirements-neural.txt       optional heavy/neural deps
├── .env.example                  copy to .env to configure
├── render.yaml                   Render blueprint
└── README.md
```

## Clean coloring-book output (subject isolation)

To match a clean reference — subject only, on white, with fine uniform lines —
turn on **Isolate subject** and set **Line weight → Fine**. This needs one
optional install:

```bash
pip install -r requirements-isolate.txt
```

It adds `rembg` (u2net background removal) and `scikit-image` (line thinning).
The u2net model auto-downloads (~176MB) from a GitHub release on first use.
Without it, the toggle safely no-ops — you still get coherent lines on the full
frame. First isolated request loads the model (~a few seconds); it caches after.

## Run it locally

```bash
cd sketchify
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 — drop a photo, pick a style, toggle shade, drag the
slider to compare, download the PNG. API docs at `/api/docs`.

## Deploy (Render, free tier)

1. In Render, choose **New +**, then **Blueprint**, and select this repository.
2. `render.yaml` sets up the rest.

It uses the classical engine (`CLEAN_LINE_BACKEND=xdog`), so it needs no GPU and no
model download, and fits the free tier.

## Deploy on Google (Cloud Run)

The `Dockerfile` works on Cloud Run or any other Docker host.

```bash
gcloud run deploy sketchify --source . --region asia-south1 \
  --allow-unauthenticated --memory 1Gi --cpu 1
```

Cloud Run needs a billing account even within its free limits. With subject isolation
turned on it needs `--memory 1Gi`, because the u2net model is large. The Dockerfile
includes that model in the image so it is not downloaded on every cold start.

## Neural backend (optional): Informative Drawings

Two ways to swap the clean-line engine for the neural model. Either one falls
back to XDoG automatically if it errors, so a request never hard-fails.

**A. Hosted on Replicate, which keeps the server light**
```
CLEAN_LINE_BACKEND=replicate
REPLICATE_API_TOKEN=<your token>
REPLICATE_MODEL_VERSION=<version hash from the model page on replicate.com>
```
`pip install -r requirements-neural.txt` (installs `requests`). The neural
inference runs on Replicate's GPUs, so the FastAPI service stays small.

**B. Local, which works offline but is heavy**
Needs `torch` and the official weights. See
`models/informative_drawings/README.md` for the exact files to drop in. Not
free-tier friendly (RAM + cold starts).

In the code and in `.env` the classical engine described above is called `xdog`.

## Roadmap

- A single continuous line style, where the whole drawing is one stroke
- Automated tests

## Author

Mohd Saqlain Hussain
