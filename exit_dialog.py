"""
exit_dialog.py — Diálogo de salida limpio y moderno.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtSignal, QRectF, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap, QBrush
from PyQt6.QtWidgets import QGraphicsOpacityEffect
from theme_manager import THEME


def _make_power_icon(size: int, color: str) -> QPixmap:
    """Ícono de power clásico: arco casi completo + línea vertical central."""
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    qc = QColor(color)
    pen_w = max(2, int(size * 0.095))

    # Glow exterior suave
    glow_pen = QPen(QColor(qc.red(), qc.green(), qc.blue(), 55), pen_w + 4,
                    Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(glow_pen)
    margin = size * 0.14
    arc_rect = QRectF(margin, margin, size - margin * 2, size - margin * 2)
    gap_deg = 38           # grados de apertura a cada lado del tope (12 en punto)
    start   = int((90 + gap_deg) * 16)
    span    = int((360 - gap_deg * 2) * 16)
    p.drawArc(arc_rect, start, span)

    # Arco principal
    pen = QPen(qc, pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawArc(arc_rect, start, span)

    # Línea vertical central a través de la brecha
    cx = size / 2
    top_y   = margin * 0.6           # un poco por encima del arco
    mid_y   = size / 2 + pen_w * 0.6 # un poco por debajo del centro
    p.drawLine(QPointF(cx, top_y), QPointF(cx, mid_y))

    p.end()
    return px


class ExitDialog(QWidget):
    confirmed = pyqtSignal()
    cancelled = pyqtSignal()
    minimized = pyqtSignal()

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

        # Tarjeta central
        self.card = QWidget(self)
        self.card.setFixedSize(480, 300)
        self.card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.card.setStyleSheet("""
            QWidget#exitCard {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 rgba(18,22,36,0.99),
                    stop:1 rgba(8,11,20,0.99));
                border-radius: 22px;
                border: 1px solid rgba(255,255,255,0.07);
            }
        """)
        self.card.setObjectName("exitCard")

        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(40, 34, 40, 28)
        lay.setSpacing(0)
        lay.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # Ícono de power con contenedor de glow
        icon_container = QWidget()
        icon_container.setFixedSize(72, 72)
        icon_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        icon_container.setStyleSheet(f"""
            QWidget {{
                background: rgba(212,175,55,0.08);
                border-radius: 36px;
                border: 1px solid rgba(212,175,55,0.22);
            }}
        """)
        icon_inner_lay = QVBoxLayout(icon_container)
        icon_inner_lay.setContentsMargins(0, 0, 0, 0)
        icon_lbl = QLabel()
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setPixmap(_make_power_icon(40, THEME['accent']))
        icon_lbl.setStyleSheet("background:transparent;")
        icon_inner_lay.addWidget(icon_lbl)

        lay.addWidget(icon_container, alignment=Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(18)

        # Título
        title = QLabel("¿Salir de Manor Arcade?")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "color:#ffffff; font-size:18px; font-weight:700;"
            " background:transparent; letter-spacing:0.3px;")
        lay.addWidget(title)
        lay.addSpacing(7)

        # Subtítulo
        sub = QLabel("Podrás continuar donde lo dejaste.")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(
            "color:rgba(255,255,255,0.35); font-size:12px; background:transparent;")
        lay.addWidget(sub)
        lay.addSpacing(26)

        # Botones
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        btn_row.setContentsMargins(0, 0, 0, 0)

        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.setFixedHeight(40)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1.5px solid rgba(255,255,255,0.2);
                border-radius: 20px;
                color: rgba(255,255,255,0.65);
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                border-color: rgba(255,255,255,0.45);
                background: rgba(255,255,255,0.07);
                color: rgba(255,255,255,0.9);
            }
            QPushButton:pressed {
                background: rgba(255,255,255,0.04);
            }
        """)
        self.btn_cancel.clicked.connect(self._cancel)

        self.btn_minimize = QPushButton("Minimizar")
        self.btn_minimize.setFixedHeight(40)
        self.btn_minimize.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_minimize.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #2A5298, stop:1 #1E3C7A);
                border: none;
                border-radius: 20px;
                color: #ffffff;
                font-size: 13px;
                font-weight: 700;
                letter-spacing: 0.3px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #3464B8, stop:1 #2A5298);
            }
            QPushButton:pressed {
                background: #1A3060;
            }
        """)
        self.btn_minimize.clicked.connect(self._minimize)

        self.btn_exit = QPushButton("Salir")
        self.btn_exit.setFixedHeight(40)
        self.btn_exit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_exit.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #C0352E, stop:1 #9E2319);
                border: none;
                border-radius: 20px;
                color: #ffffff;
                font-size: 13px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #D9403A, stop:1 #B22B22);
            }
            QPushButton:pressed {
                background: #8E1F1A;
            }
        """)
        self.btn_exit.clicked.connect(self._confirm)

        btn_row.addWidget(self.btn_cancel,   stretch=1)
        btn_row.addWidget(self.btn_minimize, stretch=1)
        btn_row.addWidget(self.btn_exit,     stretch=1)
        lay.addLayout(btn_row)
        lay.addSpacing(16)

        # Hint gamepad
        hint = QLabel("B Cancelar   ☰ Minimizar   A Salir")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(
            "color:rgba(255,255,255,0.2); font-size:10px;"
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
        self.overlay.setStyleSheet("background: rgba(0,0,0,160);")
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

    def _minimize(self):
        self.hide_dialog(self.minimized.emit)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Escape, Qt.Key.Key_B):
            self._cancel()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_A):
            self._confirm()
        elif event.key() == Qt.Key.Key_M:
            self._minimize()

    def handle_gamepad_button(self, button: str):
        if button == "ACCEPT":
            self._confirm()
        elif button == "BACK":
            self._cancel()
        elif button == "MENU":
            self._minimize()
