"""
virtual_keyboard.py
Teclado virtual flotante navegable con mando y teclado físico.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QGraphicsOpacityEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QTimer
from PyQt6.QtGui import QKeyEvent
from theme_manager import THEME

# ── Layouts ──────────────────────────────────────────────────────────────────
# Todas las filas de letras tienen 10 teclas — navegación consistente
LAYOUTS = {
    "normal": [
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"],
        ["a", "s", "d", "f", "g", "h", "j", "k", "l", "⌫"],
        ["z", "x", "c", "v", "b", "n", "m", ".", "-", "_"],
        ["ABC", "ESPACIO", "LIMPIAR", "✓ OK"],
    ],
    "upper": [
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
        ["A", "S", "D", "F", "G", "H", "J", "K", "L", "⌫"],
        ["Z", "X", "C", "V", "B", "N", "M", ".", "-", "_"],
        ["abc", "ESPACIO", "LIMPIAR", "✓ OK"],
    ],
}

KEY_W = {
    "ESPACIO": 200, "ABC": 72, "abc": 72,
    "⌫": 58, "LIMPIAR": 90, "✓ OK": 110,
}

ACTION_KEYS = {"ABC", "abc", "⌫", "ESPACIO", "LIMPIAR", "✓ OK"}


class VirtualKeyboard(QWidget):
    """
    Teclado virtual flotante.
    Señales:
        text_entered(str)  — texto final al pulsar ✓ OK o Enter
        text_changed(str)  — actualiza en cada pulsación (búsqueda en vivo)
        cancelled()        — usuario canceló
    """
    text_entered = pyqtSignal(str)
    text_changed = pyqtSignal(str)
    cancelled    = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self._upper    = False
        self._text     = ""
        self._sel_row  = 1
        self._sel_col  = 0
        self._result_count = -1   # -1 = sin info
        self._btns: list[list[QPushButton]] = []
        self._build_ui()
        self.hide()

    # ── Construcción ──────────────────────────────────────────────────────────

    def _build_ui(self):
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(0,0,0,200);")
        self.overlay.mousePressEvent = lambda e: self._cancel()

        self.panel = QWidget(self)
        self.panel.setStyleSheet(f"""
            background: #070C18;
            border: 1px solid rgba(212,175,55,0.4);
            border-radius: 20px;
        """)
        self.panel.setFixedWidth(820)

        panel_lay = QVBoxLayout(self.panel)
        panel_lay.setContentsMargins(24, 18, 24, 18)
        panel_lay.setSpacing(12)

        # ── Cabecera ──────────────────────────────────────────────────────
        hdr = QHBoxLayout(); hdr.setSpacing(10)

        icon_lbl = QLabel("🔍")
        icon_lbl.setStyleSheet("font-size:18px; background:transparent;")
        hdr.addWidget(icon_lbl)

        self._title_lbl = QLabel("Buscar juego")
        self._title_lbl.setStyleSheet(
            "color:rgba(255,255,255,0.5); font-size:13px; background:transparent;")
        hdr.addWidget(self._title_lbl)

        hdr.addStretch()

        self._result_lbl = QLabel("")
        self._result_lbl.setStyleSheet(
            f"color:{THEME['accent']}; font-size:13px; font-weight:700; background:transparent;")
        hdr.addWidget(self._result_lbl)

        close_btn = QPushButton("✕  Cerrar")
        close_btn.setFixedHeight(30)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255,255,255,0.06);
                border: 1px solid rgba(255,255,255,0.14);
                border-radius: 8px; color: rgba(255,255,255,0.45);
                font-size: 12px; padding: 0 12px;
            }}
            QPushButton:hover {{ color: #FF6B6B; border-color: #FF6B6B; }}
        """)
        close_btn.clicked.connect(self._cancel)
        hdr.addWidget(close_btn)
        panel_lay.addLayout(hdr)

        # ── Campo de texto ─────────────────────────────────────────────────
        self.display = QLineEdit()
        self.display.setFixedHeight(54)
        self.display.setStyleSheet(f"""
            QLineEdit {{
                background: #0D1525;
                border: 2px solid {THEME['accent']};
                border-radius: 14px;
                color: white;
                font-size: 22px;
                font-weight: 600;
                padding: 0 20px;
                letter-spacing: 1px;
            }}
            QLineEdit:focus {{ border-color: #F0D060; }}
        """)
        self.display.textChanged.connect(self._on_display_changed)
        panel_lay.addWidget(self.display)

        # ── Teclas ────────────────────────────────────────────────────────
        self.keys_widget = QWidget()
        self.keys_widget.setStyleSheet("background: transparent;")
        self.keys_lay = QVBoxLayout(self.keys_widget)
        self.keys_lay.setContentsMargins(0, 0, 0, 0)
        self.keys_lay.setSpacing(6)
        panel_lay.addWidget(self.keys_widget)

        # ── Hints de controles ────────────────────────────────────────────
        hint_w = QWidget()
        hint_w.setStyleSheet(
            "background: rgba(255,255,255,0.03); border-radius: 8px;")
        hl = QHBoxLayout(hint_w)
        hl.setContentsMargins(12, 7, 12, 7); hl.setSpacing(20)
        hints = [
            ("↕ ← →", "Navegar"),
            ("□  Pulsar", "tecla"),
            ("○  Borrar", "letra"),
            ("△  Cancelar", "búsqueda"),
            ("Enter", "Confirmar"),
        ]
        for icon, text in hints:
            h = QHBoxLayout(); h.setSpacing(5)
            il = QLabel(icon)
            il.setStyleSheet(f"color:{THEME['accent']};font-size:11px;"
                             "font-weight:700;background:transparent;")
            tl = QLabel(text)
            tl.setStyleSheet("color:rgba(255,255,255,0.3);font-size:11px;"
                             "background:transparent;")
            h.addWidget(il); h.addWidget(tl)
            hl.addLayout(h)
        hl.addStretch()
        panel_lay.addWidget(hint_w)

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
            row_lay.setSpacing(6)
            row_lay.addStretch()
            btn_row = []
            for key in row:
                w = KEY_W.get(key, 52)
                btn = QPushButton(key)
                btn.setFixedHeight(50)
                btn.setFixedWidth(w)
                btn.setStyleSheet(self._key_style(key, False))
                btn.clicked.connect(lambda _, k=key: self._press(k))
                row_lay.addWidget(btn)
                btn_row.append(btn)
            row_lay.addStretch()
            self.keys_lay.addWidget(row_w)
            self._btns.append(btn_row)

        self._clamp_pos()
        self._highlight()

    def _clamp_pos(self):
        self._sel_row = max(0, min(self._sel_row, len(self._btns) - 1))
        self._sel_col = max(0, min(self._sel_col, len(self._btns[self._sel_row]) - 1))

    def _key_style(self, key: str, active: bool) -> str:
        is_action = key in ACTION_KEYS
        is_num    = len(key) == 1 and key.isdigit()

        if active:
            bg = "#FF6B6B" if key == "LIMPIAR" else (
                 "#4AE870" if key == "✓ OK" else THEME['accent'])
            return f"""
                QPushButton {{
                    background: {bg};
                    border: 3px solid #fff;
                    border-radius: 10px;
                    color: #080808;
                    font-size: {'13px' if is_action else '18px'};
                    font-weight: 900;
                }}
            """

        if key == "✓ OK":
            return f"""
                QPushButton {{
                    background: rgba(40,180,80,0.22);
                    border: 1px solid rgba(40,180,80,0.55);
                    border-radius: 10px; color: #5DE87A;
                    font-size: 14px; font-weight: 800;
                }}
                QPushButton:hover {{ background: rgba(40,180,80,0.40); }}
            """
        if key == "LIMPIAR":
            return """
                QPushButton {
                    background: rgba(220,50,50,0.14);
                    border: 1px solid rgba(220,50,50,0.35);
                    border-radius: 10px; color: rgba(230,90,90,0.85);
                    font-size: 12px; font-weight: 700;
                }
                QPushButton:hover { background: rgba(220,50,50,0.32); }
            """
        if key == "⌫":
            return f"""
                QPushButton {{
                    background: rgba(255,255,255,0.10);
                    border: 1px solid rgba(255,255,255,0.18);
                    border-radius: 10px; color: rgba(255,255,255,0.75);
                    font-size: 18px; font-weight: 700;
                }}
                QPushButton:hover {{ background: {THEME['accent_dim']}; color: {THEME['accent']}; }}
            """
        if is_action:
            return f"""
                QPushButton {{
                    background: rgba(255,255,255,0.08);
                    border: 1px solid rgba(255,255,255,0.14);
                    border-radius: 10px; color: rgba(255,255,255,0.65);
                    font-size: 12px; font-weight: 600;
                }}
                QPushButton:hover {{ background: rgba(212,175,55,0.20); color: {THEME['accent']}; }}
            """
        if is_num:
            return f"""
                QPushButton {{
                    background: rgba(255,255,255,0.07);
                    border: 1px solid rgba(255,255,255,0.10);
                    border-radius: 10px; color: {THEME['accent']};
                    font-size: 16px; font-weight: 700;
                }}
                QPushButton:hover {{ background: rgba(212,175,55,0.20); }}
            """
        return """
            QPushButton {
                background: rgba(255,255,255,0.07);
                border: 1px solid rgba(255,255,255,0.10);
                border-radius: 10px; color: white;
                font-size: 18px; font-weight: 600;
            }
            QPushButton:hover { background: rgba(212,175,55,0.16); color: #D4AF37; }
        """

    def _highlight(self):
        for r, row in enumerate(self._btns):
            for c, btn in enumerate(row):
                sel = (r == self._sel_row and c == self._sel_col)
                btn.setStyleSheet(self._key_style(btn.text(), sel))

    # ── Sincronización teclado físico ─────────────────────────────────────────

    def _on_display_changed(self, text: str):
        self._text = text
        self.text_changed.emit(text)

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self._cancel()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._confirm()
        else:
            self.display.event(event)

    # ── API pública ──────────────────────────────────────────────────────────

    def open(self, initial_text: str = "", placeholder: str = "Buscar juego..."):
        self._text  = initial_text
        self._upper = False
        self._sel_row = 1
        self._sel_col = 0
        self._result_count = -1
        self._result_lbl.setText("")
        self.display.blockSignals(True)
        self.display.setText(initial_text)
        self.display.blockSignals(False)
        self.display.setPlaceholderText(placeholder)
        self._title_lbl.setText("Buscar juego")
        self._build_keys()
        self.show(); self.raise_()
        self.display.setFocus()
        self.display.setCursorPosition(len(initial_text))
        self._effect.setOpacity(0.0)
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(200)
        anim.setStartValue(0.0); anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(); self._anim = anim

    def set_result_count(self, count: int):
        """Llamado desde game_grid para mostrar cuántos juegos coinciden."""
        self._result_count = count
        if not self._text:
            self._result_lbl.setText("")
        elif count == 0:
            self._result_lbl.setText("Sin resultados")
            self._result_lbl.setStyleSheet(
                "color:#FF6B6B; font-size:13px; font-weight:700; background:transparent;")
        else:
            s = "s" if count != 1 else ""
            self._result_lbl.setText(f"{count} juego{s} encontrado{s}")
            self._result_lbl.setStyleSheet(
                f"color:{THEME['accent']}; font-size:13px; font-weight:700; background:transparent;")

    def close_kb(self):
        self._cancel()

    # ── Navegación con mando ─────────────────────────────────────────────────

    def _proportional_col(self, to_row: int) -> int:
        """Mapea la columna actual proporcionalmente a la fila destino."""
        from_len = len(self._btns[self._sel_row])
        to_len   = len(self._btns[to_row])
        if from_len == to_len:
            return min(self._sel_col, to_len - 1)
        ratio = self._sel_col / (from_len - 1) if from_len > 1 else 0
        return round(ratio * (to_len - 1))

    def navigate(self, direction: str):
        if direction == "UP":
            if self._sel_row > 0:
                new_row = self._sel_row - 1
                self._sel_col = self._proportional_col(new_row)
                self._sel_row = new_row
        elif direction == "DOWN":
            if self._sel_row < len(self._btns) - 1:
                new_row = self._sel_row + 1
                self._sel_col = self._proportional_col(new_row)
                self._sel_row = new_row
        elif direction == "LEFT":
            if self._sel_col > 0:
                self._sel_col -= 1
            else:
                # Wrap: ir al final de la misma fila
                self._sel_col = len(self._btns[self._sel_row]) - 1
        elif direction == "RIGHT":
            if self._sel_col < len(self._btns[self._sel_row]) - 1:
                self._sel_col += 1
            else:
                # Wrap: ir al principio de la misma fila
                self._sel_col = 0
        self._highlight()

    def accept(self):
        key = self._btns[self._sel_row][self._sel_col].text()
        self._press(key)

    def handle_gamepad_button(self, button: str):
        if button == "ACCEPT":
            self.accept()
        elif button == "BACK":
            # ○ en mando = borrar última letra (no cancelar)
            if self._text:
                self._press("⌫")
            else:
                self._cancel()
        elif button == "MENU":
            self._cancel()

    def handle_gamepad_move(self, direction: str):
        self.navigate(direction)

    # ── Lógica de teclas ─────────────────────────────────────────────────────

    def _confirm(self):
        self.hide()
        self.text_entered.emit(self.display.text())

    def _cancel(self):
        self.hide()
        self.cancelled.emit()

    def _press(self, key: str):
        if key == "✓ OK":
            self._confirm()
        elif key == "⌫":
            self._text = self._text[:-1]
            self._update_display(self._text)
        elif key == "ESPACIO":
            self._text += " "
            self._update_display(self._text)
        elif key == "LIMPIAR":
            self._text = ""
            self._update_display(self._text)
        elif key in ("ABC", "abc"):
            self._upper = not self._upper
            # Mantener posición proporcional al reconstruir
            old_row = self._sel_row
            old_col = self._sel_col
            self._build_keys()
            self._sel_row = min(old_row, len(self._btns) - 1)
            self._sel_col = min(old_col, len(self._btns[self._sel_row]) - 1)
            self._highlight()
        else:
            self._text += key
            self._update_display(self._text)

    def _update_display(self, text: str):
        self.display.blockSignals(True)
        self.display.setText(text)
        self.display.setCursorPosition(len(text))
        self.display.blockSignals(False)
        self.text_changed.emit(text)

    # ── Layout ───────────────────────────────────────────────────────────────

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.overlay.setGeometry(0, 0, self.width(), self.height())
        pw = self.panel.width()
        ph = self.panel.sizeHint().height()
        x  = (self.width() - pw) // 2
        y  = self.height() - ph - 30
        self.panel.move(x, max(20, y))
