// Hold-to-talk demo with the visitor's own microphone. listen.js turns the recording into words with Whisper,
// and clean.js tidies them with Utter's own rules. Both run in the browser.
(function () {
  const $ = (id) => document.getElementById(id);
  const demo = $("demo"), key = $("hold"), raw = $("raw"), out = $("out"), state = $("state"), wave = $("wave"), off = $("micOff");
  const MAX = 30000, MODEL_MB = 77;
  const bars = [];
  for (let i = 0; i < 28; i++) {
    const b = document.createElement("i");
    b.style.setProperty("--h", (0.25 + 0.75 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.6))).toFixed(2));
    wave.append(b); bars.push(b);
  }
  let phase = "off"; // off, starting, ready, recording, working
  let worker, modelReady = false, stream, audio, meter, recorder, chunks = [], cancelled = false, startedAt = 0, limit = 0, job = 0;

  const show = (look, label) => { demo.dataset.state = look; state.textContent = label; };
  key.hidden = $("hint").hidden = false;
  key.textContent = "Turn on microphone";

  function fail(message) {
    release(); phase = "off"; key.disabled = false; key.textContent = "Try again"; show("ready", message);
  }
  function release() {
    clearTimeout(limit);
    if (recorder && recorder.state !== "inactive") { cancelled = true; recorder.stop(); }
    if (stream) stream.getTracks().forEach((t) => t.stop());
    if (audio) audio.close();
    stream = audio = meter = recorder = null; off.hidden = true;
  }
  function ready(label = "Ready. Hold and speak") { phase = "ready"; key.disabled = false; key.textContent = "Hold to talk"; show("ready", label); }

  function loadModel() {
    if (worker) return;
    worker = new Worker("listen.js?v=1", { type: "module" });
    const lost = () => { worker.terminate(); worker = null; modelReady = false; fail("The speech model didn’t load. Check your connection"); };
    worker.onerror = lost;
    worker.onmessage = ({ data }) => {
      if (data.type === "progress" && phase === "starting" && stream) state.textContent = `Getting the speech model, ${Math.min(99, Math.round(data.loaded / Math.max(data.total, MODEL_MB * 1e6) * 100))}%`;
      else if (data.type === "ready") { modelReady = true; if (phase === "starting" && stream) ready(); }
      else if (data.type === "failed") lost();
      else if (data.id === job && phase === "working") data.type === "text" ? write(data.text) : ready("That didn’t work. Hold and try again");
    };
  }

  async function turnOn() {
    if (phase !== "off") return;
    if (!navigator.mediaDevices || !window.MediaRecorder || !window.Worker) { show("ready", "This browser can’t record audio"); return; }
    phase = "starting"; key.disabled = true; key.textContent = "Starting"; show("working", "Allow the microphone to continue");
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
    } catch (e) {
      fail(e.name === "NotFoundError" ? "No microphone found" : e.name === "NotAllowedError" ? "The microphone is blocked for this site" : "The microphone didn’t start");
      return;
    }
    audio = new AudioContext(); meter = audio.createAnalyser(); meter.fftSize = 1024;
    audio.createMediaStreamSource(stream).connect(meter);
    off.hidden = false;
    if (modelReady) { ready(); return; }
    show("working", "Getting the speech model"); loadModel();
  }

  function draw() {
    if (phase !== "recording") { bars.forEach((b) => { b.style.transform = ""; }); return; }
    const data = new Float32Array(meter.fftSize); meter.getFloatTimeDomainData(data);
    const step = Math.floor(data.length / bars.length);
    bars.forEach((b, i) => {
      let peak = 0; for (let j = i * step; j < (i + 1) * step; j++) peak = Math.max(peak, Math.abs(data[j]));
      b.style.transform = `scaleY(${Math.min(1, 0.08 + peak * 3).toFixed(2)})`;
    });
    requestAnimationFrame(draw);
  }

  function start() {
    if (phase !== "ready") return;
    phase = "recording"; cancelled = false; chunks = []; startedAt = performance.now();
    audio.resume();
    const rec = recorder = new MediaRecorder(stream);
    rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    rec.onstop = () => { if (!cancelled) recognise(new Blob(chunks, { type: rec.mimeType })); };
    rec.start();
    raw.textContent = ""; key.textContent = "Let go to type it"; show("recording", "Recording");
    limit = setTimeout(stop, MAX); draw();
  }
  function stop() {
    if (phase !== "recording") return;
    clearTimeout(limit);
    if (performance.now() - startedAt < 350) { cancel("Too short. Keep holding while you speak"); return; }
    phase = "working"; key.textContent = "Hold to talk"; show("working", "Working"); recorder.stop();
  }
  function cancel(label) { if (phase !== "recording") return; clearTimeout(limit); cancelled = true; recorder.stop(); ready(label); }

  async function recognise(blob) {
    const id = ++job;
    try {
      const ctx = new OfflineAudioContext(1, 16000, 16000); // decoding here also resamples to Whisper's 16 kHz
      const sound = await ctx.decodeAudioData(await blob.arrayBuffer());
      const samples = sound.getChannelData(0).slice();
      let peak = 0; for (const s of samples) peak = Math.max(peak, Math.abs(s));
      if (peak < 0.01) { ready("Nothing heard. Check your microphone"); return; }
      if (phase === "working" && id === job) worker.postMessage({ id, audio: samples }, [samples.buffer]);
    } catch { if (phase === "working") ready("That didn’t work. Hold and try again"); }
  }
  function write(heard) {
    if (!heard || /^[[(].*[\])]$/.test(heard)) { ready("No words heard. Hold and try again"); return; }
    raw.textContent = heard; $("docTitle").textContent = "Your text";
    const { text } = clean(heard);
    out.replaceChildren(...text.split("\n\n").map((para) => { const p = document.createElement("p"); p.textContent = para; return p; }));
    ready("Ready. Hold to speak again");
  }

  key.addEventListener("pointerdown", (e) => { if (e.button || phase === "off") return; e.preventDefault(); key.focus(); try { key.setPointerCapture(e.pointerId); } catch {} start(); });
  for (const t of ["pointerup", "pointercancel"]) key.addEventListener(t, stop);
  key.addEventListener("contextmenu", (e) => e.preventDefault());
  // a click without a hold (screen readers, switch control) starts the recording, and the next one ends it
  key.addEventListener("click", (e) => { if (phase === "off") turnOn(); else if (e.detail === 0) phase === "recording" ? stop() : start(); });
  key.addEventListener("keydown", (e) => { if ((e.key === " " || e.key === "Enter") && phase !== "off") { e.preventDefault(); if (!e.repeat) start(); } });
  key.addEventListener("keyup", (e) => { if ((e.key === " " || e.key === "Enter") && phase !== "off") { e.preventDefault(); stop(); } });
  off.addEventListener("click", () => { release(); phase = "off"; key.disabled = false; key.textContent = "Turn on microphone"; show("ready", "Microphone off"); key.focus(); });
  addEventListener("keydown", (e) => { if (e.code === "ControlRight") { if (!e.repeat) start(); } else if (phase === "recording" && e.ctrlKey) cancel("Cancelled, as Utter does when you press another key"); });
  addEventListener("keyup", (e) => { if (e.code === "ControlRight") stop(); });
  addEventListener("blur", stop);
  addEventListener("pagehide", () => { release(); phase = "off"; key.disabled = false; key.textContent = "Turn on microphone"; });
})();
