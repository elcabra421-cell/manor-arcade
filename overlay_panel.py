"""
overlay_panel.py
Panel flotante reutilizable, estilo RetroBat: muestra cualquier widget
(Ajustes, Ajustes por consola, Scraper) como una ventana superpuesta
sobre la pantalla principal, con fondo oscurecido y animación fade-in.
No cambia de página en el QStackedWidget — vive encima de main_page.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGraphicsOpacityEffect, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QRectF
from PyQt6.QtGui import QColor, QRegion, QPainterPath
from theme_manager import THEME


class OverlayPanel(QWidget):
    """Overlay modal flotante que envuelve un widget de contenido.
    Se posiciona con margen respecto a los bordes de la pantalla,
    con esquinas redondeadas y sombra, igual que el menú de pausa."""

    closed = pyqtSignal()

    def __init__(self, content: QWidget, parent=None, margin: int = 60):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._margin = margin
        self.hide()

        # Fondo oscurecido detrás del panel
        self.scrim = QWidget(self)
        self.scrim.setStyleSheet("background: rgba(0,0,0,210);")

        # Tarjeta flotante — sin QGraphicsEffect para evitar errores de QPainter
        # La sombra se simula con un borde semitransparente
        self.shadow_wrap = QWidget(self)
        self.shadow_wrap.setStyleSheet(f"""
            background: {THEME['gradient_bg']};
            border-radius: 22px;
            border: 1px solid rgba(0,0,0,120);
        """)

        # Tarjeta flotante que contiene el widget real (con máscara redondeada)
        self.card = QWidget(self)
        self.card.setStyleSheet(f"""
            background: {THEME['gradient_bg']};
            border-radius: 22px;
        """)

        self._card_lay = QVBoxLayout(self.card)
        self._card_lay.setContentsMargins(0, 0, 0, 0)
        card_lay = self._card_lay
        self.content = content
        # Forzar transparencia para que se vea el gradiente de la tarjeta
        # (las pantallas internas suelen tener su propio fondo opaco
        # bg_main, pensado para pantalla completa)
        self.content.setStyleSheet(
            self.content.styleSheet() + f"\n{type(content).__name__} {{ background: transparent; }}")
        # Ocultar el fondo temático interno (ThemeBackground) si existe,
        # ya que pintaría un rectángulo opaco sobre el gradiente del card
        if hasattr(self.content, "_theme_bg"):
            self.content._theme_bg.hide()
        card_lay.addWidget(self.content)

        # Efecto de opacidad para fade-in/out de todo el overlay
        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)

    def content_layout_add(self, widget: QWidget):
        """Reasigna `widget` como contenido de esta tarjeta (usado cuando
        el widget vuelve de estar embebido en el menú de pausa)."""
        widget.setParent(None)
        if hasattr(widget, "_theme_bg"):
            widget._theme_bg.hide()
        self._card_lay.addWidget(widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        self.scrim.setGeometry(0, 0, w, h)
        m = self._margin
        self.shadow_wrap.setGeometry(m, m, w - m * 2, h - m * 2)
        self.card.setGeometry(m, m, w - m * 2, h - m * 2)

        # Recortar las esquinas del contenido para que coincidan con
        # el border-radius de la tarjeta (el contenido interno suele
        # pintar un fondo rectangular que de otro modo sobresaldría).
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, self.card.width(), self.card.height()), 22, 22)
        self.card.setMask(QRegion(path.toFillPolygon().toPolygon()))

    # ── Mostrar / ocultar ────────────────────────────────────────────────

    def show_panel(self):
        if self.parent():
            self.setGeometry(self.parent().rect())
        self.show()
        self.raise_()
        self._effect.setOpacity(0.0)
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(220)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._show_anim = anim

    def hide_panel(self):
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(160)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.finished.connect(self._on_hidden)
        anim.start()
        self._hide_anim = anim

    def _on_hidden(self):
        self.hide()
        self.closed.emit()

    def mousePressEvent(self, event):
        # Clic fuera de la tarjeta (en el scrim) cierra el panel
        if not self.card.geometry().contains(event.pos()):
            self.hide_panel()
        else:
            super().mousePressEvent(event)