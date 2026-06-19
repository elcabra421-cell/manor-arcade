"""
controller_hints.py
Barra de hints de botones del mando visible en la parte inferior.
"""
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QFrame
from PyQt6.QtCore import Qt


# Botones PlayStation con colores oficiales
BTN_STYLES = {
    "X":      ("✕", "#5B9BD5", "#0D2137"),
    "O":      ("○", "#D55B5B", "#370D0D"),
    "T":      ("△", "#5BBF8A", "#0D3722"),
    "S":      ("□", "#A07FBF", "#1E0D37"),
    "↕":      ("↕", "#999",    "#1A1A1A"),
    "↑":      ("↑", "#999",    "#1A1A1A"),
    "↓":      ("↓", "#999",    "#1A1A1A"),
    "←":      ("←", "#999",    "#1A1A1A"),
    "→":      ("→", "#999",    "#1A1A1A"),
    "L1":     ("L1","#888",    "#1A1A1A"),
    "R1":     ("R1","#888",    "#1A1A1A"),
    "START":  ("≡",  "#888",   "#1A1A1A"),
    "SELECT": ("⊡",  "#888",   "#1A1A1A"),
    "□":      ("□", "#A07FBF", "#1E0D37"),
}


def _btn_widget(btn_key: str, label: str) -> QWidget:
    w = QWidget()
    w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    w.setStyleSheet("background: transparent;")
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(6)

    icon, fg, bg = BTN_STYLES.get(btn_key, (btn_key, "#888", "#1A1A1A"))

    # Badge — tamaño automático según contenido, sin fixed size
    badge = QLabel(f" {icon} ")
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setStyleSheet(f"""
        QLabel {{
            background: {bg};
            color: {fg};
            border: 1px solid {fg};
            border-radius: 9px;
            font-size: 11px;
            font-weight: 900;
            padding: 2px 6px;
            min-width: 18px;
            min-height: 18px;
        }}
    """)

    txt = QLabel(label)
    txt.setStyleSheet(
        "color: rgba(255,255,255,0.55); font-size: 11px; "
        "font-weight: 500; background: transparent;")

    lay.addWidget(badge)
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