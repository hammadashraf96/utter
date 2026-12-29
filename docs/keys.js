// Settings page: a keyboard that presses each shortcut for you (and lights up for your own keys), and a tray icon that shows its states.
import { tint } from "./site.js";
const board = document.getElementById("board"), row = (s) => s.split(" "), W = { Backspace: 2, Tab: 1.5, "\\": 1.5, Caps: 1.8, Enter: 2.2, Shift: 2.3, ShiftR: 2.7, Ctrl: 1.3, CtrlR: 1.3, Win: 1.2, Alt: 1.3, AltR: 1.3, Space: 6.4, Menu: 1.2 }, NAME = { Backspace: "Back", ShiftR: "Shift", CtrlR: "Ctrl", AltR: "Alt", Space: "Space" }, caps = {};
for (const r of [row("Esc 1 2 3 4 5 6 7 8 9 0 - = Backspace"), row("Tab Q W E R T Y U I O P [ ] \\"), row("Caps A S D F G H J K L ; ' Enter"), row("Shift Z X C V B N M , . / ShiftR"), row("Ctrl Win Alt Space AltR Menu CtrlR")]) { const d = document.createElement("div"); for (const k of r) { const i = document.createElement("i"); i.dataset.t = NAME[k] || k; i.style.setProperty("--u", W[k] || 1); d.append(i); caps[k] = i; } board.append(d); }
const press = (list) => { for (const k in caps) caps[k].classList.toggle("on", list.includes(k)); }, ways = [...document.querySelectorAll("[data-keys]")];
const pick = (b) => { for (const x of ways) x.setAttribute("aria-pressed", x === b); press(b.dataset.keys.split(" ")); document.getElementById("keySay").textContent = b.dataset.say; };
for (const b of ways) b.addEventListener("click", () => pick(b)); pick(ways[0]);
const CODE = { Escape: "Esc", ControlLeft: "Ctrl", ControlRight: "CtrlR", AltLeft: "Alt", AltRight: "AltR", ShiftLeft: "Shift", ShiftRight: "ShiftR", MetaLeft: "Win", ContextMenu: "Menu", CapsLock: "Caps", Minus: "-", Equal: "=", BracketLeft: "[", BracketRight: "]", Backslash: "\\", Semicolon: ";", Quote: "'", Comma: ",", Period: ".", Slash: "/" }, name = (e) => CODE[e.code] || e.code.replace(/^(Key|Digit)/, ""), held = new Set();
addEventListener("keydown", (e) => { if (!board.offsetParent || !caps[name(e)] || ["Tab", "Enter"].includes(e.key)) return; held.add(name(e)); press([...held]); const hit = ways.find((b) => { const k = b.dataset.keys.split(" "); return k.length === held.size && k.every((x) => held.has(x)); }); if (hit) pick(hit); });
addEventListener("keyup", (e) => { held.delete(name(e)); }); addEventListener("blur", () => held.clear());
const states = [...document.querySelectorAll("[data-tray]")], icon = document.getElementById("trayIcon");
const show = (b) => { for (const x of states) x.setAttribute("aria-pressed", x === b); icon.setAttribute("color", b.dataset.hex); document.getElementById("traySay").textContent = b.dataset.say; tint(b.dataset.tray, b); };
for (const b of states) b.addEventListener("click", () => show(b));
document.querySelector(".pick").addEventListener("opened", (e) => { if (e.detail.id !== "tray") tint("ready"); });
