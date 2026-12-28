"""Where FL Studio keeps the user's files.

Usually Documents\\Image-Line\\FL Studio, but OneDrive or the user can move Documents,
and FL's own settings can put its folder anywhere.
"""
from __future__ import annotations

import ctypes
import os
import sys
import uuid
from pathlib import Path
from typing import Callable, Optional

_DOCUMENTS = uuid.UUID("fdd39ad0-238f-46af-adb4-6c85480369c7")


def chosen_folder() -> Optional[Path]:
    """The folder picked in FL's file settings, which holds "FL Studio"."""
    if sys.platform != "win32":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Image-Line\Shared\Paths") as key:
            value = str(winreg.QueryValueEx(key, "Shared data")[0]).strip().strip('"')
    except OSError:
        return None
    return Path(os.path.expandvars(value)) if value else None


def documents() -> Optional[Path]:
    """The user's Documents folder, wherever Windows has it."""
    if sys.platform != "win32":
        return Path.home() / "Documents"
    shell32, ole32 = ctypes.WinDLL("shell32"), ctypes.WinDLL("ole32")
    shell32.SHGetKnownFolderPath.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.c_void_p,
                                             ctypes.POINTER(ctypes.c_void_p)]
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    found = ctypes.c_void_p()
    failed = shell32.SHGetKnownFolderPath(_DOCUMENTS.bytes_le, 0, None, ctypes.byref(found))
    try:
        return None if failed or not found.value else Path(ctypes.wstring_at(found.value))
    finally:
        ole32.CoTaskMemFree(found)


def user_data(chosen: Callable[[], Optional[Path]] = chosen_folder,
              documents: Callable[[], Optional[Path]] = documents) -> Path:
    """The "FL Studio" folder with Settings in it: the first place that has one."""
    picked, docs = chosen(), documents()
    home = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Documents"
    places = [picked / "FL Studio"] if picked else []
    places += [d / "Image-Line" / "FL Studio" for d in (docs, home) if d]
    return next((p for p in places if (p / "Settings").is_dir()), places[0])
