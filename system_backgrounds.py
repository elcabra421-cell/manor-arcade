"""
system_backgrounds.py — Fondos premium por sistema.
"""
from PyQt6.QtGui import QPixmap, QPainter, QLinearGradient, QColor, QRadialGradient, QPen
from PyQt6.QtCore import Qt, QRect
import random

THEMES = {
    "ps2":      {"bg1":"#010810","bg2":"#021530","accent":"#003087","glow":"#2255CC","lines":"#001850"},
    "ps1":      {"bg1":"#080808","bg2":"#141422","accent":"#2A2A55","glow":"#7777BB","lines":"#111130"},
    "n64":      {"bg1":"#100000","bg2":"#200400","accent":"#7A0000","glow":"#CC2200","lines":"#1A0000"},
    "snes":     {"bg1":"#080010","bg2":"#120028","accent":"#400080","glow":"#9933DD","lines":"#100020"},
    "nes":      {"bg1":"#0A0000","bg2":"#180000","accent":"#660000","glow":"#AA1111","lines":"#150000"},
    "gamecube": {"bg1":"#060010","bg2":"#0D0025","accent":"#280060","glow":"#7722CC","lines":"#0A0018"},
    "wii":      {"bg1":"#0A0A14","bg2":"#141428","accent":"#3333AA","glow":"#8888FF","lines":"#101020"},
    "psp":      {"bg1":"#000C14","bg2":"#001828","accent":"#003060","glow":"#0088CC","lines":"#001020"},
    "gba":      {"bg1":"#080010","bg2":"#100020","accent":"#440088","glow":"#8833CC","lines":"#0C0018"},
    "nds":      {"bg1":"#100400","bg2":"#1A0800","accent":"#662200","glow":"#FF5500","lines":"#180600"},
    "genesis":  {"bg1":"#000814","bg2":"#001020","accent":"#002266","glow":"#1155BB","lines":"#000C1A"},
    "dreamcast":{"bg1":"#080800","bg2":"#141000","accent":"#554400","glow":"#FF8800","lines":"#100E00"},
    "favorites":{"bg1":"#100800","bg2":"#201200","accent":"#503000","glow":"#D4AF37","lines":"#1A0E00"},
    "recent":   {"bg1":"#000E06","bg2":"#001A0C","accent":"#004018","glow":"#22AA55","lines":"#000E05"},
}

_cache = {}

def get_system_background(folder: str, width: int = 1920, height: int = 1080) -> QPixmap:
    key = f"{folder}_{width}_{height}"
    if key in _cache:
        return _cache[key]

    t   = THEMES.get(folder, THEMES["ps2"])
    px  = QPixmap(width, height)
    px.fill(QColor(t["bg1"]))
    p   = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Gradiente principal
    g = QLinearGradient(0, 0, width, height)
    g.setColorAt(0, QColor(t["bg1"]))
    g.setColorAt(0.5, QColor(t["bg2"]))
    g.setColorAt(1, QColor(t["bg1"]))
    p.fillRect(0, 0, width, height, g)

    # Glow central grande
    rng = random.Random(hash(folder) + 1)
    glow = QColor(t["glow"])

    # Glow izquierdo
    r1 = QRadialGradient(width * 0.2, height * 0.3, height * 0.7)
    glow.setAlpha(35)
    r1.setColorAt(0, glow)
    glow.setAlpha(0)
    r1.setColorAt(1, glow)
    p.fillRect(0, 0, width, height, r1)

    # Glow derecho más sutil
    r2 = QRadialGradient(width * 0.85, height * 0.7, height * 0.5)
    glow2 = QColor(t["accent"])
    glow2.setAlpha(50)
    r2.setColorAt(0, glow2)
    glow2.setAlpha(0)
    r2.setColorAt(1, glow2)
    p.fillRect(0, 0, width, height, r2)

    # Líneas diagonales muy sutiles
    pen = QPen(QColor(t["lines"]))
    pen.setWidth(1)
    c = QColor(t["lines"])
    c.setAlpha(18)
    pen.setColor(c)
    p.setPen(pen)
    for x in range(-height, width + height, 120):
        p.drawLine(x, 0, x + height, height)

    # Viñeta en los 4 bordes
    vignette_size = int(height * 0.45)
    dark = QColor(0, 0, 0, 200)
    clear = QColor(0, 0, 0, 0)

    # Top
    gt = QLinearGradient(0, 0, 0, vignette_size)
    gt.setColorAt(0, dark); gt.setColorAt(1, clear)
    p.fillRect(0, 0, width, vignette_size, gt)

    # Bottom
    gb = QLinearGradient(0, height - vignette_size, 0, height)
    gb.setColorAt(0, clear); gb.setColorAt(1, dark)
    p.fillRect(0, height - vignette_size, width, vignette_size, gb)

    # Left
    gl = QLinearGradient(0, 0, vignette_size, 0)
    gl.setColorAt(0, dark); gl.setColorAt(1, clear)
    p.fillRect(0, 0, vignette_size, height, gl)

    # Right
    gr = QLinearGradient(width - vignette_size, 0, width, 0)
    gr.setColorAt(0, clear); gr.setColorAt(1, dark)
    p.fillRect(width - vignette_size, 0, vignette_size, height, gr)

    p.end()
    _cache[key] = px
    return px