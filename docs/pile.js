// The words that get left out fall here. A small rigid-body solver: every word is a box the size of its ink, and boxes are pushed apart until none overlap.
const G = 2600, STEP = 1 / 300, PAD = 1.5; // the same small step on every computer, so a slow one shows the same pile
/** canvas: covers the area the words fall through; its bottom edge is the floor. color(): what to paint with. room(): how much height above the floor is free of text; words that come to rest higher go away, so none stay on top of text. */
export function pile(canvas, { color = () => "#111", font = "Bagel Fat One", most = 40, grab, room } = {}) {
  const g = canvas.getContext("2d"), all = [], still = matchMedia("(prefers-reduced-motion: reduce)").matches; let W = 0, H = 0, D = 1, raf = 0, last = 0, late = 0, calm = 0, held = null;
  const size = () => { const r = canvas.getBoundingClientRect(), dy = r.height - H; if (!r.width) return; D = Math.min(devicePixelRatio || 1, 2); canvas.width = Math.round(r.width * D); canvas.height = Math.round(r.height * D); if (H) for (const b of all) { b.y += dy; b.x = Math.max(b.w, Math.min(b.x * r.width / W, r.width - b.w)); } W = r.width; H = r.height; wake(); };
  const corners = (b) => { const c = Math.cos(b.a), s = Math.sin(b.a); return [[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([i, j]) => [b.x + c * b.w * i - s * b.h * j, b.y + s * b.w * i + c * b.h * j]); };
  // moves two bodies (or one and the wall) apart along n at point p, then takes away sideways slip there
  function part(A, B, px, py, nx, ny, deep) {
    const rax = px - A.x, ray = py - A.y, ta = rax * ny - ray * nx, wa = A.im + ta * ta * A.ii; let wb = 0, rbx = 0, rby = 0, tb = 0;
    if (B) { rbx = px - B.x; rby = py - B.y; tb = rbx * ny - rby * nx; wb = B.im + tb * tb * B.ii; }
    const l = deep / (wa + wb); A.x += nx * l * A.im; A.y += ny * l * A.im; A.a += ta * l * A.ii; if (B) { B.x -= nx * l * B.im; B.y -= ny * l * B.im; B.a -= tb * l * B.ii; }
    const tx = -ny, ty = nx; let slip = (A.x - A.px) * tx + (A.y - A.py) * ty + (rax * ty - ray * tx) * (A.a - A.pa); if (B) slip -= (B.x - B.px) * tx + (B.y - B.py) * ty + (rbx * ty - rby * tx) * (B.a - B.pa);
    const sa = rax * ty - ray * tx, sb = rbx * ty - rby * tx, w = A.im + sa * sa * A.ii + (B ? B.im + sb * sb * B.ii : 0), q = Math.max(-.5 * l, Math.min(.5 * l, -slip / w));
    A.x += tx * q * A.im; A.y += ty * q * A.im; A.a += sa * q * A.ii; if (B) { B.x -= tx * q * B.im; B.y -= ty * q * B.im; B.a -= sb * q * B.ii; }
  }
  function meet(A, B) { // separating axes: the shallowest overlap says which way to push
    const dx = A.x - B.x, dy = A.y - B.y; if (dx * dx + dy * dy > (A.r + B.r) ** 2) return;
    const ax = [Math.cos(A.a), Math.sin(A.a)], bx = [Math.cos(B.a), Math.sin(B.a)]; let deep = 1e9, nx = 0, ny = 0, ra = 0, rb = 0;
    for (const [x, y] of [ax, [-ax[1], ax[0]], bx, [-bx[1], bx[0]]]) {
      const pa = A.w * Math.abs(x * ax[0] + y * ax[1]) + A.h * Math.abs(y * ax[0] - x * ax[1]), pb = B.w * Math.abs(x * bx[0] + y * bx[1]) + B.h * Math.abs(y * bx[0] - x * bx[1]), d = dx * x + dy * y, o = pa + pb - Math.abs(d);
      if (o <= 0) return; if (o < deep) { deep = o; const s = d < 0 ? -1 : 1; nx = x * s; ny = y * s; ra = pa; rb = pb; }
    }
    const inside = (p, b, u) => { const x = p[0] - b.x, y = p[1] - b.y; return Math.abs(x * u[0] + y * u[1]) <= b.w + 1 && Math.abs(y * u[0] - x * u[1]) <= b.h + 1; }; let hit = false;
    for (const p of corners(A)) if (inside(p, B, bx)) { const d = B.x * nx + B.y * ny + rb - p[0] * nx - p[1] * ny; if (d > 0) { part(A, B, p[0], p[1], nx, ny, d * .5); hit = true; } }
    for (const p of corners(B)) if (inside(p, A, ax)) { const d = p[0] * nx + p[1] * ny - (A.x * nx + A.y * ny - ra); if (d > 0) { part(A, B, p[0], p[1], nx, ny, d * .5); hit = true; } }
    if (!hit) part(A, B, (A.x + B.x) / 2, (A.y + B.y) / 2, nx, ny, deep * .5);
  }
  function move(h) {
    let cap = 80; // pushing apart may pass speed on but never add any: nothing leaves faster than the fastest word came in
    for (const b of all) { b.px = b.x; b.py = b.y; b.pa = b.a; b.spin = b.va; b.vy += G * h; if (b === held?.b) { b.vx += ((held.x - b.x) * 190 - b.vx * 22) * h; b.vy += ((held.y - b.y) * 190 - b.vy * 22 - G) * h; } b.fall = b.vy; cap = Math.max(cap, Math.hypot(b.vx, b.vy)); b.x += b.vx * h; b.y += b.vy * h; b.a += b.va * h; b.floor = false; }
    for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) meet(all[i], all[j]);
    for (const b of all) for (const [x, y] of corners(b)) { if (y > H) { part(b, null, x, y, 0, -1, y - H); b.floor = true; } if (x < 0) part(b, null, x, y, 1, 0, -x); if (x > W) part(b, null, x, y, -1, 0, x - W); }
    let top = 0; for (const b of all) { b.vx = (b.x - b.px) / h * .999; b.vy = (b.y - b.py) / h; b.va = (b.a - b.pa) / h * .995; if (b.floor && b.fall > 420) b.vy -= b.fall * .24; const v = Math.hypot(b.vx, b.vy), most = Math.min(1800, cap); if (v > most) { b.vx *= most / v; b.vy *= most / v; } const turn = Math.min(14, Math.max(Math.abs(b.spin), cap / b.w)); b.va = Math.max(-turn, Math.min(turn, b.va)); top = Math.max(top, Math.abs(b.vx) + Math.abs(b.vy) + Math.abs(b.va) * 20); }
    return top;
  }
  function draw() {
    g.setTransform(D, 0, 0, D, 0, 0); g.clearRect(0, 0, W, H); g.fillStyle = color(); g.textBaseline = "alphabetic";
    for (const b of all) { const c = Math.cos(b.a), s = Math.sin(b.a); g.setTransform(D * c, D * s, -D * s, D * c, D * b.x, D * b.y); g.font = b.font; g.globalAlpha = b.on; g.fillText(b.text, b.ox, b.oy); } g.globalAlpha = 1;
  }
  const high = () => { const top = room ? H - room() : -1e9; return all.filter((b) => !b.out && Math.min(...corners(b).map((p) => p[1])) < top); };
  function frame(t) { const dt = Math.min((t - last) / 1000 || .016, 1 / 30); last = t; let fast = 0; late += dt; for (; late >= STEP; late -= STEP) fast = move(STEP); calm = fast < 16 && !held ? calm + 1 : 0; for (let k = all.length - 1; k >= 0; k--) if (all[k].out) { all[k].on -= dt * 4; calm = 0; if (all[k].on <= 0) all.splice(k, 1); } if (calm > 24) for (const b of high()) { b.out = true; calm = 0; } draw(); raf = calm > 24 ? 0 : requestAnimationFrame(frame); }
  function wake() { if (!W) return; calm = 0; if (still) { settle(); return; } if (!raf) { last = performance.now(); raf = requestAnimationFrame(frame); } }
  function settle(steps = 900) { for (let again = 4; again--;) { for (let k = 0; k < steps && move(STEP) > 5 + k / 200; k++); const up = high(); if (!up.length) break; for (const b of up) all.splice(all.indexOf(b), 1); } for (const b of all) b.vx = b.vy = b.va = 0; draw(); }
  function add(text, { x, y, px = 34, vx = 0, vy = 0, va = 0, a = 0 } = {}) {
    text = text.replace(/[.,!?…]+$/, "") || text; const f = `${px}px "${font}", sans-serif`; g.setTransform(1, 0, 0, 1, 0, 0); g.font = f; g.textBaseline = "alphabetic"; const m = g.measureText(text), l = -m.actualBoundingBoxLeft, r = m.actualBoundingBoxRight, w = (r - l) / 2 + PAD, h = (m.actualBoundingBoxAscent + m.actualBoundingBoxDescent) / 2 + PAD, mass = w * h / 400;
    const b = { text, font: f, w, h, r: Math.hypot(w, h), ox: -(l + r) / 2, oy: (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2, x: Math.max(w, Math.min(W - w, x ?? W / 2)), y: y ?? -h, a, vx, vy, va, im: 1 / mass, ii: 3 / (mass * (w * w + h * h)), on: 1 };
    b.px = b.x; b.py = b.y; b.pa = b.a; all.push(b); const live = all.filter((q) => !q.out); if (live.length > most) live[0].out = true; return b;
  }
  if (grab) { // words can be picked up and thrown with a mouse; a touch gives them a kick, so the page still scrolls
    const at = (e) => { const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; return { x, y, b: all.findLast((b) => { const dx = x - b.x, dy = y - b.y, c = Math.cos(b.a), s = Math.sin(b.a); return Math.abs(dx * c + dy * s) < b.w + 4 && Math.abs(dy * c - dx * s) < b.h + 4; }) }; }, busy = (e) => e.target.closest("a, button, input, textarea, summary, p, h1, h2");
    grab.addEventListener("pointerdown", (e) => { if (e.button || busy(e)) return; const p = at(e); if (!p.b) return; if (e.pointerType === "mouse") { held = p; e.preventDefault(); grab.style.cursor = "grabbing"; } else { p.b.vy -= 900; p.b.va += (p.x - p.b.x) / 12; } wake(); });
    grab.addEventListener("pointermove", (e) => { if (e.pointerType !== "mouse") return; if (held) { const p = at(e); held.x = p.x; held.y = p.y; wake(); } else grab.style.cursor = !busy(e) && at(e).b ? "grab" : ""; });
    addEventListener("pointerup", () => { if (held) { held = null; grab.style.cursor = ""; wake(); } });
  }
  size(); new ResizeObserver(size).observe(canvas);
  return {
    drop(text, opt) { const b = add(text, opt); wake(); return b; }, redraw: draw, settle,
    /** Makes the pile hold exactly these words: missing ones fall in, extra ones fade away. */
    keep(words, opt) { const want = [...words]; for (const b of all) { if (b.out) continue; const k = want.indexOf(b.said); if (k < 0) b.out = true; else want.splice(k, 1); } want.forEach((w, k) => { add(w, typeof opt === "function" ? opt(w, k) : opt).said = w; }); wake(); },
    get count() { return all.filter((b) => !b.out).length; },
  };
}
