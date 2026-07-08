"""
controller_hints.py
Barra de hints de botones del mando visible en la parte inferior.
"""
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


# ── Definición de botones ─────────────────────────────────────────────────────
# (símbolo, color texto, color fondo, circular?)
BTN_STYLES = {
    # ── Botones de cara PlayStation — círculos de colores oficiales ───────────
    "X":       ("✕",  "#5BA4E8", "#0D1B2E", True),
    "O":       ("○",  "#E05555", "#2E0D0D", True),
    "T":       ("△",  "#4DC88A", "#0D2E1C", True),
    "S":       ("□",  "#A87FD4", "#1A0D30", True),
    "✕":       ("✕",  "#5BA4E8", "#0D1B2E", True),
    "○":       ("○",  "#E05555", "#2E0D0D", True),
    "△":       ("△",  "#4DC88A", "#0D2E1C", True),
    "□":       ("□",  "#A87FD4", "#1A0D30", True),
    # ── Joysticks analógicos — círculo con punto central ─────────────────────
    "LS":      ("⊙",  "#DDDDDD", "#252535", True),   # Left Stick
    "RS":      ("⊙",  "#AAAAAA", "#252535", True),   # Right Stick
    "L3":      ("⊙",  "#DDDDDD", "#252535", True),   # L3 = pulsar LS
    "R3":      ("⊙",  "#AAAAAA", "#252535", True),   # R3 = pulsar RS
    # ── D-pad — píldora con flechas ───────────────────────────────────────────
    "DPAD":    ("✛",  "#BBBBBB", "#1E1E2E", False),
    "↑":       ("↑",  "#BBBBBB", "#1E1E2E", False),
    "↓":       ("↓",  "#BBBBBB", "#1E1E2E", False),
    "←":       ("←",  "#BBBBBB", "#1E1E2E", False),
    "→":       ("→",  "#BBBBBB", "#1E1E2E", False),
    "↕":       ("↕",  "#BBBBBB", "#1E1E2E", False),
    "←→":      ("← →","#BBBBBB", "#1E1E2E", False),
    # ── Gatillos / bumpers ────────────────────────────────────────────────────
    "L1":      ("L1", "#DDDDDD", "#252535", False),
    "R1":      ("R1", "#DDDDDD", "#252535", False),
    "L2":      ("L2", "#DDDDDD", "#252535", False),
    "R2":      ("R2", "#DDDDDD", "#252535", False),
    # ── Botones de sistema ────────────────────────────────────────────────────
    "OPTIONS": ("≡",  "#DDDDDD", "#252535", False),
    "START":   ("≡",  "#DDDDDD", "#252535", False),
    "SELECT":  ("⊟",  "#DDDDDD", "#252535", False),
    "CREATE":  ("—",  "#DDDDDD", "#252535", False),
    "—":       ("—",  "#DDDDDD", "#252535", False),
}


def make_hint_badge(btn_key: str) -> QWidget:
    """
    Crea un widget de badge para el botón indicado.
    - Botones de cara PS (X/O/△/□): círculo de color oficial.
    - Joysticks (LS/RS): círculo gris con letra pequeña debajo.
    - Resto (L1, OPTIONS, D-pad…): píldora oscura con texto claro.
    """
    info = BTN_STYLES.get(btn_key)
    if info:
        sym, fg, bg, circular = info
    else:
        sym, fg, bg, circular = btn_key, "#CCCCCC", "#252535", False

    # Joysticks analógicos: badge con símbolo + sub-etiqueta "LS" / "RS"
    if btn_key in ("LS", "RS", "L3", "R3"):
        w = QWidget()
        w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        w.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)

        circle = QLabel("⊙")
        circle.setFixedSize(22, 22)
        circle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        circle.setStyleSheet(f"""
            QLabel {{
                background: {bg};
                color: {fg};
                border: 1.5px solid rgba(255,255,255,0.25);
                border-radius: 11px;
                font-size: 13px;
                font-weight: 400;
            }}
        """)
        sub = QLabel(btn_key)
        sub.setStyleSheet(
            f"color: rgba(255,255,255,0.50); font-size: 8px; "
            f"font-weight: 700; background: transparent;")
        lay.addWidget(circle)
        lay.addWidget(sub)
        return w

    badge = QLabel(sym)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

    if circular:
        # Círculo perfecto — botones de cara PS
        badge.setFixedSize(22, 22)
        badge.setStyleSheet(f"""
            QLabel {{
                background: {bg};
                color: {fg};
                border: 1.5px solid {fg};
                border-radius: 11px;
                font-size: 10px;
                font-weight: 900;
            }}
        """)
    else:
        # Píldora oscura — gatillos, sistema, D-pad
        badge.setStyleSheet(f"""
            QLabel {{
                background: {bg};
                color: {fg};
                border: 1px solid rgba(255,255,255,0.18);
                border-radius: 5px;
                font-size: 9px;
                font-weight: 800;
                padding: 1px 7px;
                min-width: 16px;
                min-height: 16px;
            }}
        """)

    return badge


def _btn_widget(btn_key: str, label: str) -> QWidget:
    w = QWidget()
    w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    w.setStyleSheet("background: transparent;")
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(6)

    lay.addWidget(make_hint_badge(btn_key))

    txt = QLabel(label)
    txt.setStyleSheet(
        "color: rgba(255,255,255,0.55); font-size: 11px; "
        "font-weight: 500; background: transparent;")
    lay.addWidget(txt)
    return w


class ControllerHints(QWidget):
    def __init__(self, hints: list[tuple[str, str]], parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 rgba(4,6,10,0), stop:1 rgba(4,6,10,200));
        """)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(24, 0, 24, 8)
        lay.setSpacing(20)
        lay.addStretch()
        for btn_key, label in hints:
            lay.addWidget(_btn_widget(btn_key, label))
        lay.addStretch()

    def update_hints(self, hints: list[tuple[str, str]]):
        while self.layout().count():
            item = self.layout().takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        lay = self.layout()
        lay.addStretch()
        for btn_key, label in hints:
            lay.addWidget(_btn_widget(btn_key, label))
        lay.addStretch()
