// Not found: press the mouth and it can only say “um”.
import { mouth, SHAPES } from "./mouth.js";
import { pile } from "./pile.js";
const talk = document.querySelector(".talker"), canvas = document.querySelector(".lost > canvas"), m = mouth(talk.querySelector(".m-back"), talk.querySelector(".m-front")), WORDS = ["um", "uh", "er", "hmm", "um"]; let n = 0;
await document.fonts.load('40px "Bagel Fat One"').catch(() => {});
const heap = pile(canvas, { color: () => "#0d4f5b", grab: document.querySelector(".lost"), most: 34 });
function um() { const r = talk.getBoundingClientRect(), c = canvas.getBoundingClientRect(), w = WORDS[n++ % WORDS.length]; m.shape(SHAPES.u); setTimeout(() => m.shape(SHAPES.m), 150); setTimeout(() => m.shape({}), 330); setTimeout(() => heap.drop(w, { x: r.left + r.width / 2 - c.left, y: r.top + r.height * .5 - c.top, px: 46 + (n * 17) % 44, vx: -420 + (n * 97) % 560, vy: -300, va: (n % 2 ? 1 : -1) * 3 }), 90); }
talk.addEventListener("click", um); if (!matchMedia("(prefers-reduced-motion: reduce)").matches) [500, 1000, 1600].forEach((t) => setTimeout(um, t)); else [0, 1, 2].forEach(um);
