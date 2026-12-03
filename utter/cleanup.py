"""Free, offline cleanup rules applied to every transcript."""
from __future__ import annotations

import re

FILLERS = re.compile(r"(?<![\w'])(?:u+m+|u+h+|e+r+m+|e+r+|a+h+|h+m+|m+h*m+)(?![\w'])[,.]?\s*", re.I)
REPEATS = re.compile(r"\b(\w+)(?:[,]?\s+\1\b)+", re.I)
SCRATCH = re.compile(r"(?:^|(?<=[.!?\n]))[^.!?\n]*?\bscratch that\b[.,!?]?\s*", re.I)
NEW_PARAGRAPH = re.compile(r"[,.]?\s*\bnew paragraph\b[,.]?\s*", re.I)
NEW_LINE = re.compile(r"[,.]?\s*\bnew line\b[,.]?\s*", re.I)


def apply_replacements(text: str, replace: dict[str, str]) -> str:
    for wrong, right in replace.items():
        text = re.sub(rf"(?<!\w){re.escape(wrong)}(?!\w)", right, text, flags=re.I)
    return text


def _capitalize_sentences(text: str) -> str:
    def up(m: re.Match) -> str:
        return m.group(1) + m.group(2).upper()
    text = re.sub(r"(^|[.!?]\s+|\n\s*)([a-z])", up, text)
    return re.sub(r"\bi\b", "I", text)


def clean(text: str, replace: dict[str, str] | None = None) -> str:
    """Remove fillers and stutters, apply spoken commands, fix spacing and capitals."""
    t = " ".join(text.split())
    if not t:
        return ""
    t = SCRATCH.sub(" ", t)                      # "... scratch that" drops the sentence so far
    t = FILLERS.sub("", t)                       # um, uh, er, hmm
    t = REPEATS.sub(r"\1", t)                    # "I I think" -> "I think"
    t = NEW_PARAGRAPH.sub("\n\n", t)             # spoken layout commands
    t = NEW_LINE.sub("\n", t)
    if replace:
        t = apply_replacements(t, replace)
    t = re.sub(r"\s+([,.!?;:])", r"\1", t)       # no space before punctuation
    t = re.sub(r"([,;:])(?=[^\s\d])", r"\1 ", t) # one space after commas
    t = re.sub(r"[,]{2,}|,(?=[.!?])", "", t)     # stray double commas, ",."
    t = re.sub(r"^[,.\s]+", "", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r" *\n *", "\n", t).strip()
    if not t:
        return ""
    t = _capitalize_sentences(t)
    if len(t.split()) >= 3 and t[-1] not in ".!?\n:;)\"'":
        t += "."
    return t
