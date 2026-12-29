// Shared by every page: the page colour, the key-shaped tabs and the copy buttons.
const root = document.documentElement, still = matchMedia("(prefers-reduced-motion: reduce)").matches, bar = document.querySelector('meta[name="theme-color"]');
const COLOURS = { ready: "#22d3ee", recording: "#f472b6", working: "#f5d90a" }; // the tray icon's own colours, from utter/tray.py
const flood = document.createElement("div"); flood.className = "flood"; document.body.prepend(flood);
let state = "ready", running = null;
/** Turns the page the colour of a state. from: an element the new colour spreads out of. */
export function tint(next, from) {
  if (next === state) return; if (running) { running.onfinish = null; running.cancel(); } root.style.setProperty("--bg", COLOURS[state]); state = next; const c = COLOURS[next]; bar?.setAttribute("content", c); dispatchEvent(new CustomEvent("tint", { detail: c }));
  const done = () => { root.style.setProperty("--bg", c); flood.style.background = "none"; running = null; }; if (still || document.hidden) { done(); return; }
  const r = from?.getBoundingClientRect(), x = r ? r.left + r.width / 2 : innerWidth / 2, y = r ? r.top + r.height / 2 : innerHeight / 2, R = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  flood.style.background = c; running = flood.animate([{ clipPath: `circle(0px at ${x}px ${y}px)` }, { clipPath: `circle(${R}px at ${x}px ${y}px)` }], { duration: 420, easing: "cubic-bezier(.4,0,.3,1)", fill: "forwards" }); running.onfinish = () => { const a = running; done(); a?.cancel(); };
}
export const colour = () => COLOURS[state];

// Panels with data-name become tabs. A tab stays down like a held key; its name goes in the address so it can be linked to.
for (const box of document.querySelectorAll(".pick")) {
  const panes = [...box.children], list = document.createElement("div"), keys = panes.map((p) => { const id = p.id, b = document.createElement("button"); b.type = "button"; b.className = "key"; b.id = `${id}-tab`; b.textContent = p.dataset.name; b.setAttribute("role", "tab"); b.setAttribute("aria-controls", id); p.setAttribute("role", "tabpanel"); p.setAttribute("aria-labelledby", b.id); list.append(b); return b; });
  list.setAttribute("role", "tablist"); list.setAttribute("aria-label", box.getAttribute("aria-label")); box.removeAttribute("aria-label"); box.prepend(list);
  const open = (k, keep) => { panes.forEach((p, i) => { p.hidden = i !== k; keys[i].setAttribute("aria-selected", i === k); keys[i].tabIndex = i === k ? 0 : -1; }); if (keep) history.replaceState(null, "", `#${panes[k].id}`); box.dispatchEvent(new CustomEvent("opened", { detail: panes[k] })); };
  const named = () => panes.findIndex((p) => p.id === decodeURIComponent(location.hash.slice(1)));
  keys.forEach((b, k) => { b.addEventListener("click", () => open(k, true)); b.addEventListener("keydown", (e) => { const n = { ArrowDown: k + 1, ArrowRight: k + 1, ArrowUp: k - 1, ArrowLeft: k - 1, Home: 0, End: keys.length - 1 }[e.key]; if (n === undefined) return; e.preventDefault(); const t = (n + keys.length) % keys.length; open(t, true); keys[t].focus(); }); });
  const guess = () => { const a = navigator.userAgent, id = /iPhone|iPad/.test(a) ? "iphone" : /Mac/.test(a) ? "mac" : /Linux/.test(a) && !/Android/.test(a) ? "unix" : ""; return Math.max(0, box.dataset.guess ? panes.findIndex((p) => p.id === id) : 0); };
  addEventListener("hashchange", () => { const k = named(); if (k >= 0) open(k); }); box.current = () => panes.find((p) => !p.hidden); const k = named(); open(k >= 0 ? k : guess());
}
for (const b of document.querySelectorAll("[data-copy]")) { b.hidden = false; b.addEventListener("click", async () => { const pre = b.parentElement.querySelector("pre"); try { await navigator.clipboard.writeText(pre.textContent.trim()); b.textContent = "Copied"; } catch { getSelection().selectAllChildren(pre); b.textContent = "Selected. Copy it now"; } setTimeout(() => { b.textContent = "Copy"; }, 1800); }); }
const nav = document.querySelector(".top nav"), here = nav?.querySelector("[aria-current]"); if (here && nav.scrollWidth > nav.clientWidth) nav.scrollLeft = here.offsetLeft - nav.offsetLeft - (nav.clientWidth - here.offsetWidth) / 2;
