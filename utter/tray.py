"""Notification-area (system tray) icon.

The colour shows the state, hovering shows the shortcuts, left-click opens Settings and
right-click opens the menu.
"""
from __future__ import annotations

import os
import subprocess
import sys
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw

from . import winutil
from .shortcuts import combo_label, key_label

if TYPE_CHECKING:
    from .app import Utter

COLORS = {"idle": "#22d3ee", "recording": "#f472b6", "busy": "#f5d90a", "loading": "#5d6b7d", "paused": "#5d6b7d"}
STATE_TEXT = {"idle": "Ready", "recording": "Listening…", "busy": "Typing…",
              "loading": "Loading speech model…", "paused": "Paused"}
MODE_TEXT = {"local": "Local cleanup", "claude": "Claude polish"}
_TIP_MAX = 127  # Windows cuts tray tooltips at 128 characters


def make_icon(state: str, size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    color = COLORS.get(state, COLORS["idle"])
    d.rounded_rectangle([2, 2, size - 3, size - 3], radius=14, fill="#0b0f14", outline=color, width=4)
    # small waveform, echoing the portfolio logo
    pts = [(12, 34), (20, 34), (24, 18), (30, 46), (35, 24), (39, 34), (46, 34), (49, 28), (52, 34)]
    d.line([(x * size / 64, y * size / 64) for x, y in pts], fill=color, width=4, joint="curve")
    return img


def tooltip(app: Utter) -> str:
    """What Windows shows when you hover over the icon: state, mode and shortcuts."""
    cfg = app.cfg
    lines = [
        f"Utter · {STATE_TEXT.get(app.shown_state, app.shown_state)} · {MODE_TEXT[app.mode]}",
        f"Hold {key_label(cfg.push_to_talk)}: talk",
        f"{combo_label(cfg.hands_free)}: hands-free",
        f"{combo_label(cfg.toggle_mode)}: switch mode",
    ]
    text = "\n".join(lines)
    return text if len(text) <= _TIP_MAX else text[:_TIP_MAX - 1] + "…"


def build_menu(app: Utter):
    """The right-click menu. Actions hop over to the window thread through app.ui()."""
    import pystray
    from pystray import Menu, MenuItem

    def ui(fn, *args):
        return lambda icon, item: app.ui(fn, *args)

    def set_mode(mode):
        return lambda icon, item: app.ui(app.set_mode, mode)

    items = [
        MenuItem(lambda item: f"Utter: {STATE_TEXT.get(app.shown_state, app.shown_state)}", None, enabled=False),
        MenuItem(lambda item: f"Hold {key_label(app.cfg.push_to_talk)} to talk", None, enabled=False),
        Menu.SEPARATOR,
        # default=True: this is what a left-click on the icon does
        MenuItem("Settings…", ui(app.open_settings, "shortcuts"), default=True),
        MenuItem("Change shortcuts…", ui(app.open_settings, "shortcuts")),
        MenuItem("History…", ui(app.open_history)),
        Menu.SEPARATOR,
        MenuItem("Local cleanup (free)", set_mode("local"), checked=lambda i: app.mode == "local", radio=True),
        MenuItem("Claude polish", set_mode("claude"), checked=lambda i: app.mode == "claude", radio=True),
        Menu.SEPARATOR,
        MenuItem("Pause Utter", lambda icon, item: app.ui(app.toggle_pause), checked=lambda i: app.paused),
    ]
    if winutil.IS_WINDOWS:
        items.append(MenuItem("Start with Windows", ui(app.toggle_startup),
                              checked=lambda i: winutil.startup_enabled()))
    items += [Menu.SEPARATOR, MenuItem("Quit Utter", ui(app.quit))]
    return pystray.Menu(*items)


def open_path(path) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - opening the user's own file
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
