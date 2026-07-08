"""
intro_screen.py
Reproduce uno de los 3 videos de intro al azar al arrancar.
- Al terminar el video hace fade a negro y pasa a la app
- Cualquier botón del mando o teclado salta la intro
"""

import random
import sys
import os
from pathlib import Path


def _res(relative: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative
    return Path(os.path.dirname(os.path.abspath(__file__))) / relative

from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import QGraphicsOpacityEffect

INTRO_FILES = ["intro1.mp4", "intro2.mp4", "intro3.mp4"]


class IntroScreen(QWidget):
    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: #000;")
        self._skipped = False
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Video a pantalla completa
        self.video_widget = QVideoWidget()
        self.video_widget.setStyleSheet("background: #000;")
        self.video_widget.setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        layout.addWidget(self.video_widget)

        # Overlay negro para fade out
        self.fade_overlay = QWidget(self)
        self.fade_overlay.setStyleSheet("background: #000;")
        self.fade_overlay.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.overlay_effect = QGraphicsOpacityEffect()
        self.overlay_effect.setOpacity(0.0)
        self.fade_overlay.setGraphicsEffect(self.overlay_effect)

        # Player
        self._audio  = QAudioOutput()
        self._audio.setVolume(0.7)
        self._player = QMediaPlayer()
        self._player.setAudioOutput(self._audio)
        self._player.setVideoOutput(self.video_widget)
        self._player.mediaStatusChanged.connect(self._on_media_status_changed)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fade_overlay.setGeometry(0, 0, self.width(), self.height())

    def set_volume(self, v: float):
        self._audio.setVolume(max(0.0, min(1.0, v)))

    # ── Arranque ──────────────────────────────────────────────────────────────

    def start(self):
        intro_folder = _res("assets/intro")
        available = [
            intro_folder / f for f in INTRO_FILES
            if (intro_folder / f).exists()
        ]

        if not available:
            QTimer.singleShot(300, self.finished.emit)
            return

        chosen = random.choice(available)
        self._player.setSource(QUrl.fromLocalFile(str(chosen.absolute())))
        self._player.play()

    # ── Skip con cualquier tecla o botón ──────────────────────────────────────

    def keyPressEvent(self, event):
        self.skip()

    def mousePressEvent(self, event):
        self.skip()

    def skip(self):
        """Saltar la intro inmediatamente."""
        if self._skipped:
            return
        self._skipped = True
        self._player.stop()
        self._fade_out(duration=300)

    # ── Fin del video ─────────────────────────────────────────────────────────

    def _on_media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia and not self._skipped:
            self._skipped = True
            self._fade_out(duration=500)

    def _fade_out(self, duration: int = 500):
        self._anim = QPropertyAnimation(self.overlay_effect, b"opacity")
        self._anim.setDuration(duration)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self._anim.finished.connect(self._done)
        self._anim.start()

    def _done(self):
        self._player.setSource(QUrl())
        self.finished.emit()