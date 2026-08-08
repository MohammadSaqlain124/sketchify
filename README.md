# Sketchify

Turn any photo into a minimal sketch — a real image-to-image conversion, not a
TikTok/Snapchat overlay. Website-based, Python all the way through
(FastAPI + OpenCV), deploys as a single service.

Two styles, each with a shade toggle, plus a minimal↔detailed slider. The
clean-line style adds two more controls for a coloring-book-clean result:
**Isolate subject** (removes the background so only the subject is drawn) and
**Line weight** (Fine / Medium / Bold — Fine gives a uniform thin stroke).

|              | **No shade**                         | **Shade**                                  |
|--------------|--------------------------------------|--------------------------------------------|
| **Clean line** | crisp black contour lines on white   | those lines + a soft tonal wash            |
| **Pencil**     | light, linear H-pencil strokes       | full graphite B-pencil shading             |

## How the conversion works (the honest version)

The default "clean line" engine is **Coherent Line Drawing** (flow-based DoG,
in `app/engines/flow.py`) — a classical, CPU-only line renderer. It estimates
the image's edge-flow and draws *along* it, so strokes come out continuous and
follow real structure instead of fragmenting into dashes; a connected-component
pass removes floating specks without breaking lines. No model download, so the
app runs on a free tier out of the box. This path is what was tested when the
project was built.

You can upgrade "clean line" to a neural **Informative Drawings** backend for
higher fidelity, without touching any other code — see *Neural upgrade* below.
Pencil and shading are classical (fast, deterministic).

Minimalism is treated as a *subtraction* problem: the detail slider controls
what fraction of the image becomes ink, so lower = fewer, bolder lines.

## Project structure — where each file goes in the repo root

```
sketchify/                        <- repo root
├── app/
│   ├── __init__.py
│   ├── main.py                   FastAPI app: GET / and POST /api/sketch
│   ├── config.py                 env-driven settings + backend switch
│   ├── pipeline.py               bytes in -> PNG out (all the branching)
│   └── engines/
│       ├── __init__.py           style registry
│       ├── base.py               decode/encode/util
│       ├── clean_line.py         XDoG line engine (default)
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
├── uploads/  outputs/            runtime scratch (gitignored)
├── requirements.txt              core deps (deployable as-is)
├── requirements-neural.txt       optional heavy/neural deps
├── .env.example                  copy to .env to configure
├── render.yaml                   one-click Render blueprint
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

1. Push this folder to a GitHub repo.
2. Render → **New +** → **Blueprint** → pick the repo. `render.yaml` does the rest.
3. It stays on the classical engine (`CLEAN_LINE_BACKEND=xdog`), so no GPU and no
   model download — it fits the free tier. You get `sketchify.onrender.com` free.

## Deploy on Google (Cloud Run)

There's a `Dockerfile` ready for it. Cloud Run runs the Python container and gives
you a free `https://<service>-<hash>.run.app` URL.

```bash
gcloud run deploy sketchify --source . --region asia-south1 \
  --allow-unauthenticated --memory 1Gi --cpu 1
```

Notes, honestly: Cloud Run's free tier is generous but **requires a billing
account** (a card on file) even to stay within free limits. Give it `--memory 1Gi`
if you enable subject isolation — the u2net model needs the headroom (the
Dockerfile bakes the model into the image so cold starts don't re-download it).
Firebase Hosting (`*.web.app`) can sit in front as a nicer URL, but it can't run
the Python itself — it just proxies to Cloud Run.

**Free custom domains basically don't exist anymore** (Google Domains was sold;
Freenom's free TLDs are defunct). What's actually free is the platform subdomain
(`.run.app`, `.onrender.com`, `.web.app`) or a free subdomain service. A real
custom domain is ~$1–12/year.

## Neural upgrade (optional) — the "Informative Drawings" look

Two ways to swap the clean-line engine for the neural model. Either one falls
back to XDoG automatically if it errors, so a request never hard-fails.

**A. Hosted (Replicate) — recommended, keeps the server light**
```
CLEAN_LINE_BACKEND=replicate
REPLICATE_API_TOKEN=<your token>
REPLICATE_MODEL_VERSION=<version hash from the model page on replicate.com>
```
`pip install -r requirements-neural.txt` (installs `requests`). The neural
inference runs on Replicate's GPUs; your FastAPI service stays tiny.

**B. Local — full offline control, heavy**
Needs `torch` and the official weights. See
`models/informative_drawings/README.md` for the exact files to drop in. Not
free-tier friendly (RAM + cold starts).

## Roadmap

- **v2:** single continuous line (stipple → TSP path) — a separate algorithm,
  deferred on purpose.
- **v2:** subject isolation (SAM / saliency) to strip background before drawing,
  for even more minimal output.
