// A mouth with a sheet of paper for a tongue. It says a sentence word by word, then the sheet is cleaned up.
import { mouth, shapesOf, SHAPES } from "./mouth.js";
import { sheet } from "./sheet.js";
const wait = (ms, sig) => new Promise((ok) => { const t = setTimeout(() => ok(true), ms); sig?.addEventListener("abort", () => { clearTimeout(t); ok(false); }, { once: true }); });
const FILLER = /^(u+m+|u+h+|e+r+m*|h+m+)[.,]?$/i;
/** host: .talker with .m-back, .paper (.text inside) and .m-front · live: hidden status element */
export function talker(host, live) {
  const m = mouth(host.querySelector(".m-back"), host.querySelector(".m-front")), box = host.querySelector(".paper"), text = host.querySelector(".text"), page = sheet(text, live), front = host.querySelector(".m-front"); let job = null;
  const lips = () => { const r = front.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height * .42 }; };
  const fit = () => { box.style.height = "auto"; const to = box.offsetHeight; if (fit.was) { box.style.height = `${fit.was}px`; void box.offsetHeight; } box.style.height = `${to}px`; fit.was = to; };
  const narrow = (s) => ({ ...SHAPES[s], wide: 1 - (1 - SHAPES[s].wide) * .5 }); // the paper needs some width even for “oo”
  addEventListener("resize", () => { fit.was = 0; box.style.height = "auto"; });
  return {
    mouth: m, text, fit, page, lips,
    stop() { job?.abort(); job = null; m.shape("m"); m.shape({}); },
    /** Says it. Resolves true when it got to the end, false when stopped. */
    async say(raw, { pace = 1 } = {}) { job?.abort(); const { signal } = (job = new AbortController()); page.clear(); fit(); for (const w of raw.split(/\s+/)) { page.word(w, lips(), FILLER.test(w) ? 1.4 : 1); fit(); for (const [s, ms] of shapesOf(w)) { m.shape(narrow(s)); if (!await wait(ms * pace, signal)) return false; } if (!await wait((/[.?!]$/.test(w) ? 240 : /,$/.test(w) ? 150 : 34) * pace, signal)) return false; } m.shape({}); return true; },
    /** Puts words on the sheet at once, one quickly after another (for speech that has already been heard). */
    async put(raw) { job?.abort(); const { signal } = (job = new AbortController()); page.clear(); for (const w of raw.split(/\s+/)) { page.word(w, lips(), FILLER.test(w) ? 1.4 : 1); fit(); if (!await wait(38, signal)) return false; } return wait(420, signal); },
    finish(raw, clean, drop) { page.finish(raw, clean, drop); fit(); },
  };
}
export { wait };
