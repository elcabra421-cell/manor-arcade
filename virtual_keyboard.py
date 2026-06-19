"""
virtual_keyboard.py
Teclado virtual navegable con mando y teclado físico.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QGraphicsOpacityEffect


LAYOUTS = {
    "normal": [
        ["1","2","3","4","5","6","7","8","9","0","-"],
        ["q","w","e","r","t","y","u","i","o","p"],
        ["a","s","d","f","g","h","j","k","l"],
        ["z","x","c","v","b","n","m",".","_","@"],
        ["MAYUS","ESPACIO","⌫","OK","✕"],
    ],
    "upper": [
        ["1","2","3","4","5","6","7","8","9","0","-"],
        ["Q","W","E","R","T","Y","U","I","O","P"],
        ["A","S","D","F","G","H","J","K","L"],
        ["Z","X","C","V","B","N","M",".","_","@"],
        ["minús","ESPACIO","⌫","OK","✕"],
    ],
}

KEY_W = {
    "ESPACIO": 200, "MAYUS": 80, "minús": 80,
    "⌫": 70, "OK": 80, "✕": 50,
}


class VirtualKeyboard(QWidget):
    text_entered = pyqtSignal(str)
    text_changed = pyqtSignal(str)
    cancelled    = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self._upper   = False
        self._text    = ""
        self._sel_row = 4
        self._sel_col = 3   # OK
        self._btns: list[list[QPushButton]] = []
        self._build_ui()
        self.hide()

    def _build_ui(self):
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(0,0,0,190);")

        self.panel = QWidget(self)
        self.panel.setStyleSheet("""
            background: #0A0F1A;
            border: 1px solid rgba(212,175,55,0.4);
            border-radius: 16px;
        """)
        self.panel.setFixedWidth(720)

        panel_lay = QVBoxLayout(self.panel)
        panel_lay.setContentsMargins(20, 14, 20, 14)
        panel_lay.setSpacing(10)

        # ── Cabecera con título y botón cerrar ────────────────────────────
        header = QHBoxLayout()
        self._title_lbl = QLabel("Escribir texto")
        self._title_lbl.setStyleSheet(
            "color: rgba(255,255,255,0.5); font-size: 12px; background: transparent;")
        header.addWidget(self._title_lbl)
        header.addStretch()

        close_btn = QPushButton("✕  Cerrar")
        close_btn.setFixedHeight(28)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.07);
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 6px; color: rgba(255,255,255,0.5);
                font-size: 11px; padding: 0 10px;
            }
            QPushButton:hover { color: #D4AF37; border-color: #D4AF37; }
        """)
        close_btn.clicked.connect(self._cancel)
        header.addWidget(close_btn)
        panel_lay.addLayout(header)

        # ── Campo de texto ────────────────────────────────────────────────
        # NO es ReadOnly — acepta teclado físico
        self.display = QLineEdit()
        self.display.setFixedHeight(48)
        self.display.setStyleSheet("""
            QLineEdit {
                background: #161B22;
                border: 2px solid #D4AF37;
                border-radius: 10px;
                color: white;
                font-size: 18px;
                font-weight: 600;
                padding: 0 16px;
                letter-spacing: 1px;
            }
        """)
        # Sincronizar cambios del teclado físico con _text
        self.display.textChanged.connect(self._on_display_changed)
        panel_lay.addWidget(self.display)

        # ── Teclas ────────────────────────────────────────────────────────
        self.keys_widget = QWidget()
        self.keys_widget.setStyleSheet("background: transparent;")
        self.keys_lay = QVBoxLayout(self.keys_widget)
        self.keys_lay.setContentsMargins(0, 0, 0, 0)
        self.keys_lay.setSpacing(5)
        panel_lay.addWidget(self.keys_widget)

        # ── Hint ──────────────────────────────────────────────────────────
        hint = QLabel("↕←→ Navegar mando   ✕ Pulsar tecla   ○/ESC Cerrar   Enter Confirmar")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(
            "color: rgba(255,255,255,0.25); font-size: 10px; background: transparent;")
        panel_lay.addWidget(hint)

        self._build_keys()

        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(0.0)
        self.panel.setGraphicsEffect(self._effect)

    def _build_keys(self):
        while self.keys_lay.count():
            item = self.keys_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._btns.clear()

        layout = LAYOUTS["upper" if self._upper else "normal"]
        for row_idx, row in enumerate(layout):
            row_w = QWidget(); row_w.setStyleSheet("background: transparent;")
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(5)
            row_lay.addStretch()
            btn_row = []
            for col_idx, key in enumerate(row):
                w = KEY_W.get(key, 50)
                btn = QPushButton(key)
                btn.setFixedHeight(42)
                btn.setFixedWidth(w)
                btn.setStyleSheet(self._key_style(key, False))
                btn.clicked.connect(lambda _, k=key: self._press(k))
                row_lay.addWidget(btn)
                btn_row.append(btn)
            row_lay.addStretch()
            self.keys_lay.addWidget(row_w)
            self._btns.append(btn_row)

        self._highlight()

    def _key_style(self, key: str, active: bool) -> str:
        is_special = key in ("MAYUS","minús","⌫","ESPACIO","OK","✕")
        if active:
            color = "#c0392b" if key == "✕" else "#D4AF37"
            return f"""
                QPushButton {{
                    background: {color};
                    border: none; border-radius: 8px;
                    color: #000; font-size: {'12px' if is_special else '15px'};
                    font-weight: 900;
                }}
            """
        elif key == "OK":
            return """
                QPushButton {
                    background: rgba(40,160,80,0.25);
                    border: 1px solid rgba(40,160,80,0.5);
                    border-radius: 8px; color: #4CAF50;
                    font-size: 13px; font-weight: 700;
                }
                QPushButton:hover { background: rgba(40,160,80,0.45); }
            """
        elif key == "✕":
            return """
                QPushButton {
                    background: rgba(192,57,43,0.2);
                    border: 1px solid rgba(192,57,43,0.4);
                    border-radius: 8px; color: #e74c3c;
                    font-size: 13px; font-weight: 700;
                }
                QPushButton:hover { background: rgba(192,57,43,0.4); }
            """
        elif is_special:
            return """
                QPushButton {
                    background: rgba(255,255,255,0.1);
                    border: 1px solid rgba(255,255,255,0.15);
                    border-radius: 8px; color: rgba(255,255,255,0.7);
                    font-size: 12px; font-weight: 600;
                }
                QPushButton:hover { background: rgba(212,175,55,0.2); color: #D4AF37; }
            """
        else:
            return """
                QPushButton {
                    background: rgba(255,255,255,0.08);
                    border: 1px solid rgba(255,255,255,0.1);
                    border-radius: 8px; color: white;
                    font-size: 15px; font-weight: 600;
                }
                QPushButton:hover { background: rgba(212,175,55,0.15); }
            """

    def _highlight(self):
        for r, row in enumerate(self._btns):
            for c, btn in enumerate(row):
                key = btn.text()
                active = (r == self._sel_row and c == self._sel_col)
                btn.setStyleSheet(self._key_style(key, active))

    # ── Sincronización con teclado físico ─────────────────────────────────────

    def _on_display_changed(self, text: str):
        """Sincroniza _text cuando el usuario escribe con teclado físico."""
        self._text = text
        self.text_changed.emit(text)

    def keyPressEvent(self, event: QKeyEvent):
        """Captura ESC y Enter desde teclado físico."""
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self._cancel()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._confirm()
        else:
            # Dejar que el display procese normalmente el resto
            self.display.event(event)

    # ── API pública ───────────────────────────────────────────────────────────

    def open(self, initial_text: str = "", placeholder: str = ""):
        self._text = initial_text
        self._upper = False
        self._sel_row = 4
        self._sel_col = 3   # OK
        self.display.blockSignals(True)
        self.display.setText(initial_text)
        self.display.blockSignals(False)
        self.display.setPlaceholderText(placeholder)
        self._title_lbl.setText(f"Escribir: {placeholder}" if placeholder else "Escribir texto")
        self._build_keys()
        self.show(); self.raise_()
        self.display.setFocus()
        self.display.setCursorPosition(len(initial_text))
        from PyQt6.QtCore import QPropertyAnimation, QEasingCurve
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(180)
        anim.setStartValue(0.0); anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(); self._anim = anim

    def _confirm(self):
        self.hide()
        self.text_entered.emit(self.display.text())

    def _cancel(self):
        self.hide()
        self.cancelled.emit()

    def close_kb(self):
        self._cancel()

    # ── Navegación con mando ──────────────────────────────────────────────────

    def navigate(self, direction: str):
        if direction == "UP":
            if self._sel_row > 0:
                self._sel_row -= 1
                self._sel_col = min(self._sel_col, len(self._btns[self._sel_row])-1)
        elif direction == "DOWN":
            if self._sel_row < len(self._btns)-1:
                self._sel_row += 1
                self._sel_col = min(self._sel_col, len(self._btns[self._sel_row])-1)
        elif direction == "LEFT":
            if self._sel_col > 0: self._sel_col -= 1
        elif direction == "RIGHT":
            if self._sel_col < len(self._btns[self._sel_row])-1: self._sel_col += 1
        self._highlight()

    def accept(self):
        key = self._btns[self._sel_row][self._sel_col].text()
        self._press(key)

    def handle_gamepad_button(self, button: str):
        if button == "ACCEPT": self.accept()
        elif button == "BACK": self._cancel()

    def handle_gamepad_move(self, direction: str):
        self.navigate(direction)

    # ── Lógica de teclas ──────────────────────────────────────────────────────

    def _press(self, key: str):
        if key == "OK":
            self._confirm()
        elif key == "✕":
            self._cancel()
        elif key == "⌫":
            self._text = self._text[:-1]
            self.display.blockSignals(True)
            self.display.setText(self._text)
            self.display.blockSignals(False)
            self.text_changed.emit(self._text)
        elif key == "ESPACIO":
            self._text += " "
            self.display.blockSignals(True)
            self.display.setText(self._text)
            self.display.blockSignals(False)
            self.text_changed.emit(self._text)
        elif key in ("MAYUS", "minús"):
            self._upper = not self._upper
            self._build_keys()
        else:
            self._text += key
            self.display.blockSignals(True)
            self.display.setText(self._text)
            self.display.blockSignals(False)
            self.text_changed.emit(self._text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.overlay.setGeometry(0, 0, self.width(), self.height())
        pw = self.panel.width()
        ph = self.panel.sizeHint().height()
        x = (self.width() - pw) // 2
        y = self.height() - ph - 30
        self.panel.move(x, max(30, y))



LAYOUTS = {
    "normal": [
        ["1","2","3","4","5","6","7","8","9","0","-"],
        ["q","w","e","r","t","y","u","i","o","p"],
        ["a","s","d","f","g","h","j","k","l"],
        ["z","x","c","v","b","n","m",".","_","@"],
        ["MAYUS","ESPACIO","⌫","OK"],
    ],
    "upper": [
        ["1","2","3","4","5","6","7","8","9","0","-"],
        ["Q","W","E","R","T","Y","U","I","O","P"],
        ["A","S","D","F","G","H","J","K","L"],
        ["Z","X","C","V","B","N","M",".","_","@"],
        ["minús","ESPACIO","⌫","OK"],
    ],
}

KEY_W = {
    "ESPACIO": 200, "MAYUS": 90, "minús": 90,
    "⌫": 70, "OK": 90,
}


class VirtualKeyboard(QWidget):
    """
    Teclado virtual flotante.
    Señales:
        text_entered(str)  — texto completo cuando se presiona OK
        cancelled()        — usuario canceló
    """
    text_entered = pyqtSignal(str)
    text_changed = pyqtSignal(str)  # emite en tiempo real con cada tecla
    cancelled    = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self._upper    = False
        self._text     = ""
        self._sel_row  = 4
        self._sel_col  = 3   # Empieza en OK
        self._btns: list[list[QPushButton]] = []
        self._build_ui()
        self.hide()

    def _build_ui(self):
        # Overlay oscuro
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(0,0,0,180);")

        # Panel del teclado
        self.panel = QWidget(self)
        self.panel.setStyleSheet("""
            background: #0A0F1A;
            border: 1px solid rgba(212,175,55,0.4);
            border-radius: 16px;
        """)
        self.panel.setFixedWidth(700)

        panel_lay = QVBoxLayout(self.panel)
        panel_lay.setContentsMargins(20, 16, 20, 16)
        panel_lay.setSpacing(10)

        # Campo de texto
        self.display = QLineEdit()
        self.display.setFixedHeight(48)
        self.display.setReadOnly(True)
        self.display.setStyleSheet("""
            QLineEdit {
                background: #161B22;
                border: 2px solid #D4AF37;
                border-radius: 10px;
                color: white;
                font-size: 18px;
                font-weight: 600;
                padding: 0 16px;
                letter-spacing: 1px;
            }
        """)
        panel_lay.addWidget(self.display)

        # Teclas
        self.keys_widget = QWidget()
        self.keys_widget.setStyleSheet("background: transparent;")
        self.keys_lay = QVBoxLayout(self.keys_widget)
        self.keys_lay.setContentsMargins(0, 0, 0, 0)
        self.keys_lay.setSpacing(6)
        panel_lay.addWidget(self.keys_widget)

        # Hint
        hint = QLabel("↕← → Navegar   ✕ Escribir   ○ Cancelar")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(
            "color: rgba(255,255,255,0.3); font-size: 11px; background: transparent;")
        panel_lay.addWidget(hint)

        self._build_keys()

        # Opacidad para animación
        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(0.0)
        self.panel.setGraphicsEffect(self._effect)

    def _build_keys(self):
        # Limpiar layout anterior
        while self.keys_lay.count():
            item = self.keys_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._btns.clear()

        layout = LAYOUTS["upper" if self._upper else "normal"]

        for row_idx, row in enumerate(layout):
            row_w = QWidget()
            row_w.setStyleSheet("background: transparent;")
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(0, 0, 0, 0)
            row_lay.setSpacing(5)
            row_lay.addStretch()

            btn_row = []
            for col_idx, key in enumerate(row):
                w = KEY_W.get(key, 50)
                btn = QPushButton(key)
                btn.setFixedHeight(42)
                btn.setFixedWidth(w)
                btn.setStyleSheet(self._key_style(key, False))
                btn.clicked.connect(lambda _, k=key: self._press(k))
                row_lay.addWidget(btn)
                btn_row.append(btn)

            row_lay.addStretch()
            self.keys_lay.addWidget(row_w)
            self._btns.append(btn_row)

        self._highlight()

    def _key_style(self, key: str, active: bool) -> str:
        is_special = key in ("MAYUS","minús","⌫","ESPACIO","OK")
        if active:
            return f"""
                QPushButton {{
                    background: #D4AF37;
                    border: none; border-radius: 8px;
                    color: #000; font-size: {'13px' if is_special else '15px'};
                    font-weight: 900;
                }}
            """
        elif key == "OK":
            return """
                QPushButton {
                    background: rgba(40,160,80,0.3);
                    border: 1px solid rgba(40,160,80,0.6);
                    border-radius: 8px; color: #4CAF50;
                    font-size: 13px; font-weight: 700;
                }
                QPushButton:hover { background: rgba(40,160,80,0.5); }
            """
        elif is_special:
            return """
                QPushButton {
                    background: rgba(255,255,255,0.1);
                    border: 1px solid rgba(255,255,255,0.15);
                    border-radius: 8px; color: rgba(255,255,255,0.7);
                    font-size: 13px; font-weight: 600;
                }
                QPushButton:hover { background: rgba(212,175,55,0.2); color: #D4AF37; }
            """
        else:
            return """
                QPushButton {
                    background: rgba(255,255,255,0.08);
                    border: 1px solid rgba(255,255,255,0.1);
                    border-radius: 8px; color: white;
                    font-size: 15px; font-weight: 600;
                }
                QPushButton:hover { background: rgba(212,175,55,0.15); }
            """

    def _highlight(self):
        for r, row in enumerate(self._btns):
            for c, btn in enumerate(row):
                key = btn.text()
                active = (r == self._sel_row and c == self._sel_col)
                btn.setStyleSheet(self._key_style(key, active))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.overlay.setGeometry(0, 0, self.width(), self.height())
        # Centrar panel en la parte inferior
        pw = self.panel.width()
        ph = self.panel.sizeHint().height()
        x = (self.width() - pw) // 2
        y = self.height() - ph - 40
        self.panel.move(x, max(40, y))

    # ── API pública ───────────────────────────────────────────────────────────

    def open(self, initial_text: str = "", placeholder: str = ""):
        self._text = initial_text
        self._upper = False
        self._sel_row = 4
        self._sel_col = 3
        self.display.setText(self._text)
        self.display.setPlaceholderText(placeholder)
        self._build_keys()
        self.show(); self.raise_()
        from PyQt6.QtCore import QPropertyAnimation, QEasingCurve
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(200)
        anim.setStartValue(0.0); anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(); self._anim = anim

    def close_kb(self):
        self.hide()

    # ── Navegación con mando ──────────────────────────────────────────────────

    def navigate(self, direction: str):
        if direction == "UP":
            if self._sel_row > 0:
                self._sel_row -= 1
                self._sel_col = min(self._sel_col, len(self._btns[self._sel_row])-1)
        elif direction == "DOWN":
            if self._sel_row < len(self._btns) - 1:
                self._sel_row += 1
                self._sel_col = min(self._sel_col, len(self._btns[self._sel_row])-1)
        elif direction == "LEFT":
            if self._sel_col > 0:
                self._sel_col -= 1
        elif direction == "RIGHT":
            if self._sel_col < len(self._btns[self._sel_row]) - 1:
                self._sel_col += 1
        self._highlight()

    def accept(self):
        key = self._btns[self._sel_row][self._sel_col].text()
        self._press(key)

    def handle_gamepad_button(self, button: str):
        if button == "ACCEPT": self.accept()
        elif button == "BACK":
            self.hide(); self.cancelled.emit()

    def handle_gamepad_move(self, direction: str):
        self.navigate(direction)

    # ── Lógica de teclas ──────────────────────────────────────────────────────

    def _press(self, key: str):
        if key == "OK":
            self.hide()
            self.text_entered.emit(self._text)
        elif key == "⌫":
            self._text = self._text[:-1]
            self.display.setText(self._text)
            self.text_changed.emit(self._text)
        elif key == "ESPACIO":
            self._text += " "
            self.display.setText(self._text)
            self.text_changed.emit(self._text)
        elif key in ("MAYUS", "minús"):
            self._upper = not self._upper
            self._build_keys()
        else:
            self._text += key
            self.display.setText(self._text)
            self.text_changed.emit(self._text)