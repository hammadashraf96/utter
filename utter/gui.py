"""Settings and History windows, built with Tkinter (part of Python on Windows, nothing to install).

Every window here runs on the main thread. The tray icon and the keyboard listeners run on their
own threads and reach these windows only through Utter.ui(), which queues the call for this thread.
"""
from __future__ import annotations

import dataclasses
import json
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk
from typing import TYPE_CHECKING

from . import config, languages, winutil
from .shortcuts import (MODIFIERS, build_combo, combo_key_from_tk, combo_label, hold_key_from_tk,
                        key_label)

if TYPE_CHECKING:
    from .app import Utter

MODELS = [
    ("tiny.en", "fastest, least accurate"),
    ("base.en", "fast, good for PCs without an NVIDIA GPU"),
    ("small.en", "balanced (recommended)"),
    ("medium.en", "more accurate, slower"),
    ("large-v3-turbo", "accurate, any language, best with a GPU"),
    ("large-v3", "most accurate, any language, needs a GPU"),
    ("base", "fast, any language"),
    ("small", "balanced, any language"),
    ("medium", "more accurate, any language"),
]
DEVICES = [("auto", "Automatic (NVIDIA GPU if it works, else CPU)"), ("cuda", "NVIDIA GPU"), ("cpu", "CPU only")]
LANGUAGES = languages.choices()
CLAUDE_MODELS = [
    ("claude-opus-5-5", "best wording"),
    ("claude-sonnet-5-5", "balanced"),
    ("claude-haiku-5-5", "fastest and cheapest"),
]
DEFAULT_MIC = "Windows default microphone" if winutil.IS_WINDOWS else "Default microphone"


def px(widget: tk.Misc, n: int) -> int:
    """`n` pixels at 100% display scaling, converted to this screen's scaling."""
    return int(n * widget.winfo_fpixels("1i") / 96)


def bring_to_front(win: tk.Toplevel) -> None:
    win.deiconify()
    win.lift()
    win.attributes("-topmost", True)
    win.after(300, lambda: win.attributes("-topmost", False))
    win.focus_force()


def _label(v: str, d: str, pairs) -> str:
    return f"{v} — {d}" if v and pairs in (MODELS, CLAUDE_MODELS) else d


def _choices(pairs, current: str) -> tuple[list[str], str]:
    """Combobox labels, plus the label for `current` (added if it isn't one of the choices)."""
    labels = [_label(v, d, pairs) for v, d in pairs]
    for (v, _), label in zip(pairs, labels):
        if v == current:
            return labels, label
    labels.append(current)
    return labels, current


def _value(label: str, pairs) -> str:
    """The setting value behind a combobox label made by _choices."""
    for v, d in pairs:
        if label == _label(v, d, pairs):
            return v
    return label.split(" — ")[0].strip()


class SettingsWindow:
    TABS = ["shortcuts", "speech", "cleanup", "vocabulary", "general"]

    def __init__(self, app: Utter, tab: str = "shortcuts"):
        self.app = app
        cfg = app.cfg
        self.win = w = tk.Toplevel(app.root)
        w.title("Utter Settings")
        w.resizable(False, False)
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", lambda e: self.close())

        self.nb = ttk.Notebook(w)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.frames = {}
        for name, title in zip(self.TABS, ["Shortcuts", "Speech", "Cleanup", "Vocabulary", "General"]):
            frame = ttk.Frame(self.nb, padding=14)
            self.nb.add(frame, text=f"  {title}  ")
            self.frames[name] = frame

        self.ptt, self.hf, self.tm = cfg.push_to_talk, cfg.hands_free, cfg.toggle_mode
        self._build_shortcuts(self.frames["shortcuts"])
        self._build_speech(self.frames["speech"], cfg)
        self._build_cleanup(self.frames["cleanup"], cfg)
        self._build_vocabulary(self.frames["vocabulary"], cfg)
        self._build_general(self.frames["general"], cfg)

        bar = ttk.Frame(w, padding=(10, 10))
        bar.pack(fill="x")
        ttk.Button(bar, text="Cancel", command=self.close).pack(side="right")
        ttk.Button(bar, text="Save", command=self.save, default="active").pack(side="right", padx=(0, 8))
        self.show(tab)

    def show(self, tab: str) -> None:
        self.nb.select(self.frames.get(tab, self.frames["shortcuts"]))
        bring_to_front(self.win)

    def close(self) -> None:
        self.app.settings_window = None
        self.win.destroy()

    # ---------- tabs ----------
    def _build_shortcuts(self, f: ttk.Frame) -> None:
        ttk.Label(f, text="Shortcuts work in every app. Click Change, then press the keys you want.",
                  wraplength=px(f, 430)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))
        self.ptt_var = tk.StringVar(value=key_label(self.ptt))
        self.hf_var = tk.StringVar(value=combo_label(self.hf))
        self.tm_var = tk.StringVar(value=combo_label(self.tm))
        rows = [
            ("Push to talk", "Hold to talk, release to type", self.ptt_var, "hold", "ptt"),
            ("Hands-free", "Press to start, press again to stop", self.hf_var, "combo", "hf"),
            ("Switch mode", "Local cleanup ↔ Claude polish", self.tm_var, "combo", "tm"),
        ]
        for r, (title, hint, var, kind, attr) in enumerate(rows, start=1):
            box = ttk.Frame(f)
            box.grid(row=r, column=0, sticky="w", pady=6)
            ttk.Label(box, text=title, font=("Segoe UI", 10, "bold")).pack(anchor="w")
            ttk.Label(box, text=hint, foreground="#666").pack(anchor="w")
            ttk.Label(f, textvariable=var, width=20, anchor="center", relief="groove",
                      padding=(8, 4)).grid(row=r, column=1, padx=12)
            ttk.Button(f, text="Change…",
                       command=lambda k=kind, a=attr, v=var: self.capture(k, a, v)).grid(row=r, column=2)
        ttk.Label(f, text="While recording, Esc cancels without typing anything.",
                  foreground="#666").grid(row=4, column=0, columnspan=3, sticky="w", pady=(14, 0))
        ttk.Button(f, text="Restore default shortcuts",
                   command=self._default_shortcuts).grid(row=5, column=0, sticky="w", pady=(10, 0))

    def _default_shortcuts(self) -> None:
        d = config.Config()
        self.ptt, self.hf, self.tm = d.push_to_talk, d.hands_free, d.toggle_mode
        self.ptt_var.set(key_label(self.ptt))
        self.hf_var.set(combo_label(self.hf))
        self.tm_var.set(combo_label(self.tm))

    def _build_speech(self, f: ttk.Frame, cfg: config.Config) -> None:
        from .recorder import list_microphones
        try:
            mics = list_microphones()
        except Exception:
            mics = []
        mic_values = [DEFAULT_MIC] + mics
        current_mic = cfg.microphone or DEFAULT_MIC
        if current_mic not in mic_values:
            mic_values.append(current_mic)
        self.mic_var = tk.StringVar(value=current_mic)
        model_labels, model_now = _choices(MODELS, cfg.model)
        self.model_var = tk.StringVar(value=model_now)
        dev_labels, dev_now = _choices(DEVICES, cfg.device)
        self.device_var = tk.StringVar(value=dev_now)
        lang_labels, lang_now = _choices(LANGUAGES, cfg.language or "")
        self.lang_var = tk.StringVar(value=lang_now)

        rows = [("Language", self.lang_var, lang_labels), ("Speech model", self.model_var, model_labels),
                ("Microphone", self.mic_var, mic_values), ("Run on", self.device_var, dev_labels)]
        boxes = {}
        for r, (title, var, values) in enumerate(rows):
            ttk.Label(f, text=title).grid(row=r, column=0, sticky="w", pady=6)
            boxes[title] = ttk.Combobox(f, textvariable=var, values=values, state="readonly", width=48,
                                        height=16)
            boxes[title].grid(row=r, column=1, sticky="w", padx=(12, 0))
        self.speech_note = tk.StringVar()
        ttk.Label(f, textvariable=self.speech_note, wraplength=px(f, 440), foreground="#0a64c8",
                  justify="left").grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(f, wraplength=px(f, 440), foreground="#666", justify="left",
                  text="Models ending in .en understand English only; Utter switches to a model that knows "
                       "your language when you pick one. For Urdu, small works on any PC; medium or "
                       "large-v3-turbo are more accurate. A new model downloads once, then works offline.").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))
        boxes["Language"].bind("<<ComboboxSelected>>", lambda e: self._match_model_to_language())
        boxes["Speech model"].bind("<<ComboboxSelected>>", lambda e: self._match_model_to_language())

    def _match_model_to_language(self) -> str:
        """Swap an English-only model for its multilingual twin when the language needs it."""
        lang = _value(self.lang_var.get(), LANGUAGES) or None
        model = _value(self.model_var.get(), MODELS)
        if languages.needs_multilingual(lang) and model.endswith(".en"):
            model = languages.multilingual_model(model)
            labels, label = _choices(MODELS, model)
            self.model_var.set(label)
            self.speech_note.set(f"Switched the speech model to {model}: the .en models understand English only.")
        elif lang == languages.ROMAN_URDU:
            self.speech_note.set('Speak Urdu; Utter types it in English letters, like "Kya haal hai?"')
        else:
            self.speech_note.set("")
        return model

    def _build_cleanup(self, f: ttk.Frame, cfg: config.Config) -> None:
        self.mode_var = tk.StringVar(value=cfg.mode)
        ttk.Radiobutton(f, text="Local cleanup: free, offline. Removes um, uh and stutters, fixes punctuation.",
                        variable=self.mode_var, value="local").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Radiobutton(f, text="Claude polish: rewrites for grammar and flow. Sends only the text, never audio.",
                        variable=self.mode_var, value="claude").grid(row=1, column=0, columnspan=3, sticky="w",
                                                                     pady=(4, 14))
        cm_labels, cm_now = _choices(CLAUDE_MODELS, cfg.claude_model)
        self.cmodel_var = tk.StringVar(value=cm_now)
        ttk.Label(f, text="Claude model").grid(row=2, column=0, sticky="w")
        ttk.Combobox(f, textvariable=self.cmodel_var, values=cm_labels, state="readonly", width=40).grid(
            row=2, column=1, columnspan=2, sticky="w", padx=(12, 0))

        source = config.api_key_source()
        self.key_var = tk.StringVar(value=config.get_api_key() if source == "saved" else "")
        self._key_before = self.key_var.get()
        ttk.Label(f, text="API key").grid(row=3, column=0, sticky="w", pady=(10, 0))
        self.key_entry = ttk.Entry(f, textvariable=self.key_var, show="•", width=42)
        self.key_entry.grid(row=3, column=1, sticky="w", padx=(12, 0), pady=(10, 0))
        self.show_key = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text="Show", variable=self.show_key,
                        command=lambda: self.key_entry.configure(show="" if self.show_key.get() else "•")).grid(
            row=3, column=2, sticky="w", padx=(6, 0), pady=(10, 0))
        status = {"saved": "Saved in Windows Credential Manager." if winutil.IS_WINDOWS else "Saved in your keychain.",
                  "environment": "Using ANTHROPIC_API_KEY from your environment. Paste a key here to save one.",
                  "": "No key yet. Only needed for Claude polish."}[source]
        ttk.Label(f, text=status, foreground="#666").grid(row=4, column=1, columnspan=2, sticky="w", padx=(12, 0))
        link = ttk.Label(f, text="Get a key at console.anthropic.com", foreground="#0a64c8", cursor="hand2")
        link.grid(row=5, column=1, columnspan=2, sticky="w", padx=(12, 0), pady=(4, 0))
        link.bind("<Button-1>", lambda e: webbrowser.open("https://console.anthropic.com/settings/keys"))
        ttk.Label(f, wraplength=px(f, 440), foreground="#666", justify="left",
                  text="Without a key, or when Claude can't be reached, Utter uses local cleanup "
                       "and tells you.").grid(row=6, column=0, columnspan=3, sticky="w", pady=(14, 0))

    def _build_vocabulary(self, f: ttk.Frame, cfg: config.Config) -> None:
        ttk.Label(f, text="Words to expect (one per line): names, products, jargon").grid(row=0, column=0, sticky="w")
        self.hints_text = tk.Text(f, width=56, height=6, font=("Segoe UI", 10))
        self.hints_text.grid(row=1, column=0, sticky="w", pady=(4, 12))
        self.hints_text.insert("1.0", "\n".join(cfg.hints))
        ttk.Label(f, text="Fixes, one per line as   what Whisper writes = what you want").grid(row=2, column=0,
                                                                                            sticky="w")
        self.replace_text = tk.Text(f, width=56, height=6, font=("Segoe UI", 10))
        self.replace_text.grid(row=3, column=0, sticky="w", pady=(4, 0))
        self.replace_text.insert("1.0", "\n".join(f"{k} = {v}" for k, v in cfg.replace.items()))

    def _build_general(self, f: ttk.Frame, cfg: config.Config) -> None:
        self.sounds_var = tk.BooleanVar(value=cfg.sounds)
        self.restore_var = tk.BooleanVar(value=cfg.restore_clipboard)
        self.history_var = tk.BooleanVar(value=cfg.history)
        self.startup_var = tk.BooleanVar(value=winutil.startup_enabled())
        checks = [("Beep when recording starts and stops", self.sounds_var),
                  ("Put my clipboard back after Utter pastes", self.restore_var),
                  ("Keep a history of my dictations (on this PC only)", self.history_var)]
        if winutil.IS_WINDOWS:
            checks.append(("Start Utter when I sign in to Windows", self.startup_var))
        for r, (text, var) in enumerate(checks):
            ttk.Checkbutton(f, text=text, variable=var).grid(row=r, column=0, columnspan=3, sticky="w", pady=3)
        buttons = ttk.Frame(f)
        buttons.grid(row=10, column=0, columnspan=3, sticky="w", pady=(16, 0))
        ttk.Button(buttons, text="View history…", command=self.app.open_history).pack(side="left")
        ttk.Button(buttons, text="Open log", command=lambda: self.app.open_file(config.LOG_PATH)).pack(
            side="left", padx=8)
        ttk.Button(buttons, text="Open settings file",
                   command=lambda: self.app.open_file(config.CONFIG_PATH)).pack(side="left")
        from . import __version__
        ttk.Label(f, text=f"Utter {__version__} · github.com/hammadashraf96/utter", foreground="#666").grid(
            row=11, column=0, columnspan=3, sticky="w", pady=(16, 0))

    # ---------- recording a shortcut ----------
    def capture(self, kind: str, attr: str, var: tk.StringVar) -> None:
        d = tk.Toplevel(self.win)
        d.title("Press a shortcut")
        d.resizable(False, False)
        d.transient(self.win)
        msg = ("Press the key you want to hold while you talk.\n\n"
               "Good choices: Right Ctrl, Right Alt, Caps Lock, F8 to F12.") if kind == "hold" else (
               "Press the key combination you want.\n\n"
               "Hold Ctrl and/or Alt, then press a key (for example Ctrl+Alt+Space),\n"
               "or press a function key (F1 to F20) on its own.")
        ttk.Label(d, text=msg, justify="left").pack(padx=18, pady=(18, 8), anchor="w")
        shown = tk.StringVar(value="Waiting for a key…")
        ttk.Label(d, textvariable=shown, font=("Segoe UI", 14, "bold")).pack(padx=18, pady=10)
        held: set[str] = set()
        last: list[str] = []
        done = [False]

        def finish(value: str | None) -> None:
            if done[0]:
                return
            done[0] = True
            self.app.capturing = False
            d.grab_release()
            d.destroy()
            if value:
                setattr(self, attr, value)
                var.set(key_label(value) if kind == "hold" else combo_label(value))

        ttk.Button(d, text="Cancel", command=lambda: finish(None)).pack(pady=(0, 16))
        d.protocol("WM_DELETE_WINDOW", lambda: finish(None))

        def press(e):
            if kind == "hold":
                last[:] = [e.keysym]  # decided on release: AltGr sends Ctrl then Right Alt
                name = hold_key_from_tk(e.keysym)
                shown.set(key_label(name) if name else "That key types text; pick another")
                return "break"
            if e.keysym in MODIFIERS:
                held.add(MODIFIERS[e.keysym])
                shown.set(combo_label("+".join(sorted(held, key=["<ctrl>", "<alt>", "<shift>"].index))) + "+…")
                return "break"
            key = combo_key_from_tk(e.keysym)
            combo = build_combo(held, key) if key else None
            if combo:
                shown.set(combo_label(combo))
                d.after(400, lambda: finish(combo))
            else:
                shown.set("Hold Ctrl or Alt, then press a key")
            return "break"

        def release(e):
            if kind == "hold" and last:
                name = hold_key_from_tk(last[0])
                if name:
                    d.after(300, lambda: finish(name))
            elif e.keysym in MODIFIERS:
                held.discard(MODIFIERS[e.keysym])
            return "break"

        d.bind("<KeyPress>", press)
        d.bind("<KeyRelease>", release)
        self.app.capturing = True  # so pressing the current shortcut here doesn't start dictation
        bring_to_front(d)
        d.grab_set()

    # ---------- save ----------
    def save(self) -> None:
        cfg = self.app.cfg
        replace = {}
        for n, line in enumerate(self.replace_text.get("1.0", "end").splitlines(), start=1):
            if not line.strip():
                continue
            heard, sep, wanted = line.partition("=")
            if not sep or not heard.strip():
                self.nb.select(self.frames["vocabulary"])
                messagebox.showerror("Utter", f'Fix line {n} of the fixes list:\n"{line}"\n\n'
                                     "Write it as   what Whisper writes = what you want", parent=self.win)
                return
            replace[heard.strip()] = wanted.strip()
        mic = self.mic_var.get()
        new = dataclasses.replace(
            cfg,
            push_to_talk=self.ptt, hands_free=self.hf, toggle_mode=self.tm,
            microphone="" if mic == DEFAULT_MIC else mic,
            model=self._match_model_to_language(),
            device=_value(self.device_var.get(), DEVICES),
            language=_value(self.lang_var.get(), LANGUAGES) or None,
            mode=self.mode_var.get(),
            claude_model=_value(self.cmodel_var.get(), CLAUDE_MODELS),
            sounds=self.sounds_var.get(), restore_clipboard=self.restore_var.get(), history=self.history_var.get(),
            hints=[h.strip() for h in self.hints_text.get("1.0", "end").splitlines() if h.strip()],
            replace=replace,
        )
        problem = config.check(new)
        if problem:
            messagebox.showerror("Utter", problem, parent=self.win)
            return

        key = self.key_var.get().strip()
        if key != self._key_before:
            try:
                config.set_api_key(key)
            except Exception as e:
                messagebox.showerror("Utter", f"Couldn't save the API key: {e}", parent=self.win)
                return
            from .polish import reset_client
            reset_client()
        if new.mode == "claude" and not config.get_api_key():
            self.nb.select(self.frames["cleanup"])
            messagebox.showerror("Utter", "Claude polish needs an API key. Paste one, or choose local cleanup.",
                                 parent=self.win)
            return
        if winutil.IS_WINDOWS and self.startup_var.get() != winutil.startup_enabled():
            winutil.set_startup(self.startup_var.get())

        try:
            config.save(new)
        except OSError as e:
            messagebox.showerror("Utter", f"Couldn't save the settings: {e}", parent=self.win)
            return
        self.app.apply_settings(new)
        self.close()


class HistoryWindow:
    def __init__(self, app: Utter):
        self.app = app
        self.win = w = tk.Toplevel(app.root)
        w.title("Utter History")
        w.geometry(f"{px(w, 760)}x{px(w, 420)}")
        ttk.Style(w).configure("Treeview", rowheight=px(w, 24))
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", lambda e: self.close())

        top = ttk.Frame(w, padding=(10, 10, 10, 0))
        top.pack(fill="x")
        note = "Double-click a line to copy it." if app.cfg.history else \
            "History is turned off (Settings > General). Showing what was saved before."
        ttk.Label(top, text=note, foreground="#666").pack(side="left")

        body = ttk.Frame(w, padding=10)
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, columns=("time", "mode", "text"), show="headings", selectmode="browse")
        for col, title, width, stretch in [("time", "When", 150, False), ("mode", "Mode", 60, False),
                                           ("text", "Text", 500, True)]:
            self.tree.heading(col, text=title, anchor="w")
            self.tree.column(col, width=px(w, width), stretch=stretch, anchor="w")
        bar = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.copy())

        buttons = ttk.Frame(w, padding=(10, 0, 10, 10))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Close", command=self.close).pack(side="right")
        ttk.Button(buttons, text="Clear history", command=self.clear).pack(side="right", padx=8)
        ttk.Button(buttons, text="Copy", command=self.copy).pack(side="right")
        self.texts: dict[str, str] = {}
        self.reload()
        bring_to_front(w)

    def reload(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.texts.clear()
        entries = []
        if config.HISTORY_PATH.exists():
            for line in config.HISTORY_PATH.read_text(encoding="utf-8").splitlines()[-500:]:
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    continue
        for e in reversed(entries):
            text = e.get("text", "")
            iid = self.tree.insert("", "end", values=(e.get("time", "").replace("T", " "), e.get("mode", ""),
                                                      text.replace("\n", " ⏎ ")))
            self.texts[iid] = text

    def copy(self) -> None:
        sel = self.tree.selection()
        if sel:
            import pyperclip
            pyperclip.copy(self.texts[sel[0]])
            self.win.title("Utter History · copied")
            self.win.after(1500, lambda: self.win.title("Utter History"))

    def clear(self) -> None:
        if messagebox.askyesno("Utter", "Delete all saved dictations?", parent=self.win):
            config.HISTORY_PATH.unlink(missing_ok=True)
            self.reload()

    def show(self) -> None:
        self.reload()
        bring_to_front(self.win)

    def close(self) -> None:
        self.app.history_window = None
        self.win.destroy()
