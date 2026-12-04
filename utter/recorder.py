"""Microphone capture at 16 kHz mono, the format Whisper expects."""
from __future__ import annotations

import threading

import numpy as np

SAMPLE_RATE = 16_000


class Recorder:
    def __init__(self):
        self._chunks: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._stream = None

    @property
    def recording(self) -> bool:
        return self._stream is not None

    def start(self, microphone: str = "") -> None:
        """Start recording from `microphone` (a name from list_microphones), or the default one."""
        import sounddevice as sd

        if self._stream:
            return
        with self._lock:
            self._chunks = []
        device = _find_device(microphone) if microphone else None
        self._stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                      device=device, callback=self._callback)
        self._stream.start()

    def _callback(self, indata, frames, time, status) -> None:
        with self._lock:
            self._chunks.append(indata[:, 0].copy())

    def stop(self) -> np.ndarray:
        """Stop recording and return the captured audio (possibly empty)."""
        if not self._stream:
            return np.zeros(0, dtype=np.float32)
        self._stream.stop()
        self._stream.close()
        self._stream = None
        with self._lock:
            audio = np.concatenate(self._chunks) if self._chunks else np.zeros(0, dtype=np.float32)
            self._chunks = []
        return audio


def list_microphones() -> list[str]:
    """Names of the input devices, as the system's default audio API reports them."""
    import sounddevice as sd
    try:
        api = sd.query_devices(kind="input")["hostapi"]
    except Exception:  # no input device at all
        return []
    return [d["name"] for d in sd.query_devices() if d["max_input_channels"] > 0 and d["hostapi"] == api]


def _find_device(name: str) -> int | None:
    """The device index for `name`; None (the default mic) if it's been unplugged."""
    import sounddevice as sd
    try:
        api = sd.query_devices(kind="input")["hostapi"]
    except Exception:
        return None
    for i, d in enumerate(sd.query_devices()):
        if d["name"] == name and d["max_input_channels"] > 0 and d["hostapi"] == api:
            return i
    return None
