(function () {
  const $ = (id) => document.getElementById(id);
  const rough = $("rough");
  const LANGS = {
    en: { text: rough.value, say: ["um", "new line", "new paragraph", "scratch that"] },
    "ur-Latn": { text: "um kal dheere dheere chalna nayi line phir ghar aa jana", say: ["um", "nayi line", "naya paragraph", "scratch that"] },
    ur: { text: "کل ہم دیر سے آئیں گے نئی لائن کھانا تیار رکھنا", say: ["نئی لائن", "نیا پیراگراف"] },
  };
  let lang = "en";
  function run() {
    const { text, did } = clean(rough.value, { language: lang, replace: { [$("wrong").value.trim()]: $("right").value } });
    $("result").textContent = text || "Your text appears here";
    $("result").classList.toggle("empty", !text);
    $("did").replaceChildren(...did.map((d) => { const li = document.createElement("li"); li.textContent = d; return li; }));
    $("copy").disabled = !text;
  }
  function chips() {
    $("say").replaceChildren(...LANGS[lang].say.map((word) => {
      const b = document.createElement("button"); b.type = "button"; b.textContent = word;
      b.addEventListener("click", () => { rough.setRangeText(` ${word} `, rough.selectionStart, rough.selectionEnd, "end"); rough.focus(); run(); });
      return b;
    }));
    for (const el of [rough, $("result"), $("say")]) { el.dir = lang === "ur" ? "rtl" : "ltr"; el.lang = lang; }
  }
  document.querySelectorAll("[data-lang]").forEach((b) => b.addEventListener("click", () => {
    LANGS[lang].text = rough.value; lang = b.dataset.lang; rough.value = LANGS[lang].text;
    document.querySelectorAll("[data-lang]").forEach((x) => x.setAttribute("aria-pressed", x === b));
    rough.setSelectionRange(rough.value.length, rough.value.length); chips(); run();
  }));
  for (const id of ["rough", "wrong", "right"]) $(id).addEventListener("input", run);
  $("copy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("result").textContent); $("copy").textContent = "Copied"; }
    catch { $("copy").textContent = "Couldn’t copy. Select the text instead"; }
    setTimeout(() => { $("copy").textContent = "Copy text"; }, 2000);
  });
  rough.setSelectionRange(rough.value.length, rough.value.length); chips(); run();
})();
