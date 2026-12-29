// The sheet of paper: spoken words land on it one by one, then it is cleaned up. Left-out words are handed to the pile, the rest slide together.
import { follow } from "./words.js";
const still = matchMedia("(prefers-reduced-motion: reduce)").matches, h = (cls, text) => { const s = document.createElement("span"); s.className = cls; s.textContent = text; return s; };
const EASE = "cubic-bezier(.3,1.25,.5,1)";
/** paper: holds the visible words (hidden from screen readers) · live: a hidden status line that gets the finished text */
export function sheet(paper, live) {
  let said = [];
  const place = (s) => { const r = s.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height }; };
  return {
    clear() { said = []; paper.replaceChildren(); },
    /** One spoken word. from: a point on screen it flies out of. */
    word(text, from, size = 1) { const s = h("said", text); s.style.fontSize = `${size}em`; paper.append(s, " "); said.push(s); if (from && !still) { const p = place(s); s.animate([{ transform: `translate(${from.x - p.x}px, ${from.y - p.y}px) scale(.3)`, opacity: 0 }, { opacity: 1, offset: .25 }, { transform: "none" }], { duration: 340, easing: "cubic-bezier(.2,.8,.3,1)" }); } return s; },
    /** Replaces what is on the sheet with the finished text. drop(word, box, size) is called for every word left out. */
    finish(raw, text, drop) {
      const old = said.length === raw.split(/\s+/).filter(Boolean).length ? said : [], was = old.map(place), px = old[0] && parseFloat(getComputedStyle(old[0]).fontSize); let k = 0; const moves = [], out = document.createDocumentFragment();
      for (const w of follow(raw, text)) {
        const from = w.was !== undefined ? k++ : -1;
        if (w.how === "drop") { if (was[from]) drop?.(w.was, was[from], parseFloat(getComputedStyle(old[from]).fontSize)); }
        else if (w.how === "keep") { const s = h("typed", w.now); out.append(s, " "); if (was[from]) moves.push([s, was[from]]); }
        else if (w.now) { if (/^\n/.test(w.now)) { const br = h("gap", ""); if (w.now === "\n") br.classList.add("one"); out.append(br); } else { const s = h("typed", w.now); out.append(s, " "); moves.push([s, null]); } }
      }
      paper.replaceChildren(out); said = []; if (live) live.textContent = text;
      if (still || !px) return; const now = moves.map(([s]) => place(s));
      moves.forEach(([s, p], i) => s.animate(p ? [{ transform: `translate(${p.x - now[i].x}px, ${p.y - now[i].y}px) scale(${Math.min(1.5, p.w / now[i].w)})` }, { transform: "none" }] : [{ opacity: 0, transform: "scale(.6)" }, { opacity: 1, transform: "none" }], { duration: 460, easing: EASE, fill: "backwards", delay: p ? 90 : 240 }));
    },
  };
}
