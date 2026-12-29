// What happened to each word between what was said and what gets typed. Pure functions, tested in tests/site.test.mjs.
const FILLER = /^(u+m+|u+h+|e+r+m*|h+m+)\W*$/i, bare = (w) => w.toLowerCase().replace(/[^\p{L}\p{N}']/gu, "");
export const split = (text) => text.split(/\s+/).filter(Boolean);
/** Typed text → its words, with "\n" and "\n\n" kept as words of their own. */
export const splitTyped = (text) => text.split(/(\n+)|[^\S\n]+/).filter(Boolean);
/** Lines the two up. Each entry is { was, now, how }: "keep" (now may gain a capital or full stop), "drop", "turn" (a command or a vocabulary fix) or "new" (nothing said, such as a line break). When a word was said twice the later one is kept, which is also how “scratch that” works. */
export function follow(said, typed) {
  const a = split(said), b = splitTyped(typed), n = a.length, m = b.length, L = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1)), out = [];
  for (let i = 1; i <= n; i++) for (let j = 1; j <= m; j++) L[i][j] = bare(a[i - 1]) && bare(a[i - 1]) === bare(b[j - 1]) ? L[i - 1][j - 1] + 1 : Math.max(L[i - 1][j], L[i][j - 1]);
  let i = n, j = m, gone = [], fresh = [];
  const flush = () => { const words = fresh.filter((w) => !/^\n/.test(w)), turned = words.length > 0 || (fresh.length > 0 && gone.length > 0); out.unshift(...gone.map((was) => ({ was, how: turned && !FILLER.test(was) ? "turn" : "drop" })), ...fresh.map((now) => ({ now, how: "new" }))); gone = []; fresh = []; };
  while (i || j) {
    if (i && j && bare(a[i - 1]) && bare(a[i - 1]) === bare(b[j - 1])) { flush(); out.unshift({ was: a[--i], now: b[--j], how: "keep" }); }
    else if (j && (!i || L[i][j - 1] > L[i - 1][j])) fresh.unshift(b[--j]);
    else if (i && (!j || L[i - 1][j] >= L[i][j - 1])) gone.unshift(a[--i]);
    else fresh.unshift(b[--j]);
  }
  flush(); return out;
}
/** The words that were left out, in order. */
export const dropped = (said, typed) => follow(said, typed).filter((w) => w.how === "drop").map((w) => w.was);
