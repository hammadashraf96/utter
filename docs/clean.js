// The free cleanup rules from utter/cleanup.py, for the demo pages. Keep the two in step: tests/test_site_cleanup.py compares them.
(function (root) {
  const W = "[\\p{L}\\p{N}_]";
  const fillers = (list) => new RegExp(`(?<!${W}|')(?:${list})(?!${W}|')[,.]?\\s*`, "giu");
  const FILLERS = { en: fillers("u+m+|u+h+|e+r+m+|e+r+|a+h+|h+m+|m+h*m+"), "ur-Latn": fillers("u+m+|u+h+|h+m+|m+h*m+") };
  const REPEATS = new RegExp(`(?<!${W})(${W}+)(?:,?\\s+\\1(?!${W}))+`, "giu");
  const SCRATCH = new RegExp(`(?:^|(?<=[.!?\\n]))[^.!?\\n]*?(?<!${W})scratch that(?!${W})[.,!?]?\\s*`, "giu");
  const PARAGRAPH = { en: ["new paragraph"], "ur-Latn": ["new paragraph", "naya paragraph", "nayaa paragraph"], ur: ["نیا پیراگراف", "نیو پیراگراف", "new paragraph"] };
  const LINE = { en: ["new line"], "ur-Latn": ["new line", "nayi line", "nai line", "naee line"], ur: ["نئی لائن", "نیو لائن", "new line"] };
  const command = (t, list, to) => t.replace(new RegExp(`[,.،۔]?\\s*(?<!${W})(?:${list.join("|")})(?!${W})[,.،۔]?\\s*`, "giu"), to);

  function clean(text, { language = "en", replace = {} } = {}) {
    const did = new Set();
    const step = (name, next) => { if (next !== t) did.add(name); t = next; };
    let t = text.split(/\s+/).filter(Boolean).join(" ");
    if (!t) return { text: "", did: [] };
    const english = language === "en", latin = english || language === "ur-Latn";
    if (latin) {
      step("Dropped what came before “scratch that”", t.replace(SCRATCH, " "));
      step("Removed fillers", t.replace(FILLERS[language], ""));
    }
    if (english) step("Removed repeated words", t.replace(REPEATS, "$1"));
    step("Started a new paragraph", command(t, PARAGRAPH[language], "\n\n"));
    step("Started a new line", command(t, LINE[language], "\n"));
    for (const [wrong, right] of Object.entries(replace)) {
      if (wrong) step("Applied your vocabulary", t.replace(new RegExp(`(?<!${W})${wrong.replace(/[.*+?^${}()|[\]\\\/-]/g, (c) => c === "-" || c === "/" ? c : `\\${c}`)}(?!${W})`, "giu"), () => right));
    }
    t = t.replace(/\s+([,.!?;:،۔؟])/g, "$1").replace(/([,;:،])(?=[^\s\d])/g, "$1 ").replace(/,{2,}|,(?=[.!?])/g, "")
      .replace(/^[,.،۔\s]+/, "").replace(/[ \t]{2,}/g, " ").replace(/ *\n */g, "\n").trim();
    if (!t) return { text: "", did: [...did] };
    if (latin) {
      let next = t.replace(/(^|[.!?]\s+|\n\s*)([a-z])/g, (m, a, b) => a + b.toUpperCase());
      if (english) next = next.replace(new RegExp(`(?<!${W})i(?!${W})`, "gu"), "I");
      step("Added capitals", next);
      if (t.split(/\s+/).length >= 3 && !".!?\n:;)\"'".includes(t.at(-1))) step("Added a full stop", t.replace(/,+$/, "") + ".");
    } else if (t.split(/\s+/).length >= 3 && !"۔؟!?.\n".includes(t.at(-1))) step("Added a full stop", t.replace(/[،,]+$/, "") + "۔");
    return { text: t, did: [...did] };
  }
  if (typeof module !== "undefined") module.exports = clean; else root.clean = clean;
})(this);
