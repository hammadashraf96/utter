"""Free, offline cleanup rules applied to every transcript.

Which rules run depends on the language, because English rules damage other languages:
"er" is a filler in English but "he" in German, a lone "i" is "I" in English but "the" in Italian,
and Urdu repeats words on purpose ("dheere dheere", "kabhi kabhi").

  English         fillers, stutters, spoken commands, capitals, final full stop
  Roman Urdu      um/uh, spoken commands (English or Urdu), capitals, final full stop
  Urdu script     spoken commands, final "۔"
  anything else   spacing and your vocabulary fixes only
"""
from __future__ import annotations

import re

from .languages import ROMAN_URDU

FILLERS = re.compile(r"(?<![\w'])(?:u+m+|u+h+|e+r+m+|e+r+|a+h+|h+m+|m+h*m+)(?![\w'])[,.]?\s*", re.I)
FILLERS_ROMAN = re.compile(r"(?<![\w'])(?:u+m+|u+h+|h+m+|m+h*m+)(?![\w'])[,.]?\s*", re.I)
REPEATS = re.compile(r"\b(\w+)(?:[,]?\s+\1\b)+", re.I)
SCRATCH = re.compile(r"(?:^|(?<=[.!?\n]))[^.!?\n]*?\bscratch that\b[.,!?]?\s*", re.I)

# Spoken layout commands. In Urdu modes people may say them in English or in Urdu.
_PARAGRAPH = {
    "en": [r"new paragraph"],
    ROMAN_URDU: [r"new paragraph", r"naya paragraph", r"nayaa paragraph"],
    "ur": [r"نیا پیراگراف", r"نیو پیراگراف", r"new paragraph"],
}
_LINE = {
    "en": [r"new line"],
    ROMAN_URDU: [r"new line", r"nayi line", r"nai line", r"naee line"],
    "ur": [r"نئی لائن", r"نیو لائن", r"new line"],
}
_URDU_END = "۔؟!?."


def apply_replacements(text: str, replace: dict[str, str]) -> str:
    for wrong, right in replace.items():
        text = re.sub(rf"(?<!\w){re.escape(wrong)}(?!\w)", right, text, flags=re.I)
    return text


def _command(text: str, phrases: list[str], replacement: str) -> str:
    pattern = r"[,.،۔]?\s*(?<!\w)(?:" + "|".join(phrases) + r")(?!\w)[,.،۔]?\s*"
    return re.sub(pattern, replacement, text, flags=re.I)


def _capitalize_sentences(text: str, fix_i: bool) -> str:
    def up(m: re.Match) -> str:
        return m.group(1) + m.group(2).upper()
    text = re.sub(r"(^|[.!?]\s+|\n\s*)([a-z])", up, text)
    return re.sub(r"\bi\b", "I", text) if fix_i else text


def _tidy_spacing(t: str) -> str:
    t = re.sub(r"\s+([,.!?;:،۔؟])", r"\1", t)     # no space before punctuation
    t = re.sub(r"([,;:،])(?=[^\s\d])", r"\1 ", t)  # one space after commas
    t = re.sub(r"[,]{2,}|,(?=[.!?])", "", t)       # stray double commas, ",."
    t = re.sub(r"^[,.،۔\s]+", "", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    return re.sub(r" *\n *", "\n", t).strip()


def clean(text: str, replace: dict[str, str] | None = None, language: str | None = "en") -> str:
    """Tidy a transcript for `language` ("en", "ur", Roman Urdu, any other code, or None if unknown)."""
    t = " ".join(text.split())
    if not t:
        return ""
    lang = language or "en"
    english, roman, urdu = lang == "en", lang == ROMAN_URDU, lang == "ur"

    if english or roman:
        t = SCRATCH.sub(" ", t)                  # "... scratch that" drops the sentence so far
        t = (FILLERS if english else FILLERS_ROMAN).sub("", t)
    if english:
        t = REPEATS.sub(r"\1", t)                # "I I think" -> "I think"
    if lang in _PARAGRAPH:
        t = _command(t, _PARAGRAPH[lang], "\n\n")
        t = _command(t, _LINE[lang], "\n")
    if replace:
        t = apply_replacements(t, replace)
    t = _tidy_spacing(t)
    if not t:
        return ""
    if english or roman:
        t = _capitalize_sentences(t, fix_i=english)
        if len(t.split()) >= 3 and t[-1] not in ".!?\n:;)\"'":
            t = t.rstrip(",") + "."
    elif urdu and len(t.split()) >= 3 and t[-1] not in _URDU_END + "\n":
        t = t.rstrip("،,") + "۔"
    return t
