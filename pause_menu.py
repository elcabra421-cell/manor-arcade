"""
pause_menu.py — Menú de pausa estilo RetroBat: ancho, compacto, centrado.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QStackedWidget, QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QRect
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QGraphicsOpacityEffect
from theme_manager import THEME


MENU_ITEMS = [
    ("🎮", "Volver atrás",          "resume"),
    ("🖼️", "Portadas",              "scraper"),
    ("📊", "Estadísticas",          "stats"),
    ("🔄", "Actualizaciones",       "updates"),
    ("⭐", "Favoritos",             "favorites"),
    ("🔇", "Sin sonido navegación", "sound"),
    ("🎛️", "Consola",               "console_settings"),
    ("⚙️", "Ajustes",               "settings"),
    ("✕",  "Cerrar Manor Arcade",   "quit"),
]

SIDE_MARGIN = 60    # margen lateral
CONTENT_W   = 900   # ancho modo contenido embebido
CONTENT_H_RATIO = 0.85  # altura modo contenido (% de pantalla)


class ItemButton(QWidget):
    clicked = pyqtSignal()

    def __init__(self, icon: str, text: str, action: str):
        super().__init__()
        self.action  = action
        self._active = False
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(90)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 14, 12, 14)
        lay.setSpacing(8)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._icon_lbl = QLabel(icon)
        self._icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_lbl.setStyleSheet("font-size:28px; background:transparent;")

        self._txt_lbl = QLabel(text)
        self._txt_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._txt_lbl.setWordWrap(True)
        self._txt_lbl.setStyleSheet(
            f"font-size:10px; font-weight:600; background:transparent; "
            f"color:{THEME['text_dim']};")

        lay.addWidget(self._icon_lbl)
        lay.addWidget(self._txt_lbl)
        self._refresh()

    def set_active(self, v: bool):
        self._active = v
        self._refresh()

    def setText(self, text: str):
        self._txt_lbl.setText(text.strip())

    def set_icon(self, icon: str):
        self._icon_lbl.setText(icon)

    def text(self) -> str:
        return self._txt_lbl.text()

    def _refresh(self):
        if self._active:
            self.setStyleSheet(f"""
                ItemButton {{
                    background: {THEME['accent_dim']};
                    border: 2px solid {THEME['accent']};
                    border-radius: 14px;
                }}
            """)
            self._txt_lbl.setStyleSheet(
                f"font-size:11px; font-weight:700; background:transparent; "
                f"color:{THEME['accent']};")
            self._icon_lbl.setStyleSheet("font-size:30px; background:transparent;")
        else:
            self.setStyleSheet("""
                ItemButton {
                    background: transparent;
                    border: 2px solid transparent;
                    border-radius: 14px;
                }
                ItemButton:hover {
                    background: rgba(255,255,255,0.04);
                    border-color: rgba(255,255,255,0.08);
                }
            """)
            self._txt_lbl.setStyleSheet(
                f"font-size:11px; font-weight:600; background:transparent; "
                f"color:{THEME['text_dim']};")
            self._icon_lbl.setStyleSheet("font-size:28px; background:transparent;")

    def mousePressEvent(self, e):
        self.clicked.emit()


class PauseMenu(QWidget):
    action = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self._selected   = 0
        self._in_content = False
        self._build_ui()
        self.hide()

    # ─────────────────────────────────────────────────────────────────────────
    #  BUILD
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.overlay = QWidget(self)
        self.overlay.setStyleSheet("background: rgba(0,0,0,185);")

        self.panel = QWidget(self)
        self.panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.panel.setStyleSheet(f"""
            QWidget {{
                background: {THEME['gradient_bg']};
                border-radius: 20px;
            }}
        """)

        lay = QVBoxLayout(self.panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._views = QStackedWidget()
        self._views.setStyleSheet("background: transparent;")
        lay.addWidget(self._views)

        self._build_menu_view()
        self._build_content_view()

        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(0.0)
        self.panel.setGraphicsEffect(self._effect)

        self._select(0)

    def _build_menu_view(self):
        view = QWidget()
        view.setStyleSheet("background: transparent;")
        root = QVBoxLayout(view)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Cabecera ──────────────────────────────────────────────────────
        hdr = QWidget()
        hdr.setFixedHeight(52)
        hdr.setStyleSheet(f"""
            background: rgba(255,255,255,0.03);
            border-radius: 20px 20px 0 0;
            border-bottom: 1px solid rgba(255,255,255,0.06);
        """)
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(28, 0, 28, 0)

        logo = QLabel()
        px = QPixmap("assets/logos/torres_logo.png")
        if not px.isNull():
            logo.setPixmap(px.scaled(130, 36,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("MANOR ARCADE")
            logo.setStyleSheet(f"color:{THEME['accent']}; font-size:14px; font-weight:900; "
                               f"letter-spacing:3px; background:transparent;")
        hl.addWidget(logo)
        hl.addStretch()

        paused = QLabel("⏸  EN PAUSA")
        paused.setStyleSheet(f"color:{THEME['text_dim']}; font-size:10px; font-weight:700; "
                              f"letter-spacing:3px; background:transparent;")
        hl.addWidget(paused)
        root.addWidget(hdr)

        # ── Items en fila ─────────────────────────────────────────────────
        items_w = QWidget()
        items_w.setStyleSheet("background: transparent;")
        items_lay = QHBoxLayout(items_w)
        items_lay.setContentsMargins(20, 10, 20, 10)
        items_lay.setSpacing(6)

        self._buttons: list[ItemButton] = []
        for icon, text, act in MENU_ITEMS:
            btn = ItemButton(icon, text, act)
            btn.clicked.connect(lambda a=act: self._trigger(a))
            self._buttons.append(btn)
            items_lay.addWidget(btn, stretch=1)

        root.addWidget(items_w)

        # ── Footer hints ──────────────────────────────────────────────────
        ftr = QWidget()
        ftr.setFixedHeight(32)
        ftr.setStyleSheet(f"""
            background: rgba(255,255,255,0.02);
            border-radius: 0 0 20px 20px;
            border-top: 1px solid rgba(255,255,255,0.05);
        """)
        fl = QHBoxLayout(ftr)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(16)
        fl.addStretch()
        from controller_hints import make_hint_badge
        for sym, lbl in [("LS", "Mover"), ("✕", "Seleccionar"), ("OPTIONS", "Cerrar")]:
            fl.addWidget(make_hint_badge(sym))
            t = QLabel(lbl)
            t.setStyleSheet(f"color:{THEME['text_dim']}; font-size:9px; background:transparent;")
            fl.addWidget(t)
        fl.addStretch()
        root.addWidget(ftr)

        self._views.addWidget(view)

    def _build_content_view(self):
        view = QWidget()
        view.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(view)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        back_bar = QWidget()
        back_bar.setFixedHeight(44)
        back_bar.setStyleSheet(f"""
            background: rgba(255,255,255,0.03);
            border-radius: 20px 20px 0 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        """)
        bl = QHBoxLayout(back_bar)
        bl.setContentsMargins(16, 0, 16, 0)

        self.btn_content_back = QPushButton("◀  Volver al menú")
        self.btn_content_back.setFixedHeight(30)
        self.btn_content_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_content_back.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['bg_card']}; border: none; border-radius: 8px;
                color: {THEME['text_secondary']}; font-size: 12px; font-weight: 600;
                padding: 0 12px;
            }}
            QPushButton:hover {{ background: {THEME['accent_dim']}; color: {THEME['accent']}; }}
        """)
        self.btn_content_back.clicked.connect(self.show_menu_view)
        bl.addWidget(self.btn_content_back)
        bl.addStretch()
        lay.addWidget(back_bar)

        self._content_container = QWidget()
        self._content_container.setStyleSheet("background: transparent;")
        self._content_layout = QVBoxLayout(self._content_container)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._content_container, stretch=1)

        self._views.addWidget(view)
        self._embedded_widget = None

    # ─────────────────────────────────────────────────────────────────────────
    #  POSICIONAMIENTO
    # ─────────────────────────────────────────────────────────────────────────

    def _menu_rect(self) -> QRect:
        """Panel menú: ancho total - margen lateral, compacto en altura."""
        pw = self.width() - SIDE_MARGIN * 2
        ph = 200   # altura fija compacta
        px = SIDE_MARGIN
        py = (self.height() - ph) // 2
        return QRect(px, py, pw, ph)

    def _content_rect(self) -> QRect:
        """Panel contenido: más ancho y alto para ajustes."""
        pw = min(CONTENT_W, self.width() - 64)
        ph = int(self.height() * CONTENT_H_RATIO)
        px = (self.width()  - pw) // 2
        py = (self.height() - ph) // 2
        return QRect(px, py, pw, ph)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.overlay.setGeometry(0, 0, self.width(), self.height())
        if self._in_content:
            self.panel.setGeometry(self._content_rect())
        else:
            self.panel.setGeometry(self._menu_rect())

    # ─────────────────────────────────────────────────────────────────────────
    #  VISTAS
    # ─────────────────────────────────────────────────────────────────────────

    def show_content_view(self, widget: QWidget):
        if self._embedded_widget is not None:
            self._content_layout.removeWidget(self._embedded_widget)
            self._embedded_widget.setParent(None)
        if hasattr(widget, "_theme_bg"):
            widget._theme_bg.hide()
        self._content_layout.addWidget(widget)
        self._embedded_widget = widget
        self._in_content = True
        self._views.setCurrentIndex(1)
        self._animate_to(self._content_rect())

    def show_menu_view(self):
        self._in_content = False
        self._views.setCurrentIndex(0)
        self._animate_to(self._menu_rect())

    def _animate_to(self, target: QRect):
        anim = QPropertyAnimation(self.panel, b"geometry")
        anim.setDuration(220)
        anim.setStartValue(self.panel.geometry())
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._geom_anim = anim

    # ─────────────────────────────────────────────────────────────────────────
    #  LÓGICA
    # ─────────────────────────────────────────────────────────────────────────

    def _trigger(self, action: str):
        if action in ("settings", "console_settings", "scraper"):
            self.action.emit(action)
        else:
            self.close_menu()
            self.action.emit(action)

    def _select(self, idx: int):
        for i, btn in enumerate(self._buttons):
            btn.set_active(i == idx)
        self._selected = idx

    def open_menu(self):
        self._in_content = False
        self._selected = 0
        self._select(0)
        self._views.setCurrentIndex(0)
        self.panel.setGeometry(self._menu_rect())
        self.show(); self.raise_()
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(200)
        anim.setStartValue(0.0); anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._open_anim = anim

    def close_menu(self):
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(150)
        anim.setStartValue(1.0); anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.finished.connect(self.hide)
        anim.start()
        self._close_anim = anim

    # Aliases para main.py
    def show_menu(self): self.open_menu()
    def hide_menu(self):  self.close_menu()

    # ── Gamepad ───────────────────────────────────────────────────────────────

    def navigate(self, direction: str):
        if self._in_content and self._embedded_widget:
            self._embedded_widget.handle_gamepad_move(direction)
            return
        n = len(self._buttons)
        if direction in ("LEFT", "UP"):
            self._select(max(0, self._selected - 1))
        elif direction in ("RIGHT", "DOWN"):
            self._select(min(n - 1, self._selected + 1))

    def accept(self):
        if self._in_content and self._embedded_widget:
            self._embedded_widget.handle_gamepad_button("ACCEPT")
        else:
            self._trigger(self._buttons[self._selected].action)

    def back(self):
        if self._in_content:
            self._embedded_widget.handle_gamepad_button("BACK")
        else:
            self.close_menu()

    def mousePressEvent(self, event):
        if not self.panel.geometry().contains(event.pos()):
            self.close_menu()
        else:
            super().mousePressEvent(event)