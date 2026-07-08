"""
launcher.py — Usa emuladores en la carpeta emulators/ junto al exe.
"""
import subprocess
import sys
import os
from pathlib import Path


def _clean_env() -> dict:
    """Entorno limpio sin variables Qt de PyInstaller que confunden a emuladores Qt."""
    env = os.environ.copy()
    for key in ["QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
                "QT_QPA_PLATFORM", "QTDIR", "QT_AUTO_SCREEN_SCALE_FACTOR"]:
        env.pop(key, None)
    return env

# Evita ventanas CMD parpadeantes en el exe compilado
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

# Ruta base siempre relativa al exe (funciona en cualquier ubicación)
def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(os.path.dirname(os.path.abspath(__file__)))

BASE_MA  = _base_dir() / "emulators"
BASE_RB  = Path(r"F:\retrobat\emulators")   # fallback opcional

RA_EXE   = BASE_MA / "retroarch" / "retroarch.exe"
RA_CORES = BASE_MA / "retroarch" / "cores"

# Cores de RetroArch por sistema
RA_CORES_MAP = {
    "ps1":      "swanstation_libretro.dll",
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


def _get_monitor_index_for(system_folder: str, rom_path: str) -> int:
    """Devuelve el índice de monitor (0-based) según el ajuste de consola."""
    try:
        from console_settings import load_console_settings
        mon_val = load_console_settings().get(system_folder, {}).get("monitor", "Monitor 1")
        parts = mon_val.split()
        return max(0, int(parts[1]) - 1) if len(parts) >= 2 else 0
    except Exception:
        return 0


def _get_screen_geometry(mon_idx: int):
    """Devuelve (x, y, w, h) del monitor indicado. Debe llamarse desde el hilo principal."""
    # Intento Qt (hilo principal)
    try:
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        if mon_idx < len(screens):
            g = screens[mon_idx].geometry()
            return g.x(), g.y(), g.width(), g.height()
    except Exception:
        pass
    # Intento Win32
    if sys.platform == "win32":
        try:
            import ctypes
            rects = []
            RECT = ctypes.c_long * 4
            MonitorEnumProc = ctypes.WINFUNCTYPE(
                ctypes.c_bool, ctypes.c_ulong, ctypes.c_ulong,
                ctypes.POINTER(RECT), ctypes.c_double)
            def _cb(hM, hD, lp, d):
                r = lp.contents
                rects.append((r[0], r[1], r[2]-r[0], r[3]-r[1]))
                return True
            ctypes.windll.user32.EnumDisplayMonitors(None, None, MonitorEnumProc(_cb), 0)
            if mon_idx < len(rects):
                return rects[mon_idx]
        except Exception:
            pass
    return None


def _relocate_window_to_monitor(process, mon_idx: int):
    """Mueve la ventana del emulador al monitor indicado usando Win32.
    Para fullscreen borderless (PCSX2, Dolphin) también redimensiona.
    Las geometrías se capturan en el hilo principal; el bucle corre en daemon."""
    if sys.platform != "win32":
        return

    geo = _get_screen_geometry(mon_idx)
    if not geo:
        return

    gx, gy, gw, gh = geo

    import threading
    import time
    import ctypes

    pid = process.pid

    def _worker():
        user32 = ctypes.windll.user32
        WinEnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_size_t, ctypes.c_size_t)
        found = [0]

        def _enum_cb(hwnd, _lp):
            buf = ctypes.c_ulong(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(buf))
            if buf.value == pid and user32.IsWindowVisible(hwnd):
                if user32.GetWindowTextLengthW(hwnd) > 0:
                    found[0] = hwnd
                    return False
            return True

        cb = WinEnumProc(_enum_cb)
        SWP_NOZORDER     = 0x0004
        SWP_FRAMECHANGED = 0x0020
        # Esperar hasta 8 s para que aparezca la ventana del emulador
        for attempt in range(80):
            time.sleep(0.1)
            found[0] = 0
            user32.EnumWindows(cb, 0)
            if found[0]:
                hwnd = found[0]
                # Mover Y redimensionar al monitor destino (cubre fullscreen borderless)
                user32.SetWindowPos(hwnd, 0, gx, gy, gw, gh,
                                    SWP_NOZORDER | SWP_FRAMECHANGED)
                print(f"[LAUNCHER] Ventana movida → Monitor {mon_idx+1} "
                      f"({gx},{gy} {gw}×{gh}) intento={attempt+1}")
                break

    threading.Thread(target=_worker, daemon=True).start()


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
        # RetroArch es Qt — sin CREATE_NO_WINDOW y con entorno limpio
        return subprocess.Popen(command, cwd=str(RA_EXE.parent),
                                creationflags=0, env=_clean_env())
    except Exception as e:
        print(f"[LAUNCHER] Error RetroArch: {e}")
        return None


def _merge_game_overrides(base: dict, rom_path: str) -> dict:
    """Fusiona los ajustes por juego encima de los ajustes de consola."""
    try:
        from favorites_manager import get_game_settings
        overrides = get_game_settings(rom_path)
    except Exception:
        return base

    if not overrides:
        return base

    merged = dict(base)

    # "2x (720p)" → "2",  "3x (1080p)" → "3",  "1x (Nativa)" → "1", etc.
    if "resolution_override" in overrides:
        raw = overrides["resolution_override"]
        merged["resolution"] = raw.split("x")[0].strip()

    # "16:9" / "4:3" / "Auto" — ya están en el formato que espera config_writers
    if "aspect_override" in overrides:
        merged["aspect"] = overrides["aspect_override"]

    for key in ("skip_bios", "bilinear"):
        if key in overrides:
            merged[key] = overrides[key]

    return merged


def launch_game(system_folder: str, rom_path: str, title: str = ""):
    # Cargar ajustes de consola y aplicar al emulador
    _cs = {}   # console settings disponibles en todo el scope
    try:
        from console_settings import load_console_settings
        from config_writers import apply_settings, WRITERS
        _cs = load_console_settings().get(system_folder, {})
        _cs = _merge_game_overrides(_cs, rom_path)
        if system_folder in WRITERS:
            apply_settings(system_folder, _cs)
            import time
            time.sleep(0.3)
    except Exception as e:
        import traceback
        print(f"[LAUNCHER] No se pudo aplicar ajustes de consola: {e}")
        traceback.print_exc()

    # ── Trucos ───────────────────────────────────────────────────────────────
    try:
        import cheat_manager as _cm
        if system_folder in RA_CORES_MAP:
            _cheat_exe = str(RA_EXE)
        elif system_folder in DEFAULTS:
            _cheat_exe = _find_exe(*DEFAULTS[system_folder][:2]) or ""
        else:
            _cheat_exe = ""
        _cm.apply_cheats_for_launch(rom_path, system_folder, title, _cheat_exe)
    except Exception as _ce:
        print(f"[LAUNCHER] Cheats: {_ce}")

    # ── Sistemas que usan RetroArch ──────────────────────────────────────────
    if system_folder in RA_CORES_MAP:
        mon_idx = _get_monitor_index_for(system_folder, rom_path)
        proc = _launch_retroarch(system_folder, rom_path, mon_idx)
        if proc:
            _relocate_window_to_monitor(proc, mon_idx)
        return proc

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

    mon_idx = _get_monitor_index_for(system_folder, rom_path)

    command = [exe] + args
    print(f"[LAUNCHER] {' '.join(command)}")
    _QT_EMUS = {"duckstation", "pcsx2", "ppsspp", "dolphin"}
    is_qt = any(k in exe.lower() for k in _QT_EMUS)
    flags = 0 if is_qt else _NO_WINDOW
    env   = _clean_env() if is_qt else os.environ.copy()

    # Para emuladores SDL-based: variable de entorno directa
    env["SDL_VIDEO_FULLSCREEN_DISPLAY"] = str(mon_idx)
    # Para emuladores SDL2 modernos (nombre alternativo)
    env["SDL_VIDEO_DISPLAY"]            = str(mon_idx)

    try:
        proc = subprocess.Popen(command, cwd=str(Path(exe).parent),
                                creationflags=flags, env=env)
        # Fallback Win32: mueve la ventana al monitor correcto antes del fullscreen
        _relocate_window_to_monitor(proc, mon_idx)
        return proc
    except Exception as e:
        print(f"[LAUNCHER] Error: {e}")
        return None