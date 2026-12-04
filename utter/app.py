"""Utter: hold a key, speak, and clean text is typed into whatever app you're using.

Threads:
  * main thread: Tkinter (Settings and History windows, message boxes)
  * tray icon: pystray's own thread
  * keyboard: pynput listeners
  * model loading and transcription: worker threads
Anything that touches a window goes through ui(), which queues it for the main thread.
"""
from __future__ import annotations

import json
import logging
import os
import queue
import sys
import threading
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler

from pynput import keyboard

from . import cleanup, config, output, winutil
from .recorder import SAMPLE_RATE, Recorder
from .shortcuts import key_label

log = logging.getLogger("utter")
MIN_SECONDS = 0.3


def _parse_key(name: str):
    name = name.strip().lower()
    if hasattr(keyboard.Key, name):
        return getattr(keyboard.Key, name)
    return keyboard.KeyCode.from_char(name)


class Utter:
    def __init__(self, cfg: config.Config, root=None, first_run: bool = False):
        self.cfg = cfg
        self.mode = cfg.mode
        self.root = root                      # Tk root (hidden), or None without a GUI
        self.first_run = first_run
        self.recorder = Recorder()
        self.ptt_key = _parse_key(cfg.push_to_talk)
        self.source: str | None = None        # "ptt" or "hands_free" while recording
        self.transcriber = None
        self.jobs: queue.Queue = queue.Queue()
        self.icon = None
        self.state = "loading"
        self.paused = False                   # "Pause Utter" in the tray menu
        self.capturing = False                # Settings is recording a new shortcut
        self.listener = None
        self.hotkeys = None
        self.settings_window = None
        self.history_window = None
        self._ui_queue: queue.Queue = queue.Queue()
        self._load_lock = threading.Lock()

    # ---------- threads -> main thread ----------
    def ui(self, fn, *args) -> None:
        """Run fn(*args) on the main (window) thread."""
        if self.root is None:
            fn(*args)
        else:
            self._ui_queue.put((fn, args))

    def _drain_ui(self) -> None:
        while True:
            try:
                fn, args = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn(*args)
            except Exception:
                log.exception("UI action failed")
        self.root.after(50, self._drain_ui)

    # ---------- state & feedback ----------
    @property
    def shown_state(self) -> str:
        return "paused" if self.paused and self.state == "idle" else self.state

    def set_state(self, state: str) -> None:
        self.state = state
        self.refresh_icon()

    def refresh_icon(self) -> None:
        if self.icon is None:
            return
        from .tray import make_icon, tooltip
        self.icon.icon = make_icon(self.shown_state)
        self.icon.title = tooltip(self)
        self.icon.update_menu()

    def notify(self, message: str) -> None:
        """A Windows notification (toast) from the tray icon; also written to the log."""
        log.info("Notice: %s", message)
        if self.icon is not None:
            try:
                self.icon.notify(message[:250], "Utter")
            except Exception:
                log.exception("Could not show a notification")

    def sound(self, kind: str) -> None:
        if self.cfg.sounds:
            threading.Thread(target=output.beep, args=(kind,), daemon=True).start()

    # ---------- recording ----------
    def start(self, source: str) -> None:
        if self.paused or self.capturing:
            return
        if self.transcriber is None:
            self.sound("error")
            self.notify("Still loading the speech model. Try again in a moment.")
            return
        try:
            self.recorder.start(self.cfg.microphone)
        except Exception as e:
            self.sound("error")
            self.notify(f"Couldn't open the microphone ({e}). Pick one in Settings > Speech, and check "
                        "Windows Settings > Privacy & security > Microphone.")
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
        if self.capturing:
            return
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
        if self.capturing:
            return
        if self.source is None:
            self.start("hands_free")
        elif self.source == "hands_free":
            self.stop()

    def start_keyboard(self) -> None:
        self.ptt_key = _parse_key(self.cfg.push_to_talk)
        self.listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release, daemon=True)
        self.listener.start()
        self.hotkeys = keyboard.GlobalHotKeys({
            self.cfg.hands_free: self.toggle_hands_free,
            self.cfg.toggle_mode: lambda: None if self.capturing else self.ui(self.switch_mode),
        })
        self.hotkeys.daemon = True
        self.hotkeys.start()

    def stop_keyboard(self) -> None:
        for listener in (self.listener, self.hotkeys):
            if listener is not None:
                listener.stop()
        self.listener = self.hotkeys = None

    # ---------- actions (main thread) ----------
    def switch_mode(self) -> None:
        self.set_mode("claude" if self.mode == "local" else "local")

    def set_mode(self, mode: str) -> None:
        if mode == self.mode:
            return
        if mode == "claude" and not config.get_api_key():
            self.sound("error")
            self.notify("Claude polish needs an API key. Paste it in Settings > Cleanup.")
            self.open_settings("cleanup")
            self.refresh_icon()  # put the menu's radio button back
            return
        self.mode = self.cfg.mode = mode
        try:
            config.save(self.cfg)  # remember the choice next time
        except OSError:
            log.exception("Could not save the cleanup mode")
        self.refresh_icon()
        self.sound("start" if mode == "claude" else "stop")
        log.info("Cleanup mode: %s", mode)

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        if self.paused and self.source is not None:
            self.stop(cancel=True)
        self.refresh_icon()

    def toggle_startup(self) -> None:
        winutil.set_startup(not winutil.startup_enabled())
        self.refresh_icon()

    def open_settings(self, tab: str = "shortcuts") -> None:
        if self.root is None:
            return self.open_file(config.CONFIG_PATH)
        if self.settings_window is not None:
            self.settings_window.show(tab)
            return
        from .gui import SettingsWindow
        self.settings_window = SettingsWindow(self, tab)

    def open_history(self) -> None:
        if self.root is None:
            return self.open_file(config.HISTORY_PATH)
        if self.history_window is not None:
            self.history_window.show()
            return
        from .gui import HistoryWindow
        self.history_window = HistoryWindow(self)

    def open_file(self, path) -> None:
        from .tray import open_path
        if path.exists():
            open_path(path)
        else:
            self.notify(f"{path.name} doesn't exist yet.")

    def apply_settings(self, new: config.Config) -> None:
        """Use settings saved from the Settings window, without restarting Utter."""
        old, self.cfg = self.cfg, new
        self.mode = new.mode
        if (old.push_to_talk, old.hands_free, old.toggle_mode) != (new.push_to_talk, new.hands_free, new.toggle_mode):
            self.stop_keyboard()
            self.start_keyboard()
        if (old.model, old.device, old.language, old.hints) != (new.model, new.device, new.language, new.hints):
            threading.Thread(target=self.load_model, args=(True,), daemon=True).start()
        self.refresh_icon()
        log.info("Settings saved")

    def quit(self) -> None:
        log.info("Quitting")
        self.stop_keyboard()
        if self.source is not None:
            self.recorder.stop()
        if self.icon is not None:
            self.icon.stop()
        if self.root is not None:
            self.root.quit()

    # ---------- processing ----------
    def worker(self) -> None:
        while True:
            audio = self.jobs.get()
            t0 = time.perf_counter()
            try:
                raw, language = self.transcriber.transcribe(audio)
                text = cleanup.clean(raw, self.cfg.replace, language)
                mode = self.mode
                if mode == "claude" and text:
                    from .polish import polish
                    text, problem = polish(text, self.cfg.claude_model, language)
                    if problem:
                        self.notify(problem)
                if text:
                    output.type_text(text + " ", self.cfg.restore_clipboard)
                    self.save_history(raw, text, len(audio) / SAMPLE_RATE, mode)
                log.info("%.1fs audio -> %d chars in %.2fs (%s)", len(audio) / SAMPLE_RATE, len(text),
                         time.perf_counter() - t0, mode)
            except Exception as e:
                log.exception("Dictation failed")
                self.sound("error")
                self.notify(f"Dictation failed: {e}")
            finally:
                if self.source is None:
                    self.set_state("idle")

    def save_history(self, raw: str, text: str, seconds: float, mode: str) -> None:
        if not self.cfg.history:
            return
        entry = {"time": datetime.now().isoformat(timespec="seconds"), "seconds": round(seconds, 1),
                 "mode": mode, "raw": raw, "text": text}
        with open(config.HISTORY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def load_model(self, reload: bool = False) -> None:
        from .transcriber import Transcriber
        with self._load_lock:
            cfg = self.cfg
            if reload:
                self.notify(f"Loading the {cfg.model} speech model…")
            try:
                from .languages import multilingual_model, needs_multilingual
                model = multilingual_model(cfg.model) if needs_multilingual(cfg.language) else cfg.model
                transcriber = Transcriber(model, cfg.device, cfg.language, cfg.hints)
            except Exception as e:
                log.exception("Could not load the Whisper model")
                self.sound("error")
                self.notify(f"Couldn't load the speech model {cfg.model} ({e}). The first use of a model "
                            "needs internet to download it.")
                if self.transcriber is None:
                    self.set_state("loading")
                return
            self.transcriber = transcriber
            if self.state == "loading":
                self.set_state("idle")
            self.sound("start")
            log.info("Ready. Hold %s and speak.", self.cfg.push_to_talk)
            if self.first_run:
                self.first_run = False
                self.notify(f"Utter is ready. Hold {key_label(self.cfg.push_to_talk)} and speak. "
                            "Its icon is next to the clock: hover for shortcuts, click for settings.")
            elif reload:
                self.notify(f"Speech model {cfg.model} is ready.")

    def _show_icon_once(self) -> None:
        """On the first start, put the icon next to the clock instead of in the ^ overflow.

        Done once only, so if you later hide it (Windows Settings > Personalization > Taskbar),
        Utter respects that.
        """
        marker = config.HOME / ".tray-shown"
        if marker.exists():
            return
        for _ in range(10):  # Windows creates the icon's settings entry shortly after it appears
            time.sleep(2)
            if winutil.show_in_tray():
                marker.touch()
                return

    # ---------- run ----------
    def run(self) -> None:
        threading.Thread(target=self.load_model, daemon=True).start()
        if winutil.IS_WINDOWS:
            threading.Thread(target=self._show_icon_once, daemon=True).start()
        threading.Thread(target=self.worker, daemon=True).start()
        self.start_keyboard()

        import pystray

        from .tray import build_menu, make_icon, tooltip
        self.icon = pystray.Icon("utter", make_icon(self.state), tooltip(self), build_menu(self))
        if self.root is None:
            self.icon.run()  # no Tkinter: the tray menu still works, settings open as a file
            return
        self.icon.run_detached()
        self.root.after(50, self._drain_ui)
        self.root.mainloop()


# ---------- start-up ----------

def _make_root():
    """The hidden Tk root that owns every window, or None if Tkinter isn't available."""
    try:
        import tkinter as tk
        root = tk.Tk()
    except Exception:
        return None
    root.withdraw()
    root.title("Utter")
    try:
        from PIL import ImageTk

        from .tray import make_icon
        root._utter_icon = ImageTk.PhotoImage(make_icon("idle"))  # keep a reference
        root.iconphoto(True, root._utter_icon)
    except Exception:
        pass
    return root


def _message(root, text: str, error: bool = False, ask: bool = False) -> bool:
    if root is None:
        print(f"Utter: {text}", file=sys.stderr)
        return False
    from tkinter import messagebox
    if ask:
        return messagebox.askyesno("Utter", text, icon="warning")
    (messagebox.showerror if error else messagebox.showinfo)("Utter", text)
    return False


def main() -> None:
    # Started with pythonw / as Utter.exe there's no console: give libraries somewhere to write.
    has_console = sys.stderr is not None
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")  # noqa: SIM115
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")  # noqa: SIM115
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

    config.HOME.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [RotatingFileHandler(config.LOG_PATH, maxBytes=1_000_000, backupCount=1,
                                                           encoding="utf-8")]
    if has_console:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)

    winutil.sharp_text()
    root = _make_root()
    if winutil.already_running():
        _message(root, "Utter is already running.\n\nLook for its icon next to the clock (click ^ if you "
                       "don't see it). Left-click it for Settings, right-click for the menu.")
        return

    first_run = not config.CONFIG_PATH.exists()
    while True:
        try:
            cfg = config.load()
            break
        except config.ConfigError as e:
            log.error("Settings problem: %s", e)
            if not _message(root, f"{e}\n\nReset Utter's settings to the defaults?\n"
                                  "(Your current file is kept as config.toml.bak.)", ask=True):
                return
            config.CONFIG_PATH.replace(config.CONFIG_PATH.with_suffix(".toml.bak"))

    log.info("Starting Utter. Settings: %s", config.CONFIG_PATH)
    try:
        Utter(cfg, root, first_run=first_run).run()
    except Exception as e:
        log.exception("Utter stopped")
        _message(root, f"Utter stopped because of an error:\n{e}\n\nDetails are in {config.LOG_PATH}", error=True)
