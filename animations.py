"""
animations.py
Utilidades de animación reutilizables para Manor Arcade.
"""
from PyQt6.QtCore import (
    QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
    QSequentialAnimationGroup, QTimer, pyqtSignal, QObject
)
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QWidget


def fade_in(widget: QWidget, duration: int = 200, start: float = 0.0) -> QPropertyAnimation:
    effect = QGraphicsOpacityEffect()
    effect.setOpacity(start)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity")
    anim.setDuration(duration)
    anim.setStartValue(start)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    return anim


def fade_out(widget: QWidget, duration: int = 150) -> QPropertyAnimation:
    effect = widget.graphicsEffect()
    if not isinstance(effect, QGraphicsOpacityEffect):
        effect = QGraphicsOpacityEffect()
        effect.setOpacity(1.0)
        widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity")
    anim.setDuration(duration)
    anim.setStartValue(1.0)
    anim.setEndValue(0.0)
    anim.setEasingCurve(QEasingCurve.Type.InCubic)
    return anim


class FadeTransition(QObject):
    """Fade out → callback → fade in para transiciones entre vistas."""
    finished = pyqtSignal()

    def __init__(self, widget: QWidget, parent=None):
        super().__init__(parent)
        self.widget = widget
        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(1.0)
        self.widget.setGraphicsEffect(self._effect)
        self._anim = None

    def transition(self, callback, out_ms=120, in_ms=200):
        """Fade out → llama callback → fade in."""
        self._callback = callback
        self._in_ms    = in_ms
        out = QPropertyAnimation(self._effect, b"opacity")
        out.setDuration(out_ms)
        out.setStartValue(1.0)
        out.setEndValue(0.0)
        out.setEasingCurve(QEasingCurve.Type.InCubic)
        out.finished.connect(self._do_callback)
        self._anim = out
        out.start()

    def _do_callback(self):
        self._callback()
        inn = QPropertyAnimation(self._effect, b"opacity")
        inn.setDuration(self._in_ms)
        inn.setStartValue(0.0)
        inn.setEndValue(1.0)
        inn.setEasingCurve(QEasingCurve.Type.OutCubic)
        inn.finished.connect(self.finished.emit)
        self._anim = inn
        inn.start()


class CardStaggerAnimator(QObject):
    """Anima tarjetas apareciendo una por una con stagger."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._anims = []

    def animate(self, cards: list, stagger_ms: int = 40):
        """Hace aparecer una lista de widgets con fade escalonado."""
        self._anims.clear()
        for i, card in enumerate(cards):
            effect = QGraphicsOpacityEffect()
            effect.setOpacity(0.0)
            card.setGraphicsEffect(effect)
            anim = QPropertyAnimation(effect, b"opacity")
            anim.setDuration(250)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anims.append(anim)
            QTimer.singleShot(i * stagger_ms, anim.start)