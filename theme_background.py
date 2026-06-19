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

        painter.end()

    # ── Art Deco Gold (tema principal) ────────────────────────────────────────

    def _draw_art_deco_gold(self, p: QPainter, w: int, h: int):
        gold = QColor("#D4AF37")

        # --- Grid muy sutil de líneas horizontales y verticales ---
        grid_pen = QPen(QColor(212, 175, 55, 7))
        grid_pen.setWidth(1)
        p.setPen(grid_pen)
        step_x = max(1, w // 24)
        step_y = max(1, h // 18)
        for x in range(0, w, step_x):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, step_y):
            p.drawLine(0, y, w, y)

        # --- Líneas diagonales esquina superior derecha ---
        pen_d = QPen(QColor(212, 175, 55, 22))
        pen_d.setWidth(1)
        p.setPen(pen_d)
        span = min(w, h) // 3
        for i in range(8):
            off = i * (span // 7)
            p.drawLine(w - off, 0, w, off)

        # --- Líneas diagonales esquina inferior izquierda ---
        for i in range(8):
            off = i * (span // 7)
            p.drawLine(0, h - off, off, h)

        # --- Ornamento esquina superior izquierda ---
        self._draw_corner_ornament(p, w, h, corner="tl")
        self._draw_corner_ornament(p, w, h, corner="br")

        # --- Líneas horizontales decorativas (marcos) ---
        frame_pen = QPen(QColor(212, 175, 55, 14))
        frame_pen.setWidth(1)
        p.setPen(frame_pen)
        margin_x, margin_y = 40, 40
        # Línea horizontal top
        p.drawLine(margin_x + 60, margin_y, w - margin_x - 60, margin_y)
        # Línea horizontal bottom
        p.drawLine(margin_x + 60, h - margin_y, w - margin_x - 60, h - margin_y)
        # Ticks en los extremos
        tick_len = 10
        for xp in [margin_x + 60, w - margin_x - 60]:
            p.drawLine(xp, margin_y - tick_len, xp, margin_y + tick_len)
            p.drawLine(xp, h - margin_y - tick_len, xp, h - margin_y + tick_len)

        # --- Marca de agua "MA" centrada muy sutil ---
        p.save()
        font = QFont("Georgia", max(60, min(w, h) // 8), QFont.Weight.Bold)
        p.setFont(font)
        c_wm = QColor(212, 175, 55, 6)
        p.setPen(c_wm)
        fm = p.fontMetrics()
        text = "MA"
        tw   = fm.horizontalAdvance(text)
        th   = fm.height()
        p.drawText(
            int((w - tw) / 2),
            int((h + th) / 2) - fm.descent(),
            text
        )
        p.restore()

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

    # ── Glass ────────────────────────────────────────────────────────────────

    def _draw_glass_panels(self, p: QPainter, w: int, h: int):
        p.setPen(Qt.PenStyle.NoPen)
        panels = [(0.05, 0.60, 0.25, 0.35), (0.70, 0.05, 0.28, 0.30), (0.40, 0.75, 0.30, 0.22)]
        for i, (px, py, pw, ph) in enumerate(panels):
            float_y = math.sin(self._t * 0.1 + i * 2.1) * 8
            rect = QRectF(px * w, py * h + float_y, pw * w, ph * h)
            path = QPainterPath(); path.addRoundedRect(rect, 20, 20)
            p.setBrush(QBrush(QColor(255, 255, 255, 6))); p.drawPath(path)
            p.setPen(QPen(QColor(255, 255, 255, 12))); p.drawPath(path)
            p.setPen(Qt.PenStyle.NoPen)

    # ── Sunset ───────────────────────────────────────────────────────────────

    def _draw_sunset_horizon(self, p: QPainter, w: int, h: int):
        hy = h * 0.62; sr = max(w, h) * 0.22; cx = w * 0.5
        halo = QRadialGradient(cx, hy, sr * 1.6)
        c1 = QColor("#FF8C5A"); c1.setAlpha(40)
        c2 = QColor("#FF8C5A"); c2.setAlpha(0)
        halo.setColorAt(0, c1); halo.setColorAt(1, c2)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(halo))
        p.drawEllipse(QPointF(cx, hy), sr * 1.6, sr * 1.6)
        path = QPainterPath(); path.addEllipse(QPointF(cx, hy), sr, sr)
        clip = QPainterPath(); clip.addRect(0, 0, w, hy)
        sun_c = QColor("#FF8C5A"); sun_c.setAlpha(35)
        p.setBrush(QBrush(sun_c)); p.drawPath(path.intersected(clip))

    # ── Forest ───────────────────────────────────────────────────────────────

    def _draw_forest_silhouette(self, p: QPainter, w: int, h: int):
        p.setPen(Qt.PenStyle.NoPen)
        for base_pct, hex_c, bump in [(0.78, "#0F1F16", 28), (0.85, "#0C1813", 36), (0.92, "#080F0C", 44)]:
            base_y = h * base_pct; path = QPainterPath()
            path.moveTo(0, h); path.lineTo(0, base_y)
            x, step, tog = 0.0, w / 10, 1
            while x < w:
                cx_ = x + step / 2; cy_ = base_y - bump * tog
                path.quadTo(QPointF(cx_, cy_), QPointF(x + step, base_y))
                x += step; tog = 1 - tog
            path.lineTo(w, h); path.closeSubpath()
            c = QColor(hex_c); c.setAlpha(180)
            p.setBrush(QBrush(c)); p.drawPath(path)

    # ── Ocean ────────────────────────────────────────────────────────────────

    def _draw_ocean_waves(self, p: QPainter, w: int, h: int):
        for i in range(5):
            y = h * (0.70 + i * 0.06)
            alpha = max(4, 22 - i * 3)
            pen = QPen(QColor(79, 195, 232, alpha)); pen.setWidth(1); p.setPen(pen)
            path = QPainterPath(); path.moveTo(0, y)
            phase = self._t * 0.4 + i * 0.8
            for s in range(6):
                x0 = s * w / 6; x1 = x0 + w / 12; x2 = x0 + w / 6
                wave = math.sin(phase + s * 0.9) * 6
                path.quadTo(QPointF(x1, y + wave), QPointF(x2, y))
            p.drawPath(path)
