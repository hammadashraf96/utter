"""Shortcut names: turn pynput key strings into readable labels, and Tk key events into pynput strings.

Two kinds of shortcut:
  * push-to-talk is a single key held down, stored as a pynput Key name ("ctrl_r", "f8").
  * hands-free and mode toggle are combinations, stored in pynput's hotkey format ("<ctrl>+<alt>+m").
"""
from __future__ import annotations

# Tk keysym -> pynput Key name, for keys that make sense to hold for push-to-talk.
# Letters, digits and Space are left out on purpose: holding them would also type them.
_HOLD_KEYS = {
    "Control_R": "ctrl_r", "Control_L": "ctrl_l",
    "Alt_R": "alt_r", "Alt_L": "alt_l",
    "Shift_R": "shift_r", "Shift_L": "shift_l",
    "Caps_Lock": "caps_lock", "Scroll_Lock": "scroll_lock", "Pause": "pause",
    "Insert": "insert", "App": "menu", "Menu": "menu",
    **{f"F{n}": f"f{n}" for n in range(1, 21)},
}

# Tk keysym -> pynput modifier, for combinations.
MODIFIERS = {
    "Control_L": "<ctrl>", "Control_R": "<ctrl>",
    "Alt_L": "<alt>", "Alt_R": "<alt>",
    "Shift_L": "<shift>", "Shift_R": "<shift>",
}
_MOD_ORDER = ["<ctrl>", "<alt>", "<shift>"]

# Tk keysym -> pynput key, for the last key of a combination.
_COMBO_KEYS = {
    "space": "<space>", "Return": "<enter>", "Tab": "<tab>", "BackSpace": "<backspace>",
    "Delete": "<delete>", "Insert": "<insert>", "Home": "<home>", "End": "<end>",
    "Prior": "<page_up>", "Next": "<page_down>", "Up": "<up>", "Down": "<down>",
    "Left": "<left>", "Right": "<right>", "Pause": "<pause>",
    "comma": ",", "period": ".", "slash": "/", "semicolon": ";", "apostrophe": "'",
    "minus": "-", "equal": "=", "grave": "`", "bracketleft": "[", "bracketright": "]",
    "backslash": "\\",
    **{f"F{n}": f"<f{n}>" for n in range(1, 21)},
}

_NAMES = {
    "ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "cmd": "Win", "alt_gr": "AltGr",
    "caps_lock": "Caps Lock", "scroll_lock": "Scroll Lock", "pause": "Pause", "insert": "Insert",
    "menu": "Menu key", "space": "Space", "enter": "Enter", "tab": "Tab", "backspace": "Backspace",
    "delete": "Delete", "home": "Home", "end": "End", "page_up": "Page Up", "page_down": "Page Down",
    "up": "Up", "down": "Down", "left": "Left", "right": "Right", "esc": "Esc",
}


def key_label(name: str) -> str:
    """'ctrl_r' -> 'Right Ctrl', 'f8' -> 'F8', 'm' -> 'M'."""
    name = name.strip().lower().strip("<>")
    side = ""
    if name.endswith(("_r", "_l")) and name[:-2] in ("ctrl", "alt", "shift", "cmd"):
        side = "Right " if name.endswith("_r") else "Left "
        name = name[:-2]
    if name in _NAMES:
        return side + _NAMES[name]
    if len(name) > 1 and name[0] == "f" and name[1:].isdigit():
        return name.upper()
    return side + (name.upper() if len(name) == 1 else name.replace("_", " ").title())


def combo_label(combo: str) -> str:
    """'<ctrl>+<alt>+<space>' -> 'Ctrl+Alt+Space'."""
    return "+".join(key_label(part) for part in combo.split("+") if part)


def hold_key_from_tk(keysym: str) -> str | None:
    """The push-to-talk name for a Tk keysym, or None if that key can't be used."""
    return _HOLD_KEYS.get(keysym)


def combo_key_from_tk(keysym: str) -> str | None:
    """The pynput name for the last key of a combination, or None if it can't be used."""
    if keysym in _COMBO_KEYS:
        return _COMBO_KEYS[keysym]
    if len(keysym) == 1 and keysym.isalnum():
        return keysym.lower()
    return None


def build_combo(modifiers: set[str], key: str) -> str | None:
    """Join held modifiers and a key into pynput's format. None if it would clash with normal typing."""
    mods = [m for m in _MOD_ORDER if m in modifiers]
    is_fkey = key.startswith("<f") and key[2:-1].isdigit()
    if not is_fkey and not ({"<ctrl>", "<alt>"} & set(mods)):
        return None  # e.g. Shift+M or a bare letter would fire while you type
    return "+".join(mods + [key])


def check_hold_key(name: str) -> str | None:
    """An error message if `name` can't be used for push-to-talk, else None."""
    from pynput import keyboard
    name = name.strip().lower()
    if hasattr(keyboard.Key, name) or len(name) == 1:
        return None
    return f'"{name}" is not a key name Utter knows (try ctrl_r, alt_r, f8, caps_lock)'


def check_combo(combo: str) -> str | None:
    """An error message if `combo` isn't a valid hotkey, else None."""
    from pynput import keyboard
    try:
        keyboard.HotKey.parse(combo)
    except ValueError:
        return f'"{combo}" is not a valid shortcut (example: <ctrl>+<alt>+<space>)'
    return None
