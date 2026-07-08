"""
game_settings_dialog.py
Overlay de ajustes por juego individual — sobreescribe los ajustes de consola
solo para este juego. Se abre desde el panel de info con el botón ⚙.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QCheckBox, QScrollArea,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor
from theme_manager import THEME
from favorites_manager import get_game_settings, save_game_settings, has_game_settings


def _get_monitor_opts() -> list[str]:  # kept for compatibility, not used in UI
    try:
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        if screens:
            result = []
            for i, s in enumerate(screens):
                g = s.geometry()
                result.append(f"Monitor {i+1}  ({g.width()}×{g.height()})")
            return result
    except Exception:
        pass
    return ["Monitor 1", "Monitor 2"]

# Opciones disponibles para sobreescribir por juego
# (subconjunto de lo que tiene cada consola; se filtra según el sistema)
_RESOLUTION_OPTS = {
    "ps2":  ["Usar ajuste de consola", "1x (Nativa)", "2x (720p)", "3x (1080p)", "4x", "6x", "8x"],
    "ps1":  ["Usar ajuste de consola", "1x (Nativa)", "2x", "3x (1080p)", "4x", "6x", "8x"],
    "psp":  ["Usar ajuste de consola", "1x (Nativa)", "2x", "3x", "4x", "5x"],
    "gamecube": ["Usar ajuste de consola", "Auto", "1x (Nativa)", "2x (720p)", "3x (1080p)", "4x"],
    "wii":  ["Usar ajuste de consola", "Auto", "1x (Nativa)", "2x (720p)", "3x (1080p)", "4x"],
    "nes":  ["Usar ajuste de consola", "1x", "2x", "3x", "4x"],
    "snes": ["Usar ajuste de consola", "1x", "2x", "3x", "4x"],
    "gba":  ["Usar ajuste de consola", "1x", "2x", "3x", "4x"],
    "n64":  ["Usar ajuste de consola"],
    "nds":  ["Usar ajuste de consola"],
    "genesis":  ["Usar ajuste de consola"],
    "dreamcast": ["Usar ajuste de consola", "1x (Nativa)", "2x", "3x", "4x"],
}

_ASPECT_OPTS = ["Usar ajuste de consola", "Auto", "4:3", "16:9"]

_SYSTEMS_WITH_BIOS = {"ps2", "ps1", "gba"}
_SYSTEMS_WITH_RESOLUTION = {"ps2", "ps1", "psp", "gamecube", "wii", "nes", "snes", "gba", "dreamcast"}
_SYSTEMS_WITH_ASPECT = {"ps2", "ps1", "snes", "nes", "gba", "genesis", "dreamcast"}


class _Row(QWidget):
    """Fila de opción individual."""
    def __init__(self, label: str, control: QWidget):
        super().__init__()
        self.setFixedHeight(50)
        self.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 0)
        lbl = QLabel(label)
        lbl.setStyleSheet(
            f"color:{THEME['text_primary']}; font-size:13px; font-weight:600;"
            " background:transparent;")
        lay.addWidget(lbl, stretch=1)
        lay.addWidget(control)

    @staticmethod
    def combo(options: list[str], current: str) -> "tuple[_Row, QComboBox]":
        cb = QComboBox()
        cb.addItems(options)
        if current in options:
            cb.setCurrentText(current)
        cb.setFixedSize(190, 34)
        cb.setStyleSheet(f"""
            QComboBox {{
                background: rgba(255,255,255,0.07);
                border: none; border-radius: 10px;
                color: {THEME['accent']}; font-size: 12px; font-weight: 700;
                padding: 0 12px;
            }}
            QComboBox::drop-down {{ border: none; width: 20px; }}
            QComboBox QAbstractItemView {{
                background: #0E1420; color: {THEME['text_primary']};
                selection-background-color: {THEME['accent_dim']};
                border-radius: 8px;
            }}
        """)
        return cb

    @staticmethod
    def toggle(checked: bool) -> QCheckBox:
        cb = QCheckBox()
        cb.setChecked(checked)
        cb.setStyleSheet(f"""
            QCheckBox::indicator {{
                width: 42px; height: 22px; border-radius: 11px;
                background: rgba(255,255,255,0.10);
            }}
            QCheckBox::indicator:checked {{
                background: {THEME['accent']};
            }}
        """)
        return cb


class GameSettingsDialog(QWidget):
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
        self._rom_path: str = ""
        self._system: str = ""
        self._title: str = ""
        self._controls: dict = {}
        self._card: QWidget | None = None
        self._effect = QGraphicsOpacityEffect()
        self._effect.setOpacity(0.0)
        self.hide()

    # ── API pública ──────────────────────────────────────────────────────────

    def open_for(self, title: str, system_folder: str, rom_path: str):
        self._rom_path   = rom_path
        self._system     = system_folder
        self._title      = title
        self._controls   = {}
        self._rebuild()
        self.show_dialog()

    def get_overrides(self) -> dict:
        """Retorna solo las claves cuyo valor NO es 'Usar ajuste de consola'."""
        result = {}
        for key, ctrl in self._controls.items():
            if isinstance(ctrl, QComboBox):
                val = ctrl.currentText()
                if not val.startswith("Usar ajuste"):
                    result[key] = val
            elif isinstance(ctrl, QCheckBox):
                result[key] = ctrl.isChecked()
        return result

    # ── Construcción ─────────────────────────────────────────────────────────

    def _rebuild(self):
        # Eliminar card anterior
        if self._card:
            self._card.deleteLater()
            self._card = None

        saved = get_game_settings(self._rom_path)
        sys = self._system

        self._card = QWidget(self)
        self._card.setFixedWidth(440)
        self._card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._card.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 rgba(14,18,28,0.98), stop:1 rgba(6,9,16,0.99));
            border-radius: 20px;
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(60); shadow.setColor(QColor(0, 0, 0, 200))
        shadow.setOffset(0, 16)
        self._card.setGraphicsEffect(shadow)
        self._card.setGraphicsEffect(self._effect)

        lay = QVBoxLayout(self._card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Cabecera
        hdr = QWidget()
        hdr.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hdr.setStyleSheet("background: rgba(255,255,255,0.03); border-radius: 20px 20px 0 0;")
        hdr.setFixedHeight(62)
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(20, 0, 16, 0)

        icon = QLabel("⚙")
        icon.setStyleSheet(f"font-size:18px; color:{THEME['accent']}; background:transparent;")
        hl.addWidget(icon)
        hl.addSpacing(8)

        col = QVBoxLayout(); col.setSpacing(1)
        t = QLabel("Ajustes del juego")
        t.setStyleSheet(f"font-size:13px; font-weight:800; color:{THEME['text_primary']}; background:transparent;")
        s = QLabel(self._title[:42] + ("…" if len(self._title) > 42 else ""))
        s.setStyleSheet(f"font-size:10px; color:{THEME['text_dim']}; background:transparent;")
        col.addWidget(t); col.addWidget(s)
        hl.addLayout(col, stretch=1)

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(32, 32)
        close_btn.setStyleSheet(f"""
            QPushButton {{ background:transparent; border:none;
                color:rgba(255,255,255,0.35); font-size:14px; border-radius:16px; }}
            QPushButton:hover {{ background:rgba(255,255,255,0.08); color:#fff; }}
        """)
        close_btn.clicked.connect(self._close_clicked)
        hl.addWidget(close_btn)
        lay.addWidget(hdr)

        # Aviso si tiene ajustes guardados
        if has_game_settings(self._rom_path):
            badge = QLabel("⚡ Este juego tiene ajustes personalizados activos")
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setStyleSheet(
                f"background: {THEME['accent_dim']}; color:{THEME['accent']};"
                " font-size:10px; font-weight:700; padding: 6px; background:transparent;"
                f" letter-spacing:0.5px;")
            lay.addWidget(badge)

        # Separador
        self._add_sep(lay)

        # ── Opciones ──────────────────────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        content = QWidget(); content.setStyleSheet("background:transparent;")
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(0, 4, 0, 4)
        c_lay.setSpacing(0)

        rows_added = 0

        # Resolución
        if sys in _SYSTEMS_WITH_RESOLUTION:
            opts = _RESOLUTION_OPTS.get(sys, ["Usar ajuste de consola"])
            if len(opts) > 1:
                cur = saved.get("resolution_override", "Usar ajuste de consola")
                ctrl = _Row.combo(opts, cur)
                self._controls["resolution_override"] = ctrl
                row = _Row("Resolución interna", ctrl)
                c_lay.addWidget(row)
                self._add_row_sep(c_lay)
                rows_added += 1

        # Relación de aspecto
        if sys in _SYSTEMS_WITH_ASPECT:
            cur = saved.get("aspect_override", "Usar ajuste de consola")
            ctrl = _Row.combo(_ASPECT_OPTS, cur)
            self._controls["aspect_override"] = ctrl
            row = _Row("Relación de aspecto", ctrl)
            c_lay.addWidget(row)
            self._add_row_sep(c_lay)
            rows_added += 1

        # Saltar BIOS
        if sys in _SYSTEMS_WITH_BIOS:
            cur = saved.get("skip_bios", None)
            ctrl = _Row.toggle(cur if cur is not None else True)
            self._controls["skip_bios"] = ctrl
            row = _Row("Arranque rápido (saltar BIOS)", ctrl)
            c_lay.addWidget(row)
            self._add_row_sep(c_lay)
            rows_added += 1

        # Filtrado bilineal
        cur = saved.get("bilinear", None)
        ctrl = _Row.toggle(cur if cur is not None else True)
        self._controls["bilinear"] = ctrl
        c_lay.addWidget(_Row("Filtrado bilineal", ctrl))
        self._add_row_sep(c_lay)
        rows_added += 1

        if rows_added == 0:
            msg = QLabel("No hay ajustes disponibles\npara esta consola")
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            msg.setStyleSheet(f"color:{THEME['text_dim']}; font-size:12px; background:transparent;")
            c_lay.addWidget(msg)

        c_lay.addStretch()
        scroll.setWidget(content)
        scroll.setFixedHeight(min(rows_added * 52 + 16, 320))
        lay.addWidget(scroll)

        self._add_sep(lay)

        # Botones inferiores
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(16, 12, 16, 16)
        btn_row.setSpacing(8)

        btn_reset = QPushButton("Restablecer")
        btn_reset.setFixedHeight(40)
        btn_reset.setStyleSheet(f"""
            QPushButton {{ background:rgba(255,255,255,0.06); border:none;
                border-radius:18px; color:rgba(255,255,255,0.50); font-size:12px; font-weight:600; }}
            QPushButton:hover {{ background:rgba(255,255,255,0.11); color:#fff; }}
        """)
        btn_reset.clicked.connect(self._reset)

        btn_save = QPushButton("💾  Guardar")
        btn_save.setFixedHeight(40)
        btn_save.setStyleSheet(f"""
            QPushButton {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 #E8C94A, stop:1 {THEME['accent']});
                border:none; border-radius:18px; color:#0A0800;
                font-size:12px; font-weight:800; }}
            QPushButton:hover {{ background: {THEME['accent_hover']}; }}
        """)
        btn_save.clicked.connect(self._save)

        btn_row.addWidget(btn_reset, stretch=1)
        btn_row.addWidget(btn_save, stretch=2)
        lay.addLayout(btn_row)

        self._card.adjustSize()
        self._position_card()

    def _add_sep(self, lay: QVBoxLayout):
        sep = QWidget(); sep.setFixedHeight(1)
        sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sep.setStyleSheet("background:rgba(255,255,255,0.05);")
        lay.addWidget(sep)

    def _add_row_sep(self, lay: QVBoxLayout):
        sep = QWidget(); sep.setFixedHeight(1)
        sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sep.setStyleSheet("background:rgba(255,255,255,0.04);")
        lay.addWidget(sep)

    def _position_card(self):
        if not self._card:
            return
        self._card.adjustSize()
        x = (self.width() - self._card.width()) // 2
        y = (self.height() - self._card.height()) // 2
        self._card.move(x, y)

    # ── Acciones ─────────────────────────────────────────────────────────────

    def _save(self):
        overrides = self.get_overrides()
        save_game_settings(self._rom_path, overrides)
        self.hide_dialog()
        self.closed.emit()

    def _reset(self):
        save_game_settings(self._rom_path, {})
        self.hide_dialog()
        self.closed.emit()

    def _close_clicked(self):
        self.hide_dialog()

    # ── Animación ─────────────────────────────────────────────────────────────

    def show_dialog(self):
        self._effect.setOpacity(0.0)
        if self._card:
            self._card.setGraphicsEffect(self._effect)
        self.show(); self.raise_()
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(160); anim.setStartValue(0.0); anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(); self._anim = anim

    def hide_dialog(self):
        anim = QPropertyAnimation(self._effect, b"opacity")
        anim.setDuration(120); anim.setStartValue(1.0); anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.InCubic)
        anim.finished.connect(self.hide)
        anim.start(); self._anim = anim

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_card()

    def mousePressEvent(self, event):
        if self._card and not self._card.geometry().contains(event.pos()):
            self.hide_dialog()

    def handle_gamepad_button(self, button: str):
        if button == "BACK":
            self.hide_dialog()
