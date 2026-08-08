(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  
  const canvas = $("trail");
  if (canvas && !reduced) {
    const ctx = canvas.getContext("2d");
    let pts = [];
    const resize = () => { canvas.width = innerWidth; canvas.height = innerHeight; };
    resize(); addEventListener("resize", resize);

    addEventListener("mousemove", (e) => {
      pts.push({ x: e.clientX, y: e.clientY, life: 1 });
      if (pts.length > 60) pts.shift();
    });

    (function loop() {
      // fade the whole canvas slightly each frame so trails dissolve
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.lineCap = "round";
      for (let i = 1; i < pts.length; i++) {
        const a = pts[i - 1], b = pts[i];
        b.life *= 0.94;
        if (b.life < 0.04) continue;
        ctx.strokeStyle = `rgba(53,112,143,${b.life * 0.5})`; // sketch blue graphite
        ctx.lineWidth = b.life * 2.4;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
      pts = pts.filter((p) => p.life > 0.04 || p.life === 1);
      requestAnimationFrame(loop);
    })();
  }

  
  if (!reduced) {
    addEventListener("click", (e) => {
      const dot = document.createElement("span");
      dot.className = "ink-burst";
      dot.style.left = e.clientX + "px";
      dot.style.top = e.clientY + "px";
      document.body.appendChild(dot);
      setTimeout(() => dot.remove(), 520);
    });
  }

  
  const dropzone = $("dropzone"), fileInput = $("fileInput"), reveal = $("reveal");
  const baseImg = $("baseImg"), topWrap = $("topWrap"), topImg = $("topImg"), handle = $("handle");
  const spinner = $("spinner"), renderBtn = $("renderBtn"), downloadBtn = $("downloadBtn");
  const detail = $("detail"), detailVal = $("detailVal");
  const styleHint = $("styleHint"), shadeHint = $("shadeHint"), errorMsg = $("errorMsg");

  const state = {
    file: null, originalURL: null, sketchURL: null,
    style: "clean_line", shade: "false", detail: 55, isolate: "true", weight: "fine",
  };
  const HINTS = {
    style: { clean_line: "Crisp contour lines, the way you'd ink an outline.",
             pencil: "Graphite strokes with a hand-drawn softness." },
    shade: { false: "Lines only — clean and minimal.", true: "Adds tonal shading in the darker areas." },
  };

  
  function setFile(file) {
    if (!file || !file.type.startsWith("image/")) {
      return showError("That doesn't look like an image. Try a JPG, PNG, or WebP.");
    }
    clearError();
    state.file = file;
    if (state.originalURL) URL.revokeObjectURL(state.originalURL);
    state.originalURL = URL.createObjectURL(file);
    renderBtn.disabled = false;
    baseImg.src = state.originalURL;
    topImg.src = state.originalURL;
    dropzone.classList.add("hidden");
    reveal.classList.remove("hidden");
    downloadBtn.classList.add("hidden");
    baseImg.onload = syncTopWidth;
  }
  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); }
  });
  fileInput.addEventListener("change", (e) => setFile(e.target.files[0]));
  ["dragover", "dragenter"].forEach((ev) =>
    dropzone.addEventListener(ev, (e) => { e.preventDefault(); dropzone.classList.add("is-drag"); }));
  ["dragleave", "drop"].forEach((ev) =>
    dropzone.addEventListener(ev, (e) => { e.preventDefault(); dropzone.classList.remove("is-drag"); }));
  dropzone.addEventListener("drop", (e) => { if (e.dataTransfer.files.length) setFile(e.dataTransfer.files[0]); });

  
  function wireSegment(segId, key, hintEl, hintKey) {
    document.querySelectorAll(`#${segId} .seg-btn`).forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(`#${segId} .seg-btn`).forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        state[key] = btn.dataset[key];
        if (hintEl) hintEl.textContent = HINTS[hintKey][state[key]];
      });
    });
  }
  wireSegment("styleSeg", "style", styleHint, "style");
  wireSegment("shadeSeg", "shade", shadeHint, "shade");
  wireSegment("isolateSeg", "isolate", null, null);
  wireSegment("weightSeg", "weight", null, null);
  document.querySelectorAll("#styleSeg .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () =>
      document.body.classList.toggle("style-pencil", btn.dataset.style === "pencil"));
  });

  detail.addEventListener("input", () => { state.detail = Number(detail.value); detailVal.textContent = detail.value; });

  
  renderBtn.addEventListener("click", render);
  async function render() {
    if (!state.file) return;
    clearError();
    spinner.classList.remove("hidden");
    renderBtn.disabled = true;
    const form = new FormData();
    form.append("image", state.file);
    form.append("style", state.style);
    form.append("shade", state.shade);
    form.append("detail", String(state.detail));
    form.append("isolate", state.isolate);
    form.append("weight", state.weight);
    try {
      const res = await fetch("/api/sketch", { method: "POST", body: form });
      if (!res.ok) {
        let msg = "Something went wrong while drawing.";
        try { msg = (await res.json()).detail || msg; } catch (_) {}
        throw new Error(msg);
      }
      const blob = await res.blob();
      if (state.sketchURL) URL.revokeObjectURL(state.sketchURL);
      state.sketchURL = URL.createObjectURL(blob);
      baseImg.src = state.sketchURL;
      baseImg.onload = () => { syncTopWidth(); setReveal(50); };
      downloadBtn.href = state.sketchURL;
      downloadBtn.classList.remove("hidden");
    } catch (err) {
      showError(err.message);
    } finally {
      spinner.classList.add("hidden");
      renderBtn.disabled = false;
    }
  }

  
  function syncTopWidth() { topImg.style.width = reveal.clientWidth + "px"; }
  function setReveal(pct) {
    pct = Math.max(0, Math.min(100, pct));
    topWrap.style.width = pct + "%";
    handle.style.left = pct + "%";
    handle.setAttribute("aria-valuenow", Math.round(pct));
  }
  const toPct = (x) => { const r = reveal.getBoundingClientRect(); return ((x - r.left) / r.width) * 100; };
  let dragging = false;
  const start = () => (dragging = true), stop = () => (dragging = false);
  const move = (x) => { if (dragging) setReveal(toPct(x)); };
  handle.addEventListener("mousedown", start);
  reveal.addEventListener("mousedown", (e) => { start(); move(e.clientX); });
  addEventListener("mouseup", stop);
  addEventListener("mousemove", (e) => move(e.clientX));
  handle.addEventListener("touchstart", start, { passive: true });
  addEventListener("touchend", stop);
  addEventListener("touchmove", (e) => { if (dragging && e.touches.length) move(e.touches[0].clientX); }, { passive: true });
  handle.addEventListener("keydown", (e) => {
    const c = Number(handle.getAttribute("aria-valuenow"));
    if (e.key === "ArrowLeft") setReveal(c - 4);
    if (e.key === "ArrowRight") setReveal(c + 4);
  });
  addEventListener("resize", syncTopWidth);

  function showError(m) { errorMsg.textContent = m; errorMsg.classList.remove("hidden"); }
  function clearError() { errorMsg.classList.add("hidden"); }
})();
