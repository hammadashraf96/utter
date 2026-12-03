"""Utter: hold a key, speak, and clean text is typed into whatever app you're using."""
from __future__ import annotations

import json
import logging
import queue
import threading
import time
from datetime import datetime

from pynput import keyboard

from . import cleanup, config, output
from .recorder import SAMPLE_RATE, Recorder

log = logging.getLogger("utter")
MIN_SECONDS = 0.3


def _parse_key(name: str):
    name = name.strip().lower()
    if hasattr(keyboard.Key, name):
        return getattr(keyboard.Key, name)
    if len(name) == 1:
        return keyboard.KeyCode.from_char(name)
    raise SystemExit(f'Utter: unknown push_to_talk key "{name}" (try ctrl_r, alt_r, f8, f9, caps_lock)')


class Utter:
    def __init__(self, cfg: config.Config):
        self.cfg = cfg
        self.mode = cfg.mode
        self.recorder = Recorder()
        self.ptt_key = _parse_key(cfg.push_to_talk)
        self.source: str | None = None        # "ptt" or "hands_free" while recording
        self.transcriber = None
        self.jobs: queue.Queue = queue.Queue()
        self.icon = None
        self.state = "loading"

    # ---------- state & feedback ----------
    def set_state(self, state: str) -> None:
        self.state = state
        if self.icon is not None:
            from .tray import make_icon
            self.icon.icon = make_icon(state)
            self.icon.title = f"Utter: {state} · {self.mode} cleanup"

    def sound(self, kind: str) -> None:
        if self.cfg.sounds:
            threading.Thread(target=output.beep, args=(kind,), daemon=True).start()

    # ---------- recording ----------
    def start(self, source: str) -> None:
        if self.transcriber is None:
            self.sound("error")
            log.info("Still loading the Whisper model, try again in a moment")
            return
        try:
            self.recorder.start()
        except Exception as e:
            self.sound("error")
            log.error("Could not open the microphone: %s", e)
            return
        self.source = source
        self.set_state("recording")
        self.sound("start")

    def stop(self, cancel: bool = False) -> None:
        if self.source is None:
            return
        audio = self.recorder.stop()
        self.source = None
        if cancel or len(audio) < MIN_SECONDS * SAMPLE_RATE:
            self.set_state("idle")
            return
        self.sound("stop")
        self.set_state("busy")
        self.jobs.put(audio)

    # ---------- keyboard ----------
    def on_press(self, key) -> None:
        if key == self.ptt_key:
            if self.source is None:
                self.start("ptt")
        elif key == keyboard.Key.esc and self.source is not None:
            self.stop(cancel=True)
        elif self.source == "ptt":
            # another key while holding push-to-talk means a shortcut (e.g. Ctrl+C), not dictation
            self.stop(cancel=True)

    def on_release(self, key) -> None:
        if key == self.ptt_key and self.source == "ptt":
            self.stop()

    def toggle_hands_free(self) -> None:
        if self.source is None:
            self.start("hands_free")
        elif self.source == "hands_free":
            self.stop()

    def toggle_mode(self, *_args) -> None:
        self.mode = "claude" if self.mode == "local" else "local"
        log.info("Cleanup mode: %s", self.mode)
        self.set_state(self.state)
        self.sound("start" if self.mode == "claude" else "stop")

    # ---------- processing ----------
    def worker(self) -> None:
        while True:
            audio = self.jobs.get()
            t0 = time.perf_counter()
            try:
                raw = self.transcriber.transcribe(audio)
                text = cleanup.clean(raw, self.cfg.replace)
                if self.mode == "claude" and text:
                    from .polish import polish
                    text = polish(text, self.cfg.claude_model)
                if text:
                    output.type_text(text + " ", self.cfg.restore_clipboard)
                    self.save_history(raw, text, len(audio) / SAMPLE_RATE)
                log.info("%.1fs audio -> %d chars in %.2fs (%s)", len(audio) / SAMPLE_RATE, len(text),
                         time.perf_counter() - t0, self.mode)
            except Exception:
                log.exception("Dictation failed")
                self.sound("error")
            finally:
                if self.source is None:
                    self.set_state("idle")

    def save_history(self, raw: str, text: str, seconds: float) -> None:
        if not self.cfg.history:
            return
        entry = {"time": datetime.now().isoformat(timespec="seconds"), "seconds": round(seconds, 1),
                 "mode": self.mode, "raw": raw, "text": text}
        with open(config.HISTORY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def load_model(self) -> None:
        from .transcriber import Transcriber
        try:
            self.transcriber = Transcriber(self.cfg.model, self.cfg.device, self.cfg.language, self.cfg.hints)
            self.set_state("idle")
            self.sound("start")
            log.info("Ready. Hold %s and speak.", self.cfg.push_to_talk)
        except Exception:
            log.exception("Could not load the Whisper model")
            self.set_state("loading")
            self.sound("error")

    # ---------- run ----------
    def run(self) -> None:
        threading.Thread(target=self.load_model, daemon=True).start()
        threading.Thread(target=self.worker, daemon=True).start()
        keyboard.Listener(on_press=self.on_press, on_release=self.on_release, daemon=True).start()
        keyboard.GlobalHotKeys({self.cfg.hands_free: self.toggle_hands_free,
                                self.cfg.toggle_mode: self.toggle_mode}).start()
        try:
            self.run_tray()
        except Exception as e:  # no tray available (e.g. headless Linux): keep running in the terminal
            log.info("No system tray (%s); running in the terminal. Ctrl+C to quit.", e)
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass

    def run_tray(self) -> None:
        import pystray

        from .tray import make_icon, open_path

        def set_mode(mode):
            return lambda icon, item: self.toggle_mode() if self.mode != mode else None

        menu = pystray.Menu(
            pystray.MenuItem("Utter", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Local cleanup (free)", set_mode("local"), checked=lambda i: self.mode == "local", radio=True),
            pystray.MenuItem("Claude polish", set_mode("claude"), checked=lambda i: self.mode == "claude", radio=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Open settings", lambda i, it: open_path(config.CONFIG_PATH)),
            pystray.MenuItem("Open history", lambda i, it: config.HISTORY_PATH.exists() and open_path(config.HISTORY_PATH)),
            pystray.MenuItem("Quit", lambda icon, item: icon.stop()),
        )
        self.icon = pystray.Icon("utter", make_icon(self.state), "Utter: loading", menu)
        self.icon.run()


def main() -> None:
    cfg = config.load()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(config.HOME / "utter.log", encoding="utf-8")],
    )
    log.info("Settings: %s", config.CONFIG_PATH)
    Utter(cfg).run()
