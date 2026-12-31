"""Build dist/Utter-<version>-windows-x64.zip containing Utter/Utter.exe.

Run from anywhere on Windows, inside an environment with Utter installed:
    py -m pip install . pyinstaller
    py packaging/windows/build.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from utter import __version__  # noqa: E402

parts = (__version__.split(".") + ["0", "0", "0"])[:4]
nums = ", ".join(str(int(p)) for p in parts)
(HERE / "version.txt").write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers=({nums}), prodvers=({nums})),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Hammad Ashraf'),
    StringStruct('FileDescription', 'Utter: push-to-talk dictation'),
    StringStruct('FileVersion', '{__version__}'),
    StringStruct('InternalName', 'Utter'),
    StringStruct('LegalCopyright', '(c) 2026 Hammad Ashraf. Free for people and small teams, see LICENSE'),
    StringStruct('OriginalFilename', 'Utter.exe'),
    StringStruct('ProductName', 'Utter'),
    StringStruct('ProductVersion', '{__version__}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
""", encoding="utf-8")
subprocess.run([sys.executable, str(HERE / "make_icon.py")], check=True)

dist, work = ROOT / "dist", ROOT / "build" / "pyinstaller"
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                "--distpath", str(dist), "--workpath", str(work), str(HERE / "utter.spec")],
               cwd=HERE, check=True)
zip_base = dist / f"Utter-{__version__}-windows-x64"
shutil.make_archive(str(zip_base), "zip", dist, "Utter")
print(f"built {zip_base}.zip")
