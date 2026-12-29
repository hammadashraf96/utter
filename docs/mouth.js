// The mouth. One set of numbers (how open, how wide, how puckered…) becomes the lips, teeth and tongue; talking is moving those numbers around.
// It comes in two layers, so a sheet of paper can lie between them like a tongue.
const NS = "http://www.w3.org/2000/svg", f = (n) => n.toFixed(1);
const el = (tag, a = {}, ...kids) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); e.append(...kids); return e; };
/** open: gap between the lips · wide: 1 is at rest, less is "oo", more is "ee" · full: lip thickness · tongue: 0 low, 1 behind the teeth · bite: lower lip under the teeth · smile: corners up */
export const REST = { open: .06, wide: 1, full: 1, tongue: 0, bite: 0, smile: .5 };
const V = (open, wide, full = 1, tongue = 0, bite = 0) => ({ open, wide, full, tongue, bite, smile: .25 });
/** The shape for each sound, looked up by letter. */
export const SHAPES = { a: V(.95, .98), e: V(.5, 1.1, .92, .3), i: V(.42, 1.14, .9, .35), o: V(.78, .74, 1.14), u: V(.34, .62, 1.24), m: V(0, .96, .86), f: V(.14, 1, .95, 0, 1), l: V(.42, 1, 1, 1), s: V(.16, 1.08, .94, .5), r: V(.3, .82, 1.1, .4), k: V(.36, 1, 1, .2) };
const GROUP = { a: "a", e: "e", i: "i", y: "i", o: "o", u: "u", w: "u", q: "u", m: "m", b: "m", p: "m", f: "f", v: "f", l: "l", t: "l", d: "l", n: "l", s: "s", z: "s", c: "s", x: "s", j: "s", r: "r", k: "k", g: "k", h: "k" };
/** A word → the shapes it passes through, each with how long it lasts in ms. */
export const shapesOf = (word) => { const out = []; for (const ch of word.toLowerCase()) { const g = GROUP[ch]; if (g && out.at(-1)?.[0] !== g) out.push([g, "aeiou".includes(g) ? 95 : 58]); } return out.length ? out : [["k", 80]]; };

/** Paths for one pose. x runs -300…300, y -170…270, with the resting lip line at 0. */
export function pose({ open, wide, full, bite, smile }) {
  const W = 262 * wide, c = -26 * smile, a = 62 * open, b = 176 * open - 34 * bite, up = a + 76 * full * (.8 + .2 * wide), lo = Math.max(b, -20) + 92 * full, dip = 24 * full, w = W - 34;
  const top = `M${f(-W)} ${f(c)}C${f(-W * .8)} ${f(c - 26)} ${f(-W * .46)} ${f(-up)} ${f(-W * .23)} ${f(-up)}C${f(-W * .11)} ${f(-up)} ${f(-W * .06)} ${f(dip - up)} 0 ${f(dip - up)}C${f(W * .06)} ${f(dip - up)} ${f(W * .11)} ${f(-up)} ${f(W * .23)} ${f(-up)}C${f(W * .46)} ${f(-up)} ${f(W * .8)} ${f(c - 26)} ${f(W)} ${f(c)}`;
  const seam = -a + 4, inTop = `C${f(w * .74)} ${f(c * .5 - a * .72 + 6)} ${f(w * .3)} ${f(seam - 7)} 0 ${f(seam + 3)}C${f(-w * .3)} ${f(seam - 7)} ${f(-w * .74)} ${f(c * .5 - a * .72 + 6)} ${f(-w)} ${f(c + 3)}`;
  const inLow = `C${f(-w * .78)} ${f(c * .4 + b * .78 + 6)} ${f(-w * .42)} ${f(b + 6)} 0 ${f(b + 6)}C${f(w * .42)} ${f(b + 6)} ${f(w * .78)} ${f(c * .4 + b * .78 + 6)} ${f(w)} ${f(c + 3)}`;
  return {
    upper: `${top}L${f(w)} ${f(c + 3)}${inTop}Z`,
    lower: `M${f(-W)} ${f(c)}L${f(-w)} ${f(c + 3)}${inLow}L${f(W)} ${f(c)}C${f(W * .9)} ${f(lo * .58)} ${f(W * .5)} ${f(lo)} 0 ${f(lo)}C${f(-W * .5)} ${f(lo)} ${f(-W * .9)} ${f(lo * .58)} ${f(-W)} ${f(c)}Z`,
    hole: `M${f(w)} ${f(c + 3)}${inTop}${inLow}Z`,
    shine: `M${f(-W * .44)} ${f(b + (lo - b) * .46)}C${f(-W * .36)} ${f(b + (lo - b) * .72)} ${f(-W * .2)} ${f(b + (lo - b) * .8)} ${f(-W * .06)} ${f(b + (lo - b) * .8)}`,
    glint: `M${f(-W * .37)} ${f(-up * .72 - a * .1)}Q${f(-W * .3)} ${f(-up * .86)} ${f(-W * .23)} ${f(-up * .84)}`,
    a, b, w, lo, up,
  };
}
const TEETH = [0, 47, 88, 124, 154]; // edges of the teeth, from the middle out
const tooth = (x0, x1, h) => `M${x0 + 1.5} -30H${x1 - 1.5}V${h - 9}Q${x1 - 1.5} ${h} ${x1 - 10} ${h}H${x0 + 10}Q${x0 + 1.5} ${h} ${x0 + 1.5} ${h - 9}Z`;
let made = 0;
/** Draws a mouth into two elements (replacing the still picture in the page), one behind the paper and one in front of it. */
export function mouth(back, front) {
  const id = `m${++made}`, box = { viewBox: "-300 -170 600 450", "aria-hidden": "true" }, holes = [el("path"), el("path")];
  const teeth = el("g"), low = el("g"), tongue = el("g", {}, el("ellipse", { rx: 128, ry: 74, fill: "#f0607c" }), el("path", { d: "M0-52V20", stroke: "#cf3f60", "stroke-width": 7, "stroke-linecap": "round" }));
  for (const s of [-1, 1]) for (let k = 0; k < 4; k++) { const x = [s * TEETH[k], s * TEETH[k + 1]].sort((p, q) => p - q); teeth.append(el("path", { d: tooth(x[0], x[1], 40 - k * 4), fill: k ? "#fff" : "#fff" })); low.append(el("path", { d: tooth(x[0] * .82, x[1] * .82, 30 - k * 3), fill: "#e8eef0", transform: "scale(1 -1)" })); }
  const hole = el("path", { fill: "#2b0512" }), lower = el("path", { fill: "#d5122f" }), upper = el("path", { fill: "#b30b26" }), shine = el("path", { fill: "none", stroke: "#ff7d8c", "stroke-width": 15, "stroke-linecap": "round" }), glint = el("path", { fill: "none", stroke: "#e8475e", "stroke-width": 10, "stroke-linecap": "round" });
  back.replaceChildren(el("svg", box, el("defs", {}, el("clipPath", { id: `${id}b` }, holes[0])), hole, el("g", { "clip-path": `url(#${id}b)` }, low, tongue), lower, shine));
  front.replaceChildren(el("svg", box, el("defs", {}, el("clipPath", { id: `${id}f` }, holes[1])), el("g", { "clip-path": `url(#${id}f)` }, teeth), upper, glint));
  const now = { ...REST }, vel = {}, still = matchMedia("(prefers-reduced-motion: reduce)").matches; let to = { ...REST }, raf = 0, last = 0;
  function draw() {
    const p = pose(now); hole.setAttribute("d", p.hole); for (const h of holes) h.setAttribute("d", p.hole); lower.setAttribute("d", p.lower); upper.setAttribute("d", p.upper); shine.setAttribute("d", p.shine); glint.setAttribute("d", p.glint);
    teeth.setAttribute("transform", `translate(0 ${f(-p.a + 2 + 6 * now.bite)})`); low.setAttribute("transform", `translate(0 ${f(p.b + 30 - 34 * Math.min(1, now.open * 2.4))})`); tongue.setAttribute("transform", `translate(0 ${f(p.b + 34 - now.tongue * p.b * .5)})`);
    front.style.setProperty("--lip", f(p.lo));
  }
  function step(t) { const h = Math.min((t - last) / 1000 || .016, .033); last = t; let busy = false; for (const k in now) { vel[k] = (vel[k] || 0) + ((to[k] - now[k]) * 900 - (vel[k] || 0) * 46) * h; now[k] += vel[k] * h; if (Math.abs(to[k] - now[k]) > .002 || Math.abs(vel[k]) > .02) busy = true; } now.open = Math.max(0, now.open); draw(); raf = busy ? requestAnimationFrame(step) : 0; }
  draw();
  return { shape(s) { to = { ...REST, ...(typeof s === "string" ? SHAPES[s] : s) }; if (still) { Object.assign(now, to); draw(); } else if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); } }, set(s) { Object.assign(now, REST, typeof s === "string" ? SHAPES[s] : s); to = { ...now }; draw(); } };
}
