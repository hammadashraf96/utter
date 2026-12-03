"""Type text into whichever app has focus, by pasting through the clipboard."""
from __future__ import annotations

import sys
import threading
import time

import pyperclip
from pynput.keyboard import Controller, Key

_keyboard = Controller()
_PASTE_MOD = Key.cmd if sys.platform == "darwin" else Key.ctrl


def type_text(text: str, restore_clipboard: bool = True) -> None:
    if not text:
        return
    try:
        previous = pyperclip.paste() if restore_clipboard else None
    except pyperclip.PyperclipException:
        previous = None
    pyperclip.copy(text)
    time.sleep(0.05)
    with _keyboard.pressed(_PASTE_MOD):
        _keyboard.press("v")
        _keyboard.release("v")
    if previous is not None:
        # give the target app time to read the clipboard before restoring it
        threading.Timer(0.6, lambda: pyperclip.copy(previous)).start()


def beep(kind: str) -> None:
    """Short start/stop/error tones on Windows; silent elsewhere."""
    if sys.platform != "win32":
        return
    import winsound
    tones = {"start": [(880, 70)], "stop": [(660, 70)], "error": [(300, 120), (300, 120)]}
    for freq, ms in tones.get(kind, []):
        winsound.Beep(freq, ms)
