// The bench: type the way you talk, and the app's own rules answer. Words that get left out land in the tray below.
import { dropped } from "./words.js";
import { pile } from "./pile.js";
const $ = (id) => document.getElementById(id), rough = $("rough"), result = $("result");
const LANGS = {
  en: { text: rough.value, say: ["um", "new line", "new paragraph", "scratch that"] },
  "ur-Latn": { text: "um kal dheere dheere chalna nayi line phir ghar aa jana", say: ["um", "nayi line", "naya paragraph", "scratch that"] },
  ur: { text: "کل ہم دیر سے آئیں گے نئی لائن کھانا تیار رکھنا", say: ["نئی لائن", "نیا پیراگراف"] },
};
await document.fonts.load('40px "Bagel Fat One"').catch(() => {});
const bin = pile($("bin"), { color: () => "#101314", grab: $("bin").parentElement, most: 60 }); let lang = "en";
function run() {
  const { text, did } = clean(rough.value, { language: lang, replace: { [$("wrong").value.trim()]: $("right").value } }), out = dropped(rough.value, text);
  result.textContent = text || "Your text appears here"; result.classList.toggle("empty", !text); $("copy").disabled = !text;
  $("did").replaceChildren(...did.map((d) => { const li = document.createElement("li"); li.textContent = d; return li; }));
  $("binNote").textContent = out.length ? `Left out: ${out.length} ${out.length === 1 ? "word" : "words"}` : "Nothing left out";
  bin.keep(out, (w, k) => ({ x: 60 + ((k * 97) % Math.max(80, $("bin").clientWidth - 120)), y: -30 - k * 34, px: 32, va: (k % 2 ? 1 : -1) * 2 }));
}
function chips() {
  $("say").replaceChildren(...LANGS[lang].say.map((word) => { const b = document.createElement("button"); b.type = "button"; b.className = "key wee"; b.textContent = word; b.addEventListener("click", () => { rough.setRangeText(` ${word} `, rough.selectionStart, rough.selectionEnd, "end"); rough.focus(); run(); }); return b; }));
  for (const el of [rough, result, $("say")]) { el.dir = lang === "ur" ? "rtl" : "ltr"; el.lang = lang; }
}
const tabs = [...document.querySelectorAll("[data-lang]")];
for (const b of tabs) b.addEventListener("click", () => { LANGS[lang].text = rough.value; lang = b.dataset.lang; rough.value = LANGS[lang].text; for (const x of tabs) x.setAttribute("aria-pressed", x === b); rough.setSelectionRange(rough.value.length, rough.value.length); chips(); run(); });
for (const id of ["rough", "wrong", "right"]) $(id).addEventListener("input", run);
$("copy").addEventListener("click", async () => { try { await navigator.clipboard.writeText(result.textContent); $("copy").textContent = "Copied"; } catch { $("copy").textContent = "Couldn’t copy. Select the text instead"; } setTimeout(() => { $("copy").textContent = "Copy text"; }, 2000); });
rough.setSelectionRange(rough.value.length, rough.value.length); chips(); run();
