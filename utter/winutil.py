"""Small Windows-only helpers. Each one quietly does nothing on other systems."""
from __future__ import annotations

import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_NAME = "Utter"
_mutex = None  # kept alive for the life of the process


def already_running() -> bool:
    """True if another Utter is already running for this user (uses a named mutex)."""
    global _mutex
    if not IS_WINDOWS:
        return False
    import ctypes
    kernel32 = ctypes.windll.kernel32
    _mutex = kernel32.CreateMutexW(None, False, "Local\\UtterDictation")
    return kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def sharp_text() -> None:
    """Tell Windows we handle display scaling, so windows aren't blurry on high-DPI screens."""
    if not IS_WINDOWS:
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def launch_command() -> str:
    """The command that starts Utter without a console window."""
    exe = Path(sys.executable)
    if getattr(sys, "frozen", False):  # packaged Utter.exe
        return f'"{exe}"'
    pythonw = exe.with_name("pythonw.exe")
    return f'"{pythonw if pythonw.exists() else exe}" -m utter'


def startup_enabled() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            winreg.QueryValueEx(key, _RUN_NAME)
        return True
    except OSError:
        return False


def set_startup(enabled: bool) -> None:
    """Start Utter when you sign in to Windows (or stop doing so)."""
    if not IS_WINDOWS:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, _RUN_NAME, 0, winreg.REG_SZ, launch_command())
        else:
            try:
                winreg.DeleteValue(key, _RUN_NAME)
            except FileNotFoundError:
                pass


def show_in_tray() -> bool:
    """Move Utter's icon out of the ^ overflow, next to the clock (Windows 11).

    Windows 11 keeps a registry entry per tray icon, created the first time the icon appears,
    with IsPromoted=1 meaning "show on the taskbar". Only Utter's own entry is touched: same
    program file and a tooltip starting with "Utter". Returns True if the entry was found.
    """
    if not IS_WINDOWS:
        return False
    import winreg
    exes = {str(Path(p)).lower() for p in (sys.executable, getattr(sys, "_base_executable", sys.executable))}
    exes |= {e.replace("pythonw.exe", "python.exe") for e in exes} | {e.replace("python.exe", "pythonw.exe") for e in exes}
    found = False
    try:
        root = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\NotifyIconSettings")
    except OSError:
        return False  # Windows 10 and older don't have this
    with root:
        for i in range(winreg.QueryInfoKey(root)[0]):
            name = winreg.EnumKey(root, i)
            try:
                with winreg.OpenKey(root, name, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
                    exe = str(winreg.QueryValueEx(key, "ExecutablePath")[0]).lower()
                    tip = str(winreg.QueryValueEx(key, "InitialTooltip")[0])
                    if exe in exes and tip.startswith("Utter"):
                        winreg.SetValueEx(key, "IsPromoted", 0, winreg.REG_DWORD, 1)
                        found = True
            except OSError:
                continue
    return found
