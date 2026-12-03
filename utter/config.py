"""Settings: a TOML file in the user's home folder, created with defaults on first run."""
from __future__ import annotations

import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path(os.environ.get("UTTER_HOME", Path.home() / ".utter"))
CONFIG_PATH = HOME / "config.toml"
HISTORY_PATH = HOME / "history.jsonl"

DEFAULT_CONFIG = """\
# Utter settings. Edit, save, then restart Utter (tray menu > Quit, then start it again).

[hotkeys]
# Hold this key to talk, release to type. Names: ctrl_r, alt_r, shift_r, f8, f9, caps_lock, ...
push_to_talk = "ctrl_r"
# Press once to start hands-free dictation, again to stop.
hands_free = "<ctrl>+<alt>+<space>"
# Switch the cleanup mode between "local" and "claude".
toggle_mode = "<ctrl>+<alt>+m"
# While recording, Esc cancels without typing anything.

[whisper]
# tiny, base, small, medium, large-v3, or an English-only model like "small.en".
# small.en is a good balance on a GPU; use base.en on a CPU-only machine.
model = "small.en"
# "auto" uses an NVIDIA GPU (CUDA) if one works, otherwise the CPU.
device = "auto"
# Leave empty to auto-detect, or set e.g. "en".
language = "en"

[cleanup]
# "local": free, offline rules (filler words, repeats, spoken commands, capitals).
# "claude": local rules first, then Claude polishes the wording (needs ANTHROPIC_API_KEY).
mode = "local"
# Model used in "claude" mode. claude-haiku-5-5 is faster and cheaper if you prefer.
claude_model = "claude-opus-5-5"

[output]
# Put the previous clipboard back after pasting.
restore_clipboard = true
# Beep when recording starts and stops.
sounds = true
# Keep a local history of what you dictated (never uploaded).
history = true

# Words Whisper should expect, and fixes applied after transcription.
[vocabulary]
hints = ["Claude", "ESP32", "GitHub", "PlatformIO", "Advantest"]

[vocabulary.replace]
# "what Whisper writes" = "what you want"
"git hub" = "GitHub"
"e s p 32" = "ESP32"
"""


@dataclass
class Config:
    push_to_talk: str = "ctrl_r"
    hands_free: str = "<ctrl>+<alt>+<space>"
    toggle_mode: str = "<ctrl>+<alt>+m"
    model: str = "small.en"
    device: str = "auto"
    language: str | None = "en"
    mode: str = "local"
    claude_model: str = "claude-opus-5-5"
    restore_clipboard: bool = True
    sounds: bool = True
    history: bool = True
    hints: list[str] = field(default_factory=list)
    replace: dict[str, str] = field(default_factory=dict)


def load(path: Path = CONFIG_PATH) -> Config:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(DEFAULT_CONFIG, encoding="utf-8")
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        sys.exit(f"Utter: {path} has a syntax error: {e}")
    hk, wh, cl, out, voc = (raw.get(k, {}) for k in ("hotkeys", "whisper", "cleanup", "output", "vocabulary"))
    mode = cl.get("mode", "local")
    if mode not in ("local", "claude"):
        sys.exit(f'Utter: cleanup.mode must be "local" or "claude", not "{mode}"')
    return Config(
        push_to_talk=hk.get("push_to_talk", "ctrl_r"),
        hands_free=hk.get("hands_free", "<ctrl>+<alt>+<space>"),
        toggle_mode=hk.get("toggle_mode", "<ctrl>+<alt>+m"),
        model=wh.get("model", "small.en"),
        device=wh.get("device", "auto"),
        language=wh.get("language") or None,
        mode=mode,
        claude_model=cl.get("claude_model", "claude-opus-5-5"),
        restore_clipboard=out.get("restore_clipboard", True),
        sounds=out.get("sounds", True),
        history=out.get("history", True),
        hints=list(voc.get("hints", [])),
        replace=dict(voc.get("replace", {})),
    )
