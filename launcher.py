"""
launcher.py — Usa emuladores de C:\Manor Arcade\emulators\ con config de RetroBat.
"""
import subprocess
from pathlib import Path

BASE_MA  = Path(r"C:\Manor Arcade\emulators")
BASE_RB  = Path(r"F:\retrobat\emulators")

RA_EXE   = BASE_MA / "retroarch" / "retroarch.exe"
RA_CORES = BASE_MA / "retroarch" / "cores"

# Cores de RetroArch por sistema
RA_CORES_MAP = {
    "nes":      "mesen_libretro.dll",
    "snes":     "snes9x_libretro.dll",
    "n64":      "mupen64plus_next_libretro.dll",
    "genesis":  "genesis_plus_gx_libretro.dll",
    "dreamcast":"flycast_libretro.dll",
    "gamecube": "dolphin_libretro.dll",
    "gba":      "mgba_libretro.dll",
    "gb":       "gambatte_libretro.dll",
    "nds":      "melonds_libretro.dll",
}

# folder: (carpeta, exe, fullscreen_flag, es_dolphin)
DEFAULTS = {
    "ps2":      ("pcsx2",    "pcsx2-qt.exe",                       "-fullscreen",  False),
    "ps1":      ("ps1",      "duckstation-qt-x64-ReleaseLTCG.exe", "-fullscreen",  False),
    "n64":      ("n64",      "Project64.exe",                      "",             False),
    "snes":     ("snes",     "snes9x-x64.exe",                     "-fullscreen",  False),
    "nes":      ("nes",      "Mesen.exe",                          "--fullscreen", False),
    "gamecube": ("gamecube", "Dolphin.exe",                        "",             True),
    "wii":      ("gamecube", "Dolphin.exe",                        "",             True),
    "psp":      ("ppsspp",   "PPSSPPWindows64.exe",                "--fullscreen", False),
    "gba":      ("gba",      "mGBA.exe",                           "-f",           False),
    "nds":      ("nds",      "melonDS.exe",                        "--fullscreen", False),
    "genesis":  ("retroarch","retroarch.exe",                      "-f",           False),
    "dreamcast":("dreamcast","flycast.exe",                        "--fullscreen", False),
}

SKIP_FLAGS = {
    "ps2":      "--nogui",
    "ps1":      "--nogui",
    "gamecube": "--batch",
    "wii":      "--batch",
}


def _find_exe(folder: str, exe: str) -> str | None:
    """Busca el exe primero en Manor Arcade, luego en RetroBat."""
    for base in [BASE_MA, BASE_RB]:
        p = base / folder / exe
        if p.exists():
            return str(p)
    return None


def _launch_retroarch(system: str, rom_path: str, monitor: int = 0):
    """Lanza RetroArch con el core correcto en fullscreen."""
    if not RA_EXE.exists():
        print(f"[LAUNCHER] RetroArch no encontrado en {RA_EXE}")
        return None

    core_name = RA_CORES_MAP.get(system)
    if not core_name:
        print(f"[LAUNCHER] Sin core RetroArch para {system}")
        return None

    core_path = RA_CORES / core_name
    if not core_path.exists():
        print(f"[LAUNCHER] Core no encontrado: {core_path}")
        return None

    rom_abs = str(Path(rom_path).absolute())
    command = [
        str(RA_EXE),
        "--fullscreen",
        "-L", str(core_path),
        rom_abs
    ]
    print(f"[LAUNCHER] {' '.join(command)}")
    try:
        return subprocess.Popen(command, cwd=str(RA_EXE.parent))
    except Exception as e:
        print(f"[LAUNCHER] Error RetroArch: {e}")
        return None


def launch_game(system_folder: str, rom_path: str):
    # Aplicar ajustes de consola guardados justo antes de abrir el emulador
    try:
        from console_settings import load_console_settings
        from config_writers import apply_settings, WRITERS
        console_settings = load_console_settings()
        saved = console_settings.get(system_folder, {})
        if system_folder in WRITERS:
            apply_settings(system_folder, saved)
            import time
            time.sleep(0.2)
    except Exception as e:
        print(f"[LAUNCHER] No se pudo aplicar ajustes de consola: {e}")

    # ── Sistemas que usan RetroArch ──────────────────────────────────────────
    if system_folder in RA_CORES_MAP:
        try:
            from console_settings import load_console_settings
            mon_val = load_console_settings().get(system_folder, {}).get("monitor", "Monitor 1")
            mon_idx = max(0, int(mon_val.split()[1]) - 1)
        except Exception:
            mon_idx = 0
        return _launch_retroarch(system_folder, rom_path, mon_idx)

    try:
        from settings_screen import load_settings
        emu_cfg = load_settings().get("emulators", {}).get(system_folder, {})
    except Exception:
        emu_cfg = {}

    # Ruta personalizada en ajustes
    custom = emu_cfg.get("path", "")
    if custom and Path(custom).exists():
        exe = custom
        cfg = DEFAULTS.get(system_folder, ("","","",False))
    else:
        cfg = DEFAULTS.get(system_folder)
        if not cfg:
            print(f"[LAUNCHER] Sistema '{system_folder}' no registrado.")
            return None
        folder, exe_name, _, _ = cfg
        exe = _find_exe(folder, exe_name)
        if not exe:
            print(f"[LAUNCHER] No encontrado: {folder}/{exe_name}")
            print(f"           Busqué en: {BASE_MA} y {BASE_RB}")
            return None

    args = []

    # Pantalla completa
    if emu_cfg.get("fullscreen", True) and cfg[2]:
        args.append(cfg[2])

    # Skip intro
    if emu_cfg.get("skip_intro", False):
        flag = SKIP_FLAGS.get(system_folder, "")
        if flag:
            args.append(flag)

    # Args extra
    extra = emu_cfg.get("extra_args", "").strip()
    if extra:
        args += extra.split()

    # ROM con ruta absoluta
    rom_abs = str(Path(rom_path).absolute())
    if cfg[3]:  # Dolphin
        args += ["-b", "-e", rom_abs]
    else:
        args.append(rom_abs)

    command = [exe] + args
    print(f"[LAUNCHER] {' '.join(command)}")
    try:
        return subprocess.Popen(command, cwd=str(Path(exe).parent))
    except Exception as e:
        print(f"[LAUNCHER] Error: {e}")
        return None