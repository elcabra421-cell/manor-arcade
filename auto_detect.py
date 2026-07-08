"""
auto_detect.py
Detecta emuladores instalados en rutas estándar de Windows.
Busca en Program Files, AppData, Steam, rutas portables y registro.
"""
from pathlib import Path
import os


# Rutas de búsqueda por emulador (folder → lista de rutas candidatas)
_SEARCH_PATHS: dict[str, list[str]] = {
    "ps2": [
        r"C:\Program Files\PCSX2\pcsx2-qt.exe",
        r"C:\Program Files (x86)\PCSX2\pcsx2-qt.exe",
        r"C:\Program Files\PCSX2\pcsx2.exe",
        r"C:\Program Files (x86)\PCSX2\pcsx2.exe",
        r"C:\Users\{user}\AppData\Roaming\PCSX2\pcsx2-qt.exe",
        r"C:\PCSX2\pcsx2-qt.exe",
        r"D:\PCSX2\pcsx2-qt.exe",
        r"D:\Emuladores\PCSX2\pcsx2-qt.exe",
        # Steam (PCSX2 no está en Steam oficialmente, pero algunos lo instalan portablemente)
        r"C:\Tools\PCSX2\pcsx2-qt.exe",
        # Carpeta local de Manor Arcade (ya configurado)
        str(Path("emulators/pcsx2/pcsx2-qt.exe").absolute()),
    ],
    "ps1": [
        r"C:\Program Files\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe",
        r"C:\Program Files (x86)\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe",
        r"C:\Users\{user}\AppData\Local\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe",
        r"C:\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe",
        r"D:\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe",
        r"D:\Emuladores\DuckStation\duckstation-qt-x64-ReleaseLTCG.exe",
        str(Path("emulators/duckstation/duckstation-qt-x64-ReleaseLTCG.exe").absolute()),
    ],
    "n64": [
        r"C:\Program Files\Project64\Project64.exe",
        r"C:\Program Files (x86)\Project64\Project64.exe",
        r"C:\Project64\Project64.exe",
        r"D:\Project64\Project64.exe",
        r"D:\Emuladores\Project64\Project64.exe",
        str(Path("emulators/project64/Project64.exe").absolute()),
    ],
    "snes": [
        r"C:\Program Files\Snes9x\snes9x-x64.exe",
        r"C:\Program Files (x86)\Snes9x\snes9x-x64.exe",
        r"C:\Snes9x\snes9x-x64.exe",
        r"D:\Snes9x\snes9x-x64.exe",
        r"D:\Emuladores\Snes9x\snes9x-x64.exe",
        str(Path("emulators/snes9x/snes9x-x64.exe").absolute()),
    ],
    "nes": [
        r"C:\Program Files\Mesen\Mesen.exe",
        r"C:\Program Files (x86)\Mesen\Mesen.exe",
        r"C:\Mesen\Mesen.exe",
        r"D:\Mesen\Mesen.exe",
        r"D:\Emuladores\Mesen\Mesen.exe",
        str(Path("emulators/mesen/Mesen.exe").absolute()),
    ],
    "gamecube": [
        r"C:\Program Files\Dolphin\Dolphin.exe",
        r"C:\Program Files (x86)\Dolphin\Dolphin.exe",
        r"C:\Users\{user}\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Dolphin Emulator\Dolphin.lnk",
        r"C:\Users\{user}\AppData\Local\Dolphin Emulator\Dolphin.exe",
        r"C:\Dolphin\Dolphin.exe",
        r"D:\Dolphin\Dolphin.exe",
        r"D:\Emuladores\Dolphin\Dolphin.exe",
        str(Path("emulators/dolphin/Dolphin.exe").absolute()),
    ],
    "wii": [],  # Mismo emulador que GameCube; se copia el resultado
    "psp": [
        r"C:\Program Files\PPSSPP\PPSSPPWindows64.exe",
        r"C:\Program Files (x86)\PPSSPP\PPSSPPWindows64.exe",
        r"C:\PPSSPP\PPSSPPWindows64.exe",
        r"D:\PPSSPP\PPSSPPWindows64.exe",
        r"D:\Emuladores\PPSSPP\PPSSPPWindows64.exe",
        # Steam
        r"C:\Program Files (x86)\Steam\steamapps\common\PPSSPP\PPSSPPWindows64.exe",
        str(Path("emulators/ppsspp/PPSSPPWindows64.exe").absolute()),
    ],
    "gba": [
        r"C:\Program Files\mGBA\mGBA.exe",
        r"C:\Program Files (x86)\mGBA\mGBA.exe",
        r"C:\mGBA\mGBA.exe",
        r"D:\mGBA\mGBA.exe",
        r"D:\Emuladores\mGBA\mGBA.exe",
        str(Path("emulators/mgba/mGBA.exe").absolute()),
    ],
    "nds": [
        r"C:\Program Files\melonDS\melonDS.exe",
        r"C:\Program Files (x86)\melonDS\melonDS.exe",
        r"C:\melonDS\melonDS.exe",
        r"D:\melonDS\melonDS.exe",
        r"D:\Emuladores\melonDS\melonDS.exe",
        str(Path("emulators/melonds/melonDS.exe").absolute()),
    ],
    "genesis": [
        r"C:\Program Files\RetroArch\retroarch.exe",
        r"C:\Program Files (x86)\RetroArch\retroarch.exe",
        r"C:\RetroArch\retroarch.exe",
        r"D:\RetroArch\retroarch.exe",
        r"D:\Emuladores\RetroArch\retroarch.exe",
        # Steam
        r"C:\Program Files (x86)\Steam\steamapps\common\RetroArch\retroarch.exe",
        str(Path("emulators/retroarch/retroarch.exe").absolute()),
    ],
    "dreamcast": [
        r"C:\Program Files\Flycast\flycast.exe",
        r"C:\Program Files (x86)\Flycast\flycast.exe",
        r"C:\Flycast\flycast.exe",
        r"D:\Flycast\flycast.exe",
        r"D:\Emuladores\Flycast\flycast.exe",
        str(Path("emulators/flycast/flycast.exe").absolute()),
    ],
}

# Emuladores que comparten ejecutable
_SHARED = {"wii": "gamecube"}


def detect_all_emulators() -> dict[str, str]:
    """
    Busca emuladores instalados en rutas estándar de Windows.
    Devuelve {system_folder: exe_path} solo para los encontrados.
    """
    user = os.environ.get("USERNAME", "")
    results: dict[str, str] = {}

    for folder, candidates in _SEARCH_PATHS.items():
        for candidate in candidates:
            path = Path(candidate.replace("{user}", user))
            # Si es un acceso directo (.lnk), intentar resolver
            if path.suffix == ".lnk":
                resolved = _resolve_lnk(path)
                if resolved:
                    results[folder] = resolved
                    break
            elif path.exists():
                results[folder] = str(path)
                break

    # Sistemas que comparten emulador
    for target, source in _SHARED.items():
        if source in results and target not in results:
            results[target] = results[source]

    # Búsqueda extra: buscar en el PATH de Windows
    for folder, exe_name in _EXE_NAMES.items():
        if folder not in results:
            found = _which(exe_name)
            if found:
                results[folder] = found

    return results


# Nombres de ejecutables para búsqueda en PATH
_EXE_NAMES = {
    "ps2":       "pcsx2-qt.exe",
    "ps1":       "duckstation-qt-x64-ReleaseLTCG.exe",
    "n64":       "Project64.exe",
    "snes":      "snes9x-x64.exe",
    "nes":       "Mesen.exe",
    "gamecube":  "Dolphin.exe",
    "wii":       "Dolphin.exe",
    "psp":       "PPSSPPWindows64.exe",
    "gba":       "mGBA.exe",
    "nds":       "melonDS.exe",
    "genesis":   "retroarch.exe",
    "dreamcast": "flycast.exe",
}


def _which(exe: str) -> str | None:
    """Busca un ejecutable en los directorios del PATH."""
    import shutil
    result = shutil.which(exe)
    return result if result else None


def _resolve_lnk(lnk_path: Path) -> str | None:
    """Intenta resolver un acceso directo .lnk de Windows."""
    try:
        import winreg
        import subprocess
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk_path}').TargetPath"],
            capture_output=True, text=True, timeout=5
        )
        target = result.stdout.strip()
        if target and Path(target).exists():
            return target
    except Exception:
        pass
    return None


def create_rom_folders():
    """
    Crea la estructura de carpetas de ROMs en el primer arranque
    y añade un README.txt en cada una con instrucciones claras.
    """
    roms_root = Path("roms")
    folders = {
        "ps2":       ("PlayStation 2",    [".iso", ".bin", ".chd"]),
        "ps1":       ("PlayStation",       [".iso", ".bin", ".chd", ".img"]),
        "n64":       ("Nintendo 64",       [".n64", ".z64", ".v64"]),
        "snes":      ("Super Nintendo",    [".smc", ".sfc", ".snes"]),
        "nes":       ("Nintendo",          [".nes"]),
        "gamecube":  ("GameCube",          [".rvz", ".iso", ".gcm"]),
        "wii":       ("Wii",               [".rvz", ".iso", ".wbfs"]),
        "psp":       ("PSP",               [".iso", ".cso", ".pbp"]),
        "gba":       ("Game Boy Advance",  [".gba"]),
        "nds":       ("Nintendo DS",       [".nds"]),
        "genesis":   ("Sega Genesis",      [".md", ".smd", ".gen", ".bin"]),
        "dreamcast": ("Dreamcast",         [".chd", ".iso", ".cdi", ".gdi"]),
    }

    roms_root.mkdir(exist_ok=True)

    for folder_name, (system_name, extensions) in folders.items():
        folder = roms_root / folder_name
        folder.mkdir(exist_ok=True)

        readme = folder / "AQUÍ_VAN_TUS_JUEGOS.txt"
        if not readme.exists():
            exts_str = "  ".join(extensions)
            readme.write_text(
                f"=== {system_name} ===\n\n"
                f"Copia aquí tus juegos de {system_name}.\n\n"
                f"Formatos aceptados: {exts_str}\n\n"
                f"Después de copiar los archivos, Manor Arcade los\n"
                f"detectará automáticamente al seleccionar este sistema.\n\n"
                f"=== Manor Arcade by Torres Custom ===\n",
                encoding="utf-8"
            )

    # Crear carpetas de BIOS
    bios_folders = ["bios/ps2", "bios/ps1", "bios/gba", "bios/nds", "bios/dreamcast"]
    for b in bios_folders:
        Path(b).mkdir(parents=True, exist_ok=True)
