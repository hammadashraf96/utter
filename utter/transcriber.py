"""Local speech-to-text with faster-whisper. Audio never leaves the machine."""
from __future__ import annotations

import logging
import sys

import numpy as np

log = logging.getLogger("utter")


class Transcriber:
    def __init__(self, model: str, device: str = "auto", language: str | None = "en", hints: list[str] | None = None):
        self.language = language
        self.prompt = ", ".join(hints) + "." if hints else None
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

    def transcribe(self, audio: np.ndarray) -> str:
        """audio: mono float32 samples at 16 kHz."""
        segments, _ = self.model.transcribe(
            audio,
            language=self.language,
            beam_size=5,
            vad_filter=True,                # skip silence
            condition_on_previous_text=False,
            initial_prompt=self.prompt,     # biases spelling of your own words
        )
        return " ".join(s.text.strip() for s in segments).strip()
