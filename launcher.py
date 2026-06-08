import subprocess
import os
from pathlib import Path

# Buscamos la ruta base del proyecto
BASE_DIR = Path(__file__).resolve().parent

# Mapeo de rutas a los ejecutables de los emuladores
EMULATORS = {
    "ps2": BASE_DIR / "emulators" / "pcsx2" / "pcsx2-qt.exe",
    "gamecube": BASE_DIR / "emulators" / "dolphin" / "Dolphin.exe",
    "retroarch": BASE_DIR / "emulators" / "retroarch" / "retroarch.exe"
}

def launch_game(system_id, rom_path):
    """
    Lanza el juego correspondiente según el identificador del sistema.
    Devuelve el proceso creado (Popen) o None si falla.
    """
    if not os.path.exists(rom_path):
        print(f"Error: No se encontró la ROM en la ruta: {rom_path}")
        return None

    args = []

    # 1. PLAYSTATION 2 (PCSX2)
    if system_id == "ps2":
        exe = EMULATORS["ps2"]
        if exe.exists():
            args = [str(exe), "-fullscreen", rom_path]
        else:
            print(f"No se encontró el ejecutable de PCSX2 en: {exe}")

    # 2. GAMECUBE (Dolphin)
    elif system_id == "gamecube":
        exe = EMULATORS["gamecube"]
        if exe.exists():
            args = [str(exe), "-e", rom_path, "-b"]
        else:
            print(f"No se encontró el ejecutable de Dolphin en: {exe}")

    # 3. SISTEMAS RETROARCH (PS1, N64, SNES, PSP)
    elif system_id in ["ps1", "n64", "snes", "psp"]:
        exe = EMULATORS["retroarch"]
        if exe.exists():
            cores = {
                "ps1": "beetle_psx_hw_libretro.dll",
                "n64": "mupen64plus_next_libretro.dll",
                "snes": "snes9x_libretro.dll",
                "psp": "ppsspp_libretro.dll"
            }
            core_name = cores.get(system_id)
            core_path = BASE_DIR / "emulators" / "retroarch" / "cores" / core_name
            args = [str(exe), "-f", "-L", str(core_path), rom_path]
        else:
            print(f"No se encontró el ejecutable de RetroArch en: {exe}")

    if args:
        return _execute(args)
    return None

def _execute(args):
    """Ejecuta el subproceso y lo retorna."""
    return subprocess.Popen(
        args,
        creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    )