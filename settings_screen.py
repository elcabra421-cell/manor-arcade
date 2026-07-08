"""
settings_screen.py — Ajustes completos por emulador + opciones generales.
"""
import json
import sys
import os
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(os.path.dirname(os.path.abspath(__file__)))
from theme_manager import THEME, THEMES
from theme_background import ThemeBackground
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QLineEdit, QScrollArea, QFrame, QFileDialog, QTabWidget,
    QCheckBox, QSlider, QComboBox, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer

SETTINGS_FILE = Path("data/settings.json")

# Sistema, carpeta, exe por defecto, args base, soporta fullscreen, soporta skip-intro
SYSTEMS = [
    ("PlayStation 2",    "ps2",       "pcsx2",       "pcsx2-qt.exe",        True,  True),
    ("PlayStation",      "ps1",       "duckstation",  "duckstation-qt-x64-ReleaseLTCG.exe", True,  True),
    ("Nintendo 64",      "n64",       "project64",    "Project64.exe",       True,  False),
    ("Super Nintendo",   "snes",      "snes9x",       "snes9x-x64.exe",      True,  False),
    ("Nintendo",         "nes",       "mesen",        "Mesen.exe",           True,  False),
    ("GameCube",         "gamecube",  "dolphin",      "Dolphin.exe",         True,  True),
    ("Wii",              "wii",       "dolphin",      "Dolphin.exe",         True,  True),
    ("PSP",              "psp",       "ppsspp",       "PPSSPPWindows64.exe", True,  False),
    ("Game Boy Advance", "gba",       "mgba",         "mGBA.exe",            True,  False),
    ("Nintendo DS",      "nds",       "melonds",      "melonDS.exe",         False, False),
    ("Sega Genesis",     "genesis",   "retroarch",    "retroarch.exe",       True,  False),
    ("Dreamcast",        "dreamcast", "flycast",      "flycast.exe",         True,  False),
]

# Args de pantalla completa por emulador
FULLSCREEN_ARGS = {
    "ps2":       "-fullscreen",
    "ps1":       "-fullscreen",
    "n64":       "--fullscreen",
    "snes":      "-fullscreen",
    "nes":       "-fullscreen",
    "gamecube":  "",           # Dolphin usa -b -e, no tiene flag de fullscreen por CLI
    "wii":       "",
    "psp":       "--fullscreen",
    "gba":       "-f",
    "nds":       "",
    "genesis":   "-f",
    "dreamcast": "",
}

# Args de skip intro por emulador
SKIP_INTRO_ARGS = {
    "ps2":      "--nogui",
    "ps1":      "--nogui",
    "gamecube": "--batch",
    "wii":      "--batch",
}

SCALE_OPTIONS = ["Pantalla completa", "1x (Original)", "2x", "3x", "4x"]


def load_settings() -> dict:
    if SETTINGS_FILE.exists():
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_settings(data: dict):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def get_launch_command(system_folder: str, rom_path: str) -> list[str]:
    """Construye el comando de lanzamiento según los ajustes guardados."""
    settings  = load_settings()
    emu_cfg   = settings.get("emulators", {}).get(system_folder, {})
    base      = _base_dir() / "emulators"

    # Ruta del ejecutable
    custom_path = emu_cfg.get("path", "")
    if custom_path and Path(custom_path).exists():
        exe = custom_path
    else:
        for _, folder, emu_dir, exe_name, _, _ in SYSTEMS:
            if folder == system_folder:
                exe = str(base / emu_dir / exe_name)
                break
        else:
            return []

    args = []

    # Pantalla completa
    if emu_cfg.get("fullscreen", True):
        flag = FULLSCREEN_ARGS.get(system_folder, "")
        if flag:
            args.append(flag)

    # Skip intro
    if emu_cfg.get("skip_intro", False):
        flag = SKIP_INTRO_ARGS.get(system_folder, "")
        if flag:
            args.append(flag)

    # Args extra personalizados
    extra = emu_cfg.get("extra_args", "").strip()
    if extra:
        args += extra.split()

    # ROM
    if system_folder in ("gamecube", "wii"):
        args += ["-b", "-e", str(rom_path)]
    else:
        args.append(str(rom_path))

    return [exe] + args


# ── Widget de fila por emulador ───────────────────────────────────────────────

class EmulatorCard(QWidget):
    def __init__(self, display: str, folder: str, emu_dir: str,
                 exe_name: str, has_fs: bool, has_skip: bool):
        super().__init__()
        self.folder = folder
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            EmulatorCard {{
                background: {THEME['bg_card']};
                border-radius: 16px;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        # ── Cabecera: nombre + estado ─────────────────────────────────────────
        top = QHBoxLayout()
        top.setSpacing(10)

        name = QLabel(display)
        name.setStyleSheet(
            f"color: {THEME['text_primary']}; font-size: 14px; font-weight: 700; background: transparent;")
        top.addWidget(name)
        top.addStretch()

        self.status = QLabel()
        self.status.setFixedHeight(22)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet(
            "font-size: 11px; font-weight: 700; padding: 0 10px; border-radius: 11px; background: transparent;")
        top.addWidget(self.status)
        root.addLayout(top)

        # Ruta del exe
        path_row = QHBoxLayout()
        path_lbl = QLabel("Ejecutable:")
        path_lbl.setFixedWidth(90)
        path_lbl.setStyleSheet(
            f"color: {THEME['text_dim']}; font-size: 12px; background: transparent;")

        self.path_input = QLineEdit()
        self.path_input.setFixedHeight(34)
        self.path_input.setPlaceholderText(
            str(_base_dir() / "emulators" / emu_dir / exe_name))
        self.path_input.setText(
            str(_base_dir() / "emulators" / emu_dir / exe_name))
        self.path_input.setStyleSheet(f"""
            QLineEdit {{
                background: {THEME['bg_main']}; border: none;
                border-radius: 10px; color: {THEME['text_secondary']};
                font-size: 11px; padding: 0 12px;
                font-family: 'Consolas', monospace;
            }}
            QLineEdit:focus {{ background: {THEME['bg_card_hover']}; }}
        """)
        self.path_input.textChanged.connect(self._update_status)

        btn_browse = QPushButton("📂")
        btn_browse.setFixedSize(34, 34)
        btn_browse.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent_dim']}; border: none;
                border-radius: 10px; color: {THEME['accent']}; font-size: 14px;
            }}
            QPushButton:hover {{ background: {THEME['bg_card_hover']}; }}
        """)
        btn_browse.clicked.connect(self._browse)

        path_row.addWidget(path_lbl)
        path_row.addWidget(self.path_input, stretch=1)
        path_row.addWidget(btn_browse)
        root.addLayout(path_row)

        # ── Opciones ──────────────────────────────────────────────────────────
        opts = QHBoxLayout()
        opts.setSpacing(20)

        # Pantalla completa
        self.chk_fs = QCheckBox("Pantalla completa")
        self.chk_fs.setChecked(True)
        self.chk_fs.setEnabled(has_fs)
        self.chk_fs.setStyleSheet(
            "color: #C9D1D9; font-size: 12px; background: transparent;")
        opts.addWidget(self.chk_fs)

        # Skip intro
        self.chk_skip = QCheckBox("Saltar intro del emulador")
        self.chk_skip.setChecked(False)
        self.chk_skip.setEnabled(has_skip)
        self.chk_skip.setStyleSheet(
            f"color: {THEME['text_secondary'] if has_skip else THEME['text_dim']}; "
            f"font-size: 12px; background: transparent;")
        opts.addWidget(self.chk_skip)

        # Escala
        scale_lbl = QLabel("Escala:")
        scale_lbl.setStyleSheet(
            f"color: {THEME['text_dim']}; font-size: 12px; background: transparent;")
        self.scale_combo = QComboBox()
        self.scale_combo.addItems(SCALE_OPTIONS)
        self.scale_combo.setFixedHeight(32)
        self.scale_combo.setStyleSheet(f"""
            QComboBox {{
                background: {THEME['bg_main']}; border: none;
                border-radius: 10px; color: {THEME['text_secondary']};
                font-size: 12px; padding: 0 10px; min-width: 130px;
            }}
            QComboBox::drop-down {{ border: none; width: 24px; }}
            QComboBox QAbstractItemView {{
                background: {THEME['bg_card']}; color: {THEME['text_primary']};
                selection-background-color: {THEME['accent_dim']};
                border-radius: 8px;
            }}
        """)
        opts.addWidget(scale_lbl)
        opts.addWidget(self.scale_combo)
        opts.addStretch()
        root.addLayout(opts)

        # Args extra
        extra_row = QHBoxLayout()
        extra_lbl = QLabel("Args extra:")
        extra_lbl.setFixedWidth(90)
        extra_lbl.setStyleSheet(
            f"color: {THEME['text_dim']}; font-size: 12px; background: transparent;")
        self.extra_input = QLineEdit()
        self.extra_input.setFixedHeight(32)
        self.extra_input.setPlaceholderText(
            "Argumentos adicionales (ej: --no-gui --vsync)")
        self.extra_input.setStyleSheet(f"""
            QLineEdit {{
                background: {THEME['bg_main']}; border: none;
                border-radius: 10px; color: {THEME['text_secondary']};
                font-size: 11px; padding: 0 12px;
                font-family: 'Consolas', monospace;
            }}
            QLineEdit:focus {{ background: {THEME['bg_card_hover']}; }}
        """)
        extra_row.addWidget(extra_lbl)
        extra_row.addWidget(self.extra_input)
        root.addLayout(extra_row)

        self._update_status()

    def _browse(self):
        cur = self.path_input.text()
        start = str(Path(cur).parent) if cur and Path(cur).parent.exists() else "C:\\"
        path, _ = QFileDialog.getOpenFileName(
            self, f"Seleccionar emulador",
            start, "Ejecutables (*.exe);;Todos los archivos (*)"
        )
        if path:
            self.path_input.setText(path)

    def _update_status(self, *_):
        p = self.path_input.text()
        if Path(p).exists():
            self.status.setText("● Listo")
            self.status.setToolTip("Emulador encontrado")
            self.status.setStyleSheet(
                "color: #4CAF50; font-size: 11px; font-weight: 700; "
                "padding: 0 10px; border-radius: 11px; background: rgba(76,175,80,0.12);")
            self.setStyleSheet(f"""
                EmulatorCard {{
                    background: {THEME['bg_card']};
                    border-radius: 16px;
                    border-left: 3px solid #4CAF50;
                }}
            """)
        else:
            self.status.setText("● Sin emulador")
            self.status.setToolTip("No encontrado — cambia la ruta o descarga el emulador")
            self.status.setStyleSheet(
                "color: #DC6060; font-size: 11px; font-weight: 700; "
                "padding: 0 10px; border-radius: 11px; background: rgba(220,60,60,0.10);")
            self.setStyleSheet(f"""
                EmulatorCard {{
                    background: {THEME['bg_card']};
                    border-radius: 16px;
                    border-left: 3px solid rgba(220,60,60,0.7);
                }}
            """)

    def get_config(self) -> dict:
        return {
            "path":       self.path_input.text().strip(),
            "fullscreen": self.chk_fs.isChecked(),
            "skip_intro": self.chk_skip.isChecked(),
            "scale":      self.scale_combo.currentIndex(),
            "extra_args": self.extra_input.text().strip(),
        }

    def set_config(self, cfg: dict):
        if cfg.get("path"):
            self.path_input.setText(cfg["path"])
        self.chk_fs.setChecked(cfg.get("fullscreen", True))
        self.chk_skip.setChecked(cfg.get("skip_intro", False))
        self.scale_combo.setCurrentIndex(cfg.get("scale", 0))
        self.extra_input.setText(cfg.get("extra_args", ""))


# ── Pantalla de ajustes ───────────────────────────────────────────────────────

class SettingsScreen(QWidget):
    closed = pyqtSignal()
    restart_requested = pyqtSignal()
    music_settings_changed = pyqtSignal(bool, float)  # enabled, volume

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: {THEME['bg_main']};")
        self._cards: dict[str, EmulatorCard] = {}
        self._nav_items = []   # list of (widget, type) for gamepad navigation
        self._nav_idx = 0
        self._current_tab = 0
        self._theme_changed_pending = False
        self._general_only = False
        self._nav_row_map = {}
        self._nav_rows = {}
        self._build_ui()
        self._load()
        self._refresh_nav_items()
        self._nav_highlight()

        # Fondo temático animado, capa más baja
        self._theme_bg = ThemeBackground(self)
        self._theme_bg.lower()
        self._theme_bg.setGeometry(0, 0, self.width(), self.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_theme_bg"):
            self._theme_bg.setGeometry(0, 0, self.width(), self.height())
            self._theme_bg.lower()

    def set_general_only(self, enabled: bool):
        """Modo embebido en menú de pausa: oculta tabs y compacta footer."""
        self._general_only = enabled
        if enabled:
            self.tabs.tabBar().setVisible(False)
            self._current_tab = 0
            self.tabs.setCurrentIndex(0)
            # Ocultar hints en modo compacto
            if hasattr(self, "_footer_hints"):
                self._footer_hints.setVisible(False)
            # Ocultar btn_close (el menú de pausa maneja la navegación)
            if hasattr(self, "btn_close"):
                self.btn_close.setVisible(False)
        else:
            self.tabs.tabBar().setVisible(True)
            if hasattr(self, "_footer_hints"):
                self._footer_hints.setVisible(True)
            if hasattr(self, "btn_close"):
                self.btn_close.setVisible(True)
        self._nav_idx = 0
        self._refresh_nav_items()
        self._nav_highlight()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)        # ── Cabecera ──────────────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(64)
        header.setStyleSheet(f"""
            background: {THEME['bg_card']};
            border-bottom: 1px solid rgba(255,255,255,0.05);
        """)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 28, 0)

        col = QVBoxLayout(); col.setSpacing(1)
        t = QLabel("⚙️  AJUSTES")
        t.setStyleSheet(f"font-size:18px; font-weight:900; color:{THEME['accent']}; "
                        f"letter-spacing:3px; background:transparent;")
        s = QLabel("Sonido · Video · Tema · ROMs")
        s.setStyleSheet(f"font-size:10px; color:{THEME['text_dim']}; background:transparent;")
        col.addWidget(t); col.addWidget(s)
        hl.addLayout(col)
        hl.addStretch()

        self.btn_close = self._btn("✕  Volver", secondary=True)
        self.btn_close.setFixedSize(120, 36)
        self.btn_close.clicked.connect(self.closed.emit)
        hl.addWidget(self.btn_close)
        root.addWidget(header)

        # ── Tabs ──────────────────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                background: transparent;
                border: none;
            }}
            QTabBar {{
                background: {THEME['bg_card']};
            }}
            QTabBar::tab {{
                background: transparent;
                border: none;
                border-bottom: 2px solid transparent;
                color: {THEME['text_dim']};
                font-size: 12px; font-weight: 600;
                padding: 12px 22px; margin: 0;
            }}
            QTabBar::tab:selected {{
                color: {THEME['accent']};
                border-bottom: 2px solid {THEME['accent']};
            }}
            QTabBar::tab:hover {{ color: {THEME['text_primary']}; }}
        """)
        self.tabs.addTab(self._build_general_tab(), "🔧  General")
        self.tabs.addTab(self._build_roms_tab(),    "📁  ROMs")
        root.addWidget(self.tabs, stretch=1)

        # ── Footer único ──────────────────────────────────────────────────
        self._footer_widget = QWidget()
        self._footer_widget.setFixedHeight(56)
        self._footer_widget.setStyleSheet(f"""
            background: {THEME['bg_card']};
            border-top: 1px solid rgba(255,255,255,0.05);
        """)
        fl = QHBoxLayout(self._footer_widget)
        fl.setContentsMargins(20, 0, 20, 0)
        fl.setSpacing(10)

        from controller_hints import ControllerHints as CH
        self._footer_hints = CH([
            ("LS", "Navegar"), ("X", "Activar"), ("O", "Volver"), ("T", "Guardar")
        ])
        self._footer_hints.setStyleSheet("background:transparent;")
        fl.addWidget(self._footer_hints, stretch=1)

        self.btn_save = self._btn("💾  Guardar")
        self.btn_save.setFixedHeight(38)
        self.btn_save.setMinimumWidth(140)
        self.btn_save.clicked.connect(self._save)
        fl.addWidget(self.btn_save)

        root.addWidget(self._footer_widget)

    def _build_emulators_tab(self) -> QWidget:
        page = QWidget(); page.setStyleSheet("background: transparent;")
        lay  = QVBoxLayout(page)
        lay.setContentsMargins(20, 14, 20, 14)
        lay.setSpacing(10)

        info_card = QWidget()
        info_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        info_card.setStyleSheet(f"""
            QWidget {{
                background: {THEME['accent_dim']};
                border-radius: 12px;
                border-left: 3px solid {THEME['accent']};
            }}
        """)
        info_inner = QHBoxLayout(info_card)
        info_inner.setContentsMargins(16, 10, 16, 10)
        info_lbl = QLabel(
            "Configura la ruta de cada emulador. El borde verde indica que está listo. "
            "Usa 📂 para buscar el .exe si está en otra carpeta.")
        info_lbl.setWordWrap(True)
        info_lbl.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:11px; background:transparent;")
        info_inner.addWidget(info_lbl)
        lay.addWidget(info_card)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: rgba(255,255,255,0.04); width: 4px; border-radius: 2px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(212,175,55,0.4); border-radius: 2px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget(); container.setStyleSheet("background: transparent;")
        c_lay = QVBoxLayout(container)
        c_lay.setContentsMargins(0, 0, 4, 0)
        c_lay.setSpacing(8)

        for display, folder, emu_dir, exe, has_fs, has_skip in SYSTEMS:
            card = EmulatorCard(display, folder, emu_dir, exe, has_fs, has_skip)
            self._cards[folder] = card
            c_lay.addWidget(card)

        c_lay.addStretch()
        scroll.setWidget(container)
        lay.addWidget(scroll, stretch=1)
        return page

    def _build_general_tab(self) -> QWidget:
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._general_scroll = QScrollArea()
        self._general_scroll.setWidgetResizable(True)
        self._general_scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: rgba(255,255,255,0.04);
                width: 4px; border-radius: 2px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(212,175,55,0.4);
                border-radius: 2px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        self._general_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._general_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll = self._general_scroll

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(container)
        lay.setContentsMargins(28, 18, 28, 20)
        lay.setSpacing(16)

        self._general_nav_items = []
        self._nav_rows = {}

        # ── Helpers ───────────────────────────────────────────────────────

        def _section_hdr(icon: str, title: str) -> QWidget:
            w = QWidget()
            w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            w.setFixedHeight(28)
            hl = QHBoxLayout(w)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setSpacing(8)

            bar = QWidget()
            bar.setFixedSize(3, 16)
            bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            bar.setStyleSheet(f"background:{THEME['accent']}; border-radius:2px;")
            hl.addWidget(bar, alignment=Qt.AlignmentFlag.AlignVCenter)

            lbl = QLabel(f"{icon}  {title}")
            lbl.setStyleSheet(f"""
                color: {THEME['text_secondary']};
                font-size: 11px; font-weight: 700;
                letter-spacing: 2px;
                background: transparent;
            """)
            hl.addWidget(lbl)
            hl.addStretch()
            return w

        def _card_widget() -> QWidget:
            w = QWidget()
            w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            w.setStyleSheet(f"""
                QWidget {{
                    background: {THEME['bg_card']};
                    border-radius: 16px;
                }}
            """)
            return w

        def _nav_row(label_text, widget, sublabel=""):
            row = QWidget()
            row.setFixedHeight(60)
            row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            row.setStyleSheet("background: transparent; border-radius: 10px;")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(20, 0, 20, 0)
            rl.setSpacing(12)

            ind = QLabel("▶")
            ind.setFixedWidth(14)
            ind.setStyleSheet(
                f"color:{THEME['accent']}; font-size:13px; font-weight:900; background:transparent;")
            ind.setVisible(False)
            rl.addWidget(ind)

            col = QVBoxLayout(); col.setSpacing(2)
            lbl = QLabel(label_text)
            lbl.setStyleSheet(
                f"color:{THEME['text_primary']}; font-size:14px; font-weight:600; background:transparent;")
            col.addWidget(lbl)
            if sublabel:
                sub = QLabel(sublabel)
                sub.setStyleSheet(
                    f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
                col.addWidget(sub)
            rl.addLayout(col, stretch=1)
            rl.addWidget(widget)

            row._indicator = ind
            row._label = lbl
            self._nav_rows[id(widget)] = row
            return row

        def _slider_row(label_text, slider, val_lbl, sublabel=""):
            row = QWidget()
            row.setFixedHeight(72)
            row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            row.setStyleSheet("background: transparent; border-radius: 10px;")
            rl = QVBoxLayout(row)
            rl.setContentsMargins(20, 10, 20, 10)
            rl.setSpacing(6)

            top = QHBoxLayout(); top.setSpacing(10)
            ind = QLabel("▶")
            ind.setFixedWidth(14)
            ind.setStyleSheet(
                f"color:{THEME['accent']}; font-size:13px; font-weight:900; background:transparent;")
            ind.setVisible(False)
            top.addWidget(ind)

            lbl = QLabel(label_text)
            lbl.setStyleSheet(
                f"color:{THEME['text_primary']}; font-size:14px; font-weight:600; background:transparent;")
            top.addWidget(lbl, stretch=1)
            top.addWidget(val_lbl)
            rl.addLayout(top)
            rl.addWidget(slider)

            row._indicator = ind
            row._label = lbl
            self._nav_rows[id(slider)] = row
            return row

        def _add_card_section(section_rows: list) -> QWidget:
            card = _card_widget()
            cl = QVBoxLayout(card)
            cl.setContentsMargins(0, 6, 0, 6)
            cl.setSpacing(0)
            for i, row in enumerate(section_rows):
                cl.addWidget(row)
                if i < len(section_rows) - 1:
                    sep = QWidget()
                    sep.setFixedHeight(1)
                    sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                    sep.setStyleSheet("background: rgba(255,255,255,0.05);")
                    cl.addWidget(sep)
            return card

        # ── SONIDO ────────────────────────────────────────────────────────
        lay.addWidget(_section_hdr("🔊", "SONIDO"))

        self.chk_sound  = self._chk("Sonidos de navegación", True)
        self.chk_vsound = self._chk("Audio en videos de fondo", True)
        r_sound  = _nav_row("Sonidos de interfaz",   self.chk_sound,  "Clics y efectos al navegar")
        r_vsound = _nav_row("Audio en videos",        self.chk_vsound, "Sonido en el preview del juego")
        lay.addWidget(_add_card_section([r_sound, r_vsound]))
        self._general_nav_items += [(self.chk_sound,"check"), (self.chk_vsound,"check")]

        # ── MÚSICA ────────────────────────────────────────────────────────
        lay.addWidget(_section_hdr("🎵", "MÚSICA DE FONDO"))

        self.chk_music = self._chk("Reproducir música de fondo", True)
        r_music = _nav_row("Música de fondo", self.chk_music, "Reproduce canciones en loop")

        # Botón pausa/play música
        self.btn_music_toggle = QPushButton("⏸  Pausar música")
        self.btn_music_toggle.setFixedSize(150, 34)
        self.btn_music_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_music_toggle.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent_dim']};
                border-radius: 10px; color: {THEME['accent']};
                font-size: 12px; font-weight: 700;
            }}
            QPushButton:hover {{ background: {THEME['bg_card_hover']}; }}
        """)
        self.btn_music_toggle.clicked.connect(self._on_music_toggle_btn)
        r_music2 = _nav_row("Pausar / Reanudar", self.btn_music_toggle, "Pausa sin cerrar")

        self.music_vol_val = QLabel("50%")
        self.music_vol_val.setFixedWidth(36)
        self.music_vol_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.music_vol_val.setStyleSheet(
            f"color:{THEME['accent']}; font-size:12px; font-weight:700; background:transparent;")
        self.music_vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.music_vol_slider.setRange(0, 100)
        self.music_vol_slider.setValue(50)
        self.music_vol_slider.setStyleSheet(self._slider_style())
        self.music_vol_slider.valueChanged.connect(lambda v: self.music_vol_val.setText(f"{v}%"))
        r_mvol = _slider_row("Volumen", self.music_vol_slider, self.music_vol_val)
        lay.addWidget(_add_card_section([r_music, r_music2, r_mvol]))
        self._general_nav_items += [(self.chk_music,"check"), (self.music_vol_slider,"slider")]

        # ── VIDEO PREVIEW ─────────────────────────────────────────────────
        lay.addWidget(_section_hdr("🎬", "VIDEO PREVIEW"))

        self.chk_vpreview = self._chk("Mostrar video al seleccionar juego", True)
        r_vprev = _nav_row("Video preview", self.chk_vpreview, "Muestra el gameplay al seleccionar")

        self.delay_val = QLabel("2.0s")
        self.delay_val.setFixedWidth(36)
        self.delay_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.delay_val.setStyleSheet(
            f"color:{THEME['accent']}; font-size:12px; font-weight:700; background:transparent;")
        self.delay_slider = QSlider(Qt.Orientation.Horizontal)
        self.delay_slider.setRange(5, 50)
        self.delay_slider.setValue(20)
        self.delay_slider.setStyleSheet(self._slider_style())
        self.delay_slider.valueChanged.connect(lambda v: self.delay_val.setText(f"{v/10:.1f}s"))
        r_delay = _slider_row("Retardo antes de reproducir", self.delay_slider, self.delay_val)
        lay.addWidget(_add_card_section([r_vprev, r_delay]))
        self._general_nav_items += [(self.chk_vpreview,"check"), (self.delay_slider,"slider")]

        # ── INICIO ────────────────────────────────────────────────────────
        lay.addWidget(_section_hdr("🚀", "INICIO"))

        self.chk_intro      = self._chk("Video de intro al arrancar", True)
        self.chk_autoscrape = self._chk("Ofrecer descarga de portadas", True)
        self.chk_kiosk      = self._chk("Modo kiosco (ocultar barra de Windows)", False)
        r_intro   = _nav_row("Video de intro",       self.chk_intro,      "Animación al arrancar Manor Arcade")
        r_ascrape = _nav_row("Sugerir portadas",      self.chk_autoscrape, "Pregunta al iniciar si faltan portadas")
        r_kiosk   = _nav_row("Modo kiosco",           self.chk_kiosk,      "Solo Manor Arcade visible en pantalla")

        self.intro_vol_val = QLabel("70%")
        self.intro_vol_val.setFixedWidth(36)
        self.intro_vol_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.intro_vol_val.setStyleSheet(
            f"color:{THEME['accent']}; font-size:12px; font-weight:700; background:transparent;")
        self.intro_vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.intro_vol_slider.setRange(0, 100)
        self.intro_vol_slider.setValue(70)
        self.intro_vol_slider.setStyleSheet(self._slider_style())
        self.intro_vol_slider.valueChanged.connect(lambda v: self.intro_vol_val.setText(f"{v}%"))
        r_ivol = _slider_row("Volumen de intro", self.intro_vol_slider, self.intro_vol_val, "Volumen del video al arrancar")

        lay.addWidget(_add_card_section([r_intro, r_ivol, r_ascrape, r_kiosk]))
        self._general_nav_items += [(self.chk_intro,"check"), (self.intro_vol_slider,"slider"),
                                    (self.chk_autoscrape,"check"), (self.chk_kiosk,"check")]

        # ── TEMA VISUAL ───────────────────────────────────────────────────
        lay.addWidget(_section_hdr("🎨", "TEMA VISUAL"))

        theme_grid = QWidget()
        theme_grid.setStyleSheet("background: transparent;")
        tg_lay = QGridLayout(theme_grid)
        tg_lay.setSpacing(10)
        tg_lay.setContentsMargins(0, 0, 0, 0)
        self._theme_cards = {}
        self._theme_grid_widget = theme_grid
        for i, (key, data) in enumerate(THEMES.items()):
            card = self._build_theme_card(key, data)
            self._theme_cards[key] = card
            tg_lay.addWidget(card, i // 3, i % 3)
            self._general_nav_items.append((card, "theme"))
        lay.addWidget(theme_grid)
        self._update_theme_selection()

        lay.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll, stretch=1)

        return page

    def _slider_style_active(self) -> str:
        return f"""
            QSlider::groove:horizontal {{
                background: {THEME['accent']}; height: 5px; border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: #FFF; width: 20px; height: 20px;
                border-radius: 10px; margin: -8px 0;
            }}
        """

    def _slider_style(self) -> str:
        return f"""
            QSlider::groove:horizontal {{
                background: {THEME['bg_main']}; height: 5px; border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {THEME['accent']}; width: 18px; height: 18px;
                border-radius: 9px; margin: -7px 0;
            }}
            QSlider::sub-page:horizontal {{
                background: {THEME['accent']}; border-radius: 2px;
            }}
        """



    def _section_card(self, title: str) -> dict:
        """Crea una tarjeta flotante con título de sección y devuelve
        {'card': widget, 'layout': layout interno para agregar contenido}."""
        card = QWidget()
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setStyleSheet(f"""
            QWidget {{
                background: {THEME['bg_card']};
                border-radius: 16px;
            }}
        """)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(
            f"color: {THEME['accent']}; font-size: 13px; font-weight: bold; "
            f"background: transparent;")
        lay.addWidget(title_lbl)

        return {"card": card, "layout": lay}

    def _build_theme_card(self, key: str, data: dict) -> QPushButton:
        btn = QPushButton()
        btn.setFixedSize(180, 100)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)

        preview = data["gradient_bg"]
        accent = data["accent"]

        layout = QVBoxLayout(btn)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        name_lbl = QLabel(data["name"])
        name_lbl.setObjectName(f"theme_name_{key}")
        name_lbl.setStyleSheet(
            f"color: {data['text_primary']}; font-size: 13px; "
            f"font-weight: 800; background: transparent;")
        desc_lbl = QLabel(data["description"])
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(
            f"color: {data['text_secondary']}; font-size: 10px; "
            f"background: transparent;")

        dot_row = QHBoxLayout()
        dot_row.setSpacing(4)
        for c in [accent, data["bg_card_hover"], data["border"]]:
            dot = QLabel()
            dot.setFixedSize(14, 14)
            dot.setStyleSheet(
                f"background: {c}; border-radius: 7px;")
            dot_row.addWidget(dot)
        dot_row.addStretch()

        layout.addWidget(name_lbl)
        layout.addWidget(desc_lbl, stretch=1)
        layout.addLayout(dot_row)

        btn.setStyleSheet(f"""
            QPushButton {{
                background: {preview};
                border: none;
                border-radius: 14px;
            }}
            QPushButton:hover {{
                background: {data['bg_card_hover']};
            }}
        """)
        btn.clicked.connect(lambda: self._select_theme(key))
        return btn

    def _select_theme(self, key: str):
        """Muestra diálogo de confirmación antes de cambiar el tema."""
        if key == THEME.current_key:
            return
        self._show_theme_confirm(key)

    def _show_theme_confirm(self, key: str):
        from PyQt6.QtWidgets import QDialog
        data = THEMES[key]

        dlg = QDialog(self)
        dlg.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        dlg.setModal(True)
        dlg.setFixedSize(460, 300)

        # Estado de navegación: 0=Cancelar, 1=Confirmar
        dlg._focus = 1   # empieza en Confirmar

        root = QVBoxLayout(dlg)
        root.setContentsMargins(0, 0, 0, 0)

        card = QWidget()
        card.setFixedSize(460, 300)
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setStyleSheet(f"""
            QWidget {{
                background: #0D1117;
                border-radius: 22px;
            }}
        """)
        root.addWidget(card)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(32, 26, 32, 26)
        lay.setSpacing(14)

        # ── Preview del tema ──────────────────────────────────────────────
        preview = QWidget()
        preview.setFixedHeight(52)
        preview.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        preview.setStyleSheet(f"""
            QWidget {{
                background: {data['gradient_bg']};
                border-radius: 12px;
            }}
        """)
        pv_lay = QHBoxLayout(preview)
        pv_lay.setContentsMargins(16, 0, 16, 0)
        pv_lay.setSpacing(8)
        for c in [data['accent'], data['bg_card_hover'], data['border']]:
            dot = QLabel()
            dot.setFixedSize(14, 14)
            dot.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            dot.setStyleSheet(f"background:{c}; border-radius:7px;")
            pv_lay.addWidget(dot)
        pv_lay.addStretch()
        name_p = QLabel(data['name'])
        name_p.setStyleSheet(
            f"color:{data['text_primary']}; font-size:14px; "
            f"font-weight:800; background:transparent;")
        pv_lay.addWidget(name_p)
        lay.addWidget(preview)

        # ── Texto ─────────────────────────────────────────────────────────
        title = QLabel("¿Cambiar tema visual?")
        title.setStyleSheet(
            f"color:#FFFFFF; font-size:16px; "
            f"font-weight:700; background:transparent;")
        lay.addWidget(title)

        msg = QLabel(
            f"Manor Arcade se <b>reiniciará automáticamente</b><br>"
            f"para aplicar el tema <b>{data['name']}</b>.")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setStyleSheet(
            f"color:rgba(255,255,255,0.75); font-size:12px; "
            f"line-height:160%; background:transparent;")
        lay.addWidget(msg, stretch=1)

        # ── Botones ───────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setFixedHeight(42)
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_confirm = QPushButton(f"✓  Aplicar  {data['name']}")
        btn_confirm.setFixedHeight(42)
        btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_row.addWidget(btn_cancel, stretch=1)
        btn_row.addWidget(btn_confirm, stretch=2)
        lay.addLayout(btn_row)

        def _update_btn_styles():
            # Cancelar
            if dlg._focus == 0:
                btn_cancel.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(255,255,255,0.15);
                        border-radius: 12px;
                        color: #FFFFFF;
                        font-size: 13px; font-weight: 700;
                        padding: 2px 0;
                    }}
                """)
            else:
                btn_cancel.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(255,255,255,0.07);
                        border-radius: 12px;
                        color: rgba(255,255,255,0.5);
                        font-size: 13px; font-weight: 600;
                    }}
                    QPushButton:hover {{
                        background: rgba(255,255,255,0.12);
                        color: #fff;
                    }}
                """)
            # Confirmar
            if dlg._focus == 1:
                btn_confirm.setStyleSheet(f"""
                    QPushButton {{
                        background: {data['accent']};
                        border-radius: 12px;
                        color: #000;
                        font-size: 14px; font-weight: 900;
                        padding: 2px 0;
                    }}
                """)
            else:
                btn_confirm.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(255,255,255,0.06);
                        border-radius: 12px;
                        color: {data['accent']};
                        font-size: 13px; font-weight: 700;
                    }}
                    QPushButton:hover {{
                        background: {data['accent']};
                        color: #000;
                    }}
                """)

        _update_btn_styles()

        # Centrar sobre la ventana padre
        parent_rect = self.window().geometry()
        dlg.move(
            parent_rect.x() + (parent_rect.width()  - dlg.width())  // 2,
            parent_rect.y() + (parent_rect.height() - dlg.height()) // 2,
        )

        def _cancel():
            self._theme_dlg = None
            dlg.reject()

        def _confirm():
            self._theme_dlg = None
            dlg.accept()
            THEME.set_theme(key)
            self._theme_changed_pending = True
            self._save()

        def _navigate(direction: str):
            if direction in ("LEFT", "UP"):
                dlg._focus = 0
            elif direction in ("RIGHT", "DOWN"):
                dlg._focus = 1
            _update_btn_styles()

        def _accept():
            if dlg._focus == 0:
                _cancel()
            else:
                _confirm()

        btn_cancel.clicked.connect(_cancel)
        btn_confirm.clicked.connect(_confirm)

        # Guardar referencia para el gamepad
        self._theme_dlg = dlg
        self._theme_dlg_navigate = _navigate
        self._theme_dlg_accept   = _accept
        self._theme_dlg_cancel   = _cancel

        dlg.finished.connect(lambda: setattr(self, "_theme_dlg", None))
        dlg.exec()

    def _update_theme_selection(self):
        for key, card in self._theme_cards.items():
            data = THEMES[key]
            active = (key == THEME.current_key)
            bg = data['bg_card_hover'] if active else data['gradient_bg']
            card.setStyleSheet(f"""
                QPushButton {{
                    background: {bg};
                    border: none;
                    border-radius: 14px;
                }}
                QPushButton:hover {{
                    background: {data['bg_card_hover']};
                }}
            """)
            # Mostrar check en el nombre si est\u00e1 activo
            name_lbl = card.findChild(QLabel, f"theme_name_{key}")
            if name_lbl:
                check = "✓  " if active else ""
                name_lbl.setText(f"{check}{data['name']}")

    def _build_roms_tab(self) -> QWidget:
        import subprocess
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: rgba(255,255,255,0.04); width: 4px; border-radius: 2px; margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(212,175,55,0.4); border-radius: 2px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        """)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(container)
        lay.setContentsMargins(24, 16, 24, 20)
        lay.setSpacing(6)

        roms_root = _base_dir() / "roms"

        # Cabecera informativa
        info_card = QWidget()
        info_card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        info_card.setStyleSheet(f"""
            QWidget {{
                background: {THEME['accent_dim']};
                border-radius: 12px;
                border-left: 3px solid {THEME['accent']};
            }}
        """)
        info_lay = QHBoxLayout(info_card)
        info_lay.setContentsMargins(16, 12, 16, 12)
        info_lbl = QLabel(f"📂  Carpeta raíz de ROMs:  <span style='font-family:Consolas;'>{roms_root}</span>")
        info_lbl.setTextFormat(Qt.TextFormat.RichText)
        info_lbl.setWordWrap(True)
        info_lbl.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:11px; background:transparent;")
        info_lay.addWidget(info_lbl, stretch=1)

        btn_open_root = QPushButton("Abrir")
        btn_open_root.setFixedSize(64, 30)
        btn_open_root.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open_root.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent']}; border: none; border-radius: 8px;
                color: #000; font-size: 11px; font-weight: 700;
            }}
            QPushButton:hover {{ background: {THEME['accent_hover']}; }}
        """)
        btn_open_root.clicked.connect(
            lambda: subprocess.Popen(f'explorer "{roms_root}"', shell=True))
        info_lay.addWidget(btn_open_root)
        lay.addWidget(info_card)
        lay.addSpacing(8)

        base = _base_dir() / "roms"
        for display, folder, _, _, _, _ in SYSTEMS:
            folder_path = base / folder
            exists = folder_path.exists()
            rom_files = []
            if exists:
                try:
                    rom_files = [f for f in folder_path.iterdir() if f.is_file()]
                except Exception:
                    pass

            row = QWidget()
            row.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            row.setFixedHeight(56)
            row.setStyleSheet(f"""
                QWidget {{
                    background: {THEME['bg_card']};
                    border-radius: 12px;
                }}
            """)
            row_lay = QHBoxLayout(row)
            row_lay.setContentsMargins(16, 0, 12, 0)
            row_lay.setSpacing(12)

            # Icono de estado
            state_dot = QLabel("●")
            state_dot.setFixedWidth(14)
            color = "#4CAF50" if (exists and rom_files) else ("#E8A020" if exists else THEME['text_dim'])
            state_dot.setStyleSheet(f"color:{color}; font-size:10px; background:transparent;")
            row_lay.addWidget(state_dot)

            # Nombre del sistema
            name_lbl = QLabel(display)
            name_lbl.setFixedWidth(150)
            name_lbl.setStyleSheet(
                f"color:{THEME['text_primary']}; font-size:13px; font-weight:600; background:transparent;")
            row_lay.addWidget(name_lbl)

            # Ruta
            path_lbl = QLabel(f"roms/{folder}/")
            path_lbl.setStyleSheet(
                f"color:{THEME['text_dim']}; font-size:11px; "
                f"font-family:'Consolas',monospace; background:transparent;")
            row_lay.addWidget(path_lbl, stretch=1)

            # Conteo
            if exists and rom_files:
                count_lbl = QLabel(f"{len(rom_files)} ROMs")
                count_lbl.setStyleSheet("color:#4CAF50; font-size:11px; font-weight:600; background:transparent;")
            elif exists:
                count_lbl = QLabel("Vacía")
                count_lbl.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
            else:
                count_lbl = QLabel("Sin carpeta")
                count_lbl.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
            count_lbl.setFixedWidth(80)
            row_lay.addWidget(count_lbl)

            # Botón abrir
            btn_folder = QPushButton("📂")
            btn_folder.setFixedSize(34, 34)
            btn_folder.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_folder.setToolTip(f"Abrir {folder_path}")
            btn_folder.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['accent_dim']}; border: none;
                    border-radius: 10px; font-size: 14px;
                }}
                QPushButton:hover {{ background: {THEME['bg_card_hover']}; }}
            """)
            fp = str(folder_path)
            btn_folder.clicked.connect(
                lambda _, p=fp: (
                    Path(p).mkdir(parents=True, exist_ok=True),
                    subprocess.Popen(f'explorer "{p}"', shell=True)
                ))
            row_lay.addWidget(btn_folder)

            lay.addWidget(row)

        lay.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll, stretch=1)
        return page

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _sec(self, txt: str) -> QLabel:
        l = QLabel(txt)
        l.setStyleSheet(
            f"color: {THEME['accent']}; font-size: 13px; font-weight: bold; "
            f"padding: 6px 0 2px 0; background: transparent;")
        return l

    def _on_music_toggle_btn(self):
        """Pausa o reanuda la música desde el botón en ajustes."""
        try:
            from PyQt6.QtMultimedia import QMediaPlayer
            # Buscar el music player desde la ventana principal
            main_win = self.window()
            if hasattr(main_win, "_music"):
                mp = main_win._music
                if mp._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                    mp._player.pause()
                    self.btn_music_toggle.setText("▶  Reanudar música")
                else:
                    mp._player.play()
                    self.btn_music_toggle.setText("⏸  Pausar música")
        except Exception:
            pass

    def _chk(self, txt: str, checked: bool) -> QCheckBox:
        c = QCheckBox(txt)
        c.setChecked(checked)
        c.setStyleSheet(
            f"color: {THEME['text_secondary']}; font-size: 13px; background: transparent;")
        return c

    def _btn(self, txt: str, secondary=False) -> QPushButton:
        b = QPushButton(txt)
        if secondary:
            b.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['bg_card']}; border: none;
                    border-radius: 12px; color: {THEME['text_dim']};
                    font-size: 13px; font-weight: bold; padding: 10px 18px;
                }}
                QPushButton:hover {{ background: {THEME['bg_card_hover']}; color: {THEME['accent']}; }}
            """)
        else:
            b.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['accent']}; border: none; border-radius: 12px;
                    color: #000; font-size: 14px; font-weight: bold; padding: 10px 22px;
                }}
                QPushButton:hover {{ background: {THEME['accent_hover']}; }}
            """)
        return b

    # ── Carga / Guardado ──────────────────────────────────────────────────────

    def _load(self):
        data = load_settings()
        emus = data.get("emulators", {})
        for folder, card in self._cards.items():
            if folder in emus:
                card.set_config(emus[folder])
        g = data.get("general", {})
        self.chk_sound.setChecked(g.get("sound", True))
        self.chk_vsound.setChecked(g.get("video_sound", True))
        self.chk_music.setChecked(g.get("music_enabled", True))
        self.music_vol_slider.setValue(int(g.get("music_volume", 0.5) * 100))
        self.chk_vpreview.setChecked(g.get("video_preview", True))
        self.chk_intro.setChecked(g.get("intro", True))
        self.intro_vol_slider.setValue(int(g.get("intro_volume", 0.7) * 100))
        self.chk_autoscrape.setChecked(g.get("auto_scrape", True))
        self.delay_slider.setValue(int(g.get("video_delay", 2.0) * 10))
        if hasattr(self, "chk_kiosk"):
            self.chk_kiosk.setChecked(g.get("kiosk", False))

    def _save(self):
        data = load_settings()
        data["emulators"] = {f: c.get_config() for f, c in self._cards.items()}
        data["general"] = {
            "sound":         self.chk_sound.isChecked(),
            "video_sound":   self.chk_vsound.isChecked(),
            "music_enabled": self.chk_music.isChecked(),
            "music_volume":  self.music_vol_slider.value() / 100,
            "video_preview": self.chk_vpreview.isChecked(),
            "intro":         self.chk_intro.isChecked(),
            "intro_volume":  self.intro_vol_slider.value() / 100,
            "auto_scrape":   self.chk_autoscrape.isChecked(),
            "video_delay":   self.delay_slider.value() / 10,
            "kiosk":         self.chk_kiosk.isChecked() if hasattr(self, "chk_kiosk") else False,
        }
        save_settings(data)
        # Modo kiosco
        if hasattr(self, "chk_kiosk"):
            main_win = self.window()
            kiosk_on = self.chk_kiosk.isChecked()
            if hasattr(main_win, "_kiosk_enabled"):
                if kiosk_on and not main_win._kiosk_enabled:
                    main_win._enable_kiosk()
                elif not kiosk_on and main_win._kiosk_enabled:
                    main_win._disable_kiosk()

        self.music_settings_changed.emit(
            self.chk_music.isChecked(), self.music_vol_slider.value() / 100)

        if self._theme_changed_pending:
            self._theme_changed_pending = False
            self._toast("✅  Ajustes guardados — reiniciando para aplicar el tema...")
            QTimer.singleShot(900, self.restart_requested.emit)
        else:
            self._toast("✅  Ajustes guardados")

    def _toast(self, msg: str):
        t = QLabel(msg, self)
        t.setStyleSheet(
            "background: rgba(20,180,80,0.92); border-radius: 8px; color: white; "
            "font-size: 13px; font-weight: bold; padding: 10px 22px;")
        t.adjustSize()
        t.move((self.width()-t.width())//2, self.height()-80)
        t.show(); t.raise_()
        QTimer.singleShot(2500, t.deleteLater)

    def handle_gamepad_button(self, button: str):
        # Si hay diálogo de tema activo, redirigir
        if getattr(self, "_theme_dlg", None):
            if button == "ACCEPT":
                self._theme_dlg_accept()
            elif button == "BACK":
                self._theme_dlg_cancel()
            return

        if button == "BACK":
            self.closed.emit()
        elif button == "ACCEPT":
            self._nav_activate()
        elif button == "FAVORITE":
            self._save()
        elif button == "LEFT":
            self._switch_tab(-1)
        elif button == "RIGHT":
            self._switch_tab(1)

    def handle_gamepad_move(self, direction: str):
        # Si hay diálogo de tema activo, redirigir
        if getattr(self, "_theme_dlg", None):
            self._theme_dlg_navigate(direction)
            return

        if not hasattr(self, "tabs"): return

        # Si el ítem enfocado es un slider, LEFT/RIGHT lo ajusta
        if self._nav_items and direction in ("LEFT", "RIGHT"):
            widget, wtype = self._nav_items[self._nav_idx]
            if wtype == "slider":
                step = -1 if direction == "LEFT" else 1
                widget.setValue(widget.value() + step)
                return

        if direction == "UP":
            self._nav_idx = max(0, self._nav_idx - 1)
            self._nav_highlight()
        elif direction == "DOWN":
            self._nav_idx = min(max(0, len(self._nav_items)-1), self._nav_idx + 1)
            self._nav_highlight()
        elif direction == "LEFT":
            self._switch_tab(-1)
        elif direction == "RIGHT":
            self._switch_tab(1)

    def _switch_tab(self, delta: int):
        if not hasattr(self, "tabs"): return
        if self._general_only: return
        new_idx = max(0, min(1, self._current_tab + delta))
        if new_idx != self._current_tab:
            self._current_tab = new_idx
            self.tabs.setCurrentIndex(new_idx)
            self._nav_idx = 0
            self._refresh_nav_items()
            self._nav_highlight()

    def _refresh_nav_items(self):
        """Selecciona la lista de navegación correspondiente a la pestaña activa,
        agregando solo los botones visibles al final."""
        if self._current_tab == 0:  # General
            base = list(self._general_nav_items)
        else:
            base = []
        # Solo agregar botones que estén visibles
        if hasattr(self, "btn_close") and self.btn_close.isVisible():
            base.append((self.btn_close, "action"))
        if hasattr(self, "btn_save"):
            base.append((self.btn_save, "action"))
        self._nav_items = base

    def _nav_highlight(self):
        active_row_widget = None
        for i, (widget, wtype) in enumerate(self._nav_items):
            active = (i == self._nav_idx)

            # Resaltar la fila contenedora si existe
            row = self._nav_rows.get(id(widget))
            if row:
                if active:
                    row.setStyleSheet(f"""
                        background: {THEME['accent_dim']};
                        border-radius: 12px;
                    """)
                    if hasattr(row, '_indicator'):
                        row._indicator.setVisible(True)
                    if hasattr(row, '_label'):
                        row._label.setStyleSheet(
                            f"color: {THEME['accent']}; font-size: 13px; "
                            f"font-weight: 700; background: transparent;")
                    active_row_widget = row
                else:
                    row.setStyleSheet(f"""
                        background: {THEME['bg_card']};
                        border-radius: 12px;
                    """)
                    if hasattr(row, '_indicator'):
                        row._indicator.setVisible(False)
                    if hasattr(row, '_label'):
                        row._label.setStyleSheet(
                            f"color: {THEME['text_secondary']}; font-size: 13px; "
                            f"background: transparent;")

            # Estilos adicionales por tipo
            if wtype == "slider":
                widget.setStyleSheet(
                    self._slider_style_active() if active
                    else self._slider_style())
            elif wtype == "theme":
                key = [k for k, v in self._theme_cards.items() if v is widget][0]
                data = THEMES[key]
                is_selected = (key == THEME.current_key)
                if active:
                    bg = data["accent_dim"]
                elif is_selected:
                    bg = data["bg_card_hover"]
                else:
                    bg = data["gradient_bg"]
                widget.setStyleSheet(f"""
                    QPushButton {{
                        background: {bg};
                        border: {'2px solid ' + data['accent'] if active else 'none'};
                        border-radius: 14px;
                    }}
                """)
            elif wtype == "action":
                is_save = (widget is self.btn_save)
                if active:
                    if is_save:
                        widget.setStyleSheet(f"""
                            QPushButton {{
                                background: {THEME['accent_hover']};
                                border: 2px solid {THEME['text_primary']};
                                border-radius: 12px;
                                color: #000; font-size: 14px;
                                font-weight: bold; padding: 10px 22px;
                            }}
                        """)
                    else:
                        widget.setStyleSheet(f"""
                            QPushButton {{
                                background: {THEME['accent_dim']};
                                border: 2px solid {THEME['accent']};
                                border-radius: 12px;
                                color: {THEME['accent']}; font-size: 13px;
                                font-weight: bold; padding: 10px 18px;
                            }}
                        """)
                else:
                    if is_save:
                        widget.setStyleSheet(f"""
                            QPushButton {{
                                background: {THEME['accent']}; border: 2px solid transparent;
                                border-radius: 12px;
                                color: #000; font-size: 14px;
                                font-weight: bold; padding: 10px 22px;
                            }}
                            QPushButton:hover {{ background: {THEME['accent_hover']}; }}
                        """)
                    else:
                        widget.setStyleSheet(f"""
                            QPushButton {{
                                background: {THEME['bg_card']}; border: 2px solid transparent;
                                border-radius: 12px; color: {THEME['text_dim']};
                                font-size: 13px; font-weight: bold; padding: 10px 18px;
                            }}
                            QPushButton:hover {{
                                background: {THEME['bg_card_hover']};
                                color: {THEME['accent']};
                            }}
                        """)

        # Auto-scroll para que la fila activa sea visible
        if active_row_widget and hasattr(self, "_general_scroll"):
            from PyQt6.QtCore import QTimer
            sc = self._general_scroll
            w  = active_row_widget
            QTimer.singleShot(0, lambda: sc.ensureWidgetVisible(w, 0, 60))
        elif hasattr(self, "_general_scroll") and hasattr(self, "_theme_grid_widget"):
            # Si estamos en la sección de temas, hacer scroll al grid
            for i, (widget, wtype) in enumerate(self._nav_items):
                if wtype == "theme" and i == self._nav_idx:
                    sc = self._general_scroll
                    tg = self._theme_grid_widget
                    from PyQt6.QtCore import QTimer
                    QTimer.singleShot(0, lambda: sc.ensureWidgetVisible(tg, 0, 60))
                    break

    def _nav_activate(self):
        if not self._nav_items: return
        widget, wtype = self._nav_items[self._nav_idx]
        if wtype == "check":
            widget.setChecked(not widget.isChecked())
        elif wtype == "slider":
            pass  # Left/right handles slider
        elif wtype == "theme":
            widget.click()
        elif wtype == "action":
            widget.click()
