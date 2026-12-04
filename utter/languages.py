"""Languages Utter can dictate in, and the special "Roman Urdu" mode.

Whisper writes each language in its own script. Roman Urdu (Urdu typed in English letters,
"Kya haal hai?") isn't a Whisper language, so Utter gets it by running Whisper in English mode with
a Roman Urdu example as the prompt, which makes it write what it hears in Latin letters. In tests on
Google FLEURS Urdu clips that romanized 29 of 30 sentences; the occasional sentence Whisper translates
to English instead is caught by looks_english() and redone through Hindi (see transcriber.py).
"""
from __future__ import annotations

import re

ROMAN_URDU = "ur-Latn"   # stored in settings as the language for Roman Urdu

# Shown first in Settings, then every other Whisper language A-Z.
FEATURED = [
    ("en", "English"),
    ("ur", "Urdu (اردو)"),
    (ROMAN_URDU, "Urdu in English letters (Kya haal hai?)"),
    ("", "Detect automatically"),
]

WHISPER_LANGUAGES = {
    "af": "Afrikaans", "am": "Amharic", "ar": "Arabic", "as": "Assamese", "az": "Azerbaijani",
    "ba": "Bashkir", "be": "Belarusian", "bg": "Bulgarian", "bn": "Bengali", "bo": "Tibetan",
    "br": "Breton", "bs": "Bosnian", "ca": "Catalan", "cs": "Czech", "cy": "Welsh", "da": "Danish",
    "de": "German", "el": "Greek", "es": "Spanish", "et": "Estonian", "eu": "Basque",
    "fa": "Persian", "fi": "Finnish", "fo": "Faroese", "fr": "French", "gl": "Galician",
    "gu": "Gujarati", "ha": "Hausa", "haw": "Hawaiian", "he": "Hebrew", "hi": "Hindi",
    "hr": "Croatian", "ht": "Haitian Creole", "hu": "Hungarian", "hy": "Armenian", "id": "Indonesian",
    "is": "Icelandic", "it": "Italian", "ja": "Japanese", "jw": "Javanese", "ka": "Georgian",
    "kk": "Kazakh", "km": "Khmer", "kn": "Kannada", "ko": "Korean", "la": "Latin",
    "lb": "Luxembourgish", "ln": "Lingala", "lo": "Lao", "lt": "Lithuanian", "lv": "Latvian",
    "mg": "Malagasy", "mi": "Maori", "mk": "Macedonian", "ml": "Malayalam", "mn": "Mongolian",
    "mr": "Marathi", "ms": "Malay", "mt": "Maltese", "my": "Myanmar", "ne": "Nepali", "nl": "Dutch",
    "nn": "Norwegian Nynorsk", "no": "Norwegian", "oc": "Occitan", "pa": "Punjabi", "pl": "Polish",
    "ps": "Pashto", "pt": "Portuguese", "ro": "Romanian", "ru": "Russian", "sa": "Sanskrit",
    "sd": "Sindhi", "si": "Sinhala", "sk": "Slovak", "sl": "Slovenian", "sn": "Shona",
    "so": "Somali", "sq": "Albanian", "sr": "Serbian", "su": "Sundanese", "sv": "Swedish",
    "sw": "Swahili", "ta": "Tamil", "te": "Telugu", "tg": "Tajik", "th": "Thai", "tk": "Turkmen",
    "tl": "Tagalog", "tr": "Turkish", "tt": "Tatar", "uk": "Ukrainian", "ur": "Urdu",
    "uz": "Uzbek", "vi": "Vietnamese", "yi": "Yiddish", "yo": "Yoruba", "yue": "Cantonese",
    "zh": "Chinese",
}


def choices() -> list[tuple[str, str]]:
    """(code, label) for the Settings language list: featured first, then the rest A-Z."""
    featured = {code for code, _ in FEATURED}
    rest = sorted(((c, n) for c, n in WHISPER_LANGUAGES.items() if c not in featured), key=lambda x: x[1])
    return FEATURED + rest


def whisper_language(language: str | None) -> str | None:
    """The language code to give Whisper (Roman Urdu runs in English mode)."""
    return "en" if language == ROMAN_URDU else (language or None)


def needs_multilingual(language: str | None) -> bool:
    """True if this language can't use an English-only (.en) model. Roman Urdu included:
    an English-only model can't understand Urdu speech at all."""
    return language not in ("en",)


def multilingual_model(model: str) -> str:
    """The multilingual twin of an English-only model: small.en -> small."""
    return model[:-3] if model.endswith(".en") else model


# Primes Whisper to write Urdu speech in Latin letters, the way people text.
# A longer, everyday example worked better than a short one (29/30 vs 27/30 FLEURS clips).
ROMAN_PROMPT = ("Kya haal hai? Main theek hoon. Mujhe kal office jana hai, phir meeting hai. "
                "Yeh kaam bohat zaroori hai, is liye jaldi karna hoga. Aap ne khana kha liya?")

_URDU_WORDS = set("""hai hain ka ki ke ko se mein main ne aur ye yeh wo woh tha thi the nahi nahin bhi kar
raha rahe rahi liye par kya kia ho hoon hun gaya gayi gaye tum aap hum mujhe mera meri mere apna apni
jab tab agar lekin magar kyun kaise kahan yahan wahan sab kuch bohat bahut acha accha theek""".split())
_ENGLISH_WORDS = set("""the is are was were of and to in that it for with on this be has have had will
would can could should an as at by from they their there which who what about been not""".split())


def looks_english(text: str) -> bool:
    """True if `text` reads as English sentences rather than Roman Urdu."""
    words = re.findall(r"[a-z']+", text.lower())
    ur = sum(w in _URDU_WORDS for w in words)
    en = sum(w in _ENGLISH_WORDS for w in words)
    return en >= 2 and en > ur
