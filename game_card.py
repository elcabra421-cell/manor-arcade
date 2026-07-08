"""
game_card.py — Tarjeta de juego premium.
Portada a sangre, badge de sistema, hover/selección con acento del tema.
"""
from pathlib import Path
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import (
    QPixmap, QPainter, QColor, QLinearGradient,
    QBrush, QFont, QPen, QPainterPath, QFontMetrics
)
from PyQt6.QtCore import Qt, QRect, QRectF, QPointF, pyqtSignal
from theme_manager import THEME

CARD_W = 186
CARD_H = 268

# Etiquetas cortas por sistema
_SYSTEM_BADGE = {
    "nes":       "NES",  "snes":     "SNES",  "n64":      "N64",
    "gamecube":  "GCN",  "wii":      "Wii",   "ps1":      "PS1",
    "ps2":       "PS2",  "psp":      "PSP",   "gba":      "GBA",
    "nds":       "NDS",  "genesis":  "GEN",   "dreamcast": "DC",
    "favorites": "FAV",  "recent":   "REC",   "playstation": "PS1",
}


class GameCard(QWidget):
    clicked = pyqtSignal()

    def __init__(self, title: str, rom_path: str,
                 cover_path: str | None = None, system: str = ""):
        super().__init__()
        self.title_text  = title
        self.rom_path    = rom_path
        self._cover_path = cover_path
        self._system     = system
        self._badge_text = _SYSTEM_BADGE.get(system.lower(), "")
        self._is_selected = False
        self._is_hovered  = False
        self._pixmap: QPixmap | None = None

        self.setFixedSize(CARD_W, CARD_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background: #0A0C16;")

    # ── Portada ───────────────────────────────────────────────────────────────

    def _load_cover(self, path: str | None):
        if path and Path(path).exists():
            px = QPixmap(path)
            if not px.isNull():
                scaled = px.scaled(
                    CARD_W, CARD_H,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation
                )
                if scaled.width() > CARD_W or scaled.height() > CARD_H:
                    x = (scaled.width()  - CARD_W) // 2
                    y = (scaled.height() - CARD_H) // 2
                    scaled = scaled.copy(x, y, CARD_W, CARD_H)
                self.set_pixmap(scaled)
                return
        self._pixmap = None

    def set_pixmap(self, px: "QPixmap"):
        """Portada pre-escalada. Oscurece covers muy brillantes para la UI oscura."""
        if px and not px.isNull():
            img = px.toImage()
            w, h = img.width(), img.height()
            pts = [
                img.pixelColor(w // 4,     h // 4),
                img.pixelColor(w // 2,     h // 4),
                img.pixelColor(3 * w // 4, h // 4),
                img.pixelColor(w // 2,     h // 2),
                img.pixelColor(w // 4,     3 * h // 4),
                img.pixelColor(3 * w // 4, 3 * h // 4),
            ]
            avg = sum((c.red() + c.green() + c.blue()) // 3 for c in pts) / len(pts)
            if avg < 22:
                # Imagen demasiado oscura (captura de gameplay negra) → placeholder
                self._pixmap = None
            elif avg > 200:
                alpha = min(int((avg - 200) / 55 * 80), 80)
                dark = QPixmap(px)
                qp = QPainter(dark)
                qp.fillRect(dark.rect(), QColor(0, 0, 0, alpha))
                qp.end()
                self._pixmap = dark
            else:
                self._pixmap = px
        else:
            self._pixmap = px
        self.update()

    def set_cover(self, path: str):
        self._load_cover(path)

    # ── Estado ────────────────────────────────────────────────────────────────

    def set_selected(self, v: bool):
        self._is_selected = v
        if v:
            self.setGraphicsEffect(None)
        self.update()

    def enterEvent(self, event):
        self._is_hovered = True
        self.update()

    def leaveEvent(self, event):
        self._is_hovered = False
        self.update()

    # ── Pintura ───────────────────────────────────────────────────────────────

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        r  = self.rect()
        rx = 12.0

        # Color de acento — disponible en toda la función
        accent = QColor(THEME['accent'])
        ar, ag, ab = accent.red(), accent.green(), accent.blue()

        # Fondo base del tema — siempre primero, evita cualquier blanco de Qt
        p.fillRect(r, QColor(THEME['bg_main']))

        clip = _rrect(r, rx)

        # ── Sombra ambiental exterior ─────────────────────────────────────
        # Da sensación de elevación a las tarjetas sin seleccionar
        shadow_alpha = 55 if self._is_hovered else 30
        for i in range(1, 4):
            a = max(0, shadow_alpha - i * 10)
            p.setPen(QPen(QColor(0, 0, 0, a), i * 2))
            adj = i * 2
            p.drawPath(_rrect(
                r.adjusted(-adj + 1, -adj + 1, adj - 1, adj - 1),
                rx + adj
            ))

        # ── 1. Portada / placeholder ──────────────────────────────────────
        p.setClipPath(clip)

        if self._pixmap:
            p.drawPixmap(0, 0, self._pixmap)
        else:
            # Gradiente placeholder
            bg = QLinearGradient(0, 0, 0, CARD_H)
            bg.setColorAt(0.0, QColor(20, 24, 44))
            bg.setColorAt(1.0, QColor(10, 12, 22))
            p.fillRect(r, QBrush(bg))

            # Scanlines retro
            p.setPen(QPen(QColor(255, 255, 255, 7)))
            for y in range(0, CARD_H, 4):
                p.drawLine(0, y, CARD_W, y)

            # Icono centrado
            p.setPen(QColor(255, 255, 255, 30))
            p.setFont(QFont("Segoe UI Emoji", 36))
            p.drawText(
                QRect(0, 0, CARD_W, CARD_H - 110),
                Qt.AlignmentFlag.AlignCenter, "🎮"
            )
            p.setPen(QColor(255, 255, 255, 20))
            p.setFont(QFont("Segoe UI", 7, QFont.Weight.Medium))
            p.drawText(
                QRect(0, CARD_H // 2 + 36, CARD_W, 16),
                Qt.AlignmentFlag.AlignCenter, "SIN PORTADA"
            )

        p.setClipping(False)

        # ── 2. Velo + viñetas ─────────────────────────────────────────────
        p.setClipPath(clip)

        if self._is_selected:
            # Seleccionado: brillo sutil para que destaque
            p.fillRect(r, QBrush(QColor(255, 255, 255, 22)))
        else:
            # No seleccionado: velo muy leve para dar profundidad
            p.fillRect(r, QBrush(QColor(0, 0, 0, 18)))

        # Viñeta lateral — más suave en seleccionado
        lat_alpha = 40 if self._is_selected else 70
        vign = QLinearGradient(0, 0, CARD_W, 0)
        vign.setColorAt(0.00, QColor(0, 0, 0, lat_alpha))
        vign.setColorAt(0.18, QColor(0, 0, 0, 0))
        vign.setColorAt(0.82, QColor(0, 0, 0, 0))
        vign.setColorAt(1.00, QColor(0, 0, 0, lat_alpha))
        p.fillRect(r, QBrush(vign))

        # Viñeta superior (espacio para badge)
        top_alpha = 120 if self._is_selected else 160
        top_v = QLinearGradient(0, 0, 0, 52)
        top_v.setColorAt(0.0, QColor(0, 0, 0, top_alpha))
        top_v.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRect(0, 0, CARD_W, 52), QBrush(top_v))

        # Glass highlight — más visible en seleccionado
        glass_alpha = 45 if self._is_selected else 30
        glass = QLinearGradient(0, 0, 0, 48)
        glass.setColorAt(0.0, QColor(255, 255, 255, glass_alpha))
        glass.setColorAt(0.55, QColor(255, 255, 255, 8))
        glass.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRect(0, 0, CARD_W, 48), QBrush(glass))

        p.setClipping(False)

        # ── 3. Gradiente inferior ─────────────────────────────────────────
        p.setClipPath(clip)
        gh = 108
        gr = QLinearGradient(0, CARD_H - gh, 0, CARD_H)
        if self._is_selected:
            # Seleccionado: gradiente con tinte del acento mezclado
            gr.setColorAt(0.00, QColor(0, 0, 0,   0))
            gr.setColorAt(0.22, QColor(ar // 4, ag // 4, ab // 4, 130))
            gr.setColorAt(0.60, QColor(ar // 5, ag // 5, ab // 5, 210))
            gr.setColorAt(1.00, QColor(0, 0, 0, 255))
        else:
            gr.setColorAt(0.00, QColor(0, 0, 0,   0))
            gr.setColorAt(0.25, QColor(0, 0, 0, 145))
            gr.setColorAt(0.60, QColor(0, 0, 0, 215))
            gr.setColorAt(1.00, QColor(0, 0, 0, 255))
        p.fillRect(QRect(0, CARD_H - gh, CARD_W, gh), QBrush(gr))
        p.setClipping(False)

        # ── 4. Línea de acento inferior ───────────────────────────────────
        # Línea delgada de color del tema sobre el gradiente inferior
        accent_line = QLinearGradient(0, 0, CARD_W, 0)
        accent_line.setColorAt(0.0,  QColor(ar, ag, ab, 0))
        accent_line.setColorAt(0.25, QColor(ar, ag, ab, 90))
        accent_line.setColorAt(0.75, QColor(ar, ag, ab, 90))
        accent_line.setColorAt(1.0,  QColor(ar, ag, ab, 0))
        p.setClipPath(clip)
        p.fillRect(QRect(0, CARD_H - gh, CARD_W, 1), QBrush(accent_line))
        p.setClipping(False)

        # ── 5. Hover ──────────────────────────────────────────────────────
        if self._is_hovered and not self._is_selected:
            p.setClipPath(clip)
            p.fillRect(r, QBrush(QColor(255, 255, 255, 20)))
            p.setClipping(False)
            p.setPen(QPen(QColor(255, 255, 255, 70), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(_rrect(r.adjusted(1, 1, -2, -2), rx - 0.5))

        # ── 6. Botón play (seleccionado) ──────────────────────────────────
        if self._is_selected:
            img_h = CARD_H - 90
            cx    = float(CARD_W // 2)
            cy    = float(img_h // 2)
            p.setClipPath(clip)

            # Anillo difuso del acento (muy sutil)
            p.setPen(QPen(QColor(ar, ag, ab, 55), 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(cx, cy), 30.0, 30.0)

            # Sin círculo oscuro — la portada se ve limpia

            # Triángulo play
            tri = QPainterPath()
            tx, ty = cx - 9.0, cy - 11.0
            tri.moveTo(tx + 2,  ty)
            tri.lineTo(tx + 23, ty + 11)
            tri.lineTo(tx + 2,  ty + 22)
            tri.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor(255, 255, 255, 240)))
            p.drawPath(tri)
            p.setClipping(False)

        # ── 7. Badge de sistema ───────────────────────────────────────────
        if self._badge_text:
            badge_font = QFont("Segoe UI", 7, QFont.Weight.Bold)
            fm = QFontMetrics(badge_font)
            bw = fm.horizontalAdvance(self._badge_text) + 12
            bh = 16
            bx = CARD_W - bw - 8
            by = 8

            # Fondo del badge
            badge_bg = QPainterPath()
            badge_bg.addRoundedRect(QRectF(bx, by, bw, bh), 4, 4)
            p.setPen(QPen(QColor(ar, ag, ab, 70), 1))
            p.setBrush(QBrush(QColor(0, 0, 0, 160)))
            p.drawPath(badge_bg)

            # Texto del badge
            p.setFont(badge_font)
            p.setPen(QColor(ar, ag, ab, 220))
            p.drawText(QRect(bx, by, bw, bh), Qt.AlignmentFlag.AlignCenter,
                       self._badge_text)

        # ── 8. Título (2 líneas máx, ellipsis) ───────────────────────────
        f_title = QFont("Segoe UI", 10, QFont.Weight.Bold)
        title_rect = QRect(12, CARD_H - 86, CARD_W - 24, 76)
        flags = (Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom |
                 Qt.TextFlag.TextWordWrap)

        # Truncar a 2 líneas máx
        display_title = _clamp_lines(self.title_text, f_title, CARD_W - 24, 2)

        # Sombra del título
        p.setFont(f_title)
        p.setPen(QColor(0, 0, 0, 170))
        p.drawText(title_rect.adjusted(1, 1, 1, 1), flags, display_title)

        # Texto principal
        p.setPen(QColor(255, 255, 255, 255 if self._is_selected else 230))
        p.drawText(title_rect, flags, display_title)

        # ── 9. Borde base ─────────────────────────────────────────────────
        if not self._is_selected and not self._is_hovered:
            p.setPen(QPen(QColor(255, 255, 255, 13)))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(_rrect(r.adjusted(0, 0, -1, -1), rx - 0.5))

        # ── 10. Estado seleccionado ───────────────────────────────────────
        if self._is_selected:
            # Halo exterior concéntrico
            for i in range(1, 5):
                c = QColor(ar, ag, ab, max(0, 62 - i * 13))
                p.setPen(QPen(c, i * 2))
                adj = i * 2
                p.drawPath(_rrect(
                    r.adjusted(-adj + 1, -adj + 1, adj - 1, adj - 1),
                    rx + adj
                ))

            # Borde de acento nítido
            p.setPen(QPen(QColor(THEME['accent']), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(_rrect(r.adjusted(1, 1, -2, -2), rx - 1))

            # Shimmer en cresta superior
            shimmer = QLinearGradient(0, 0, CARD_W, 0)
            shimmer.setColorAt(0.0, QColor(255, 255, 255, 0))
            shimmer.setColorAt(0.5, QColor(255, 255, 255, 115))
            shimmer.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setPen(QPen(QBrush(shimmer), 1.2))
            p.drawLine(QPointF(rx, 1.0), QPointF(CARD_W - rx, 1.0))

            # Tinte de acento superior — más intenso en seleccionado
            p.setClipPath(clip)
            top_glow = QLinearGradient(0, 0, 0, 65)
            top_glow.setColorAt(0.0, QColor(ar, ag, ab, 110))
            top_glow.setColorAt(0.6, QColor(ar, ag, ab, 20))
            top_glow.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillRect(QRect(0, 0, CARD_W, 65), QBrush(top_glow))
            p.setClipping(False)

        p.end()

    def mousePressEvent(self, e):
        self.clicked.emit()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rrect(rect, radius: float) -> QPainterPath:
    path = QPainterPath()
    r = QRectF(rect.x(), rect.y(), rect.width(), rect.height())
    path.addRoundedRect(r, radius, radius)
    return path


def _clamp_lines(text: str, font: QFont, max_w: int, max_lines: int) -> str:
    """Recorta el título a max_lines líneas; agrega '…' si se trunca."""
    fm = QFontMetrics(font)
    words = text.split()
    lines, current = [], ""
    for word in words:
        test = (current + " " + word).strip()
        if fm.horizontalAdvance(test) <= max_w:
            current = test
        else:
            if current:
                lines.append(current)
            if len(lines) >= max_lines:
                break
            current = word
    if current and len(lines) < max_lines:
        lines.append(current)
    result = "\n".join(lines)
    # Si el texto original tenía más contenido, agregar ellipsis
    if "\n".join(lines) != text and len(lines) == max_lines:
        last = lines[-1]
        while fm.horizontalAdvance(last + "…") > max_w and len(last) > 0:
            last = last[:-1].rstrip()
        lines[-1] = last + "…"
        result = "\n".join(lines)
    return result
