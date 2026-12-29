// How it works: one example sentence, followed through the five steps. Its loudness is worked out from the same mouth shapes that say it.
import { shapesOf } from "./mouth.js";
import { sheet } from "./sheet.js";
import { pile } from "./pile.js";
const SAID = "um, can we we move the review to Friday?", still = matchMedia("(prefers-reduced-motion: reduce)").matches, LOUD = { a: 1, e: .8, i: .7, o: .95, u: .62, m: .3, f: .2, l: .42, s: .3, r: .5, k: .26 };
const parts = [], words = []; let end = 0; for (const w of SAID.split(" ")) { const at = end; for (const [s, ms] of shapesOf(w)) { parts.push([end, end + ms * 1.5, LOUD[s]]); end += ms * 1.5; } words.push([w, at, end]); end += /[,?]/.test(w) ? 150 : 45; }
const STEP = 26, BARS = Array.from({ length: Math.ceil(end / STEP) }, (_, k) => { const t = k * STEP, p = parts.find(([a, b]) => t >= a && t < b); return p ? p[2] * (.55 + .45 * Math.abs(Math.sin(k * 1.9) * Math.cos(k * .7))) : .05; });
const typed = clean(SAID).text, el = (id) => document.getElementById(id), $ = (box, s) => box.querySelector(s);
/** Runs draw(0…1) over ms and resolves true at the end; stop() ends it early. */
function run(ms, draw) { let raf, ok; const p = new Promise((r) => { ok = r; }), t0 = performance.now(); if (still) { draw(1); ok(true); } else { const f = (t) => { const k = Math.min(1, (t - t0) / ms); draw(k); if (k < 1) raf = requestAnimationFrame(f); else ok(true); }; raf = requestAnimationFrame(f); } p.stop = () => { cancelAnimationFrame(raf); ok(false); }; return p; }
function trace(canvas, upTo, { color = "#101314", window: win } = {}) {
  const w = canvas.clientWidth, h = canvas.clientHeight, d = Math.min(devicePixelRatio || 1, 2); if (!w) return; if (canvas.width !== Math.round(w * d)) { canvas.width = w * d; canvas.height = h * d; } const g = canvas.getContext("2d"), s = w / BARS.length; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h);
  if (win !== undefined) { g.fillStyle = "#f5d90a"; g.beginPath(); g.roundRect(win * w - w * .07, 0, w * .14, h, 10); g.fill(); }
  BARS.forEach((v, k) => { g.fillStyle = k / BARS.length <= upTo ? color : "#c3ced2"; const b = Math.max(4, v * h * .86); g.beginPath(); g.roundRect(k * s + s * .16, (h - b) / 2, s * .68, b, s * .34); g.fill(); });
}
const STEPS = {
  record(box) {
    const c = $(box, "canvas"), say = $(box, ".say"), key = $(box, ".hold"), stop = $(box, ".cancel"); let job, at = 0;
    const show = (k) => { at = k; trace(c, k, { color: "#b8256f" }); say.textContent = `Recording, ${(k * end / 1000).toFixed(1)} seconds`; };
    const go = async () => { job?.stop(); key.classList.add("down"); job = run(end * 1.05, show); if (await job) { key.classList.remove("down"); say.textContent = `Let go. ${(end / 1000).toFixed(1)} seconds recorded`; } };
    key.addEventListener("click", go); stop.addEventListener("click", () => { job?.stop(); key.classList.remove("down"); trace(c, 0); say.textContent = "Cancelled. Nothing is typed."; });
    return { go, stop: () => { job?.stop(); key.classList.remove("down"); if (at < 1) show(1); } };
  },
  transcribe(box) {
    const c = $(box, "canvas"), at = $(box, ".heardat"); let job; const spans = words.map(([w, a, b]) => { const s = document.createElement("span"); s.textContent = w; s.style.left = `${(a + b) / 2 / end * 100}%`; at.append(s); return [s, a / end, b / end]; });
    const lay = () => { const ends = []; for (const [s, a, b] of spans) { const w = s.offsetWidth, W = at.clientWidth, x = Math.max(0, Math.min(W - w, (a + b) / 2 * W - w / 2)); let r = ends.findIndex((e) => e + 8 < x); if (r < 0) r = ends.length; ends[r] = x + w; s.style.left = `${x}px`; s.style.top = `${r * 26}px`; } };
    const go = async () => { job?.stop(); lay(); job = run(3600, (k) => { trace(c, 1, k < 1 ? { window: k } : {}); for (const [s, , b] of spans) s.style.opacity = k * 1.02 >= b || k === 1 ? 1 : 0; }); await job; };
    $(box, ".again").addEventListener("click", go); return { go, stop: () => { job?.stop(); trace(c, 1); for (const [s] of spans) s.style.opacity = 1; } };
  },
  clean(box) {
    const text = $(box, ".text"), page = sheet(text), c = $(box, ".fall"), heap = pile(c, { color: () => "#101314", grab: $(box, ".stage"), most: 14 }); let timer;
    const go = () => { clearTimeout(timer); page.clear(); for (const w of SAID.split(" ")) page.word(w, null, /^(um|uh)/.test(w) ? 1.35 : 1); timer = setTimeout(() => page.finish(SAID, typed, (w, p, px) => { const r = c.getBoundingClientRect(); heap.drop(w, { x: p.x - r.left, y: p.y - r.top, px, vx: 90, vy: -140, va: 2 }); }), still ? 0 : 900); };
    $(box, ".again").addEventListener("click", go); return { go, stop: () => clearTimeout(timer) };
  },
  polish(box) {
    const text = $(box, ".text"), keys = [...box.querySelectorAll("[data-mode]")], sent = $(box, ".sent"); const set = (b) => { for (const k of keys) k.setAttribute("aria-pressed", k === b); const claude = b.dataset.mode === "claude"; text.textContent = claude ? "Could we move the review to Friday?" : typed; sent.textContent = claude ? "This text, to Anthropic, with your own key" : "Nothing"; if (!still) text.animate([{ opacity: .2 }, { opacity: 1 }], 220); };
    for (const k of keys) k.addEventListener("click", () => set(k)); return { go: () => set(keys[0]) };
  },
  type(box) {
    const out = $(box, ".win p"), list = $(box, ".kept"), sw = $(box, "[data-keep]"); let timer; const row = () => { list.textContent = sw.getAttribute("aria-pressed") === "true" ? `Saved in your history file: “${typed}”` : "History is off, so nothing is kept."; };
    const go = () => { clearTimeout(timer); out.textContent = "Hi Sam, "; list.textContent = ""; timer = setTimeout(() => { out.textContent = `Hi Sam, ${typed} `; row(); }, still ? 0 : 700); };
    sw.addEventListener("click", () => { sw.setAttribute("aria-pressed", sw.getAttribute("aria-pressed") !== "true"); row(); }); $(box, ".again").addEventListener("click", go); return { go, stop: () => clearTimeout(timer) };
  },
};
await document.fonts.load('40px "Bagel Fat One"').catch(() => {});
const box = document.querySelector(".pick"), live = new Map(); let on; const open = (pane) => { on?.stop?.(); if (!live.has(pane)) live.set(pane, STEPS[pane.id](pane)); on = live.get(pane); on.go(); };
box.addEventListener("opened", (e) => open(e.detail)); open(box.current()); addEventListener("resize", () => { on?.stop?.(); });
