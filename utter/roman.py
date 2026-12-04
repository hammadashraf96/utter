"""Devanagari to Roman Urdu letters, the way people text ("क्या हाल है" -> "kya haal hai").

Used only as a fallback for Roman Urdu mode: when Whisper translates a sentence to English instead
of romanizing it, Utter re-transcribes that sentence in Hindi mode. Devanagari spells out every
vowel, so it converts to Latin letters far more reliably than Urdu script (which leaves most
vowels out).
"""
from __future__ import annotations

import re

_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
    "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
    "ल": "l", "व": "w", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    # precomposed nukta letters (Urdu sounds)
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f", "य़": "y",
}
_NUKTA = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f", "य": "y"}
_MATRAS = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri", "े": "e", "ै": "ai",
           "ो": "o", "ौ": "au", "ॅ": "e", "ॉ": "o"}
_VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri", "ए": "e",
           "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o"}
_NASAL = {"ं", "ँ"}
_VIRAMA, _NUKTA_SIGN, _VISARGA = "्", "़", "ः"
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Very common words whose chat spelling the letter rules don't produce.
_WORDS = {
    "में": "mein", "मैं": "main", "नहीं": "nahi", "नही": "nahi", "है": "hai", "हैं": "hain",
    "यह": "yeh", "वह": "woh", "ये": "ye", "वो": "wo", "क्या": "kya", "और": "aur", "हूँ": "hoon",
    "हूं": "hoon", "कि": "ke", "क्यों": "kyun", "बहुत": "bohat", "था": "tha", "थी": "thi",
    "थे": "the", "तो": "to", "भी": "bhi", "ही": "hi", "जी": "ji", "लिए": "liye", "लिये": "liye",
}


def _syllables(word: str) -> list[list[str]] | None:
    """Split a Devanagari word into [consonants, vowel] pieces; vowel 'a*' marks the inherent a."""
    out: list[list[str]] = []
    i = 0
    while i < len(word):
        ch = word[i]
        if ch in _CONSONANTS:
            sound = _CONSONANTS[ch]
            if i + 1 < len(word) and word[i + 1] == _NUKTA_SIGN:
                sound = _NUKTA.get(ch, sound)
                i += 1
            out.append([sound, "a*"])
        elif ch == _NUKTA_SIGN:
            pass
        elif ch in _MATRAS and out:
            out[-1][1] = _MATRAS[ch]
        elif ch == _VIRAMA and out:
            out[-1][1] = ""
        elif ch in _VOWELS:
            out.append(["", _VOWELS[ch]])
        elif ch in _NASAL and out:
            out[-1][1] = (out[-1][1].replace("a*", "a")) + "n"
        elif ch == _VISARGA and out:
            out[-1][1] += "h"
        else:
            return None  # not a Devanagari word
        i += 1
    return out


def _word(word: str) -> str:
    if word in _WORDS:
        return _WORDS[word]
    syl = _syllables(word)
    if syl is None:
        return word.translate(_DIGITS)
    # Hindi/Urdu drop the inherent "a" at the end of a word and between two voiced syllables
    # (समझना -> samajhna, not samajhana).
    if len(syl) > 1 and syl[-1][1] == "a*":
        syl[-1][1] = ""
    for k in range(len(syl) - 2, 0, -1):  # right to left: delete "a" in vowel-C-a-C-vowel
        if syl[k][1] == "a*" and syl[k][0] and syl[k - 1][1] and syl[k + 1][1]:
            syl[k][1] = ""
    # Chat style writes a long "aa" only in a closed syllable (haal, aap, kaam) and "a" in an open one
    # or at the end (jana, khana, zyada, tha); a final "ee" is written "i" (paani, thi).
    parts = []
    for k, (c, v) in enumerate(syl):
        v = v.replace("a*", "a")
        if v == "aa" and c and (k == len(syl) - 1 or syl[k + 1][1]):
            v = "a"
        if v == "ee" and k == len(syl) - 1:
            v = "i"
        parts.append(c + v)
    return "".join(parts)


def devanagari_to_roman(text: str) -> str:
    """Convert Devanagari text to Roman letters; anything else is kept as it is."""
    text = text.replace("।", ".").replace("॥", ".")
    return re.sub(r"[ऀ-ॿ]+", lambda m: _word(m.group(0)), text)
