// The front page. The example plays once by itself; after that the visitor's own microphone does the talking.
// listen.js turns the recording into words with Whisper and clean.js tidies them with the app's own rules. Both run in the browser.
import { talker, wait } from "./talker.js";
import { pile } from "./pile.js";
import { tint, colour } from "./site.js";
const $ = (id) => document.getElementById(id), key = $("hold"), state = $("state"), off = $("micOff"), again = $("again"), hero = document.querySelector(".hero"), canvas = $("fall"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const EXAMPLE = "um, can we we move the review to Friday? I need uh one more day on the report.", MAX = 30000, MODEL_MB = 77;
key.hidden = $("hint").hidden = false; key.textContent = "Turn on microphone";
again.hidden = false; const t = talker($("talker"), $("live")); let shade = colour();
await document.fonts.load('40px "Bagel Fat One"').catch(() => {});
const mix = (c) => { const n = parseInt(c.slice(1), 16); return `rgb(${[16, 8, 0].map((s) => Math.round((n >> s & 255) * .34 + 8)).join(" ")})`; };
const room = () => canvas.getBoundingClientRect().bottom - document.querySelector(".try").getBoundingClientRect().bottom - 8;
const heap = pile(canvas, { color: () => mix(shade), grab: hero, room });
addEventListener("tint", (e) => { shade = e.detail; heap.redraw(); });
// what earlier sentences left behind
const old = ["um", "uh", "erm", "um", "hmm", "uh", "um", "um", "uh", "er", "um", "the the", "uh", "um", "hmm", "um"], wide = canvas.clientWidth, big = Math.min(wide < 700 ? .62 : 1.05, Math.max(.5, room() / 185)); for (let k = 0; k < (wide < 700 ? 9 : 16); k++) heap.drop(old[k], { x: wide * ((k * .37 + .06) % 1), y: canvas.clientHeight - 60 - k * 26, px: [78, 52, 40, 104, 46, 68, 36, 58][k % 8] * big, a: Math.sin(k * 2.1) * .35 }); heap.settle();
const drop = (word, p, px) => { const r = canvas.getBoundingClientRect(); heap.drop(word, { x: p.x - r.left, y: p.y - r.top, px: Math.max(px, 30), vx: (Math.random() - .5) * 260, vy: -160, va: (Math.random() - .5) * 5 }); };

let playing = false;
async function example() {
  playing = true; again.textContent = "Stop"; key.classList.add("down"); state.textContent = "Recording (example)"; tint("recording", key);
  const ended = await t.say(EXAMPLE, { pace: .86 }); if (!ended) return; key.classList.remove("down"); state.textContent = "Working"; tint("working", key); if (!await wait(520)) return; if (!playing) return;
  t.finish(EXAMPLE, clean(EXAMPLE).text, drop); rest(); state.textContent = "";
}
function rest() { playing = false; again.textContent = "Play the example"; key.classList.remove("down"); tint("ready", key); }
function halt() { if (!playing) return; t.stop(); t.page.clear(); t.finish(EXAMPLE, clean(EXAMPLE).text); rest(); state.textContent = ""; }
again.addEventListener("click", () => { if (playing) halt(); else if (phase === "off" || phase === "ready") example(); });

// ---- the visitor's microphone ----
let phase = "off", worker, loaded = false, stream, audio, meter, recorder, chunks = [], cancelled = false, began = 0, limit = 0, job = 0; // off, starting, ready, recording, working
const look = (colourOf, label) => { tint(colourOf, key); state.textContent = label; };
function release() { clearTimeout(limit); if (recorder && recorder.state !== "inactive") { cancelled = true; recorder.stop(); } stream?.getTracks().forEach((x) => x.stop()); audio?.close(); stream = audio = meter = recorder = null; off.hidden = true; key.classList.remove("down"); }
function fail(message) { release(); phase = "off"; key.disabled = false; key.textContent = "Try again"; look("ready", message); }
function ready(label = "Ready. Hold and speak") { phase = "ready"; key.disabled = false; key.textContent = "Hold to talk"; key.classList.remove("down"); t.mouth.shape({}); look("ready", label); }
function load() {
  if (worker) return; worker = new Worker("listen.js?v=2", { type: "module" }); const lost = () => { worker?.terminate(); worker = null; loaded = false; fail("The speech model didn’t load. Check your connection"); };
  worker.onerror = lost; worker.onmessage = ({ data }) => {
    if (data.type === "progress" && phase === "starting" && stream) state.textContent = `Getting the speech model, ${Math.min(99, Math.round(data.loaded / Math.max(data.total, MODEL_MB * 1e6) * 100))}%`;
    else if (data.type === "ready") { loaded = true; if (phase === "starting" && stream) ready(); } else if (data.type === "failed") lost();
    else if (data.id === job && phase === "working") data.type === "text" ? write(data.text) : ready("That didn’t work. Hold and try again");
  };
}
async function turnOn() {
  if (phase !== "off") return; halt(); if (!navigator.mediaDevices || !window.MediaRecorder || !window.Worker) { look("ready", "This browser can’t record audio"); return; }
  phase = "starting"; key.disabled = true; key.textContent = "Starting"; look("working", "Allow the microphone to continue");
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } }); }
  catch (e) { fail(e.name === "NotFoundError" ? "No microphone found" : e.name === "NotAllowedError" ? "The microphone is blocked for this site" : "The microphone didn’t start"); return; }
  audio = new AudioContext(); meter = audio.createAnalyser(); meter.fftSize = 1024; audio.createMediaStreamSource(stream).connect(meter); off.hidden = false; if (loaded) ready(); else { look("working", "Getting the speech model"); load(); }
}
/** While recording, the mouth follows your voice: louder opens it, brighter sounds spread it, darker ones round it. The sheet keeps the loudness as bars. */
function listenIn(bars) {
  const wave = new Float32Array(meter.fftSize), tones = new Uint8Array(meter.frequencyBinCount); let next = 0;
  const tick = (now) => {
    if (phase !== "recording") return; meter.getFloatTimeDomainData(wave); meter.getByteFrequencyData(tones); let sum = 0, low = 0, high = 0; for (const v of wave) sum += v * v; const loud = Math.min(1, Math.sqrt(sum / wave.length) * 7); for (let k = 3; k < 18; k++) low += tones[k]; for (let k = 34; k < 72; k++) high += tones[k] * .5; const bright = high / (low + high + 1);
    t.mouth.shape({ open: loud < .06 ? 0 : .12 + loud * .85, wide: 1 - (.5 - bright) * .34 * Math.min(1, loud * 3), full: 1.08 - bright * .2, tongue: bright > .55 ? .6 : 0, smile: .3 });
    if (now > next) { next = now + 90; const i = document.createElement("i"); i.style.setProperty("--v", Math.max(.12, loud).toFixed(2)); bars.append(i); t.fit(); } requestAnimationFrame(tick);
  }; requestAnimationFrame(tick);
}
function start() {
  if (phase !== "ready") return; halt(); phase = "recording"; cancelled = false; chunks = []; began = performance.now(); audio.resume(); $("to").textContent = "Your words"; t.page.clear(); const bars = document.createElement("div"); bars.className = "bars"; t.text.append(bars);
  const rec = (recorder = new MediaRecorder(stream)); rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); }; rec.onstop = () => { if (!cancelled) recognise(new Blob(chunks, { type: rec.mimeType })); }; rec.start();
  key.textContent = "Let go to type it"; key.classList.add("down"); look("recording", "Recording"); limit = setTimeout(stop, MAX); listenIn(bars);
}
function stop() { if (phase !== "recording") return; clearTimeout(limit); if (performance.now() - began < 350) { cancel("Too short. Keep holding while you speak"); return; } phase = "working"; key.textContent = "Hold to talk"; key.classList.remove("down"); t.mouth.shape({}); look("working", "Working"); recorder.stop(); }
function cancel(label) { if (phase !== "recording") return; clearTimeout(limit); cancelled = true; recorder.stop(); t.page.clear(); t.fit(); ready(label); }
async function recognise(blob) {
  const id = ++job;
  try {
    const sound = await new OfflineAudioContext(1, 16000, 16000).decodeAudioData(await blob.arrayBuffer()), samples = sound.getChannelData(0).slice(); // decoding here also resamples to Whisper's 16 kHz
    let peak = 0; for (const s of samples) peak = Math.max(peak, Math.abs(s)); if (peak < .01) { ready("Nothing heard. Check your microphone"); return; } if (phase === "working" && id === job) worker.postMessage({ id, audio: samples }, [samples.buffer]);
  } catch { if (phase === "working") ready("That didn’t work. Hold and try again"); }
}
async function write(heard) { if (!heard || /^[[(].*[\])]$/.test(heard)) { t.page.clear(); t.fit(); ready("No words heard. Hold and try again"); return; } const id = job; if (!await t.put(heard) || id !== job || phase !== "working") return; t.finish(heard, clean(heard).text, drop); ready("Ready. Hold to speak again"); }

key.addEventListener("pointerdown", (e) => { if (e.button || phase === "off") return; e.preventDefault(); key.focus(); try { key.setPointerCapture(e.pointerId); } catch {} start(); });
for (const n of ["pointerup", "pointercancel"]) key.addEventListener(n, stop);
key.addEventListener("contextmenu", (e) => e.preventDefault());
key.addEventListener("click", (e) => { if (phase === "off") turnOn(); else if (e.detail === 0) phase === "recording" ? stop() : start(); }); // a click without a hold (screen readers, switch control) starts, and the next one ends
key.addEventListener("keydown", (e) => { if ((e.key === " " || e.key === "Enter") && phase !== "off") { e.preventDefault(); if (!e.repeat) start(); } });
key.addEventListener("keyup", (e) => { if ((e.key === " " || e.key === "Enter") && phase !== "off") { e.preventDefault(); stop(); } });
off.addEventListener("click", () => { release(); phase = "off"; key.disabled = false; key.textContent = "Turn on microphone"; look("ready", "Microphone off"); key.focus(); });
addEventListener("keydown", (e) => { if (e.code === "ControlRight") { if (!e.repeat) start(); } else if (phase === "recording" && e.ctrlKey) cancel("Cancelled, as Utter does when you press another key"); });
addEventListener("keyup", (e) => { if (e.code === "ControlRight") stop(); }); addEventListener("blur", stop);
addEventListener("pagehide", () => { release(); phase = "off"; key.disabled = false; key.textContent = "Turn on microphone"; });
if (!still) new IntersectionObserver(([e], io) => { if (e.isIntersecting && !document.hidden) { io.disconnect(); setTimeout(() => { if (phase === "off" && !playing) example(); }, 900); } }, { threshold: .3 }).observe($("talker"));
