// The website's word matching. Run with: node --test tests/*.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { follow, dropped, splitTyped } from "../docs/words.js";
import { pose, shapesOf, SHAPES } from "../docs/mouth.js";
const clean = ((m) => (new Function("module", readFileSync(new URL("../docs/clean.js", import.meta.url), "utf8")).call({}, m), m.exports))({ exports: {} });
const left = (said, opt) => dropped(said, clean(said, opt).text);
test("fillers and repeats are what gets left out", () => { assert.deepEqual(left("um, can we we move the review to Friday? I need uh one more day on the report."), ["um,", "we", "uh"]); });
test("scratch that leaves out what came before it", () => { assert.deepEqual(left("let's tell the team tomorrow scratch that let's tell the team today."), ["let's", "tell", "the", "team", "tomorrow", "scratch", "that"]); });
test("spoken commands turn into breaks instead of falling", () => { const f = follow("ship it new paragraph thanks a lot", clean("ship it new paragraph thanks a lot").text); assert.deepEqual(f.filter((w) => w.how === "drop"), []); assert.deepEqual(f.filter((w) => w.how === "turn").map((w) => w.was), ["new", "paragraph"]); assert.ok(f.some((w) => w.how === "new" && w.now === "\n\n")); });
test("vocabulary fixes turn into the right word", () => { const raw = "push it to git hub today", f = follow(raw, clean(raw, { replace: { "git hub": "GitHub" } }).text); assert.deepEqual(f.filter((w) => w.how === "turn").map((w) => w.was), ["git", "hub"]); assert.ok(f.some((w) => w.now === "GitHub")); });
test("a filler next to a fix still falls", () => { assert.deepEqual(left("push it to git hub um", { replace: { "git hub": "GitHub" } }), ["um"]); });
test("the language wall lists what the app lists", () => { const names = readFileSync(new URL("../docs/langs.js", import.meta.url), "utf8").match(/NAMES = "([^"]+)"/)[1].split(", "), app = [...readFileSync(new URL("../utter/languages.py", import.meta.url), "utf8").split("WHISPER_LANGUAGES = {")[1].split("\n}")[0].matchAll(/": "([^"]+)"/g)].map((m) => m[1]); assert.deepEqual([...names].sort(), [...app, "English"].sort()); });
test("the followed words always spell the finished text", () => { for (const s of ["um", "", "yes ok", "well ,, this is odd ,.  right", "hi everyone new paragraph the build is fixed, new line thanks", "the the the end"]) { const t = clean(s).text; assert.equal(follow(s, t).filter((w) => w.now).map((w) => w.now).join("|"), splitTyped(t).join("|")); } });
test("works for Urdu script and Roman Urdu", () => { assert.deepEqual(left("um kal dheere dheere chalna nayi line phir ghar aa jana", { language: "ur-Latn" }), ["um"]); const raw = "کل ہم دیر سے آئیں گے نئی لائن کھانا تیار رکھنا"; assert.ok(follow(raw, clean(raw, { language: "ur" }).text).some((w) => w.now === "\n")); });
test("every word gives the mouth something to do, in shapes it knows", () => { for (const w of ["um", "review", "Friday?", "99", "کل"]) for (const [s, ms] of shapesOf(w)) { assert.ok(SHAPES[s], s); assert.ok(ms > 0); } });
test("lips never cross", () => { for (const s of Object.values(SHAPES)) { const p = pose(s); assert.ok(p.b + 6 >= -p.a - 4 || s.bite, JSON.stringify(s)); assert.ok(p.lo > p.b); for (const d of [p.upper, p.lower, p.hole]) assert.doesNotMatch(d, /NaN|undefined/); } });
