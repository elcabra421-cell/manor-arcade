"""
fix_snes_gamepad.py
Agrega/actualiza el mapeo de mando (DualSense detectado como Joypad #1) en
snes9x.conf sin tocar el resto de la configuración existente.

Uso:
    cd "C:\\Manor Arcade"
    py fix_snes_gamepad.py
"""
import re
from pathlib import Path

CONF = Path(r"C:\Manor Arcade\emulators\snes\snes9x.conf")

GAMEPAD_SECTION = """[Controls\\Win]
     JoypadEnableAllDevices       = TRUE
     Joypad1:Up                   = (J0)POV Down
     Joypad1:Down                 = (J0)POV Up
     Joypad1:Left                 = (J0)POV Left
     Joypad1:Right                = (J0)POV Right
     Joypad1:A                    = (J0)Button 1
     Joypad1:B                    = (J0)Button 2
     Joypad1:Y                    = (J0)Button 3
     Joypad1:X                    = (J0)Button 0
     Joypad1:L                    = (J0)Button 4
     Joypad1:R                    = (J0)Button 5
     Joypad1:Start                = (J0)Button 9
     Joypad1:Select               = (J0)Button 8
"""

if not CONF.exists():
    print(f"❌ No se encontró {CONF}")
    raise SystemExit(1)

content = CONF.read_text(encoding="utf-8", errors="ignore")

# Eliminar sección [Controls\Win] existente si la hay (para evitar duplicados)
content = re.sub(
    r"\[Controls\\Win\].*?(?=\n\[|\Z)",
    "",
    content,
    flags=re.DOTALL
)

# Agregar la nueva sección al final
content = content.rstrip() + "\n\n" + GAMEPAD_SECTION

CONF.write_text(content, encoding="utf-8")
print("✅ Mando configurado en snes9x.conf (Joypad #1 / DualSense)")
print("   Cruceta -> D-Pad, X->B, O->A, T->Y, S->X, L1->L, R1->R, START/SELECT")