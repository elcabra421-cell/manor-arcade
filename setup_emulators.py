"""
setup_emulators.py
Copia los archivos de configuración óptimos a cada emulador.
Corre UNA VEZ después de instalar Manor Arcade.
"""
import shutil
from pathlib import Path

BASE     = Path(r"C:\Manor Arcade")
EMUS     = BASE / "emulators"
SAVES    = BASE / "saves"
SCREENS  = BASE / "screenshots"

# Crear carpetas de saves y screenshots
FOLDERS = [
    SAVES / "ps1", SAVES / "ps2",
    SAVES / "n64", SAVES / "snes" / "snes9x",
    SAVES / "nes", SAVES / "gamecube",
    SAVES / "psp", SAVES / "gba",
    SAVES / "nds", SAVES / "genesis",
    SCREENS / "ps1", SCREENS / "ps2",
    SCREENS / "snes", SCREENS / "n64",
    SCREENS / "nes",  SCREENS / "gamecube",
    SCREENS / "psp",  SCREENS / "gba",
    SCREENS / "nds",
]

print("Creando carpetas...")
for f in FOLDERS:
    f.mkdir(parents=True, exist_ok=True)
    print(f"  ✅ {f}")

# Copiar configs
CONFIGS = [
    # (origen_relativo, destino)
    ("emulator_configs/ps1/portable.txt",     EMUS / "ps1" / "portable.txt"),
    ("emulator_configs/ps1/settings.ini",      EMUS / "ps1" / "settings.ini"),
    ("emulator_configs/n64/Project64.cfg",     EMUS / "n64" / "Project64.cfg"),
    ("emulator_configs/nes/settings.json",     EMUS / "nes" / "settings.json"),
    ("emulator_configs/nds/melonDS.ini",       EMUS / "nds" / "melonDS.ini"),
    ("emulator_configs/gba/config.ini",        EMUS / "gba" / "config.ini"),
    ("emulator_configs/psp/PSP/SYSTEM/ppsspp.ini",
        EMUS / "ppsspp" / "PSP" / "SYSTEM" / "ppsspp.ini"),
    ("emulator_configs/gamecube/User/Config/Dolphin.ini",
        EMUS / "gamecube" / "User" / "Config" / "Dolphin.ini"),
]

script_dir = Path(__file__).parent

print("\nCopiando configs...")
for src_rel, dst in CONFIGS:
    src = script_dir / src_rel
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        print(f"  ✅ {dst.name} → {dst.parent}")
    else:
        print(f"  ⚠️  No encontrado: {src}")

print("\n✅ Configuración completada.")
print("   Todos los emuladores arrancarán en pantalla completa automáticamente.")
print("   Los saves se guardarán en C:\\Manor Arcade\\saves\\")
