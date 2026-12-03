"""System-tray icon: shows state by colour and offers mode switch, settings and quit."""
from __future__ import annotations

import os
import subprocess
import sys

from PIL import Image, ImageDraw

COLORS = {"idle": "#22d3ee", "recording": "#f472b6", "busy": "#f5d90a", "loading": "#5d6b7d"}


def make_icon(state: str, size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    color = COLORS.get(state, COLORS["idle"])
    d.rounded_rectangle([2, 2, size - 3, size - 3], radius=14, fill="#0b0f14", outline=color, width=4)
    # small waveform, echoing the portfolio logo
    pts = [(12, 34), (20, 34), (24, 18), (30, 46), (35, 24), (39, 34), (46, 34), (49, 28), (52, 34)]
    d.line([(x * size / 64, y * size / 64) for x, y in pts], fill=color, width=4, joint="curve")
    return img


def open_path(path) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - opening the user's own config file
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
