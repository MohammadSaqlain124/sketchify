# Local neural backend — Informative Drawings

You only need this if you set `CLEAN_LINE_BACKEND=local`. Otherwise ignore this
folder entirely; the app runs fine on the classical XDoG engine.

The loader in `app/engines/neural.py` deliberately imports the **official** model
architecture rather than reimplementing it, so the checkpoint always matches.
Drop these two things in here:

```
models/informative_drawings/
├── model.py                        <- copied verbatim from the official repo
└── contour_style/
    └── netG_A_latest.pth           <- the pretrained weights for that style
```

Steps:

1. Get the model code + weights from the official Informative Drawings project
   (Chan et al., "Learning to generate line drawings that convey geometry and
   semantics", CVPR 2022). Search for the `carolineec/informative-drawings`
   repository; it links the pretrained checkpoints.
2. Copy their `model.py` into this folder (it defines the `Generator` class the
   loader expects: `Generator(3, 1, 3)`).
3. Put the weights under a style subfolder matching `LOCAL_MODEL_STYLE`
   (default `contour_style`), named `netG_A_latest.pth`.
4. `pip install torch` (uncomment it in `requirements-neural.txt`).
5. Set `CLEAN_LINE_BACKEND=local` in your `.env` and restart.

If anything is missing or mismatched, the backend returns nothing and the app
silently falls back to XDoG — so you'll get lines either way.
