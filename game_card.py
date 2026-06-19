"""
game_card.py — Tarjeta de juego premium.
Portada a sangre, gradiente de título, borde dorado con halo en selección.
"""
from pathlib import Path
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import (
    QPixmap, QPainter, QColor, QLinearGradient, QRadialGradient,
    QBrush, QFont, QPen, QPainterPath
)
from PyQt6.QtCore import Qt, QRect, QRectF, QPointF, pyqtSignal
from theme_manager import THEME

CARD_W = 182
CARD_H = 262


class GameCard(QWidget):
    clicked = pyqtSignal()

    def __init__(self, title: str, rom_path: str, cover_path: str | None = None):
        super().__init__()
        self.title_text   = title
        self.rom_path     = rom_path
        self._cover_path  = cover_path
        self._is_selected = False
        self._pixmap: QPixmap | None = None

        self.setFixedSize(CARD_W, CARD_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background: transparent;")
        self._load_cover(cover_path)

    # ── Portada ───────────────────────────────────────────────────────────────

    def _load_cover(self, path: str | None):
        if path and Path(path).exists():
            px = QPixmap(path)
            if not px.isNull():
                self._pixmap = px.scaled(
                    CARD_W, CARD_H,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation
                )
                if self._pixmap.width() > CARD_W or self._pixmap.height() > CARD_H:
                    x = (self._pixmap.width()  - CARD_W) // 2
                    y = (self._pixmap.height() - CARD_H) // 2
                    self._pixmap = self._pixmap.copy(x, y, CARD_W, CARD_H)

    def set_cover(self, path: str):
        self._load_cover(path)
        self.update()

    # ── Selección ─────────────────────────────────────────────────────────────

    def set_selected(self, v: bool):
        self._is_selected = v
        self.update()

    # ── Pintura ───────────────────────────────────────────────────────────────

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        r    = self.rect()
        rx   = 14.0

        # ── 1. Fondo / portada ────────────────────────────────────────────
        clip = _rrect(r, rx)
        p.setClipPath(clip)

        if self._pixmap:
            p.drawPixmap(0, 0, self._pixmap)
        else:
            # Gradiente premium sin portada
            bg = QLinearGradient(0, 0, 0, CARD_H)
            bg.setColorAt(0.0, QColor("#1C2340"))
            bg.setColorAt(0.5, QColor("#0F1628"))
            bg.setColorAt(1.0, QColor("#070C18"))
            p.fillRect(r, QBrush(bg))

            # Scanlines sutiles
            p.setPen(QPen(QColor(0, 0, 0, 28)))
            for y in range(0, CARD_H, 3):
                p.drawLine(0, y, CARD_W, y)

            # Cruz de guía decorativa (fina)
            pen_dec = QPen(QColor(255, 255, 255, 8))
            pen_dec.setWidth(1)
            p.setPen(pen_dec)
            p.drawLine(CARD_W // 2, 30, CARD_W // 2, CARD_H - 80)
            p.drawLine(20, CARD_H // 2 - 20, CARD_W - 20, CARD_H // 2 - 20)

            # Ícono centrado
            p.setPen(QColor(255, 255, 255, 22))
            f = QFont("Segoe UI Emoji", 30)
            p.setFont(f)
            p.drawText(QRect(0, 20, CARD_W, CARD_H - 100),
                       Qt.AlignmentFlag.AlignCenter, "🎮")

        p.setClipping(False)

        # ── 2. Viñeta lateral (profundidad) ───────────────────────────────
        p.setClipPath(clip)
        vign = QLinearGradient(0, 0, CARD_W, 0)
        vign.setColorAt(0.0, QColor(0, 0, 0, 55))
        vign.setColorAt(0.25, QColor(0, 0, 0, 0))
        vign.setColorAt(0.75, QColor(0, 0, 0, 0))
        vign.setColorAt(1.0, QColor(0, 0, 0, 55))
        p.fillRect(r, QBrush(vign))
        p.setClipping(False)

        # ── 3. Gradiente inferior (zona del título) ───────────────────────
        p.setClipPath(clip)
        gh = 100
        gr = QLinearGradient(0, CARD_H - gh, 0, CARD_H)
        gr.setColorAt(0.00, QColor(0, 0, 0,   0))
        gr.setColorAt(0.30, QColor(0, 0, 0, 160))
        gr.setColorAt(0.70, QColor(0, 0, 0, 220))
        gr.setColorAt(1.00, QColor(0, 0, 0, 250))
        p.fillRect(QRect(0, CARD_H - gh, CARD_W, gh), QBrush(gr))

        # Línea de separación sutil antes del título
        p.setPen(QPen(QColor(255, 255, 255, 18)))
        p.drawLine(14, CARD_H - gh + 2, CARD_W - 14, CARD_H - gh + 2)
        p.setClipping(False)

        # ── 4. Título ────────────────────────────────────────────────────
        alpha = 255 if self._is_selected else 215
        p.setPen(QColor(255, 255, 255, alpha))
        f2 = QFont("Segoe UI", 10, QFont.Weight.Bold)
        p.setFont(f2)
        title_rect = QRect(10, CARD_H - 80, CARD_W - 20, 72)
        p.drawText(
            title_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom |
            Qt.TextFlag.TextWordWrap,
            self.title_text
        )

        # ── 5. Borde base (siempre visible, sutil) ────────────────────────
        border_path = _rrect(r.adjusted(0, 0, -1, -1), rx - 0.5)
        p.setPen(QPen(QColor(255, 255, 255, 16)))
        p.drawPath(border_path)

        # ── 6. Estado seleccionado ────────────────────────────────────────
        if self._is_selected:
            accent = QColor(THEME['accent'])

            # Borde dorado — 2px nítido
            gold_pen = QPen(accent)
            gold_pen.setWidth(2)
            p.setPen(gold_pen)
            p.drawPath(_rrect(r.adjusted(1, 1, -2, -2), rx - 1))

            # Halo exterior simulado: capas concéntricas de opacidad decreciente
            for i in range(1, 5):
                c = QColor(accent)
                c.setAlpha(max(0, 70 - i * 14))
                pen_h = QPen(c)
                pen_h.setWidth(i * 2)
                p.setPen(pen_h)
                adj = i * 2
                p.drawPath(_rrect(
                    r.adjusted(-adj + 1, -adj + 1, adj - 1, adj - 1),
                    rx + adj
                ))

            # Brillo superior (rayo dorado que baja desde arriba)
            p.setClipPath(clip)
            top_glow = QLinearGradient(0, 0, 0, 60)
            top_glow.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 90))
            top_glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(QRect(0, 0, CARD_W, 60), QBrush(top_glow))

            # Brillo inferior sutil
            bot_glow = QLinearGradient(0, CARD_H - 30, 0, CARD_H)
            bot_glow.setColorAt(0.0, QColor(0, 0, 0, 0))
            bot_glow.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 40))
            p.fillRect(QRect(0, CARD_H - 30, CARD_W, 30), QBrush(bot_glow))
            p.setClipping(False)

            # Línea brillante en el borde superior (shimmer)
            shimmer = QLinearGradient(0, 0, CARD_W, 0)
            shimmer.setColorAt(0.0, QColor(255, 255, 255, 0))
            shimmer.setColorAt(0.5, QColor(255, 255, 255, 90))
            shimmer.setColorAt(1.0, QColor(255, 255, 255, 0))
            pen_sh = QPen(QBrush(shimmer), 1)
            p.setPen(pen_sh)
            p.drawLine(QPointF(rx, 1.0), QPointF(CARD_W - rx, 1.0))

        p.end()

    def mousePressEvent(self, e):
        self.clicked.emit()


# ── Helper ────────────────────────────────────────────────────────────────────

def _rrect(rect, radius: float) -> QPainterPath:
    path = QPainterPath()
    r = QRectF(rect.x(), rect.y(), rect.width(), rect.height())
    path.addRoundedRect(r, radius, radius)
    return path
