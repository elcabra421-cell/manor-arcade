"""
theme_background.py
Fondo visual dinámico por tema: gradiente base + luces ambientales animadas
+ patrones decorativos únicos por tema.
"""
import math
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import (
    QPainter, QColor, QLinearGradient, QRadialGradient,
    QPen, QBrush, QPainterPath, QFont
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF
from theme_manager import THEME, THEMES


# (x%, y%, radio%, color_hex, velocidad)
THEME_LIGHTS = {
    "gold": [
        (0.10, 0.08, 0.42, "#D4AF37", 0.13),
        (0.88, 0.18, 0.32, "#A07820", 0.09),
        (0.50, 0.92, 0.48, "#C49B20", 0.07),
        (0.72, 0.60, 0.22, "#D4AF37", 0.16),
    ],
    "glass": [
        (0.10, 0.15, 0.40, "#8B9CFF", 0.20),
        (0.90, 0.10, 0.35, "#C792EA", 0.14),
        (0.50, 0.90, 0.45, "#7CDBFF", 0.12),
        (0.75, 0.75, 0.30, "#8B9CFF", 0.18),
    ],
    "minimal": [
        (0.50, 0.10, 0.30, "#FFFFFF", 0.05),
        (0.85, 0.85, 0.35, "#FFFFFF", 0.04),
    ],
    "sunset": [
        (0.20, 0.15, 0.45, "#FF8C5A", 0.10),
        (0.80, 0.30, 0.35, "#C792EA", 0.08),
        (0.50, 0.95, 0.50, "#FF6A3D", 0.06),
    ],
    "forest": [
        (0.15, 0.20, 0.40, "#6FD99A", 0.08),
        (0.85, 0.15, 0.30, "#3E8E63", 0.10),
        (0.50, 0.90, 0.45, "#6FD99A", 0.06),
    ],
    "ocean": [
        (0.20, 0.10, 0.40, "#4FC3E8", 0.12),
        (0.85, 0.25, 0.35, "#2E6F8E", 0.09),
        (0.50, 0.90, 0.50, "#4FC3E8", 0.07),
        (0.10, 0.80, 0.25, "#7CDBFF", 0.14),
    ],
    "castle": [
        (0.20, 0.12, 0.45, "#C8A44A", 0.05),
        (0.78, 0.10, 0.38, "#7A5FC0", 0.07),
        (0.50, 0.88, 0.42, "#C8A44A", 0.04),
        (0.08, 0.70, 0.22, "#AA7733", 0.09),
    ],
    "vicecity": [
        (0.10, 0.15, 0.44, "#FF1A8C", 0.12),
        (0.90, 0.10, 0.36, "#CC44FF", 0.09),
        (0.50, 0.80, 0.50, "#FF1A8C", 0.07),
        (0.75, 0.55, 0.28, "#FF1A8C", 0.15),
    ],
    "coaster": [
        (0.20, 0.18, 0.44, "#FFD100", 0.14),
        (0.80, 0.12, 0.36, "#FF4466", 0.11),
        (0.50, 0.10, 0.30, "#00DDFF", 0.09),
        (0.10, 0.75, 0.28, "#FFD100", 0.08),
        (0.88, 0.70, 0.32, "#FF4466", 0.10),
    ],
}


class ThemeBackground(QWidget):
    """
    Widget de fondo a pantalla completa con gradiente + luces animadas.
    Colocar como primer widget (z-order más bajo).
    """

    def __init__(self, parent=None, animate: bool = False):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._t = 0.0
        self._animate = animate

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        if animate:
            self._timer.start(50)

        THEME.theme_changed.connect(lambda _: self.update())

    def _tick(self):
        self._t += 0.02
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        if w < 1 or h < 1:
            return

        key    = THEME.current_key
        colors = THEME.colors

        # ── 1. Gradiente base ──────────────────────────────────────────────────
        base = QLinearGradient(0, 0, 0, h)
        bg   = QColor(colors["bg_main"])
        base.setColorAt(0.0, bg.lighter(120))
        base.setColorAt(1.0, bg)
        painter.fillRect(0, 0, w, h, QBrush(base))

        # ── 2. Luces ambientales ───────────────────────────────────────────────
        lights = THEME_LIGHTS.get(key, [])
        for i, (lx, ly, lr, color_hex, speed) in enumerate(lights):
            phase    = self._t * speed + i * 1.7
            offset_x = math.sin(phase)         * 0.025
            offset_y = math.cos(phase * 0.8)   * 0.025
            pulse    = 0.82 + 0.18 * math.sin(phase * 1.3)

            cx     = (lx + offset_x) * w
            cy     = (ly + offset_y) * h
            radius = lr * max(w, h) * pulse

            grad = QRadialGradient(cx, cy, radius)
            c_in  = QColor(color_hex); c_in.setAlpha(60)
            c_out = QColor(color_hex); c_out.setAlpha(0)
            grad.setColorAt(0.0, c_in)
            grad.setColorAt(1.0, c_out)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(grad))
            painter.drawEllipse(QPointF(cx, cy), radius, radius)

        # ── 3. Patrón decorativo por tema ──────────────────────────────────────
        if key == "gold":
            self._draw_art_deco_gold(painter, w, h)
        elif key == "glass":
            self._draw_glass_panels(painter, w, h)
        elif key == "sunset":
            self._draw_sunset_horizon(painter, w, h)
        elif key == "forest":
            self._draw_forest_silhouette(painter, w, h)
        elif key == "ocean":
            self._draw_ocean_waves(painter, w, h)
        elif key == "minimal":
            self._draw_minimal_geometry(painter, w, h)
        elif key == "castle":
            self._draw_castle_medieval(painter, w, h)
        elif key == "vicecity":
            self._draw_vicecity_retrowave(painter, w, h)
        elif key == "coaster":
            self._draw_coaster_park(painter, w, h)

        painter.end()

    # ── Art Deco Gold — ciudad dorada en el horizonte ────────────────────────

    def _draw_art_deco_gold(self, p: QPainter, w: int, h: int):
        horizon_y = int(h * 0.66)

        # --- Grid art deco muy sutil ---
        p.setPen(QPen(QColor(212, 175, 55, 6), 1))
        step_x = max(1, w // 24)
        step_y = max(1, h // 18)
        for x in range(0, w, step_x):
            p.drawLine(x, 0, x, horizon_y)
        for y in range(0, h, step_y):
            p.drawLine(0, y, w, y)

        # --- Ornamentos de esquina ---
        self._draw_corner_ornament(p, w, h, corner="tl")
        self._draw_corner_ornament(p, w, h, corner="br")

        # --- Líneas diagonales esquinas ---
        p.setPen(QPen(QColor(212, 175, 55, 18), 1))
        span = min(w, h) // 3
        for i in range(6):
            off = i * (span // 5)
            p.drawLine(w - off, 0, w, off)
            p.drawLine(0, h - off, off, h)

        # ── Ciudad dorada ─────────────────────────────────────────────────────

        # Halo dorado en el horizonte (contaminación lumínica)
        city_glow = QRadialGradient(w * 0.50, horizon_y, w * 0.75)
        cg1 = QColor(212, 175, 55, 35)
        cg2 = QColor(212, 175, 55, 0)
        city_glow.setColorAt(0.0, cg1)
        city_glow.setColorAt(1.0, cg2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(city_glow))
        p.drawRect(0, int(horizon_y * 0.50), w, int(h * 0.55))

        # Edificios traseros — lejanos, pequeños
        BACK = [
            (0.01, 50, 16), (0.04, 38, 12), (0.07, 62, 18), (0.10, 32, 11),
            (0.13, 70, 20), (0.16, 42, 14), (0.19, 55, 17), (0.22, 28, 10),
            (0.25, 65, 19), (0.28, 40, 13), (0.31, 78, 22), (0.34, 35, 11),
            (0.37, 60, 18), (0.40, 48, 15), (0.43, 72, 21), (0.46, 33, 11),
            (0.49, 82, 24), (0.52, 44, 14), (0.55, 58, 17), (0.58, 46, 15),
            (0.61, 68, 20), (0.64, 34, 11), (0.67, 75, 22), (0.70, 50, 15),
            (0.73, 61, 18), (0.76, 38, 13), (0.79, 80, 23), (0.82, 43, 14),
            (0.85, 56, 17), (0.88, 31, 10), (0.91, 66, 19), (0.94, 40, 13),
            (0.97, 53, 16), (0.99, 36, 12),
        ]
        p.setPen(Qt.PenStyle.NoPen)
        for bx, bh_px, bw_px in BACK:
            rx = int(bx * w)
            ry = horizon_y - bh_px
            p.setBrush(QBrush(QColor(14, 10, 2, 225)))
            p.drawRect(rx, ry, bw_px, bh_px + int(h * 0.34))
            # Ventanitas doradas tenues (1×2 px)
            for col in range(rx + 2, rx + bw_px - 2, 5):
                for row in range(ry + 3, ry + bh_px - 3, 6):
                    sv = (col * 11 + row * 7) % 100
                    if sv < 45:
                        a = 28 + sv % 20
                        p.setBrush(QBrush(QColor(212, 175, 55, a)))
                        p.drawRect(col, row, 2, 2)

        # Edificios primer plano — ciudad principal dorada
        FRONT = [
            (0.00, 88, 26), (0.03, 68, 21), (0.06, 108, 30), (0.10, 58, 19),
            (0.13, 128, 34), (0.17, 72, 23), (0.21, 92, 28), (0.25, 52, 17),
            (0.28, 112, 32), (0.32, 78, 25), (0.36, 142, 38), (0.41, 62, 20),
            (0.45, 102, 30), (0.49, 82, 26), (0.53, 132, 36), (0.58, 58, 19),
            (0.62, 148, 40), (0.67, 75, 24), (0.71, 98, 29), (0.75, 68, 21),
            (0.79, 122, 34), (0.83, 53, 17), (0.87, 108, 30), (0.91, 78, 25),
            (0.94, 92, 28), (0.97, 63, 20),
        ]
        for bx, bh_px, bw_px in FRONT:
            rx = int(bx * w)
            ry = horizon_y - bh_px
            p.setBrush(QBrush(QColor(10, 7, 0, 252)))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(rx, ry, bw_px, bh_px + int(h * 0.34))

            # Borde superior dorado sutil
            p.setPen(QPen(QColor(212, 175, 55, 40), 1))
            p.drawLine(rx, ry, rx + bw_px, ry)
            p.setPen(Qt.PenStyle.NoPen)

            # Antena/aguja en edificios altos con luz roja
            if bh_px >= 115:
                sx = rx + bw_px // 2
                p.setPen(QPen(QColor(212, 175, 55, 55), 1))
                p.drawLine(sx, ry, sx, ry - 14)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(255, 80, 60, 120)))
                p.drawEllipse(QPointF(sx, ry - 15), 2, 2)

            # Ventanas doradas (3×4 px)
            for col in range(rx + 4, rx + bw_px - 4, 8):
                for row in range(ry + 5, ry + bh_px - 5, 10):
                    sv = (col * 13 + row * 9) % 100
                    if sv < 50:
                        a = 50 + sv % 40
                        if sv % 6 == 0:
                            wc = QColor(255, 220, 120, a)   # dorado brillante
                        elif sv % 4 == 0:
                            wc = QColor(255, 255, 200, a)   # blanco cálido
                        else:
                            wc = QColor(212, 160, 40, a)    # dorado oscuro
                        p.setBrush(QBrush(wc))
                        p.drawRect(col, row, 3, 4)

        # Suelo oscuro debajo del horizonte
        ground = QLinearGradient(0, horizon_y, 0, h)
        ground.setColorAt(0.0, QColor(8, 5, 0, 215))
        ground.setColorAt(1.0, QColor(4, 3, 0, 255))
        p.setBrush(QBrush(ground))
        p.drawRect(0, horizon_y, w, h - horizon_y)

        # Línea de horizonte dorada
        p.setPen(QPen(QColor(212, 175, 55, 50), 1))
        p.drawLine(0, horizon_y, w, horizon_y)
        p.setPen(Qt.PenStyle.NoPen)

    def _draw_corner_ornament(self, p: QPainter, w: int, h: int, corner: str):
        """Ornamento art deco en una esquina."""
        size = 80
        pen = QPen(QColor(212, 175, 55, 28))
        pen.setWidth(1)
        p.setPen(pen)

        if corner == "tl":
            ox, oy = 20, 20
            # L shape exterior
            p.drawLine(ox, oy, ox + size, oy)
            p.drawLine(ox, oy, ox, oy + size)
            # Inner echo
            p.setPen(QPen(QColor(212, 175, 55, 16)))
            p.drawLine(ox + 8, oy + 8, ox + size - 20, oy + 8)
            p.drawLine(ox + 8, oy + 8, ox + 8, oy + size - 20)
            # Diamond tip
            p.setPen(QPen(QColor(212, 175, 55, 35)))
            diamond = QPainterPath()
            diamond.moveTo(ox + 4, oy)
            diamond.lineTo(ox + 8, oy + 4)
            diamond.lineTo(ox + 4, oy + 8)
            diamond.lineTo(ox, oy + 4)
            diamond.closeSubpath()
            p.fillPath(diamond, QBrush(QColor(212, 175, 55, 22)))
        else:  # br
            ox, oy = w - 20 - size, h - 20 - size
            p.drawLine(ox + size, oy + size, ox, oy + size)
            p.drawLine(ox + size, oy + size, ox + size, oy)
            p.setPen(QPen(QColor(212, 175, 55, 16)))
            p.drawLine(ox + size - 8, oy + size - 8, ox + 20, oy + size - 8)
            p.drawLine(ox + size - 8, oy + size - 8, ox + size - 8, oy + 20)

    # ── Glass — ciudad lejana de noche en el horizonte ───────────────────────

    def _draw_glass_panels(self, p: QPainter, w: int, h: int):
        p.setPen(Qt.PenStyle.NoPen)

        # Horizonte: la ciudad ocupa el tercio inferior de la pantalla
        horizon_y = int(h * 0.68)

        # Halo de luz de ciudad sobre el horizonte (contaminación lumínica)
        city_glow = QRadialGradient(w * 0.50, horizon_y, w * 0.80)
        cg1 = QColor(80, 100, 200, 38)
        cg2 = QColor(40, 60, 140, 0)
        city_glow.setColorAt(0.0, cg1)
        city_glow.setColorAt(1.0, cg2)
        p.setBrush(QBrush(city_glow))
        p.drawRect(0, int(horizon_y * 0.55), w, int(h * 0.50))

        # Estrellas en el cielo
        import random
        rng = random.Random(42)
        for _ in range(90):
            sx = rng.randint(0, w)
            sy = rng.randint(0, int(horizon_y * 0.85))
            sa = rng.randint(35, 110)
            p.setBrush(QBrush(QColor(200, 215, 255, sa)))
            p.drawEllipse(QPointF(sx, sy), 0.8, 0.8)

        # ── Edificios capa trasera — muy lejos, muy pequeños ─────────────────
        # (x%, altura_px_desde_horizonte, ancho_px)
        BACK = [
            (0.01, 55, 18), (0.04, 40, 14), (0.07, 65, 20), (0.10, 35, 12),
            (0.13, 72, 22), (0.16, 45, 16), (0.19, 58, 18), (0.22, 30, 10),
            (0.25, 68, 20), (0.28, 42, 14), (0.31, 80, 24), (0.34, 38, 12),
            (0.37, 62, 18), (0.40, 50, 16), (0.43, 75, 22), (0.46, 35, 12),
            (0.49, 85, 26), (0.52, 44, 14), (0.55, 60, 18), (0.58, 48, 16),
            (0.61, 70, 20), (0.64, 36, 12), (0.67, 78, 24), (0.70, 52, 16),
            (0.73, 63, 18), (0.76, 40, 14), (0.79, 82, 25), (0.82, 45, 15),
            (0.85, 58, 18), (0.88, 33, 11), (0.91, 68, 20), (0.94, 42, 14),
            (0.97, 55, 17), (0.99, 38, 13),
        ]
        for bx, bh_px, bw_px in BACK:
            rx = int(bx * w)
            ry = horizon_y - bh_px
            p.setBrush(QBrush(QColor(12, 14, 32, 230)))
            p.drawRect(rx, ry, bw_px, bh_px + int(h * 0.32))
            # Ventanitas (1×2 px)
            for col in range(rx + 2, rx + bw_px - 2, 5):
                for row in range(ry + 3, ry + bh_px - 3, 6):
                    sv = (col * 11 + row * 7) % 100
                    if sv < 50:
                        wc = QColor(200, 220, 255, 40 + sv % 25) if sv % 4 != 0 \
                             else QColor(255, 240, 170, 40 + sv % 25)
                        p.setBrush(QBrush(wc))
                        p.drawRect(col, row, 2, 2)

        # ── Edificios capa delantera — ciudad principal ───────────────────────
        FRONT = [
            (0.00, 90, 28), (0.03, 70, 22), (0.06, 110, 32), (0.10, 60, 20),
            (0.13, 130, 36), (0.17, 75, 24), (0.21, 95, 30), (0.25, 55, 18),
            (0.28, 115, 34), (0.32, 80, 26), (0.36, 145, 40), (0.41, 65, 22),
            (0.45, 105, 32), (0.49, 85, 28), (0.53, 135, 38), (0.58, 60, 20),
            (0.62, 150, 42), (0.67, 78, 25), (0.71, 100, 30), (0.75, 70, 22),
            (0.79, 125, 36), (0.83, 55, 18), (0.87, 110, 32), (0.91, 80, 26),
            (0.94, 95, 30), (0.97, 65, 21),
        ]
        for bx, bh_px, bw_px in FRONT:
            rx = int(bx * w)
            ry = horizon_y - bh_px
            p.setBrush(QBrush(QColor(8, 9, 22, 255)))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(rx, ry, bw_px, bh_px + int(h * 0.32))

            # Borde superior con tinte índigo
            p.setPen(QPen(QColor(139, 156, 255, 35), 1))
            p.drawLine(rx, ry, rx + bw_px, ry)
            p.setPen(Qt.PenStyle.NoPen)

            # Antena en edificios más altos
            if bh_px >= 120:
                sx = rx + bw_px // 2
                p.setPen(QPen(QColor(139, 156, 255, 50), 1))
                p.drawLine(sx, ry, sx, ry - 12)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(QColor(255, 100, 100, 110)))
                p.drawEllipse(QPointF(sx, ry - 13), 2, 2)

            # Ventanas (3×4 px)
            for col in range(rx + 4, rx + bw_px - 4, 8):
                for row in range(ry + 5, ry + bh_px - 5, 10):
                    sv = (col * 13 + row * 9) % 100
                    if sv < 52:
                        a = 55 + sv % 35
                        wc = QColor(200, 220, 255, a) if sv % 5 != 0 \
                             else QColor(255, 245, 180, a)
                        p.setBrush(QBrush(wc))
                        p.drawRect(col, row, 3, 4)

        # Franja de suelo oscuro debajo del horizonte
        ground = QLinearGradient(0, horizon_y, 0, h)
        ground.setColorAt(0.0, QColor(6, 7, 18, 220))
        ground.setColorAt(1.0, QColor(4, 5, 14, 255))
        p.setBrush(QBrush(ground))
        p.drawRect(0, horizon_y, w, h - horizon_y)

        # Línea de horizonte brillante
        p.setPen(QPen(QColor(139, 156, 255, 45), 1))
        p.drawLine(0, horizon_y, w, horizon_y)
        p.setPen(Qt.PenStyle.NoPen)

    # ── Sunset ───────────────────────────────────────────────────────────────

    def _draw_sunset_horizon(self, p: QPainter, w: int, h: int):
        horizon_y = int(h * 0.60)
        p.setPen(Qt.PenStyle.NoPen)

        # ── Cielo degradado multicapa ─────────────────────────────────────────
        sky = QLinearGradient(0, 0, 0, horizon_y)
        sky.setColorAt(0.00, QColor(14, 6, 30))      # violeta oscuro arriba
        sky.setColorAt(0.35, QColor(60, 15, 50))     # magenta oscuro
        sky.setColorAt(0.65, QColor(180, 55, 30))    # naranja quemado
        sky.setColorAt(0.85, QColor(230, 110, 20))   # naranja brillante
        sky.setColorAt(1.00, QColor(255, 160, 30))   # amarillo horizonte
        p.setBrush(QBrush(sky))
        p.drawRect(0, 0, w, horizon_y)

        # ── Sol ───────────────────────────────────────────────────────────────
        sun_cx = w * 0.50
        sun_cy = horizon_y * 1.0
        sun_r  = min(w, h) * 0.085

        # Rayos del sol (degradado radial amplio)
        for radius, alpha in [(sun_r * 4.5, 18), (sun_r * 3.0, 28), (sun_r * 1.8, 40)]:
            sun_halo = QRadialGradient(sun_cx, sun_cy, radius)
            sh1 = QColor(255, 180, 40, alpha)
            sh0 = QColor(255, 140, 20, 0)
            sun_halo.setColorAt(0, sh1); sun_halo.setColorAt(1, sh0)
            p.setBrush(QBrush(sun_halo))
            p.drawEllipse(QPointF(sun_cx, sun_cy), radius, radius)

        # Disco solar (solo mitad superior visible)
        sun_path = QPainterPath()
        sun_path.addEllipse(QPointF(sun_cx, sun_cy), sun_r, sun_r)
        clip_sky = QPainterPath()
        clip_sky.addRect(0, 0, w, horizon_y)
        sun_fill = QLinearGradient(0, sun_cy - sun_r, 0, sun_cy)
        sun_fill.setColorAt(0, QColor(255, 230, 120, 220))
        sun_fill.setColorAt(1, QColor(255, 160, 30, 200))
        p.setBrush(QBrush(sun_fill))
        p.drawPath(sun_path.intersected(clip_sky))

        # Líneas de rayas sobre el sol (efecto retro)
        for i in range(5):
            frac = (i + 1) / 6
            sy2 = sun_cy - sun_r + frac * sun_r * 2
            if sy2 < horizon_y:
                half = math.sqrt(max(0, sun_r ** 2 - (sy2 - sun_cy) ** 2))
                stripe = QColor(26, 14, 31, int(60 + frac * 80))
                p.setPen(QPen(stripe, max(1, int(3 * (1 - frac)))))
                p.drawLine(int(sun_cx - half), int(sy2), int(sun_cx + half), int(sy2))
        p.setPen(Qt.PenStyle.NoPen)

        # ── Nubes silueta ─────────────────────────────────────────────────────
        CLOUDS = [
            (0.10, 0.18, 0.18, 0.06), (0.35, 0.10, 0.22, 0.07),
            (0.62, 0.15, 0.20, 0.06), (0.82, 0.08, 0.16, 0.05),
        ]
        for cx3, cy3, cw, ch3 in CLOUDS:
            cloud_c = QColor(200, 80, 30, 35)
            p.setBrush(QBrush(cloud_c))
            bx = int(cx3 * w); by = int(cy3 * horizon_y)
            bw = int(cw * w);  bh = int(ch3 * horizon_y)
            p.drawEllipse(bx, by, bw, bh)
            p.drawEllipse(bx + bw // 4, by - bh // 3, int(bw * 0.7), int(bh * 1.1))
            p.drawEllipse(bx + int(bw * 0.55), by, int(bw * 0.6), bh)

        # ── Reflejo del sol en el agua ────────────────────────────────────────
        water = QLinearGradient(0, horizon_y, 0, h)
        water.setColorAt(0.0, QColor(180, 70, 20, 200))
        water.setColorAt(0.3, QColor(80, 25, 10, 210))
        water.setColorAt(1.0, QColor(20, 8, 5, 240))
        p.setBrush(QBrush(water))
        p.drawRect(0, horizon_y, w, h - horizon_y)

        # Columna reflejo del sol en el agua
        refl_path = QPainterPath()
        refl_path.moveTo(sun_cx, horizon_y)
        refl_path.lineTo(sun_cx - w * 0.10, h)
        refl_path.lineTo(sun_cx + w * 0.10, h)
        refl_path.closeSubpath()
        refl_grad = QLinearGradient(0, horizon_y, 0, h)
        rg1 = QColor(255, 160, 30, 70)
        rg2 = QColor(255, 120, 10, 0)
        refl_grad.setColorAt(0, rg1); refl_grad.setColorAt(1, rg2)
        p.setBrush(QBrush(refl_grad))
        p.drawPath(refl_path)

        # Ondas de reflexión animadas
        for i in range(6):
            wy2 = horizon_y + int((i + 1) * (h - horizon_y) / 7)
            phase = self._t * 0.5 + i * 0.6
            alpha = int(30 - i * 3)
            wave_c = QColor(255, 150, 40, max(0, alpha))
            p.setPen(QPen(wave_c, 1))
            wp = QPainterPath()
            segs = 10
            for s in range(segs + 1):
                wx3 = s * w / segs
                wy3 = wy2 + 3 * math.sin(phase + s * 1.2)
                if s == 0: wp.moveTo(wx3, wy3)
                else: wp.lineTo(wx3, wy3)
            p.drawPath(wp)
        p.setPen(Qt.PenStyle.NoPen)

        # ── Silueta de palmeras ───────────────────────────────────────────────
        def _palm(px, py, ph, flip=False):
            trunk_w = max(2, int(ph * 0.06))
            # Tronco curvo
            tc = QColor(15, 8, 3, 180)
            p.setBrush(QBrush(tc)); p.setPen(Qt.PenStyle.NoPen)
            lean = int(ph * 0.12) * (-1 if flip else 1)
            trunk = QPainterPath()
            trunk.moveTo(px - trunk_w, py)
            trunk.quadTo(QPointF(px + lean // 2, py - ph // 2),
                         QPointF(px + lean, py - ph))
            trunk.lineTo(px + lean + trunk_w, py - ph)
            trunk.quadTo(QPointF(px + lean // 2 + trunk_w, py - ph // 2),
                         QPointF(px + trunk_w, py))
            trunk.closeSubpath()
            p.drawPath(trunk)
            # Hojas (3 frondas)
            top_x = px + lean; top_y = py - ph
            leaf_c = QColor(10, 20, 5, 160)
            p.setBrush(QBrush(leaf_c))
            for ang_off, length in [(-0.4, ph * 0.45), (0.2, ph * 0.40), (0.8, ph * 0.38),
                                     (-1.0, ph * 0.35), (1.4, ph * 0.32)]:
                base_ang = -math.pi / 2 + ang_off
                lx2 = top_x + math.cos(base_ang) * length
                ly2 = top_y + math.sin(base_ang) * length
                leaf = QPainterPath()
                leaf.moveTo(top_x, top_y)
                mid_x = (top_x + lx2) / 2 + math.cos(base_ang + math.pi/2) * length * 0.12
                mid_y = (top_y + ly2) / 2 + math.sin(base_ang + math.pi/2) * length * 0.12
                leaf.quadTo(QPointF(mid_x, mid_y), QPointF(lx2, ly2))
                p.setPen(QPen(leaf_c, max(1, int(length * 0.06))))
                p.drawPath(leaf)
            p.setPen(Qt.PenStyle.NoPen)

        palm_h = int(h * 0.28)
        _palm(int(w * 0.06), horizon_y, palm_h, flip=False)
        _palm(int(w * 0.11), horizon_y, int(palm_h * 0.85), flip=True)
        _palm(int(w * 0.90), horizon_y, palm_h, flip=True)
        _palm(int(w * 0.95), horizon_y, int(palm_h * 0.78), flip=False)

        # Línea de horizonte
        p.setPen(QPen(QColor(255, 140, 30, 60), 1))
        p.drawLine(0, horizon_y, w, horizon_y)
        p.setPen(Qt.PenStyle.NoPen)

    # ── Forest — bosque de pinos en capas con luna y niebla ──────────────────

    def _draw_forest_silhouette(self, p: QPainter, w: int, h: int):
        p.setPen(Qt.PenStyle.NoPen)

        # Cielo nocturno degradado
        sky = QLinearGradient(0, 0, 0, h * 0.65)
        sky.setColorAt(0.0, QColor(8, 18, 12))
        sky.setColorAt(1.0, QColor(14, 28, 20))
        p.setBrush(QBrush(sky))
        p.drawRect(0, 0, w, int(h * 0.65))

        # Luna
        moon_x, moon_y = w * 0.80, h * 0.14
        moon_r = max(w, h) * 0.04
        moon_glow = QRadialGradient(moon_x, moon_y, moon_r * 3.5)
        mg1 = QColor("#6FD99A"); mg1.setAlpha(30)
        mg0 = QColor("#6FD99A"); mg0.setAlpha(0)
        moon_glow.setColorAt(0, mg1); moon_glow.setColorAt(1, mg0)
        p.setBrush(QBrush(moon_glow))
        p.drawEllipse(QPointF(moon_x, moon_y), moon_r * 3.5, moon_r * 3.5)
        p.setBrush(QBrush(QColor(220, 255, 235, 210)))
        p.drawEllipse(QPointF(moon_x, moon_y), moon_r, moon_r)

        # Estrellas
        import random
        rng = random.Random(77)
        for _ in range(60):
            sx = rng.randint(0, w)
            sy = rng.randint(0, int(h * 0.50))
            sa = rng.randint(30, 100)
            p.setBrush(QBrush(QColor(200, 255, 220, sa)))
            p.drawEllipse(QPointF(sx, sy), 0.8, 0.8)

        def _pine_tree(painter, tx, base_y, tree_h, color, alpha):
            """Dibuja un árbol de pino con múltiples triángulos escalonados."""
            c = QColor(color); c.setAlpha(alpha)
            painter.setBrush(QBrush(c))
            painter.setPen(Qt.PenStyle.NoPen)
            levels = 4
            trunk_w = max(2, int(tree_h * 0.06))
            trunk_h = int(tree_h * 0.18)
            # Tronco
            tc = QColor(color); tc.setAlpha(max(0, alpha - 40))
            painter.setBrush(QBrush(tc))
            painter.drawRect(tx - trunk_w // 2, base_y - trunk_h, trunk_w, trunk_h)
            painter.setBrush(QBrush(c))
            # Triángulos de copa (de abajo hacia arriba)
            for lv in range(levels):
                frac = lv / levels
                lv_y  = base_y - trunk_h - int(tree_h * 0.55 * frac)
                lv_w  = int(tree_h * (0.55 - frac * 0.30))
                lv_h  = int(tree_h * (0.45 - frac * 0.05))
                tri = QPainterPath()
                tri.moveTo(tx, lv_y - lv_h)
                tri.lineTo(tx - lv_w, lv_y)
                tri.lineTo(tx + lv_w, lv_y)
                tri.closeSubpath()
                painter.drawPath(tri)

        # Capa 1 — árboles lejanos (más claros, más pequeños)
        layer1 = [
            (0.03, 0.72, 0.12), (0.09, 0.70, 0.14), (0.15, 0.73, 0.11),
            (0.21, 0.69, 0.15), (0.27, 0.72, 0.13), (0.33, 0.68, 0.16),
            (0.39, 0.71, 0.12), (0.45, 0.74, 0.10), (0.51, 0.69, 0.15),
            (0.57, 0.72, 0.13), (0.63, 0.70, 0.14), (0.69, 0.73, 0.11),
            (0.75, 0.68, 0.16), (0.81, 0.71, 0.12), (0.87, 0.70, 0.14),
            (0.93, 0.73, 0.11), (0.97, 0.69, 0.15),
        ]
        for fx, fy, fh in layer1:
            _pine_tree(p, int(fx * w), int(fy * h), int(fh * h), "#1A3D24", 130)

        # Capa 2 — árboles medios
        layer2 = [
            (0.01, 0.80, 0.17), (0.07, 0.77, 0.20), (0.13, 0.81, 0.16),
            (0.19, 0.76, 0.21), (0.25, 0.79, 0.18), (0.31, 0.75, 0.22),
            (0.37, 0.80, 0.17), (0.43, 0.77, 0.20), (0.49, 0.82, 0.15),
            (0.55, 0.76, 0.21), (0.61, 0.79, 0.18), (0.67, 0.78, 0.19),
            (0.73, 0.75, 0.22), (0.79, 0.80, 0.17), (0.85, 0.77, 0.20),
            (0.91, 0.81, 0.16), (0.96, 0.76, 0.21),
        ]
        for fx, fy, fh in layer2:
            _pine_tree(p, int(fx * w), int(fy * h), int(fh * h), "#143020", 175)

        # Niebla baja entre capas
        mist = QLinearGradient(0, int(h * 0.72), 0, int(h * 0.85))
        m1 = QColor(20, 60, 35, 0); m2 = QColor(30, 70, 45, 50); m3 = QColor(20, 60, 35, 0)
        mist.setColorAt(0, m1); mist.setColorAt(0.5, m2); mist.setColorAt(1, m3)
        p.setBrush(QBrush(mist))
        p.drawRect(0, int(h * 0.72), w, int(h * 0.13))

        # Capa 3 — árboles primer plano (más oscuros, más grandes)
        layer3 = [
            (0.00, 0.92, 0.22), (0.06, 0.88, 0.26), (0.12, 0.93, 0.21),
            (0.18, 0.87, 0.27), (0.24, 0.91, 0.23), (0.30, 0.86, 0.28),
            (0.36, 0.92, 0.22), (0.42, 0.89, 0.25), (0.48, 0.94, 0.20),
            (0.54, 0.87, 0.27), (0.60, 0.91, 0.23), (0.66, 0.89, 0.25),
            (0.72, 0.86, 0.28), (0.78, 0.92, 0.22), (0.84, 0.88, 0.26),
            (0.90, 0.93, 0.21), (0.96, 0.87, 0.27),
        ]
        for fx, fy, fh in layer3:
            _pine_tree(p, int(fx * w), int(fy * h), int(fh * h), "#0C1F12", 220)

    # ── Ocean — mar abierto con horizonte, reflejo y olas ────────────────────

    def _draw_ocean_waves(self, p: QPainter, w: int, h: int):
        horizon_y = int(h * 0.48)
        p.setPen(Qt.PenStyle.NoPen)

        # Cielo degradado
        sky = QLinearGradient(0, 0, 0, horizon_y)
        sky.setColorAt(0.0, QColor(5, 15, 30))
        sky.setColorAt(0.7, QColor(8, 25, 52))
        sky.setColorAt(1.0, QColor(12, 40, 70))
        p.setBrush(QBrush(sky))
        p.drawRect(0, 0, w, horizon_y)

        # Luna y halo
        moon_x, moon_y = w * 0.72, h * 0.12
        moon_r = max(w, h) * 0.035
        moon_halo = QRadialGradient(moon_x, moon_y, moon_r * 5)
        mh1 = QColor("#4FC3E8"); mh1.setAlpha(25)
        mh0 = QColor("#4FC3E8"); mh0.setAlpha(0)
        moon_halo.setColorAt(0, mh1); moon_halo.setColorAt(1, mh0)
        p.setBrush(QBrush(moon_halo))
        p.drawEllipse(QPointF(moon_x, moon_y), moon_r * 5, moon_r * 5)
        p.setBrush(QBrush(QColor(210, 240, 255, 220)))
        p.drawEllipse(QPointF(moon_x, moon_y), moon_r, moon_r)

        # Estrellas
        import random
        rng = random.Random(13)
        for _ in range(70):
            sx = rng.randint(0, w)
            sy = rng.randint(0, int(horizon_y * 0.80))
            sa = rng.randint(40, 120)
            p.setBrush(QBrush(QColor(200, 230, 255, sa)))
            p.drawEllipse(QPointF(sx, sy), 0.9, 0.9)

        # Agua — gradiente profundo
        sea = QLinearGradient(0, horizon_y, 0, h)
        sea.setColorAt(0.0, QColor(10, 40, 80))
        sea.setColorAt(0.4, QColor(5, 25, 55))
        sea.setColorAt(1.0, QColor(3, 12, 30))
        p.setBrush(QBrush(sea))
        p.drawRect(0, horizon_y, w, h - horizon_y)

        # Reflejo de la luna en el agua (columna brillante)
        refl_x = moon_x
        refl_grad = QLinearGradient(refl_x - w * 0.06, horizon_y, refl_x + w * 0.06, horizon_y)
        rg1 = QColor(79, 195, 232, 0)
        rg2 = QColor(79, 195, 232, 50)
        refl_grad.setColorAt(0, rg1); refl_grad.setColorAt(0.5, rg2); refl_grad.setColorAt(1, rg1)
        refl_v = QLinearGradient(refl_x, horizon_y, refl_x, h)
        rv1 = QColor(79, 195, 232, 45)
        rv2 = QColor(79, 195, 232, 0)
        refl_v.setColorAt(0, rv1); refl_v.setColorAt(0.7, rv2)
        p.setBrush(QBrush(refl_v))
        shimmer_w = int(w * 0.12)
        refl_path = QPainterPath()
        refl_path.moveTo(refl_x, horizon_y)
        refl_path.lineTo(refl_x - shimmer_w * 0.3, horizon_y)
        refl_path.lineTo(refl_x - shimmer_w, h)
        refl_path.lineTo(refl_x + shimmer_w, h)
        refl_path.lineTo(refl_x + shimmer_w * 0.3, horizon_y)
        refl_path.closeSubpath()
        p.drawPath(refl_path)

        # Olas — múltiples capas animadas
        wave_layers = [
            (0.55, 8,  1.4, QColor(30, 80, 140, 60),  QColor(50, 120, 180, 25)),
            (0.63, 10, 1.0, QColor(25, 65, 120, 80),  QColor(45, 105, 165, 35)),
            (0.72, 12, 0.7, QColor(20, 55, 100, 100), QColor(35, 90, 150, 45)),
            (0.81, 14, 0.5, QColor(15, 45, 85, 120),  QColor(25, 75, 130, 55)),
            (0.90, 16, 0.3, QColor(10, 35, 70, 140),  QColor(18, 60, 110, 65)),
        ]
        for wy_pct, amp, speed, fill_c, crest_c in wave_layers:
            base_y = int(wy_pct * h)
            phase  = self._t * speed

            # Construir forma de ola
            wave_path = QPainterPath()
            wave_path.moveTo(0, h)
            wave_path.lineTo(0, base_y)
            segs = 20
            for s in range(segs + 1):
                wx = s * w / segs
                wy2 = base_y + amp * math.sin(phase + s * 6.28 / 8)
                if s == 0:
                    wave_path.moveTo(0, h)
                    wave_path.lineTo(0, wy2)
                else:
                    prev_x = (s - 1) * w / segs
                    prev_y = base_y + amp * math.sin(phase + (s - 1) * 6.28 / 8)
                    mid_x  = (prev_x + wx) / 2
                    wave_path.quadTo(QPointF(prev_x + (wx - prev_x) * 0.5, prev_y),
                                     QPointF(wx, wy2))
            wave_path.lineTo(w, h)
            wave_path.closeSubpath()
            p.setBrush(QBrush(fill_c))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(wave_path)

            # Cresta de la ola (línea brillante)
            p.setPen(QPen(crest_c, 1))
            crest = QPainterPath()
            crest.moveTo(0, base_y + amp * math.sin(phase))
            for s in range(1, segs + 1):
                wx  = s * w / segs
                wy2 = base_y + amp * math.sin(phase + s * 6.28 / 8)
                prev_x = (s - 1) * w / segs
                prev_y = base_y + amp * math.sin(phase + (s - 1) * 6.28 / 8)
                crest.quadTo(QPointF(prev_x + (wx - prev_x) * 0.5, prev_y),
                             QPointF(wx, wy2))
            p.drawPath(crest)

        # Línea de horizonte brillante
        hl_grad = QLinearGradient(0, horizon_y - 1, 0, horizon_y + 3)
        hl1 = QColor("#4FC3E8"); hl1.setAlpha(70)
        hl0 = QColor("#4FC3E8"); hl0.setAlpha(0)
        hl_grad.setColorAt(0, hl0); hl_grad.setColorAt(0.4, hl1); hl_grad.setColorAt(1, hl0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(hl_grad))
        p.drawRect(0, horizon_y - 1, w, 4)

    # ── Minimal Geometry ──────────────────────────────────────────────────────

    def _draw_minimal_geometry(self, p: QPainter, w: int, h: int):
        p.setPen(Qt.PenStyle.NoPen)
        # Círculos concéntricos sutiles centrados
        cx, cy = w * 0.78, h * 0.22
        for i in range(6):
            r = (i + 1) * max(w, h) * 0.08
            c = QColor(255, 255, 255, max(2, 8 - i))
            p.setPen(QPen(c, 1))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), r, r)

        cx2, cy2 = w * 0.18, h * 0.80
        for i in range(5):
            r = (i + 1) * max(w, h) * 0.07
            c = QColor(255, 255, 255, max(2, 6 - i))
            p.setPen(QPen(c, 1))
            p.drawEllipse(QPointF(cx2, cy2), r, r)

        # Línea diagonal muy sutil
        p.setPen(QPen(QColor(255, 255, 255, 6), 1))
        p.drawLine(int(w * 0.05), int(h * 0.05), int(w * 0.95), int(h * 0.95))
        p.drawLine(int(w * 0.95), int(h * 0.05), int(w * 0.05), int(h * 0.95))

    # ── Light — círculos suaves sobre blanco ──────────────────────────────────

    def _draw_castle_medieval(self, p: QPainter, w: int, h: int):
        """Castillo medieval de noche — silueta lejana con luna brillante."""
        import random
        rng = random.Random(13)
        p.setPen(Qt.PenStyle.NoPen)

        gy = int(h * 0.82)   # suelo más abajo = castillo se ve más lejos

        # ── Cielo nocturno ────────────────────────────────────────────────────
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0.00, QColor(2,   1,   8))
        sky.setColorAt(0.40, QColor(5,   3,  16))
        sky.setColorAt(0.75, QColor(10,  6,  26))
        sky.setColorAt(1.00, QColor(5,   3,  12))
        p.setBrush(QBrush(sky)); p.drawRect(0, 0, w, h)

        # ── Luna brillante con halo espectacular ──────────────────────────────
        mx = w * 0.68; my = h * 0.16; mr = min(w, h) * 0.095
        # Capas de halo exterior → interior (de más grande a más pequeño)
        for hr3, ha3, hcol in [
            (mr*6.0, 8,  (160, 175, 255)),
            (mr*4.0, 18, (180, 195, 255)),
            (mr*2.5, 35, (200, 215, 255)),
            (mr*1.6, 55, (225, 232, 255)),
        ]:
            mg = QRadialGradient(mx, my, hr3)
            mc1 = QColor(*hcol); mc1.setAlpha(ha3)
            mc0 = QColor(*hcol); mc0.setAlpha(0)
            mg.setColorAt(0, mc1); mg.setColorAt(1, mc0)
            p.setBrush(QBrush(mg)); p.drawEllipse(QPointF(mx, my), hr3, hr3)
        # Disco de la luna — blanco brillante con gradiente radial
        moon_g = QRadialGradient(mx - mr*0.28, my - mr*0.28, mr*1.15)
        moon_g.setColorAt(0.00, QColor(255, 255, 248))
        moon_g.setColorAt(0.45, QColor(238, 242, 228))
        moon_g.setColorAt(0.80, QColor(200, 208, 190))
        moon_g.setColorAt(1.00, QColor(160, 170, 152))
        p.setBrush(QBrush(moon_g)); p.drawEllipse(QPointF(mx, my), mr, mr)
        # Brillo central (destello blanco puro)
        core_g = QRadialGradient(mx - mr*0.2, my - mr*0.2, mr*0.55)
        core_g.setColorAt(0.0, QColor(255, 255, 255, 200))
        core_g.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(core_g)); p.drawEllipse(QPointF(mx, my), mr, mr)
        # Rayo de luz de la luna hacia el suelo (column of moonlight)
        ray_g = QLinearGradient(mx, my + mr, mx, gy)
        ray_g.setColorAt(0.0, QColor(200, 215, 255, 30))
        ray_g.setColorAt(1.0, QColor(200, 215, 255, 0))
        p.setBrush(QBrush(ray_g))
        ray_w = int(w * 0.18)
        p.drawRect(int(mx - ray_w//2), int(my + mr), ray_w, int(gy - my - mr))

        # ── Estrellas ─────────────────────────────────────────────────────────
        for _ in range(110):
            sx = rng.randint(0, w); sy = rng.randint(0, int(gy*0.65))
            sa = rng.randint(30, 120)
            tw  = rng.randint(0, 3)
            p.setBrush(QBrush(QColor(220, 218, 200, sa + int(20*math.sin(self._t*0.06+sx*0.01)))))
            p.drawEllipse(QPointF(sx, sy), 0.6+tw*0.2, 0.6+tw*0.2)

        # ── Castillo ──────────────────────────────────────────────────────────
        STONE  = QColor(16, 12, 26)   # piedra oscura
        STONE2 = QColor(24, 18, 38)   # piedra levemente iluminada por la luna

        def merlons(bx2, btop, bw2, count, mw2=10, mh2=9):
            """Almenas sobre un tramo de muro."""
            p.setBrush(QBrush(STONE))
            gap = bw2 / count
            for mi in range(count):
                p.drawRect(int(bx2 + mi*gap), int(btop - mh2), int(mw2), mh2)

        def window_glow(wx3, wy3, flicker_seed):
            """Ventana con resplandor de antorcha interior."""
            pulse = 0.7 + 0.3*math.sin(self._t*0.18 + flicker_seed)
            wg = QRadialGradient(wx3, wy3, 18*pulse)
            wc1 = QColor(255, 160, 50); wc1.setAlpha(int(90*pulse))
            wc0 = QColor(255, 120, 20); wc0.setAlpha(0)
            wg.setColorAt(0, wc1); wg.setColorAt(1, wc0)
            p.setBrush(QBrush(wg)); p.drawEllipse(QPointF(wx3,wy3), 18*pulse, 18*pulse)
            # Arco de ventana
            wc2 = QColor(255, 170, 60); wc2.setAlpha(int(130*pulse))
            p.setBrush(QBrush(wc2))
            p.drawRect(int(wx3-4), int(wy3-7), 8, 12)
            p.drawEllipse(QPointF(wx3, wy3-7), 4, 4)

        def torch_flame(tx3, ty3, seed):
            """Antorcha con llama animada."""
            flick = math.sin(self._t*0.22 + seed)
            # Palo
            p.setPen(QPen(QColor(100, 70, 30, 120), 2))
            p.drawLine(int(tx3), int(ty3), int(tx3), int(ty3+12))
            p.setPen(Qt.PenStyle.NoPen)
            # Llama
            for fr, fa, fc in [(12+flick*2, 70, QColor(255,80,20)),
                               (8+flick,    100, QColor(255,160,40)),
                               (4,          160, QColor(255,220,80))]:
                fc.setAlpha(int(fa*(0.8+0.2*math.sin(self._t*0.3+seed))))
                p.setBrush(QBrush(fc))
                p.drawEllipse(QPointF(tx3+flick*1.5, ty3-fr*0.5), fr*0.5, fr*0.6)
            # Halo de la antorcha
            tg = QRadialGradient(tx3, ty3, 30)
            tc1 = QColor(255,140,30); tc1.setAlpha(int(45*(0.8+0.2*flick)))
            tc0 = QColor(255,140,30); tc0.setAlpha(0)
            tg.setColorAt(0, tc1); tg.setColorAt(1, tc0)
            p.setBrush(QBrush(tg)); p.drawEllipse(QPointF(tx3, ty3), 30, 30)

        p.setBrush(QBrush(STONE))

        # ── Torres exteriores — más pequeñas (castillo lejano) ────────────────
        ltx = int(w*0.12); ltw = int(w*0.08); lth = int(h*0.20)
        rtx = int(w*0.80); rtw = int(w*0.08); rth = int(h*0.18)
        p.drawRect(ltx, gy-lth, ltw, lth)
        p.drawRect(rtx, gy-rth, rtw, rth)
        merlons(ltx, gy-lth, ltw, 3, mw2=7, mh2=6)
        merlons(rtx, gy-rth, rtw, 3, mw2=7, mh2=6)
        # Tejados cónicos
        for tx5, tw5, th5 in [(ltx, ltw, lth), (rtx, rtw, rth)]:
            cone = QPainterPath()
            cone.moveTo(tx5 + tw5//2, gy - th5 - int(h*0.07))
            cone.lineTo(tx5 - 2, gy - th5 - 4)
            cone.lineTo(tx5 + tw5 + 2, gy - th5 - 4)
            cone.closeSubpath()
            p.setBrush(QBrush(QColor(10, 7, 20))); p.drawPath(cone)
        # Banderas
        for tx5, tw5, th5 in [(ltx, ltw, lth), (rtx, rtw, rth)]:
            pole_x = tx5 + tw5//2
            pole_top = gy - th5 - int(h*0.07) - 2
            p.setPen(QPen(QColor(140, 110, 40, 80), 1))
            p.drawLine(pole_x, pole_top, pole_x, pole_top - int(h*0.04))
            p.setPen(Qt.PenStyle.NoPen)
            flag = QPainterPath()
            flag.moveTo(pole_x, pole_top - int(h*0.04))
            flag.lineTo(pole_x + int(w*0.018), pole_top - int(h*0.025))
            flag.lineTo(pole_x, pole_top - int(h*0.012))
            flag.closeSubpath()
            fc2 = QColor(140, 25, 25); fc2.setAlpha(140)
            p.setBrush(QBrush(fc2)); p.drawPath(flag)

        # ── Murallas laterales ─────────────────────────────────────────────────
        wth = int(h*0.09)
        p.setBrush(QBrush(STONE))
        p.drawRect(ltx+ltw, gy-wth, int(w*0.12), wth)
        merlons(ltx+ltw, gy-wth, int(w*0.12), 4, mw2=6, mh2=5)
        p.drawRect(int(w*0.68), gy-wth, rtx-int(w*0.68), wth)
        merlons(int(w*0.68), gy-wth, rtx-int(w*0.68), 4, mw2=6, mh2=5)

        # ── Torres interiores ──────────────────────────────────────────────────
        ith = int(h*0.17); itw = int(w*0.07)
        iltx = int(w*0.34); irtx = int(w*0.59)
        p.setBrush(QBrush(STONE))
        p.drawRect(iltx, gy-ith, itw, ith)
        p.drawRect(irtx, gy-ith, itw, ith)
        merlons(iltx, gy-ith, itw, 3, mw2=7, mh2=6)
        merlons(irtx, gy-ith, itw, 3, mw2=7, mh2=6)

        # ── Keep central ──────────────────────────────────────────────────────
        ckx = int(w*0.40); ckw = int(w*0.20); ckh = int(h*0.32)
        p.setBrush(QBrush(STONE))
        p.drawRect(ckx, gy-ckh, ckw, ckh)
        # Iluminación lunar en la fachada
        moon_lit = QLinearGradient(ckx + ckw, gy-ckh, ckx, gy)
        moon_lit.setColorAt(0.0, QColor(200, 215, 255, 28))
        moon_lit.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(moon_lit)); p.drawRect(ckx, gy-ckh, ckw, ckh)
        merlons(ckx, gy-ckh, ckw, 5, mw2=9, mh2=8)
        # Puerta
        gate_cx = ckx + ckw//2; gate_w = int(w*0.045); gate_h = int(h*0.075)
        p.setBrush(QBrush(QColor(4, 2, 8)))
        p.drawRect(gate_cx - gate_w//2, gy - gate_h, gate_w, gate_h)
        gate_arc = QPainterPath()
        gate_arc.addEllipse(QPointF(gate_cx, gy - gate_h), gate_w*0.5, gate_w*0.5)
        p.drawPath(gate_arc)

        # ── Ventanas con resplandor ────────────────────────────────────────────
        for wx4, wy4, fs in [
            (ckx + ckw//4,   gy - ckh*0.72, 1.1),
            (ckx + ckw*3//4, gy - ckh*0.72, 2.3),
            (ckx + ckw//4,   gy - ckh*0.44, 3.5),
            (ckx + ckw*3//4, gy - ckh*0.44, 4.7),
            (iltx + itw//2,  gy - ith*0.55,  5.9),
            (irtx + itw//2,  gy - ith*0.55,  7.1),
            (ltx  + ltw//2,  gy - lth*0.52,  8.3),
            (rtx  + rtw//2,  gy - rth*0.52,  9.5),
        ]:
            window_glow(int(wx4), int(wy4), fs)

        # ── Antorchas ─────────────────────────────────────────────────────────
        for tx6, ty6, ts in [
            (ltx+ltw + int(w*0.04), gy-wth, 1.0),
            (int(w*0.68) + int(w*0.05), gy-wth, 3.4),
            (ckx + ckw//2 - int(w*0.04), gy-ckh, 6.2),
            (ckx + ckw//2 + int(w*0.04), gy-ckh, 7.8),
        ]:
            torch_flame(tx6, ty6, ts)

        # ── Neblina de perspectiva sobre el castillo ───────────────────────────
        for haze_y, haze_a in [
            (gy - ckh*1.05, 0),
            (gy - ckh*0.60, 18),
            (gy,            38),
        ]:
            hz = QLinearGradient(0, haze_y, 0, gy)
            hz.setColorAt(0.0, QColor(18, 14, 40, 0))
            hz.setColorAt(1.0, QColor(18, 14, 40, haze_a))
            p.setBrush(QBrush(hz))
            p.drawRect(0, int(haze_y), w, int(gy - haze_y))

        # ── Colinas lejanas (silueta) ──────────────────────────────────────────
        hills = QPainterPath()
        hills.moveTo(0, gy)
        hills.cubicTo(w*0.10, gy - h*0.06, w*0.22, gy - h*0.04, w*0.32, gy - h*0.02)
        hills.cubicTo(w*0.42, gy,           w*0.50, gy - h*0.03, w*0.58, gy - h*0.02)
        hills.cubicTo(w*0.68, gy,           w*0.82, gy - h*0.05, w*0.92, gy - h*0.03)
        hills.cubicTo(w*0.96, gy - h*0.01,  w,      gy,           w,      gy)
        hills.lineTo(0, gy); hills.closeSubpath()
        p.setBrush(QBrush(QColor(8, 6, 18))); p.drawPath(hills)

        # ── Foso / suelo ──────────────────────────────────────────────────────
        p.setPen(Qt.PenStyle.NoPen)
        grd = QLinearGradient(0, gy, 0, h)
        grd.setColorAt(0, QColor(8,  5, 20, 245))
        grd.setColorAt(1, QColor(3,  2,  8, 255))
        p.setBrush(QBrush(grd)); p.drawRect(0, gy, w, h-gy)

        # Agua del foso con reflejo de luna
        moat_h = int(h*0.035)
        moat_g = QLinearGradient(0, gy, 0, gy+moat_h)
        moat_g.setColorAt(0, QColor(14, 22, 55, 210))
        moat_g.setColorAt(1, QColor(6,  10, 28, 230))
        p.setBrush(QBrush(moat_g)); p.drawRect(0, gy, w, moat_h)
        # Columna de reflejo de luna en el agua
        ref_g = QRadialGradient(mx, gy + moat_h*0.5, w*0.10)
        rc1 = QColor(220, 228, 255); rc1.setAlpha(45)
        rc0 = QColor(220, 228, 255); rc0.setAlpha(0)
        ref_g.setColorAt(0, rc1); ref_g.setColorAt(1, rc0)
        p.setBrush(QBrush(ref_g))
        p.drawEllipse(QPointF(mx, gy + moat_h*0.5), w*0.10, moat_h*0.6)

        # ── Niebla baja ───────────────────────────────────────────────────────
        for mi2, (m_y, m_a) in enumerate([(gy - h*0.06, 0), (gy - h*0.01, 65), (gy + moat_h, 0)]):
            mist_g = QLinearGradient(0, gy - h*0.06, 0, gy + moat_h)
            mist_g.setColorAt(0.0, QColor(22, 18, 45, 0))
            mist_g.setColorAt(0.5, QColor(18, 15, 40, 70))
            mist_g.setColorAt(1.0, QColor(12, 10, 30, 0))
            p.setBrush(QBrush(mist_g))
            p.drawRect(0, int(gy - h*0.06), w, int(h*0.06 + moat_h))

    # ── Vice City — retrowave synthwave ──────────────────────────────────────

    def _draw_vicecity_retrowave(self, p: QPainter, w: int, h: int):
        """Vice City — skyline retro teal con siluetas, sol y palmeras."""
        import random
        rng = random.Random(88)

        horizon_y = int(h * 0.60)
        ground_y  = int(h * 0.82)
        p.setPen(Qt.PenStyle.NoPen)

        # ── Cielo: degradado teal oscuro → brillante ──────────────────────────
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0.00, QColor(4,  18, 28))
        sky.setColorAt(0.28, QColor(6,  48, 62))
        sky.setColorAt(0.55, QColor(10, 95, 95))
        sky.setColorAt(0.75, QColor(14, 140, 125))
        sky.setColorAt(1.00, QColor(8,  55, 55))
        p.setBrush(QBrush(sky)); p.drawRect(0, 0, w, h)

        # ── Resplandor suave detrás del sol ───────────────────────────────────
        sun_x = w * 0.20; sun_y = int(horizon_y * 0.94)
        sun_r = min(w, h) * 0.072
        for sr, sa in [(sun_r*4.5, 12), (sun_r*2.8, 28), (sun_r*1.6, 55)]:
            sg = QRadialGradient(sun_x, sun_y, sr)
            sc1 = QColor(185, 235, 180); sc1.setAlpha(sa)
            sc0 = QColor(185, 235, 180); sc0.setAlpha(0)
            sg.setColorAt(0, sc1); sg.setColorAt(1, sc0)
            p.setBrush(QBrush(sg)); p.drawEllipse(QPointF(sun_x, sun_y), sr, sr)
        # Disco del sol — blanco suave
        sun_d = QRadialGradient(sun_x - sun_r*0.22, sun_y - sun_r*0.22, sun_r)
        sun_d.setColorAt(0.00, QColor(255, 255, 245))
        sun_d.setColorAt(0.55, QColor(225, 248, 210))
        sun_d.setColorAt(1.00, QColor(165, 215, 155))
        p.setBrush(QBrush(sun_d)); p.drawEllipse(QPointF(sun_x, sun_y), sun_r, sun_r)

        # ── Silueta de ciudad — ruta continua (limpia, sin gaps) ──────────────
        # Definimos el perfil del skyline como una lista ordenada (x_frac, y_frac_altura)
        # donde y_frac_altura es la fracción de horizon_y que ocupa el edificio
        PROFILE = [
            0.00,0.12, 0.04,0.12, 0.04,0.20, 0.07,0.20, 0.07,0.14,
            0.10,0.14, 0.10,0.26, 0.14,0.26, 0.14,0.18, 0.17,0.18,
            0.17,0.34, 0.21,0.34, 0.21,0.22, 0.24,0.22, 0.24,0.42,
            0.29,0.42, 0.29,0.28, 0.32,0.28, 0.32,0.38, 0.36,0.38,
            0.36,0.52, 0.41,0.52, 0.41,0.62, 0.47,0.62, 0.47,0.55,
            0.51,0.55, 0.51,0.68, 0.56,0.68, 0.56,0.58, 0.60,0.58,
            0.60,0.46, 0.63,0.46, 0.63,0.36, 0.66,0.36, 0.66,0.48,
            0.70,0.48, 0.70,0.30, 0.73,0.30, 0.73,0.40, 0.77,0.40,
            0.77,0.24, 0.80,0.24, 0.80,0.32, 0.84,0.32, 0.84,0.20,
            0.87,0.20, 0.87,0.28, 0.91,0.28, 0.91,0.16, 0.94,0.16,
            0.94,0.22, 0.97,0.22, 0.97,0.12, 1.00,0.12,
        ]

        # Capa lejana — misma forma pero más pequeña y más tenue
        far_col = QColor(22, 26, 72, 160)
        sky_path_far = QPainterPath()
        sky_path_far.moveTo(0, horizon_y)
        for i in range(0, len(PROFILE)-1, 2):
            xf = PROFILE[i] * w
            yf = horizon_y - PROFILE[i+1] * horizon_y * 0.55
            sky_path_far.lineTo(xf, yf)
        sky_path_far.lineTo(w, horizon_y); sky_path_far.closeSubpath()
        p.setBrush(QBrush(far_col)); p.drawPath(sky_path_far)

        # Capa principal — perfil completo
        city_col = QColor(30, 28, 82, 235)
        sky_path = QPainterPath()
        sky_path.moveTo(0, horizon_y)
        for i in range(0, len(PROFILE)-1, 2):
            xf = PROFILE[i] * w
            yf = horizon_y - PROFILE[i+1] * horizon_y
            sky_path.lineTo(xf, yf)
        sky_path.lineTo(w, horizon_y); sky_path.closeSubpath()
        p.setBrush(QBrush(city_col)); p.drawPath(sky_path)

        # Sutil gradiente azul-violeta encima de los edificios (ambiente)
        city_glow = QLinearGradient(0, horizon_y * 0.3, 0, horizon_y)
        city_glow.setColorAt(0.0, QColor(50, 30, 110, 0))
        city_glow.setColorAt(1.0, QColor(50, 30, 110, 45))
        p.setBrush(QBrush(city_glow)); p.drawPath(sky_path)

        # ── Agua entre horizonte y suelo ──────────────────────────────────────
        water = QLinearGradient(0, horizon_y, 0, ground_y)
        water.setColorAt(0.00, QColor(12, 110, 108))
        water.setColorAt(0.45, QColor(8,   70,  72))
        water.setColorAt(1.00, QColor(5,   38,  42))
        p.setBrush(QBrush(water)); p.drawRect(0, horizon_y, w, ground_y - horizon_y)

        # Reflejo del sol en el agua — columna de luz
        ref_w = int(w * 0.14)
        ref_g2 = QLinearGradient(sun_x, horizon_y, sun_x, ground_y)
        ref_g2.setColorAt(0.0, QColor(210, 248, 195, 55))
        ref_g2.setColorAt(1.0, QColor(210, 248, 195, 0))
        p.setBrush(QBrush(ref_g2))
        ref_path = QPainterPath()
        ref_path.moveTo(sun_x - 4, horizon_y)
        ref_path.lineTo(sun_x - ref_w, ground_y)
        ref_path.lineTo(sun_x + ref_w, ground_y)
        ref_path.lineTo(sun_x + 4, horizon_y)
        ref_path.closeSubpath()
        p.drawPath(ref_path)

        # Líneas de agua sutiles
        p.setPen(QPen(QColor(18, 150, 138, 25), 1))
        for wi2 in range(7):
            wy4 = horizon_y + int((ground_y - horizon_y) * (0.10 + wi2 * 0.13))
            p.drawLine(0, wy4, w, wy4)
        p.setPen(Qt.PenStyle.NoPen)

        # ── Palmeras — silueta de primer plano ────────────────────────────────
        PALM_C = QColor(5, 14, 22)

        def draw_palm(px, py, ph, lean=1):
            """Palmera con tronco curvado bezier y hojas como paths rellenos."""
            # Tronco
            tx_top = px + lean * int(ph * 0.14)
            ty_top = int(py - ph)
            trunk = QPainterPath()
            trunk.moveTo(px - 4, py)
            trunk.cubicTo(px - 3 + lean*ph*0.04, py - ph*0.4,
                          px + lean*ph*0.08,      py - ph*0.75,
                          tx_top - 3,             ty_top)
            trunk.lineTo(tx_top + 3, ty_top)
            trunk.cubicTo(px + lean*ph*0.10,      py - ph*0.72,
                          px + 3 + lean*ph*0.05,  py - ph*0.38,
                          px + 4, py)
            trunk.closeSubpath()
            p.setBrush(QBrush(PALM_C)); p.drawPath(trunk)

            # Hojas — cada una es un path relleno triangular curvo
            FRONDS = [
                (-1.0, -0.30, 0.42), (-0.65, -0.65, 0.38), (-0.25, -0.90, 0.36),
                ( 0.20, -0.95, 0.36),(  0.60, -0.72, 0.38),(  0.92, -0.35, 0.40),
                (-0.45, -0.50, 0.30),(  0.40, -0.55, 0.30),
            ]
            for fdx, fdy, flen in FRONDS:
                sway = math.sin(self._t * 0.06 + px * 0.008) * 4
                ex = tx_top + fdx * ph * flen + sway
                ey = ty_top + fdy * ph * flen * 0.55
                # Hoja como path de 3 puntos (punta, base-izq, base-der)
                leaf = QPainterPath()
                leaf.moveTo(tx_top, ty_top)
                mid_x = tx_top + fdx * ph * flen * 0.55 + sway * 0.5
                mid_y = ty_top + fdy * ph * flen * 0.28
                leaf.quadTo(mid_x, mid_y, ex, ey)
                leaf.quadTo(mid_x + fdx*3, mid_y + fdy*3, tx_top, ty_top)
                leaf.closeSubpath()
                p.setBrush(QBrush(PALM_C)); p.drawPath(leaf)

        PALMS = [
            (int(w*0.06), ground_y, int(h*0.34),  1),
            (int(w*0.14), ground_y, int(h*0.28),  1),
            (int(w*0.21), ground_y, int(h*0.32),  1),
            (int(w*0.79), ground_y, int(h*0.31), -1),
            (int(w*0.86), ground_y, int(h*0.29), -1),
            (int(w*0.93), ground_y, int(h*0.34), -1),
        ]
        for px4, py4, ph4, ln4 in PALMS:
            draw_palm(px4, py4, ph4, ln4)

        # ── Suelo (franja oscura) ─────────────────────────────────────────────
        grd = QLinearGradient(0, ground_y, 0, h)
        grd.setColorAt(0.0, QColor(5,  22, 26))
        grd.setColorAt(1.0, QColor(2,   8, 10))
        p.setBrush(QBrush(grd)); p.drawRect(0, ground_y, w, h - ground_y)

        # Línea de separación suelo/agua
        p.setPen(QPen(QColor(16, 140, 130, 60), 2))
        p.drawLine(0, ground_y, w, ground_y)
        p.setPen(Qt.PenStyle.NoPen)

    # ── Parque de diversiones ─────────────────────────────────────────────────

    def _draw_coaster_park(self, p: QPainter, w: int, h: int):
        import random
        rng2 = random.Random(77)
        ground_y = int(h * 0.70)
        p.setPen(Qt.PenStyle.NoPen)

        # ── Cielo profundo ────────────────────────────────────────────────────
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0.00, QColor(3,   3,  14))
        sky.setColorAt(0.50, QColor(6,   5,  22))
        sky.setColorAt(0.78, QColor(14,  8,  38))
        sky.setColorAt(1.00, QColor(8,   5,  20))
        p.setBrush(QBrush(sky)); p.drawRect(0, 0, w, h)

        # Gran resplandor de feria en el horizonte
        for gx5, gc_hex, ga, gr in [
            (0.50, "#FF9900", 60, 0.80),
            (0.30, "#FF4466", 35, 0.45),
            (0.75, "#CC44FF", 30, 0.38),
        ]:
            gg2 = QRadialGradient(w*gx5, ground_y, w*gr)
            gc  = QColor(gc_hex); gc.setAlpha(ga)
            gc0 = QColor(gc_hex); gc0.setAlpha(0)
            gg2.setColorAt(0, gc); gg2.setColorAt(1, gc0)
            p.setBrush(QBrush(gg2))
            p.drawEllipse(QPointF(w*gx5, ground_y), w*gr, h*0.42)

        # ── Estrellas ─────────────────────────────────────────────────────────
        for _ in range(70):
            sx = rng2.randint(0, w); sy = rng2.randint(0, int(ground_y*0.5))
            sa = rng2.randint(40, 110)
            p.setBrush(QBrush(QColor(255, 255, 220, sa)))
            p.drawEllipse(QPointF(sx, sy), 0.8, 0.8)

        # ── Fuegos artificiales (3 grandes con bloom fuerte) ──────────────────
        FW = [
            (0.14, 0.13, "#FF3366", 44),
            (0.42, 0.08, "#FFD100", 50),
            (0.68, 0.14, "#00DDFF", 40),
        ]
        for fx, fy, chex, rl in FW:
            cx2 = fx*w; cy2 = fy*h
            pulse = 0.82 + 0.18*math.sin(self._t*1.0 + fx*8)
            r = rl*pulse; c = QColor(chex)
            # bloom grande
            for br, ba in [(r*3.5, 18), (r*2.0, 35), (r*1.0, 60)]:
                bg = QRadialGradient(cx2, cy2, br)
                bc_ = QColor(c); bc_.setAlpha(ba)
                b0  = QColor(c); b0.setAlpha(0)
                bg.setColorAt(0, bc_); bg.setColorAt(1, b0)
                p.setBrush(QBrush(bg)); p.drawEllipse(QPointF(cx2,cy2),br,br)
            # rayos
            for i in range(20):
                ang = (i/20)*2*math.pi + self._t*0.04
                fd  = 0.45 + 0.55*math.sin(self._t*0.9 + i*0.55)
                rc  = QColor(c); rc.setAlpha(int(90*fd*pulse))
                p.setPen(QPen(rc, 1.5))
                p.drawLine(int(cx2), int(cy2),
                           int(cx2+math.cos(ang)*r), int(cy2+math.sin(ang)*r))
            p.setPen(Qt.PenStyle.NoPen)
            cc = QColor(c); cc.setAlpha(int(230*pulse))
            p.setBrush(QBrush(cc)); p.drawEllipse(QPointF(cx2,cy2), 5*pulse, 5*pulse)

        # ── Silueta de montaña rusa (izquierda, limpia) ───────────────────────
        TRACK_PTS = [
            (0.01,0),(0.05,-22),(0.09,-58),(0.12,-96),(0.15,-138),
            (0.18,-168),(0.21,-136),(0.24,-82),(0.27,-40),(0.30,-64),
            (0.33,-104),(0.36,-72),(0.39,-32),(0.42,-55),(0.45,-118),
            (0.48,-150),(0.51,-116),(0.54,-62),(0.57,-26),(0.60,-48),
            (0.63,-84),(0.66,-54),(0.68,-18),(0.70,0),
        ]

        def track_y_at(frac):
            for i in range(len(TRACK_PTS)-1):
                x0,y0 = TRACK_PTS[i]; x1,y1 = TRACK_PTS[i+1]
                if x0 <= frac <= x1:
                    t2 = (frac-x0)/(x1-x0)
                    return ground_y + y0 + (y1-y0)*t2
            return ground_y

        # Pilotes (silueta oscura primero, luego rieles encima)
        p.setPen(QPen(QColor(180, 140, 0, 50), 2))
        for frac, dy in TRACK_PTS:
            if dy < -18:
                tx = int(frac*w)
                p.drawLine(tx, int(ground_y+dy), tx, ground_y)
        p.setPen(Qt.PenStyle.NoPen)

        # Riel (doble, brillante)
        STEPS = 120
        for offset, alpha, width in [(0, 80, 3), (5, 80, 3)]:
            rp = QPainterPath()
            for s in range(STEPS+1):
                frac = TRACK_PTS[0][0] + s*(TRACK_PTS[-1][0]-TRACK_PTS[0][0])/STEPS
                rx2 = frac*w; ry2 = track_y_at(frac)+offset
                if s == 0: rp.moveTo(rx2, ry2)
                else:
                    pf = TRACK_PTS[0][0]+(s-1)*(TRACK_PTS[-1][0]-TRACK_PTS[0][0])/STEPS
                    rp.quadTo(QPointF((pf+frac)/2*w, (track_y_at(pf)+offset+ry2)/2),
                              QPointF(rx2, ry2))
            p.setPen(QPen(QColor(255, 200, 0, alpha), width))
            p.drawPath(rp)
        p.setPen(Qt.PenStyle.NoPen)

        # Vagón
        car_frac = TRACK_PTS[0][0] + (self._t*0.032 % (TRACK_PTS[-1][0]-TRACK_PTS[0][0]))
        car_x = int(car_frac*w); car_y = int(track_y_at(car_frac))-8
        p.setBrush(QBrush(QColor(255, 50, 90, 200)))
        p.drawRoundedRect(car_x-14, car_y-7, 28, 12, 4, 4)
        p.setBrush(QBrush(QColor(255, 230, 100, 160)))
        for wx3 in [car_x-7, car_x+1, car_x+9]:
            p.drawRoundedRect(wx3-3, car_y-5, 5, 4, 1, 1)

        # ── NORIA GRANDE — protagonista visual ────────────────────────────────
        wx2 = int(w*0.83); wy2 = int(ground_y - h*0.28)
        wr  = int(min(w,h)*0.195); rot_w = self._t*0.09

        # Bloom enorme de la noria
        for br2, ba2 in [(wr*2.2, 16), (wr*1.6, 28), (wr*1.1, 42)]:
            wbl = QRadialGradient(wx2, wy2, br2)
            wc1 = QColor(255,200,30); wc1.setAlpha(ba2)
            wc0 = QColor(255,200,30); wc0.setAlpha(0)
            wbl.setColorAt(0,wc1); wbl.setColorAt(1,wc0)
            p.setBrush(QBrush(wbl)); p.drawEllipse(QPointF(wx2,wy2),br2,br2)

        # Radios (12)
        p.setPen(QPen(QColor(255,209,0,50),2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(12):
            ang = rot_w + i*math.pi/6
            p.drawLine(int(wx2), int(wy2),
                       int(wx2+math.cos(ang)*wr), int(wy2+math.sin(ang)*wr))

        # Anillo exterior
        p.setPen(QPen(QColor(255,209,0,80), 3))
        p.drawEllipse(QPointF(wx2,wy2), wr, wr)
        # Anillo interior
        p.setPen(QPen(QColor(255,209,0,45), 2))
        p.drawEllipse(QPointF(wx2,wy2), wr*0.45, wr*0.45)
        p.setPen(Qt.PenStyle.NoPen)

        # Luces en aro exterior (24 luces de colores grandes)
        LC = ["#FF3366","#FFD100","#00DDFF","#FF8C00","#CC44FF","#00FF88"]
        for i in range(24):
            ang = rot_w + i*math.pi/12
            bx3 = wx2+math.cos(ang)*wr; by3 = wy2+math.sin(ang)*wr
            bc  = QColor(LC[i%6])
            pa4 = int(180+70*math.sin(self._t*2.8+i*1.2))
            bc.setAlpha(pa4); p.setBrush(QBrush(bc))
            p.drawEllipse(QPointF(bx3,by3), 5, 5)
            # mini halo por cada luz
            hh = QRadialGradient(bx3, by3, 12)
            hh1 = QColor(LC[i%6]); hh1.setAlpha(int(pa4*0.25))
            hh0 = QColor(LC[i%6]); hh0.setAlpha(0)
            hh.setColorAt(0,hh1); hh.setColorAt(1,hh0)
            p.setBrush(QBrush(hh)); p.drawEllipse(QPointF(bx3,by3),12,12)

        # Cabinas (8, rectangulares, con brillo)
        for i in range(8):
            ang  = rot_w + i*math.pi/4
            cabx = wx2+math.cos(ang)*wr
            caby = wy2+math.sin(ang)*wr
            cc   = QColor(LC[i%6]); cc.setAlpha(190)
            p.setBrush(QBrush(cc))
            p.drawRoundedRect(int(cabx)-7, int(caby)-5, 14, 10, 3, 3)

        # Eje central
        p.setBrush(QBrush(QColor(255,230,80,180)))
        p.drawEllipse(QPointF(wx2,wy2), 7, 7)

        # Soporte en A
        p.setPen(QPen(QColor(255,200,0,60), 3))
        p.drawLine(wx2, int(wy2+wr), int(wx2-wr*0.50), ground_y)
        p.drawLine(wx2, int(wy2+wr), int(wx2+wr*0.50), ground_y)
        p.drawLine(int(wx2-wr*0.28), int(ground_y-h*0.05),
                   int(wx2+wr*0.28), int(ground_y-h*0.05))
        p.setPen(Qt.PenStyle.NoPen)

        # ── Guirnaldas de luces (2 filas, bombillas grandes con glow) ─────────
        BULB_COLS = [QColor(255,70,100), QColor(255,210,0), QColor(0,210,255),
                     QColor(255,130,0),  QColor(190,60,255), QColor(0,240,120)]
        for row_i, (sag, y_base, br3) in enumerate([
            (45, ground_y - h*0.05, 5.5),
            (30, ground_y - h*0.14, 4.0),
        ]):
            step_b = max(28, w // 26)
            for bx2 in range(0, w, step_b):
                # Cable catenario
                p.setPen(QPen(QColor(60, 50, 40, 50), 1))
                SEG = 10
                for cs in range(SEG):
                    t0 = cs/SEG; t1 = (cs+1)/SEG
                    p.drawLine(int(bx2+t0*step_b), int(y_base+sag*4*t0*(1-t0)),
                               int(bx2+t1*step_b), int(y_base+sag*4*t1*(1-t1)))
                p.setPen(Qt.PenStyle.NoPen)
                # Bombilla en el punto más bajo
                mid_x = bx2 + step_b*0.5
                mid_y = y_base + sag
                ci    = (bx2//step_b + row_i*3) % len(BULB_COLS)
                bc    = QColor(BULB_COLS[ci])
                pa5   = int(160+90*math.sin(self._t*2.0 + bx2*0.07 + row_i*2.1))
                bc.setAlpha(pa5); p.setBrush(QBrush(bc))
                p.drawEllipse(QPointF(mid_x, mid_y), br3, br3)
                # Glow grande
                hbg = QRadialGradient(mid_x, mid_y, br3*5)
                hb1 = QColor(BULB_COLS[ci]); hb1.setAlpha(int(pa5*0.28))
                hb0 = QColor(BULB_COLS[ci]); hb0.setAlpha(0)
                hbg.setColorAt(0,hb1); hbg.setColorAt(1,hb0)
                p.setBrush(QBrush(hbg))
                p.drawEllipse(QPointF(mid_x, mid_y), br3*5, br3*5)

        # ── Suelo ─────────────────────────────────────────────────────────────
        grd = QLinearGradient(0, ground_y, 0, h)
        grd.setColorAt(0, QColor(16, 10, 40, 230))
        grd.setColorAt(1, QColor(5,   3, 16, 255))
        p.setBrush(QBrush(grd)); p.drawRect(0, ground_y, w, h-ground_y)

        # Reflejos de color en el suelo
        for rfx, rfc, rfa in [
            (0.25, "#FF3366", 38), (0.50, "#FF9900", 45),
            (0.75, "#FFD100", 40), (0.85, "#CC44FF", 30),
        ]:
            rfg = QRadialGradient(w*rfx, ground_y+4, w*0.22)
            rc3 = QColor(rfc); rc3.setAlpha(rfa)
            rc0 = QColor(rfc); rc0.setAlpha(0)
            rfg.setColorAt(0, rc3); rfg.setColorAt(1, rc0)
            p.setBrush(QBrush(rfg))
            p.drawEllipse(QPointF(w*rfx, ground_y+4), w*0.22, h*0.06)
