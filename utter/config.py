"""Settings: a TOML file in the user's home folder, created with defaults on first run.

The Settings window writes this file for you; you can still edit it by hand.
The Claude API key is not kept here: it goes in the system keychain (Windows Credential Manager).
"""
from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path(os.environ.get("UTTER_HOME", Path.home() / ".utter"))
CONFIG_PATH = HOME / "config.toml"
HISTORY_PATH = HOME / "history.jsonl"
LOG_PATH = HOME / "utter.log"

KEYRING_SERVICE = "Utter"
KEYRING_USER = "anthropic-api-key"


class ConfigError(ValueError):
    """The settings file can't be used; the message says why, in plain words."""


@dataclass
class Config:
    push_to_talk: str = "ctrl_r"
    hands_free: str = "<ctrl>+<alt>+<space>"
    toggle_mode: str = "<ctrl>+<alt>+m"
    model: str = "small.en"
    device: str = "auto"
    language: str | None = "en"
    microphone: str = ""            # input device name; empty means the system default
    mode: str = "local"
    claude_model: str = "claude-opus-5-5"
    restore_clipboard: bool = True
    sounds: bool = True
    history: bool = True
    hints: list[str] = field(default_factory=lambda: ["Claude", "ESP32", "GitHub", "PlatformIO", "Advantest"])
    replace: dict[str, str] = field(default_factory=lambda: {"git hub": "GitHub", "e s p 32": "ESP32"})


def _q(value: str) -> str:
    # JSON string escapes are valid TOML basic-string escapes
    return json.dumps(value, ensure_ascii=False)


def render(cfg: Config) -> str:
    """The TOML text for `cfg`, with the comments that explain each setting."""
    hints = ", ".join(_q(h) for h in cfg.hints)
    replace = "\n".join(f"{_q(k)} = {_q(v)}" for k, v in cfg.replace.items())
    b = lambda v: "true" if v else "false"  # noqa: E731
    return f"""\
# Utter settings. Easiest to change from the tray icon: right-click it > Settings.
# If you edit this file by hand, quit Utter (tray menu > Quit Utter) and start it again.

[hotkeys]
# Hold this key to talk, release to type. Names: ctrl_r, alt_r, shift_r, f8, f9, caps_lock, ...
push_to_talk = {_q(cfg.push_to_talk)}
# Press once to start hands-free dictation, again to stop.
hands_free = {_q(cfg.hands_free)}
# Switch the cleanup mode between "local" and "claude".
toggle_mode = {_q(cfg.toggle_mode)}
# While recording, Esc cancels without typing anything.

[whisper]
# tiny, base, small, medium, large-v3, or an English-only model like "small.en".
# small.en is a good balance on a GPU; use base.en on a CPU-only machine.
model = {_q(cfg.model)}
# "auto" uses an NVIDIA GPU (CUDA) if one works, otherwise the CPU. Or "cuda" / "cpu".
device = {_q(cfg.device)}
# Leave empty to auto-detect, or set e.g. "en".
language = {_q(cfg.language or "")}

[audio]
# Microphone name as shown in Settings. Empty uses the default microphone.
microphone = {_q(cfg.microphone)}

[cleanup]
# "local": free, offline rules (filler words, repeats, spoken commands, capitals).
# "claude": local rules first, then Claude polishes the wording (needs an API key, set in Settings).
mode = {_q(cfg.mode)}
# Model used in "claude" mode. claude-haiku-5-5 is faster and cheaper if you prefer.
claude_model = {_q(cfg.claude_model)}

[output]
# Put the previous clipboard back after pasting.
restore_clipboard = {b(cfg.restore_clipboard)}
# Beep when recording starts and stops.
sounds = {b(cfg.sounds)}
# Keep a local history of what you dictated (never uploaded).
history = {b(cfg.history)}

# Words Whisper should expect, and fixes applied after transcription.
[vocabulary]
hints = [{hints}]

[vocabulary.replace]
# "what Whisper writes" = "what you want"
{replace}
"""


def save(cfg: Config, path: Path = CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(render(cfg), encoding="utf-8")
    tmp.replace(path)


def load(path: Path = CONFIG_PATH) -> Config:
    """Read the settings, creating the file with defaults if it's missing. Raises ConfigError."""
    if not path.exists():
        save(Config(), path)
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"The settings file has a typing mistake:\n{e}") from e
    hk, wh, au, cl, out, voc = (raw.get(k, {}) for k in
                                ("hotkeys", "whisper", "audio", "cleanup", "output", "vocabulary"))
    d = Config()
    cfg = Config(
        push_to_talk=hk.get("push_to_talk", d.push_to_talk),
        hands_free=hk.get("hands_free", d.hands_free),
        toggle_mode=hk.get("toggle_mode", d.toggle_mode),
        model=wh.get("model", d.model),
        device=wh.get("device", d.device),
        language=wh.get("language", d.language) or None,
        microphone=au.get("microphone", ""),
        mode=cl.get("mode", d.mode),
        claude_model=cl.get("claude_model", d.claude_model),
        restore_clipboard=out.get("restore_clipboard", True),
        sounds=out.get("sounds", True),
        history=out.get("history", True),
        hints=list(voc.get("hints", [])),
        replace=dict(voc.get("replace", {})),
    )
    problem = check(cfg)
    if problem:
        raise ConfigError(problem)
    return cfg


def check(cfg: Config) -> str | None:
    """A plain-words problem with `cfg`, or None if it's usable."""
    from .shortcuts import check_combo, check_hold_key
    if cfg.mode not in ("local", "claude"):
        return f'Cleanup mode must be "local" or "claude", not "{cfg.mode}".'
    if cfg.device not in ("auto", "cuda", "cpu"):
        return f'Whisper device must be "auto", "cuda" or "cpu", not "{cfg.device}".'
    if cfg.hands_free == cfg.toggle_mode:
        return "The hands-free and switch-mode shortcuts are the same; pick two different ones."
    return check_hold_key(cfg.push_to_talk) or check_combo(cfg.hands_free) or check_combo(cfg.toggle_mode)


# ---------- Claude API key: kept in the system keychain, not in the settings file ----------

def _saved_key() -> str:
    try:
        import keyring
        return keyring.get_password(KEYRING_SERVICE, KEYRING_USER) or ""
    except Exception:  # keyring not installed, or no keychain on this system
        return ""


def get_api_key() -> str:
    """The saved key, else ANTHROPIC_API_KEY from the environment, else ''."""
    return _saved_key() or os.environ.get("ANTHROPIC_API_KEY", "")


def api_key_source() -> str:
    """'saved', 'environment' or '' (none)."""
    if _saved_key():
        return "saved"
    return "environment" if os.environ.get("ANTHROPIC_API_KEY") else ""


def set_api_key(key: str) -> None:
    """Save `key` in the keychain, or remove the saved key when `key` is empty."""
    import keyring
    if key:
        keyring.set_password(KEYRING_SERVICE, KEYRING_USER, key)
    else:
        try:
            keyring.delete_password(KEYRING_SERVICE, KEYRING_USER)
        except keyring.errors.PasswordDeleteError:
            pass
