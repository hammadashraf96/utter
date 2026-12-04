"""Write utter.ico (all Windows icon sizes) from the same drawing the tray icon uses."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from utter.tray import make_icon  # noqa: E402

out = Path(__file__).with_name("utter.ico")
make_icon("idle", 256).save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"wrote {out}")
