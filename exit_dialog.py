"""
exit_dialog.py — Diálogo de salida limpio y moderno.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QGraphicsDropShadowEffect
from theme_manager import THEME


class ExitDialog(QWidget):
    confirmed = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self._build_ui()
        self.hide()

    def _build_ui(self):
        # Scrim oscuro
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(0,0,0,0);")

        # Tarjeta central — sin borde visible
        self.card = QWidget(self)
        self.card.setFixedSize(420, 280)
        self.card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.card.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 rgba(14,18,28,0.98),
                stop:1 rgba(6,9,16,0.99));
            border-radius: 20px;
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(60)
        shadow.setColor(QColor(0, 0, 0, 200))
        shadow.setOffset(0, 20)

        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(40, 36, 40, 30)
        lay.setSpacing(0)
        lay.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # Ícono de poder — solo texto dorado, sin círculo bordeado
        icon = QLabel("⏻")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            f"color:{THEME['accent']}; font-size:32px; background:transparent;")
        lay.addWidget(icon)
        lay.addSpacing(18)

        # Título
        title = QLabel("¿Salir de Manor Arcade?")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "color:#ffffff; font-size:18px; font-weight:700;"
            " background:transparent; letter-spacing:0.2px;")
        lay.addWidget(title)
        lay.addSpacing(8)

        # Subtítulo
        sub = QLabel("Podrás continuar donde lo dejaste.")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(
            "color:rgba(255,255,255,0.38); font-size:12px; background:transparent;")
        lay.addWidget(sub)
        lay.addSpacing(30)

        # Línea separadora muy sutil
        sep = QWidget(); sep.setFixedHeight(1)
        sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sep.setStyleSheet("background:rgba(255,255,255,0.06);")
        lay.addWidget(sep)
        lay.addSpacing(22)

        # Botones
        btn_row = QHBoxLayout(); btn_row.setSpacing(10)

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setFixedHeight(46)
        self.btn_cancel.setSizePolicy(
            self.btn_cancel.sizePolicy().horizontalPolicy(),
            self.btn_cancel.sizePolicy().verticalPolicy())
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.06);
                border: none;
                border-radius: 22px;
                color: rgba(255,255,255,0.55);
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: rgba(255,255,255,0.11);
                color: rgba(255,255,255,0.85);
            }
        """)
        self.btn_cancel.clicked.connect(self._cancel)

        self.btn_exit = QPushButton("⏻  Salir")
        self.btn_exit.setFixedHeight(46)
        self.btn_exit.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #C0352E, stop:1 #8E1F1A);
                border: none;
                border-radius: 22px;
                color: #ffffff;
                font-size: 14px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #D9403A, stop:1 #A82520);
            }
            QPushButton:pressed {
                background: #8E1F1A;
            }
        """)
        self.btn_exit.clicked.connect(self._confirm)

        btn_row.addWidget(self.btn_cancel, stretch=1)
        btn_row.addWidget(self.btn_exit, stretch=1)
        lay.addLayout(btn_row)
        lay.addSpacing(14)

        # Hint gamepad — texto plano, sin cajas
        hint = QLabel("B  Cancelar       A  Confirmar")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(
            "color:rgba(255,255,255,0.18); font-size:10px;"
            " letter-spacing:1.5px; background:transparent;")
        lay.addWidget(hint)

        # Efecto de opacidad
        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(0.0)
        self.card.setGraphicsEffect(self._effect)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.overlay.setGeometry(0, 0, self.width(), self.height())
        x = (self.width()  - self.card.width())  // 2
        y = (self.height() - self.card.height()) // 2
        self.card.move(x, y)

    def show_dialog(self):
        self.show(); self.raise_()
        self.overlay.setStyleSheet("background: rgba(0,0,0,155);")
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(180)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._anim = anim
        self.btn_cancel.setFocus()

    def hide_dialog(self, callback=None):
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(130)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        if callback:
            anim.finished.connect(callback)
        anim.finished.connect(self.hide)
        anim.finished.connect(lambda: self.overlay.setStyleSheet(
            "background: rgba(0,0,0,0);"))
        anim.start()
        self._anim = anim

    def _cancel(self):
        self.hide_dialog()
        self.cancelled.emit()

    def _confirm(self):
        self.hide_dialog(self.confirmed.emit)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Escape, Qt.Key.Key_B):
            self._cancel()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_A):
            self._confirm()

    def handle_gamepad_button(self, button: str):
        if button == "ACCEPT":
            self._confirm()
        elif button == "BACK":
            self._cancel()
