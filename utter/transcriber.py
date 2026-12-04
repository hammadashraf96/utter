"""Local speech-to-text with faster-whisper. Audio never leaves the machine."""
from __future__ import annotations

import logging
import sys

import numpy as np

from .languages import ROMAN_PROMPT, ROMAN_URDU, looks_english, whisper_language

log = logging.getLogger("utter")


class Transcriber:
    def __init__(self, model: str, device: str = "auto", language: str | None = "en", hints: list[str] | None = None):
        self.language = language
        hint_text = ", ".join(hints) + "." if hints else ""
        if language == ROMAN_URDU:
            self.prompt = f"{ROMAN_PROMPT} {hint_text}".strip()
        else:
            self.prompt = hint_text or None
        try:
            self.model = self._load(model, device, "default")
            self.device = device
        except Exception as e:
            # On a GPU without CUDA/cuBLAS libraries, faster-whisper loads fine but fails on the
            # first transcription, so _load() runs a warm-up and any failure lands here.
            if device == "cpu":
                raise
            hint = ("" if getattr(sys, "frozen", False)  # Utter.exe: nothing to pip install
                    else ' For GPU speed install the CUDA libraries: pip install "utter[gpu]"')
            log.warning("Whisper on %s failed (%s); using the CPU instead.%s", device, e, hint)
            self.model = self._load(model, "cpu", "int8")
            self.device = "cpu"
        log.info("Whisper model %s ready on %s", model, self.device)

    @staticmethod
    def _load(model: str, device: str, compute_type: str):
        from faster_whisper import WhisperModel
        m = WhisperModel(model, device=device, compute_type=compute_type)
        list(m.transcribe(np.zeros(16_000, dtype=np.float32), beam_size=1)[0])  # warm-up: surfaces CUDA errors now
        return m

    def _run(self, audio: np.ndarray, language: str | None, prompt: str | None) -> tuple[str, str | None]:
        segments, info = self.model.transcribe(
            audio,
            language=language,
            beam_size=5,
            vad_filter=True,                # skip silence
            condition_on_previous_text=False,
            initial_prompt=prompt,          # biases spelling of your own words (and Roman Urdu style)
        )
        text = " ".join(s.text.strip() for s in segments).strip()
        return text, info.language

    def transcribe(self, audio: np.ndarray) -> tuple[str, str | None]:
        """Text for `audio` (mono float32 at 16 kHz), and the language it's written in.

        The language is what the cleanup rules need: the chosen one, the detected one in
        auto mode, or ROMAN_URDU for Urdu in English letters.
        """
        text, detected = self._run(audio, whisper_language(self.language), self.prompt)
        if self.language != ROMAN_URDU:
            return text, self.language or detected
        if text and looks_english(text) and self._spoken_in_urdu(audio):
            # Whisper translated instead of romanizing: redo it in Hindi mode, whose Devanagari
            # spells every vowel, and convert that to Roman letters.
            from .roman import devanagari_to_roman
            hindi, _ = self._run(audio, "hi", None)
            log.info("Roman Urdu: Whisper translated to English; used the Hindi fallback instead")
            text = devanagari_to_roman(hindi) or text
        return text, ROMAN_URDU

    def _spoken_in_urdu(self, audio: np.ndarray) -> bool:
        """True if the speech sounds like Urdu/Hindi rather than English (Whisper's own detector)."""
        try:
            _, _, probs = self.model.detect_language(audio)
        except Exception:  # older faster-whisper: assume the user meant Urdu
            return True
        p = dict(probs)
        return p.get("ur", 0) + p.get("hi", 0) > p.get("en", 0)
