from controller_hints import ControllerHints
"""
console_settings.py
Pantalla de ajustes por consola — navegable con mando y ratón.
Igual que RetroBat: lista de consolas → seleccionar → ajustar opciones.
"""
import json
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFrame, QStackedWidget,
    QComboBox, QCheckBox, QSlider
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QPixmap
from config_writers import apply_settings
from theme_manager import THEME
from theme_background import ThemeBackground

SETTINGS_FILE = Path("data/console_settings.json")

# Detectar monitores disponibles
def _get_monitor_options():
    # Intento 1: Qt (siempre funciona cuando QApplication ya existe)
    try:
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        if screens and len(screens) > 0:
            opts = []
            for i, s in enumerate(screens):
                g = s.geometry()
                opts.append(f"Monitor {i+1}  ({g.width()}×{g.height()})")
            if len(opts) >= 1:
                return opts
    except Exception:
        pass
    # Intento 2: Win32 EnumDisplayMonitors
    try:
        import ctypes
        import sys as _sys
        if _sys.platform == "win32":
            rects = []
            MonitorEnumProc = ctypes.WINFUNCTYPE(
                ctypes.c_bool, ctypes.c_ulong, ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_long * 4), ctypes.c_double)
            def _cb(hMon, hDC, lpRect, data):
                r = lpRect.contents
                rects.append((r[2]-r[0], r[3]-r[1]))
                return True
            ctypes.windll.user32.EnumDisplayMonitors(None, None, MonitorEnumProc(_cb), 0)
            if rects:
                return [f"Monitor {i+1}  ({w}×{h})" for i,(w,h) in enumerate(rects)]
    except Exception:
        pass
    return ["Monitor 1", "Monitor 2"]

# Variable de módulo con valores seguros por defecto
# Se actualiza al abrir la pantalla de ajustes (cuando QApp ya existe)
_MONITOR_OPT = {
    "key":     "monitor",
    "label":   "Monitor de salida",
    "type":    "combo",
    "values":  ["Monitor 1", "Monitor 2"],
    "default": "Monitor 1",
}

# Definición de opciones por consola
# Solo se incluyen ajustes que el emulador realmente soporta vía config
CONSOLE_OPTIONS = {
    "ps2": {
        "name": "PlayStation 2",
        "options": [
            {"key": "resolution",   "label": "Resolución interna",
             "type": "combo",
             "values": ["1x (Nativa)", "2x (720p)", "3x (1080p)", "4x", "6x", "8x"],
             "default": "3x (1080p)"},
            {"key": "aspect",       "label": "Relación de aspecto",
             "type": "combo", "values": ["Auto", "4:3", "16:9"], "default": "Auto"},
            {"key": "bilinear",     "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            {"key": "anisotropic",  "label": "Filtrado anisotrópico",
             "type": "combo",
             "values": ["Off", "2x", "4x", "8x", "16x"], "default": "8x"},
            {"key": "vsync",        "label": "Sincronización vertical",
             "type": "bool", "default": False},
            {"key": "fullscreen",   "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "skip_bios",    "label": "Arranque rápido (saltar BIOS)",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "ps1": {
        "name": "PlayStation",
        "options": [
            {"key": "resolution",  "label": "Resolución interna",
             "type": "combo",
             "values": ["1x (Nativa)", "2x", "3x (1080p)", "4x"],
             "default": "2x"},
            {"key": "aspect",      "label": "Relación de aspecto",
             "type": "combo", "values": ["Auto", "4:3", "16:9"], "default": "Auto"},
            {"key": "bilinear",    "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "snes": {
        "name": "Super Nintendo",
        "options": [
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "bilinear",    "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            {"key": "aspect",      "label": "Relación de aspecto",
             "type": "combo", "values": ["4:3", "16:9"], "default": "4:3"},
            _MONITOR_OPT,
        ]
    },
    "n64": {
        "name": "Nintendo 64",
        "options": [
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "nes": {
        "name": "Nintendo",
        "options": [
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "bilinear",    "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "gamecube": {
        "name": "GameCube",
        "options": [
            {"key": "resolution",   "label": "Resolución interna",
             "type": "combo",
             "values": ["Auto", "1x (Nativa)", "2x (720p)", "3x (1080p)", "4x"],
             "default": "2x (720p)"},
            {"key": "bilinear",     "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            {"key": "anisotropic",  "label": "Filtrado anisotrópico",
             "type": "combo",
             "values": ["1x", "2x", "4x", "8x", "16x"], "default": "8x"},
            {"key": "fullscreen",   "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "skip_bios",    "label": "Saltar intro de GameCube",
             "type": "bool", "default": True},
            {"key": "fast_disc",    "label": "Velocidad de disco rápida",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "wii": {
        "name": "Wii",
        "options": [
            {"key": "resolution",  "label": "Resolución interna",
             "type": "combo",
             "values": ["Auto", "1x (Nativa)", "2x (720p)", "3x (1080p)", "4x"],
             "default": "2x (720p)"},
            {"key": "bilinear",    "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "skip_bios",   "label": "Saltar intro de Wii",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "psp": {
        "name": "PSP",
        "options": [
            {"key": "resolution",  "label": "Resolución interna",
             "type": "combo",
             "values": ["1x (Nativa)", "2x", "3x", "4x", "5x"], "default": "2x"},
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "vsync",       "label": "Sincronización vertical",
             "type": "bool", "default": False},
            {"key": "anisotropic", "label": "Filtrado anisotrópico",
             "type": "combo",
             "values": ["0", "2", "4", "8", "16"], "default": "4"},
        ]
    },
    "nds": {
        "name": "Nintendo DS",
        "options": [
            {"key": "bilinear",    "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            _MONITOR_OPT,
        ]
    },
    "gba": {
        "name": "Game Boy Advance",
        "options": [
            {"key": "resolution",  "label": "Escala",
             "type": "combo", "values": ["1x", "2x", "3x", "4x"], "default": "2x"},
            {"key": "bilinear",    "label": "Filtrado bilineal",
             "type": "bool", "default": True},
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "skip_bios",   "label": "Saltar BIOS",
             "type": "bool", "default": False},
            _MONITOR_OPT,
        ]
    },
    "genesis": {
        "name": "Sega Genesis",
        "options": [
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "aspect",      "label": "Relación de aspecto",
             "type": "combo", "values": ["4:3", "16:9", "Auto"], "default": "4:3"},
            _MONITOR_OPT,
        ]
    },
    "dreamcast": {
        "name": "Dreamcast",
        "options": [
            {"key": "fullscreen",  "label": "Pantalla completa",
             "type": "bool", "default": True},
            {"key": "resolution",  "label": "Resolución interna",
             "type": "combo",
             "values": ["1x (Nativa)", "2x", "3x", "4x"], "default": "2x"},
            _MONITOR_OPT,
        ]
    },
}


def load_console_settings() -> dict:
    if SETTINGS_FILE.exists():
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_console_settings(data: dict):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ── Fila de opción ────────────────────────────────────────────────────────────

class OptionRow(QWidget):
    changed = pyqtSignal()

    def __init__(self, opt: dict, current_value):
        super().__init__()
        self.opt = opt
        self.setStyleSheet("background: transparent;")
        self.setFixedHeight(52)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 0)
        lay.setSpacing(10)

        self.indicator = QLabel("▶")
        self.indicator.setFixedWidth(14)
        self.indicator.setStyleSheet(
            f"color: {THEME['accent']}; font-size: 13px; font-weight: 900; "
            f"background: transparent;")
        self.indicator.setVisible(False)
        lay.addWidget(self.indicator)

        lbl = QLabel(opt["label"])
        lbl.setStyleSheet(
            f"color: {THEME['text_primary']}; font-size: 14px; "
            f"font-weight: 600; background: transparent;")
        lay.addWidget(lbl, stretch=1)

        if opt["type"] == "bool":
            self.control = QCheckBox()
            self.control.setChecked(bool(current_value))
            self.control.setStyleSheet(f"""
                QCheckBox::indicator {{
                    width: 44px; height: 24px;
                    border-radius: 12px;
                    background: {THEME['bg_card']};
                }}
                QCheckBox::indicator:checked {{
                    background: {THEME['accent']};
                }}
            """)
            self.control.stateChanged.connect(lambda _: self.changed.emit())

        elif opt["type"] == "combo":
            self.control = QComboBox()
            self.control.addItems(opt["values"])
            if current_value in opt["values"]:
                self.control.setCurrentText(current_value)
            elif opt.get("default") in opt["values"]:
                self.control.setCurrentText(opt["default"])
            self.control.setFixedSize(200, 36)
            self.control.setStyleSheet(f"""
                QComboBox {{
                    background: {THEME['bg_card']};
                    border: none;
                    border-radius: 12px;
                    color: {THEME['accent']};
                    font-size: 13px;
                    font-weight: 700;
                    padding: 0 14px;
                }}
                QComboBox::drop-down {{ border: none; width: 24px; }}
                QComboBox QAbstractItemView {{
                    background: {THEME['bg_card']}; color: {THEME['text_primary']};
                    selection-background-color: {THEME['accent_dim']};
                    border-radius: 10px;
                }}
            """)
            self.control.currentTextChanged.connect(lambda _: self.changed.emit())

        lay.addWidget(self.control)

    def get_value(self):
        if self.opt["type"] == "bool":
            return self.control.isChecked()
        else:
            return self.control.currentText()


# ── Pantalla de ajustes de una consola ───────────────────────────────────────

class ConsoleSettingsPage(QWidget):
    back = pyqtSignal()
    saved = pyqtSignal(str)   # system_folder

    def __init__(self, system_folder: str):
        super().__init__()
        self.system_folder = system_folder
        self.config = CONSOLE_OPTIONS.get(system_folder, {})
        self.setStyleSheet(f"background: {THEME['bg_main']};")
        self._rows: list[OptionRow] = []
        self._selected = 0
        self._build_ui()
        self._load()

        self._theme_bg = ThemeBackground(self)
        self._theme_bg.lower()
        self._theme_bg.setGeometry(0, 0, self.width(), self.height())

    def resizeEvent(self, event):
        if hasattr(self, "_theme_bg"):
            self._theme_bg.setGeometry(0, 0, self.width(), self.height())
            self._theme_bg.lower()

    def _build_ui(self):
        name  = self.config.get("name", self.system_folder.upper())
        icon  = CONSOLE_ICONS.get(self.system_folder, "🎮")
        color = CONSOLE_COLORS.get(self.system_folder, THEME['accent'])

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Cabecera ──────────────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(64)
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        header.setStyleSheet(f"background:{THEME['bg_card']}; border-bottom:1px solid rgba(255,255,255,0.05);")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 28, 0)

        self.btn_back = QPushButton("◀  Volver")
        self.btn_back.setFixedSize(120, 36)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1.5px solid rgba(255,255,255,0.18);
                border-radius: 18px;
                color: {THEME['text_dim']};
                font-size: 12px;
                font-weight: 600;
                padding: 0 12px;
            }}
            QPushButton:hover {{
                border-color: {THEME['accent']};
                color: {THEME['accent']};
                background: rgba(255,255,255,0.05);
            }}
        """)
        self.btn_back.clicked.connect(self.back.emit)
        hl.addWidget(self.btn_back)
        hl.addStretch()

        # Título con ícono y strip de color
        title_row = QHBoxLayout(); title_row.setSpacing(10)
        strip = QWidget(); strip.setFixedSize(4, 28)
        strip.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        strip.setStyleSheet(f"background:{color}; border-radius:2px;")
        title_row.addWidget(strip)
        ico_lbl = QLabel(icon); ico_lbl.setStyleSheet("font-size:20px; background:transparent;")
        title_row.addWidget(ico_lbl)
        t = QLabel(name.upper())
        t.setStyleSheet(f"font-size:15px; font-weight:900; color:{THEME['accent']}; letter-spacing:2px; background:transparent;")
        title_row.addWidget(t)
        hl.addLayout(title_row)
        hl.addStretch()

        self.btn_save = QPushButton("💾  Guardar")
        self.btn_save.setFixedSize(130, 36)
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent']};
                border: none;
                border-radius: 18px;
                color: #000;
                font-size: 12px;
                font-weight: 700;
                padding: 0 14px;
            }}
            QPushButton:hover {{
                background: {THEME['accent_hover']};
            }}
        """)
        self.btn_save.clicked.connect(self._save)
        hl.addWidget(self.btn_save)
        root.addWidget(header)

        # ── Opciones ──────────────────────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background:transparent; border:none; } QScrollBar:vertical { background:rgba(255,255,255,0.04); width:4px; border-radius:2px; } QScrollBar::handle:vertical { background:rgba(212,175,55,0.4); border-radius:2px; min-height:30px; } QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }")

        container = QWidget(); container.setStyleSheet("background:transparent;")
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(28, 14, 28, 14)
        c_lay.setSpacing(0)

        card_w = QWidget()
        card_w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card_w.setStyleSheet(f"QWidget {{ background:{THEME['bg_card']}; border-radius:16px; }}")
        card_lay = QVBoxLayout(card_w)
        card_lay.setContentsMargins(0, 6, 0, 6)
        card_lay.setSpacing(0)

        real_monitors = _get_monitor_options()
        for i, opt in enumerate(self.config.get("options", [])):
            if opt.get("key") == "monitor":
                opt = dict(opt, values=real_monitors,
                           default=real_monitors[0] if real_monitors else "Monitor 1")
            row = OptionRow(opt, opt.get("default"))
            self._rows.append(row)
            card_lay.addWidget(row)
            if i < len(self.config.get("options", [])) - 1:
                sep = QWidget(); sep.setFixedHeight(1)
                sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                sep.setStyleSheet("background:rgba(255,255,255,0.04);")
                card_lay.addWidget(sep)

        c_lay.addWidget(card_w)
        c_lay.addStretch()
        scroll.setWidget(container)
        root.addWidget(scroll, stretch=1)

        # ── Footer ────────────────────────────────────────────────────────
        footer = QWidget()
        footer.setFixedHeight(38)
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setStyleSheet(f"background:{THEME['bg_card']}; border-top:1px solid rgba(255,255,255,0.05);")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0); fl.setSpacing(18); fl.addStretch()
        from controller_hints import make_hint_badge
        for sym, lbl in [("LS","Mover"),("✕","Cambiar"),("△","Guardar"),("○","Volver")]:
            fl.addWidget(make_hint_badge(sym))
            t = QLabel(lbl)
            t.setStyleSheet(f"color:{THEME['text_dim']}; font-size:10px; background:transparent;")
            fl.addWidget(t)
        fl.addStretch()
        root.addWidget(footer)

        self._highlight(0)

    def _btn_back_style(self, active: bool) -> str:
        if active:
            return f"""
                QPushButton {{
                    background: {THEME['accent_dim']};
                    border: 2px solid {THEME['accent']};
                    border-radius: 20px; color: {THEME['accent']};
                    font-size: 13px; font-weight: 700;
                }}
            """
        return f"""
            QPushButton {{
                background: {THEME['bg_card']};
                border: 2px solid transparent;
                border-radius: 20px; color: {THEME['text_dim']};
                font-size: 13px; font-weight: 600;
            }}
            QPushButton:hover {{ background: {THEME['bg_card_hover']}; color: {THEME['accent']}; }}
        """

    def _btn_save_style(self, active: bool) -> str:
        if active:
            return f"""
                QPushButton {{
                    background: {THEME['accent_hover']}; border: 2px solid {THEME['text_primary']};
                    border-radius: 20px; color: #000;
                    font-size: 13px; font-weight: 800;
                }}
            """
        return f"""
            QPushButton {{
                background: {THEME['accent']}; border: 2px solid transparent;
                border-radius: 20px; color: #000;
                font-size: 13px; font-weight: 800;
            }}
            QPushButton:hover {{ background: {THEME['accent_hover']}; }}
        """

    def _update_footer_highlight(self):
        n = len(self._rows)
        self.btn_back.setStyleSheet(self._btn_back_style(self._selected == n))
        self.btn_save.setStyleSheet(self._btn_save_style(self._selected == n + 1))

    def _highlight(self, idx: int):
        for i, row in enumerate(self._rows):
            if i == idx:
                row.setStyleSheet(f"""
                    background: {THEME['accent_dim']};
                    border-radius: 14px;
                    border: 2px solid {THEME['accent']};
                """)
                row.indicator.setVisible(True)
            else:
                row.setStyleSheet(f"""
                    background: {THEME['bg_card']};
                    border-radius: 14px;
                    border: 2px solid transparent;
                """)
                row.indicator.setVisible(False)
        self._update_footer_highlight()

    def _load(self):
        data = load_console_settings()
        saved = data.get(self.system_folder, {})
        for row in self._rows:
            key = row.opt["key"]
            if key in saved:
                val = saved[key]
                if row.opt["type"] == "bool":
                    row.control.setChecked(bool(val))
                else:
                    # El valor guardado puede ser numérico (ej. resolution=4)
                    # mientras que los valores del combo son strings (ej. "4x").
                    # Buscar el match correspondiente.
                    if val in row.opt["values"]:
                        row.control.setCurrentText(val)
                    else:
                        for v in row.opt["values"]:
                            # Comparar el prefijo numérico: "4x (1080p)" -> "4"
                            v_num = v.split("x")[0].strip()
                            if str(val) == v_num:
                                row.control.setCurrentText(v)
                                break

    def _save(self):
        data = load_console_settings()
        settings = {}
        for row in self._rows:
            val = row.get_value()
            settings[row.opt["key"]] = val
            # Convertir valores legibles a valores numéricos
            if row.opt["key"] == "resolution" and isinstance(val, str):
                num = val.split("x")[0].strip()
                try:
                    settings[row.opt["key"]] = int(num)
                except ValueError:
                    settings[row.opt["key"]] = val

        data[self.system_folder] = settings
        save_console_settings(data)

        # Aplicar al archivo de config del emulador
        apply_settings(self.system_folder, settings)

        self._toast("✅  Ajustes guardados y aplicados")
        self.saved.emit(self.system_folder)

    def _toast(self, msg: str):
        t = QLabel(msg, self)
        t.setStyleSheet(
            "background: rgba(20,180,80,0.92); border-radius: 8px; "
            "color: white; font-size: 13px; font-weight: bold; padding: 10px 22px;")
        t.adjustSize()
        t.move((self.width() - t.width()) // 2, self.height() - 80)
        t.show(); t.raise_()
        QTimer.singleShot(2500, t.deleteLater)

    def navigate(self, direction: str):
        max_idx = len(self._rows) + 1  # +1 = Volver, +2 = Guardar (índices n, n+1)
        if direction == "UP" and self._selected > 0:
            self._selected -= 1
            self._highlight(self._selected)
        elif direction == "DOWN" and self._selected < max_idx:
            self._selected += 1
            self._highlight(self._selected)
        elif direction in ("LEFT", "RIGHT") and self._selected < len(self._rows):
            # Izquierda/Derecha cicla el valor del control actualmente seleccionado
            row = self._rows[self._selected]
            if row.opt["type"] == "bool":
                row.control.setChecked(not row.control.isChecked())
            elif row.opt["type"] == "combo":
                total = row.control.count()
                if total > 1:
                    step = 1 if direction == "RIGHT" else -1
                    row.control.setCurrentIndex(
                        (row.control.currentIndex() + step) % total)

    def accept(self):
        n = len(self._rows)
        if self._selected == n:
            self.back.emit()
            return
        elif self._selected == n + 1:
            self._save()
            return
        if self._rows:
            row = self._rows[self._selected]
            if row.opt["type"] == "bool":
                row.control.setChecked(not row.control.isChecked())
            elif row.opt["type"] == "combo":
                idx = row.control.currentIndex()
                row.control.setCurrentIndex(
                    (idx + 1) % row.control.count())

    def handle_gamepad_button(self, button: str):
        if button == "BACK":
            self.back.emit()
        elif button == "ACCEPT":
            self.accept()
        elif button == "FAVORITE":
            self._save()

    def handle_gamepad_move(self, direction: str):
        self.navigate(direction)


# ── Lista de consolas ─────────────────────────────────────────────────────────

CONSOLE_ICONS = {
    "ps2":"🎮","ps1":"🎮","n64":"🕹️","snes":"🕹️","nes":"🕹️",
    "gamecube":"🎲","psp":"📱","gba":"📱","gb":"📱","nds":"📱",
    "genesis":"🕹️","dreamcast":"🎲",
}
CONSOLE_COLORS = {
    "ps2":"#003087","ps1":"#003087","n64":"#E60012","snes":"#E60012",
    "nes":"#E60012","gamecube":"#6A0DAD","psp":"#1A3A8C","gba":"#8B1A1A",
    "gb":"#306230","nds":"#C40000","genesis":"#2A2A4E","dreamcast":"#FF6600",
}


class ConsoleCard(QWidget):
    clicked = pyqtSignal()

    def __init__(self, folder: str, name: str):
        super().__init__()
        self.folder  = folder
        self._active = False
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(62)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        color = CONSOLE_COLORS.get(folder, THEME['accent'])
        icon  = CONSOLE_ICONS.get(folder, "🎮")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 0, 20, 0)
        lay.setSpacing(14)

        strip = QWidget()
        strip.setFixedSize(4, 32)
        strip.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        strip.setStyleSheet(f"background:{color}; border-radius:2px;")
        lay.addWidget(strip)

        ico = QLabel(icon)
        ico.setFixedWidth(28)
        ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico.setStyleSheet("font-size:20px; background:transparent;")
        lay.addWidget(ico)

        self._lbl = QLabel(name)
        self._lbl.setStyleSheet(
            f"font-size:14px; font-weight:600; background:transparent; color:{THEME['text_secondary']};")
        lay.addWidget(self._lbl, stretch=1)

        self._arrow = QLabel("›")
        self._arrow.setStyleSheet(f"font-size:18px; color:{THEME['text_dim']}; background:transparent;")
        lay.addWidget(self._arrow)

        self._refresh()

    def set_active(self, v: bool):
        self._active = v; self._refresh()

    def _refresh(self):
        if self._active:
            self.setStyleSheet("ConsoleCard { background:" + THEME['accent_dim'] + "; border-radius:12px; }")
            self._lbl.setStyleSheet(f"font-size:14px; font-weight:700; background:transparent; color:{THEME['accent']};")
            self._arrow.setStyleSheet(f"font-size:18px; color:{THEME['accent']}; background:transparent;")
        else:
            self.setStyleSheet("ConsoleCard { background:transparent; border-radius:12px; }")
            self._lbl.setStyleSheet(f"font-size:14px; font-weight:600; background:transparent; color:{THEME['text_secondary']};")
            self._arrow.setStyleSheet(f"font-size:18px; color:{THEME['text_dim']}; background:transparent;")

    def mousePressEvent(self, e): self.clicked.emit()


class ConsoleListPage(QWidget):
    console_selected = pyqtSignal(str)
    back = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background: {THEME['bg_main']};")
        self._selected = 0
        self._cards: list[ConsoleCard] = []
        self._consoles = self._detect_active()
        self._build_ui()
        self._theme_bg = ThemeBackground(self)
        self._theme_bg.lower()
        self._theme_bg.setGeometry(0, 0, self.width(), self.height())

    def _detect_active(self):
        all_sys = [
            ("ps2","PlayStation 2"),("ps1","PlayStation"),
            ("snes","Super Nintendo"),("n64","Nintendo 64"),
            ("nes","Nintendo"),("gamecube","GameCube"),
            ("psp","PSP"),("nds","Nintendo DS"),
            ("gba","Game Boy Advance"),("gb","Game Boy"),
            ("genesis","Sega Genesis"),("dreamcast","Dreamcast"),
        ]
        try:
            from game_scanner import scan_games
            return [(f, n) for f, n in all_sys if scan_games(f)]
        except Exception:
            return all_sys

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_theme_bg"):
            self._theme_bg.setGeometry(0, 0, self.width(), self.height())
            self._theme_bg.lower()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Cabecera
        header = QWidget()
        header.setFixedHeight(64)
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        header.setStyleSheet(f"background:{THEME['bg_card']}; border-bottom:1px solid rgba(255,255,255,0.05);")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 28, 0)

        col = QVBoxLayout(); col.setSpacing(1)
        t = QLabel("🎛️  AJUSTES POR CONSOLA")
        t.setStyleSheet(f"font-size:15px; font-weight:900; color:{THEME['accent']}; letter-spacing:2px; background:transparent;")
        s = QLabel(f"{len(self._consoles)} consolas activas")
        s.setStyleSheet(f"font-size:10px; color:{THEME['text_dim']}; background:transparent;")
        col.addWidget(t); col.addWidget(s)
        hl.addLayout(col); hl.addStretch()

        self.btn_back = QPushButton("✕  Volver")
        self.btn_back.setFixedSize(110, 34)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setStyleSheet(f"QPushButton {{ background:transparent; border-radius:8px; color:{THEME['text_dim']}; font-size:12px; font-weight:600; }} QPushButton:hover {{ color:{THEME['accent']}; }}")
        self.btn_back.clicked.connect(self.back.emit)
        hl.addWidget(self.btn_back)
        root.addWidget(header)

        # Lista
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background:transparent; border:none; } QScrollBar:vertical { background:rgba(255,255,255,0.04); width:4px; border-radius:2px; } QScrollBar::handle:vertical { background:rgba(212,175,55,0.4); border-radius:2px; min-height:30px; } QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }")

        container = QWidget(); container.setStyleSheet("background:transparent;")
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(28, 14, 28, 14)
        c_lay.setSpacing(0)

        card_w = QWidget()
        card_w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card_w.setStyleSheet(f"QWidget {{ background:{THEME['bg_card']}; border-radius:16px; }}")
        card_lay = QVBoxLayout(card_w)
        card_lay.setContentsMargins(0, 6, 0, 6)
        card_lay.setSpacing(0)

        for i, (folder, name) in enumerate(self._consoles):
            cc = ConsoleCard(folder, name)
            cc.clicked.connect(lambda f=folder: self.console_selected.emit(f))
            self._cards.append(cc)
            card_lay.addWidget(cc)
            if i < len(self._consoles) - 1:
                sep = QWidget()
                sep.setFixedHeight(1)
                sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                sep.setStyleSheet("background:rgba(255,255,255,0.04);")
                card_lay.addWidget(sep)

        c_lay.addWidget(card_w)
        c_lay.addStretch()
        scroll.setWidget(container)
        root.addWidget(scroll, stretch=1)

        # Footer
        footer = QWidget()
        footer.setFixedHeight(38)
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setStyleSheet(f"background:{THEME['bg_card']}; border-top:1px solid rgba(255,255,255,0.05);")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(20, 0, 20, 0); fl.setSpacing(18); fl.addStretch()
        from controller_hints import make_hint_badge
        for sym, lbl in [("LS","Mover"),("✕","Seleccionar"),("○","Volver")]:
            fl.addWidget(make_hint_badge(sym))
            t = QLabel(lbl)
            t.setStyleSheet(f"color:{THEME['text_dim']}; font-size:10px; background:transparent;")
            fl.addWidget(t)
        fl.addStretch()
        root.addWidget(footer)

        self._highlight(0)

    def _highlight(self, idx: int):
        for i, c in enumerate(self._cards):
            c.set_active(i == idx)

    def navigate(self, direction: str):
        n = len(self._cards) - 1
        if direction == "UP" and self._selected > 0:
            self._selected -= 1; self._highlight(self._selected)
        elif direction == "DOWN" and self._selected < n:
            self._selected += 1; self._highlight(self._selected)

    def accept(self):
        folder = self._consoles[self._selected][0]
        self.console_selected.emit(folder)

    def handle_gamepad_button(self, button: str):
        if button == "ACCEPT": self.accept()
        elif button == "BACK": self.back.emit()

    def handle_gamepad_move(self, direction: str):
        self.navigate(direction)

    def keyPressEvent(self, event):
        k = event.key()
        if k == Qt.Key.Key_Up: self.navigate("UP")
        elif k == Qt.Key.Key_Down: self.navigate("DOWN")
        elif k == Qt.Key.Key_Return: self.accept()
        elif k == Qt.Key.Key_Escape: self.back.emit()
        super().keyPressEvent(event)



# ── Pantalla principal de ajustes de consola ─────────────────────────────────

class ConsoleSettingsScreen(QWidget):
    closed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: #07090C;")
        self._stack = QStackedWidget(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._stack)

        self._list_page = ConsoleListPage()
        self._list_page.console_selected.connect(self._open_console)
        self._list_page.back.connect(self.closed.emit)
        self._stack.addWidget(self._list_page)   # 0

        self._console_page: ConsoleSettingsPage | None = None

    def _open_console(self, folder: str):
        # Eliminar página anterior si existe
        if self._console_page:
            self._stack.removeWidget(self._console_page)
            self._console_page.deleteLater()

        self._console_page = ConsoleSettingsPage(folder)
        self._console_page.back.connect(
            lambda: self._stack.setCurrentIndex(0))
        self._console_page.saved.connect(
            lambda _: self._stack.setCurrentIndex(0))
        self._stack.addWidget(self._console_page)
        self._stack.setCurrentIndex(1)

    def handle_gamepad_button(self, button: str):
        idx = self._stack.currentIndex()
        if idx == 0:
            self._list_page.handle_gamepad_button(button)
        elif idx == 1 and self._console_page:
            self._console_page.handle_gamepad_button(button)

    def handle_gamepad_move(self, direction: str):
        idx = self._stack.currentIndex()
        if idx == 0:
            self._list_page.handle_gamepad_move(direction)
        elif idx == 1 and self._console_page:
            self._console_page.handle_gamepad_move(direction)