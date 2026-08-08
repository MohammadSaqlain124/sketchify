# Sketchify — container image for Google Cloud Run / any Docker host.
FROM python:3.12-slim

# system libs OpenCV needs at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgl1 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt requirements-isolate.txt ./
# core deps; drop the second line if you don't want subject-isolation on the server
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -r requirements-isolate.txt

COPY . .

# bake the u2net model into the image so cold starts don't re-download it
RUN python -c "from rembg import new_session; new_session('u2net')" || true

ENV PORT=8080 CLEAN_LINE_BACKEND=xdog
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
