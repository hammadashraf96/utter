# PyInstaller recipe for Utter.exe. Build with:  py packaging/windows/build.py
# One folder (not one file): starts fast, because nothing is unpacked on every launch.
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules, copy_metadata

datas = (
    collect_data_files("faster_whisper")      # Silero voice-activity model
    + collect_data_files("_sounddevice_data")  # PortAudio
    + copy_metadata("keyring")                 # keyring finds its backends through package metadata
)
binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("onnxruntime")
hiddenimports = (
    collect_submodules("keyring.backends")
    + ["pystray._win32", "pynput.keyboard._win32", "pynput.mouse._win32", "PIL.ImageTk"]
)

a = Analysis(
    ["launcher.py"],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=["matplotlib", "pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Utter",
    icon="utter.ico",
    console=False,          # tray app: no console window
    version="version.txt",
)
coll = COLLECT(exe, a.binaries, a.datas, name="Utter")
