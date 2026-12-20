// Hold-to-talk demo. The speech is a written sample; the cleanup is Utter's own rules (clean.js).
(function () {
  const $ = (id) => document.getElementById(id);
  const SAMPLES = [
    ["Message to Sam", "um, can we we move the review to Friday? I need uh one more day on the report."],
    ["Shopping list", "eggs and milk new line bread new line uh coffee the the dark roast"],
    ["Email to the team", "hi everyone, new paragraph the build is uh fixed. new paragraph thanks for for waiting."],
    ["Notes", "call the dentist on Monday scratch that call the dentist on Tuesday at nine."],
  ];
  const demo = $("demo"), key = $("hold"), raw = $("raw"), out = $("out"), state = $("state"), wave = $("wave");
  let n = 0, words = [], heard = 0, timer = 0, working = 0, holding = false;
  for (let i = 0; i < 28; i++) { const b = document.createElement("i"); b.style.setProperty("--h", (0.25 + 0.75 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.6))).toFixed(2)); b.style.setProperty("--d", `${-(i * 137 % 900)}ms`); wave.append(b); }
  const set = (s, label) => { demo.dataset.state = s; state.textContent = label; };
  key.hidden = $("hint").hidden = false;

  function start() {
    if (holding || working) return;
    holding = true; heard = 0;
    const [title, speech] = SAMPLES[n];
    words = speech.split(" ");
    $("docTitle").textContent = title; out.replaceChildren(); raw.textContent = "";
    set("recording", "Recording"); key.textContent = "Let go to type it";
    timer = setInterval(() => {
      heard++; raw.textContent = words.slice(0, heard).join(" ");
      if (heard >= words.length) { clearInterval(timer); state.textContent = "Let go of the key"; demo.dataset.state = "heard"; }
    }, 230);
  }
  function stop() {
    if (!holding) return;
    holding = false; clearInterval(timer); key.textContent = "Hold to talk";
    if (!heard) { set("ready", "Nothing heard. Keep holding while the words appear"); return; }
    set("working", "Working");
    working = setTimeout(() => {
      working = 0;
      const { text } = clean(words.slice(0, heard).join(" "));
      out.replaceChildren(...text.split("\n\n").map((para) => { const p = document.createElement("p"); p.textContent = para; return p; }));
      if (heard >= words.length) n = (n + 1) % SAMPLES.length;
      set("ready", "Ready. Hold again for another sample");
    }, 450);
  }
  // a click without a hold (screen readers, switch control) plays the whole sample
  function whole() { if (holding || working) return; start(); clearInterval(timer); heard = words.length; raw.textContent = words.join(" "); stop(); }

  key.addEventListener("pointerdown", (e) => { if (e.button) return; e.preventDefault(); key.focus(); try { key.setPointerCapture(e.pointerId); } catch {} start(); });
  for (const t of ["pointerup", "pointercancel"]) key.addEventListener(t, stop);
  key.addEventListener("contextmenu", (e) => e.preventDefault());
  key.addEventListener("click", (e) => { if (e.detail === 0 && !holding) whole(); });
  key.addEventListener("keydown", (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); if (!e.repeat) start(); } });
  key.addEventListener("keyup", (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); stop(); } });
  addEventListener("keydown", (e) => { if (e.code === "ControlRight" && !e.repeat) start(); else if (holding && e.ctrlKey) { holding = false; clearInterval(timer); key.textContent = "Hold to talk"; set("ready", "Cancelled, as Utter does when you press another key"); } });
  addEventListener("keyup", (e) => { if (e.code === "ControlRight") stop(); });
  addEventListener("blur", stop);
})();
