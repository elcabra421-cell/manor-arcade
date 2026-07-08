"""
setup_wizard.py — Asistente de primera configuración de Manor Arcade.
Se muestra solo la primera vez o cuando el usuario lo solicita.
Pasos: Bienvenida → Controles → BIOS → Juegos
"""
import json
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QCheckBox, QScrollArea, QProgressBar, QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QThread, pyqtSlot
from PyQt6.QtGui import QPixmap
from theme_manager import THEME
from theme_background import ThemeBackground

WIZARD_FLAG = Path("data/setup_done.json")
ROM_EXTENSIONS = {".nes", ".snes", ".sfc", ".n64", ".z64", ".v64", ".gba",
                  ".gb", ".gbc", ".nds", ".iso", ".bin", ".img", ".chd",
                  ".rvz", ".wbfs", ".cso", ".pbp", ".smd", ".md", ".gen"}
SYSTEM_MAP = {
    ".nes": "nes",   ".snes": "snes", ".sfc": "snes",
    ".n64": "n64",   ".z64":  "n64",  ".v64": "n64",
    ".gba": "gba",   ".gb":   "gb",   ".gbc": "gb",
    ".nds": "nds",   ".rvz":  "gamecube", ".wbfs": "gamecube",
    ".cso": "psp",   ".pbp":  "psp",
    ".smd": "genesis", ".md": "genesis", ".gen": "genesis",
    ".iso": ("ps1", "ps2", "psp", "gamecube", "dreamcast"),
    ".bin": ("ps1", "dreamcast"), ".img": ("ps1", "dreamcast"),
    ".chd": ("ps1", "ps2", "dreamcast"),
}

CONSOLES_DISPLAY = [
    ("ps2",       "PlayStation 2",    "💿", "#1A3A6E"),
    ("ps1",       "PlayStation",      "💿", "#2D2D6E"),
    ("n64",       "Nintendo 64",      "🎮", "#8B1A1A"),
    ("snes",      "Super Nintendo",   "🎮", "#6B2D8B"),
    ("nes",       "Nintendo",         "🎮", "#8B2222"),
    ("psp",       "PSP",              "📱", "#1A5C5C"),
    ("gba",       "Game Boy Advance", "📱", "#3D4A1A"),
    ("nds",       "Nintendo DS",      "📱", "#4A3D1A"),
    ("gamecube",  "GameCube",         "💿", "#3D1A5C"),
    ("genesis",   "Sega Genesis",     "🎮", "#1A1A3D"),
    ("dreamcast", "Dreamcast",        "💿", "#1A3D3D"),
]

BIOS_REQUIREMENTS = [
    {"folder": "bios/ps2",      "label": "PS2 BIOS",        "system": "PlayStation 2",    "required": True},
    {"folder": "bios/ps1",      "label": "PS1 BIOS",        "system": "PlayStation",      "required": True},
    {"file":   "bios/gba/gba_bios.bin",  "label": "GBA BIOS",  "system": "Game Boy Advance", "required": False},
    {"file":   "bios/nds/bios7.bin",     "label": "NDS BIOS (ARM7)", "system": "Nintendo DS", "required": False},
    {"file":   "bios/nds/bios9.bin",     "label": "NDS BIOS (ARM9)", "system": "Nintendo DS", "required": False},
    {"file":   "bios/nds/firmware.bin",  "label": "NDS Firmware",    "system": "Nintendo DS", "required": False},
    {"file":   "bios/dreamcast/dc_boot.bin", "label": "Dreamcast BIOS", "system": "Dreamcast", "required": False},
]


def _bios_present(req: dict) -> bool:
    if "folder" in req:
        folder = Path(req["folder"])
        if not folder.exists():
            return False
        return any(f.suffix.lower() == ".bin" and f.stat().st_size > 100_000
                   for f in folder.iterdir() if f.is_file())
    return Path(req["file"]).exists()


def _count_roms(folder_name: str) -> int:
    folder = Path("roms") / folder_name
    if not folder.exists():
        return 0
    count = 0
    for f in folder.iterdir():
        if f.is_file() and f.suffix.lower() in ROM_EXTENSIONS:
            count += 1
    return count


def is_first_run() -> bool:
    return not WIZARD_FLAG.exists()


def mark_setup_done():
    WIZARD_FLAG.parent.mkdir(parents=True, exist_ok=True)
    WIZARD_FLAG.write_text(json.dumps({"done": True}), encoding="utf-8")


# ── Scanner de ROMs ───────────────────────────────────────────────────────────

class RomScanner(QThread):
    progress      = pyqtSignal(str)
    finished_scan = pyqtSignal(dict)

    def __init__(self, search_paths: list[str]):
        super().__init__()
        self._paths = search_paths
        self._stop  = False

    def stop(self): self._stop = True

    def run(self):
        found: dict[str, int] = {}
        roms_root = Path("roms"); roms_root.mkdir(exist_ok=True)
        for base in self._paths:
            if self._stop: break
            base_p = Path(base)
            if not base_p.exists(): continue
            self.progress.emit(f"Buscando en {base_p.name}…")
            try:
                for f in base_p.rglob("*"):
                    if self._stop: break
                    if f.suffix.lower() not in ROM_EXTENSIONS: continue
                    sys_key = SYSTEM_MAP.get(f.suffix.lower())
                    if not sys_key: continue
                    if isinstance(sys_key, tuple):
                        size_mb = f.stat().st_size / (1024 * 1024)
                        if size_mb > 1000:   sys_key = "ps2"
                        elif size_mb > 600:  sys_key = "gamecube"
                        elif size_mb > 100:  sys_key = "ps1"
                        elif size_mb > 50:   sys_key = "psp"
                        else:                sys_key = sys_key[0]
                    dest = roms_root / sys_key; dest.mkdir(exist_ok=True)
                    link = dest / f.name
                    if not link.exists():
                        try:
                            os.symlink(f.absolute(), link)
                        except Exception:
                            pass
                    found[sys_key] = found.get(sys_key, 0) + 1
            except PermissionError:
                continue
        self.finished_scan.emit(found)


# ── Utilidades ────────────────────────────────────────────────────────────────

def _card() -> QWidget:
    w = QWidget()
    w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    w.setStyleSheet(f"QWidget{{background:{THEME['bg_card']};border-radius:16px;}}")
    return w


# ── Paso 1: Bienvenida ────────────────────────────────────────────────────────

class StepWelcome(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background:transparent;")

        root = QHBoxLayout(self)
        root.setContentsMargins(80, 60, 80, 48)
        root.setSpacing(56)

        # ── Columna izquierda ─────────────────────────────────────────────
        left = QVBoxLayout()
        left.setSpacing(0)
        left.addStretch(1)

        badge = QLabel("✨  PRIMERA VEZ")
        badge.setStyleSheet(f"color:{THEME['accent']};font-size:14px;font-weight:800;"
                            f"letter-spacing:4px;background:transparent;")
        left.addWidget(badge)
        left.addSpacing(18)

        title = QLabel("¡Bienvenido a\nManor Arcade!")
        title.setWordWrap(True)
        title.setStyleSheet("color:#fff;font-size:58px;font-weight:900;"
                            "line-height:1.1;background:transparent;")
        left.addWidget(title)
        left.addSpacing(24)

        desc = QLabel(
            "Tu consola de entretenimiento retro personal.\n"
            "En unos pasos configuraremos tu mando, verificaremos\n"
            "los archivos de sistema y encontraremos tus juegos."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color:{THEME['text_secondary']};font-size:17px;"
                           f"line-height:1.7;background:transparent;")
        left.addWidget(desc)
        left.addSpacing(40)

        steps_lbl = QLabel("Esto tomará solo unos minutos  →")
        steps_lbl.setStyleSheet(f"color:{THEME['accent']};font-size:15px;"
                                f"font-weight:700;background:transparent;")
        left.addWidget(steps_lbl)
        left.addStretch(2)

        root.addLayout(left, stretch=5)

        # ── Columna derecha: características ──────────────────────────────
        right = QVBoxLayout()
        right.setSpacing(14)
        right.addStretch(1)

        features = [
            ("🎮", "Mando automático",      "Cualquier control compatible con Windows"),
            ("🎨", "6 temas visuales",      "Personaliza el aspecto de tu consola"),
            ("🖼️", "Portadas automáticas",   "Carátulas y videos de cada juego"),
            ("🔒", "Modo kiosco",           "Solo Manor Arcade visible en pantalla"),
        ]
        for icon, title_f, sub in features:
            card = QWidget()
            card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            card.setStyleSheet(f"QWidget{{background:{THEME['bg_card']};"
                               f"border-radius:14px;border:1px solid rgba(255,255,255,0.06);}}")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(20, 16, 20, 16)
            cl.setSpacing(16)

            ico = QLabel(icon)
            ico.setFixedWidth(36)
            ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ico.setStyleSheet("font-size:26px;background:transparent;border:none;")
            cl.addWidget(ico)

            col = QVBoxLayout(); col.setSpacing(4)
            t_lbl = QLabel(title_f)
            t_lbl.setStyleSheet("color:#fff;font-size:16px;font-weight:700;"
                                "background:transparent;border:none;")
            s_lbl = QLabel(sub)
            s_lbl.setWordWrap(True)
            s_lbl.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;"
                                "background:transparent;border:none;")
            col.addWidget(t_lbl); col.addWidget(s_lbl)
            cl.addLayout(col, stretch=1)
            right.addWidget(card)

        right.addStretch(1)
        root.addLayout(right, stretch=4)


# ── Paso 2: Controles ─────────────────────────────────────────────────────────

class StepControllers(QWidget):
    def __init__(self):
        super().__init__(); self.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(self); lay.setContentsMargins(80, 60, 80, 32); lay.setSpacing(0)

        badge = QLabel("PASO 2  —  CONTROLES")
        badge.setStyleSheet(f"color:{THEME['accent']};font-size:13px;font-weight:800;"
                            f"letter-spacing:4px;background:transparent;")
        lay.addWidget(badge)
        lay.addSpacing(16)

        t = QLabel("Control detectado")
        t.setStyleSheet("color:#fff;font-size:42px;font-weight:900;background:transparent;")
        lay.addWidget(t)
        lay.addSpacing(14)

        s = QLabel("Manor Arcade configura automáticamente el mapeo de botones "
                   "para DualSense, Xbox, Switch Pro y cualquier control compatible con Windows.")
        s.setWordWrap(True)
        s.setStyleSheet(f"color:{THEME['text_secondary']};font-size:16px;background:transparent;")
        lay.addWidget(s)
        lay.addSpacing(28)

        self._ctrl_lay = QVBoxLayout(); self._ctrl_lay.setSpacing(10)
        lay.addLayout(self._ctrl_lay)
        self._detect()

        kc = _card()
        kl = QHBoxLayout(kc); kl.setContentsMargins(20, 16, 20, 16)
        self.chk_kiosk = QCheckBox()
        self.chk_kiosk.setChecked(False)
        self.chk_kiosk.setStyleSheet(f"""
            QCheckBox::indicator{{width:24px;height:24px;border-radius:6px;
                background:rgba(255,255,255,0.08);border:none;}}
            QCheckBox::indicator:checked{{background:{THEME['accent']};}}
        """)
        kl.addWidget(self.chk_kiosk); kl.addSpacing(14)
        col = QVBoxLayout(); col.setSpacing(3)
        kl_lbl = QLabel("Modo kiosco")
        kl_lbl.setStyleSheet("color:#fff;font-size:15px;font-weight:700;background:transparent;")
        ks_lbl = QLabel("Oculta la barra de Windows — solo Manor Arcade visible en pantalla")
        ks_lbl.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;background:transparent;")
        col.addWidget(kl_lbl); col.addWidget(ks_lbl)
        kl.addLayout(col, stretch=1)
        lay.addSpacing(18)
        lay.addWidget(kc)
        lay.addStretch()

    def _detect(self):
        try:
            import pygame
            if not pygame.get_init(): pygame.init()
            if not pygame.joystick.get_init(): pygame.joystick.init()
            count = pygame.joystick.get_count()
            if count == 0:
                self._add_row("⚠️", "Sin controles detectados",
                              "Conecta un control USB o Bluetooth y reinicia Manor Arcade", dim=True)
            else:
                for i in range(count):
                    js = pygame.joystick.Joystick(i)
                    self._add_row("✅", js.get_name(), "Configurado automáticamente")
        except Exception:
            self._add_row("⚠️", "No se pudo detectar controles", "", dim=True)

    def _add_row(self, icon, name, sub, dim=False):
        c = _card(); rl = QHBoxLayout(c); rl.setContentsMargins(16, 12, 16, 12)
        ic = QLabel(icon); ic.setStyleSheet("font-size:20px;background:transparent;")
        rl.addWidget(ic); rl.addSpacing(12)
        col = QVBoxLayout(); col.setSpacing(3)
        n = QLabel(name)
        n.setStyleSheet(f"color:{'rgba(255,255,255,0.4)' if dim else '#fff'};"
                        "font-size:15px;font-weight:600;background:transparent;")
        col.addWidget(n)
        if sub:
            s = QLabel(sub)
            s.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;background:transparent;")
            col.addWidget(s)
        rl.addLayout(col, stretch=1)
        self._ctrl_lay.addWidget(c)

    def kiosk_enabled(self) -> bool:
        return self.chk_kiosk.isChecked()


# ── Paso 3: BIOS ──────────────────────────────────────────────────────────────

class StepBios(QWidget):
    def __init__(self):
        super().__init__(); self.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(self); lay.setContentsMargins(80, 60, 80, 32); lay.setSpacing(0)

        badge = QLabel("PASO 3  —  ARCHIVOS DE SISTEMA")
        badge.setStyleSheet(f"color:{THEME['accent']};font-size:13px;font-weight:800;"
                            f"letter-spacing:4px;background:transparent;")
        lay.addWidget(badge)
        lay.addSpacing(16)

        t = QLabel("BIOS de consolas")
        t.setStyleSheet("color:#fff;font-size:42px;font-weight:900;background:transparent;")
        lay.addWidget(t)
        lay.addSpacing(12)

        s = QLabel("Algunas consolas necesitan el archivo BIOS original para funcionar. "
                   "Colócalos en la carpeta bios/ de Manor Arcade.")
        s.setWordWrap(True)
        s.setStyleSheet(f"color:{THEME['text_secondary']};font-size:16px;background:transparent;")
        lay.addWidget(s)
        lay.addSpacing(24)

        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}"
                             "QScrollBar:vertical{background:rgba(255,255,255,0.04);width:4px;border-radius:2px;}"
                             "QScrollBar::handle:vertical{background:rgba(212,175,55,0.4);border-radius:2px;min-height:30px;}"
                             "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}")
        scroll.setMinimumHeight(240)
        cw = QWidget(); cw.setStyleSheet("background:transparent;")
        cl = QVBoxLayout(cw); cl.setSpacing(8); cl.setContentsMargins(0, 0, 4, 0)

        self._missing_required = 0

        for req in BIOS_REQUIREMENTS:
            present = _bios_present(req)
            required = req["required"]
            if not present and required:
                self._missing_required += 1

            c = _card()
            rl = QHBoxLayout(c); rl.setContentsMargins(18, 12, 18, 12); rl.setSpacing(14)

            ic = QLabel("✅" if present else ("⚠️" if not required else "❌"))
            ic.setFixedWidth(26)
            ic.setStyleSheet("font-size:18px;background:transparent;")
            rl.addWidget(ic)

            col = QVBoxLayout(); col.setSpacing(3)
            lbl = QLabel(req["label"])
            status_color = ("#6FD99A" if present
                            else (THEME["accent"] if not required else "#FF6B6B"))
            lbl.setStyleSheet(f"color:{status_color};font-size:15px;font-weight:700;background:transparent;")
            col.addWidget(lbl)

            path_lbl = QLabel(req.get("folder", req.get("file", "")))
            path_lbl.setStyleSheet(f"color:{THEME['text_dim']};font-size:11px;background:transparent;")
            col.addWidget(path_lbl)
            rl.addLayout(col, stretch=1)

            sys_lbl = QLabel(req["system"])
            sys_lbl.setStyleSheet(f"color:{THEME['text_dim']};font-size:12px;background:transparent;")
            rl.addWidget(sys_lbl)

            status = QLabel("Encontrado" if present else ("Opcional" if not required else "Requerido"))
            sc = "#6FD99A" if present else (THEME["accent"] if not required else "#FF6B6B")
            status.setStyleSheet(f"color:{sc};font-size:12px;font-weight:700;background:transparent;")
            rl.addWidget(status)
            cl.addWidget(c)

        scroll.setWidget(cw)
        lay.addWidget(scroll)
        lay.addSpacing(14)

        if self._missing_required > 0:
            warn = QLabel(f"⚠️  Faltan {self._missing_required} archivo(s) requerido(s). "
                          f"Puedes continuar y agregarlos después — algunas consolas no funcionarán hasta entonces.")
            warn.setWordWrap(True)
            warn.setStyleSheet(f"color:{THEME['accent']};font-size:13px;font-weight:600;"
                               "background:transparent;")
            lay.addWidget(warn)
        else:
            ok = QLabel("✅  Todos los archivos de sistema están en su lugar.")
            ok.setStyleSheet("color:#6FD99A;font-size:14px;font-weight:700;background:transparent;")
            lay.addWidget(ok)

        lay.addStretch()

    def all_required_present(self) -> bool:
        return self._missing_required == 0


# ── Paso 4: Juegos ────────────────────────────────────────────────────────────

class StepRoms(QWidget):
    def __init__(self):
        super().__init__(); self.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(self); lay.setContentsMargins(80, 52, 80, 24); lay.setSpacing(0)

        badge = QLabel("PASO 4  —  TUS JUEGOS")
        badge.setStyleSheet(f"color:{THEME['accent']};font-size:13px;font-weight:800;"
                            f"letter-spacing:4px;background:transparent;")
        lay.addWidget(badge)
        lay.addSpacing(16)

        t = QLabel("Estado de tus consolas")
        t.setStyleSheet("color:#fff;font-size:42px;font-weight:900;background:transparent;")
        lay.addWidget(t)
        lay.addSpacing(12)

        s = QLabel(
            "Cada consola tiene su carpeta lista. Puedes agregar tus juegos "
            "ahora o en cualquier momento después — Manor Arcade los detectará automáticamente."
        )
        s.setWordWrap(True)
        s.setStyleSheet(f"color:{THEME['text_secondary']};font-size:16px;background:transparent;")
        lay.addWidget(s)
        lay.addSpacing(22)

        # ── Grid de consolas ──────────────────────────────────────────────
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}"
                             "QScrollBar:vertical{background:rgba(255,255,255,0.04);width:4px;border-radius:2px;}"
                             "QScrollBar::handle:vertical{background:rgba(212,175,55,0.4);border-radius:2px;min-height:30px;}"
                             "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}")
        scroll.setMinimumHeight(200)
        cw = QWidget(); cw.setStyleSheet("background:transparent;")
        grid = QGridLayout(cw); grid.setSpacing(10); grid.setContentsMargins(0, 0, 4, 0)

        self._console_cards: dict[str, QLabel] = {}

        for idx, (folder, name, icon, color) in enumerate(CONSOLES_DISPLAY):
            count = _count_roms(folder)
            row, col_pos = divmod(idx, 3)

            card = QWidget()
            card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            has_games = count > 0
            border_color = THEME['accent'] if has_games else "rgba(255,255,255,0.06)"
            card.setStyleSheet(
                f"QWidget{{background:{THEME['bg_card']};border-radius:12px;"
                f"border:1px solid {border_color};}}"
            )
            cl = QVBoxLayout(card); cl.setContentsMargins(14, 12, 14, 12); cl.setSpacing(4)

            top = QHBoxLayout(); top.setSpacing(8)
            ico_lbl = QLabel(icon)
            ico_lbl.setStyleSheet("font-size:20px;background:transparent;border:none;")
            top.addWidget(ico_lbl)

            status_dot = QLabel("●")
            dot_color = "#6FD99A" if has_games else "rgba(255,255,255,0.2)"
            status_dot.setStyleSheet(f"color:{dot_color};font-size:10px;background:transparent;border:none;")
            top.addStretch()
            top.addWidget(status_dot)
            cl.addLayout(top)

            name_lbl = QLabel(name)
            name_lbl.setStyleSheet(f"color:#fff;font-size:13px;font-weight:700;"
                                   "background:transparent;border:none;")
            cl.addWidget(name_lbl)

            count_lbl = QLabel(
                f"{count} juego{'s' if count != 1 else ''}" if has_games
                else "Sin juegos — listo"
            )
            count_color = "#6FD99A" if has_games else THEME["text_dim"]
            count_lbl.setStyleSheet(f"color:{count_color};font-size:12px;"
                                    "background:transparent;border:none;")
            cl.addWidget(count_lbl)

            self._console_cards[folder] = count_lbl
            grid.addWidget(card, row, col_pos)

        scroll.setWidget(cw)
        lay.addWidget(scroll)
        lay.addSpacing(14)

        # ── Sección de búsqueda opcional ──────────────────────────────────
        scan_card = _card()
        scan_card.setStyleSheet(
            f"QWidget{{background:rgba(212,175,55,0.07);border-radius:14px;"
            f"border:1px solid rgba(212,175,55,0.2);}}"
        )
        scl = QHBoxLayout(scan_card); scl.setContentsMargins(20, 14, 20, 14); scl.setSpacing(16)

        scan_ico = QLabel("🔍")
        scan_ico.setStyleSheet("font-size:24px;background:transparent;")
        scl.addWidget(scan_ico)

        scan_text = QVBoxLayout(); scan_text.setSpacing(3)
        scan_title = QLabel("Buscar ROMs en mi PC")
        scan_title.setStyleSheet(f"color:{THEME['accent']};font-size:15px;font-weight:700;background:transparent;")
        scan_sub = QLabel("Escanea automáticamente el equipo y organiza los juegos encontrados por consola")
        scan_sub.setWordWrap(True)
        scan_sub.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;background:transparent;")
        scan_text.addWidget(scan_title); scan_text.addWidget(scan_sub)
        scl.addLayout(scan_text, stretch=1)

        self.btn_scan = QPushButton("Buscar")
        self.btn_scan.setFixedSize(100, 36)
        self.btn_scan.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_scan.setStyleSheet(f"""
            QPushButton{{background:{THEME['accent']};border-radius:10px;
                color:#000;font-size:13px;font-weight:700;border:none;}}
            QPushButton:hover{{background:{THEME['accent_hover']};}}
        """)
        self.btn_scan.clicked.connect(self._start_scan)
        scl.addWidget(self.btn_scan)
        lay.addWidget(scan_card)
        lay.addSpacing(10)

        self.lbl_progress = QLabel("")
        self.lbl_progress.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;background:transparent;")
        lay.addWidget(self.lbl_progress)

        self.prog_bar = QProgressBar()
        self.prog_bar.setRange(0, 0)
        self.prog_bar.setFixedHeight(4); self.prog_bar.setTextVisible(False); self.prog_bar.hide()
        self.prog_bar.setStyleSheet(f"""
            QProgressBar{{background:rgba(255,255,255,0.06);border:none;border-radius:2px;}}
            QProgressBar::chunk{{background:{THEME['accent']};border-radius:2px;}}
        """)
        lay.addWidget(self.prog_bar)
        lay.addStretch()

        self._scanner: RomScanner | None = None
        self._scan_done = False

    def _detect_paths(self) -> list[Path]:
        paths = [Path("roms").absolute()]
        for p in [
            Path.home() / "ROMs", Path.home() / "Roms", Path.home() / "Games",
            Path("D:/ROMs"), Path("D:/Roms"), Path("E:/ROMs"), Path("E:/Roms"),
        ]:
            if p.exists(): paths.append(p)
        return paths[:8]

    def _start_scan(self):
        if self._scanner and self._scanner.isRunning():
            return
        paths = [str(p) for p in self._detect_paths()]
        self.btn_scan.setEnabled(False)
        self.btn_scan.setText("…")
        self._scanner = RomScanner(paths)
        self._scanner.progress.connect(self._on_progress)
        self._scanner.finished_scan.connect(self._on_scan_done)
        self._scanner.start()
        self.prog_bar.show()
        self.lbl_progress.setText("Buscando ROMs en tu PC…")

    def _on_progress(self, msg: str):
        self.lbl_progress.setText(msg)

    @pyqtSlot(dict)
    def _on_scan_done(self, found: dict):
        self._scan_done = True
        self.prog_bar.hide()
        self.btn_scan.setEnabled(True)
        self.btn_scan.setText("Buscar")
        if found:
            total = sum(found.values())
            self.lbl_progress.setText(
                f"✅  Se encontraron {total} juego{'s' if total != 1 else ''} en "
                f"{len(found)} consola{'s' if len(found) != 1 else ''}."
            )
            for folder, count in found.items():
                lbl = self._console_cards.get(folder)
                if lbl:
                    lbl.setText(f"{count} juego{'s' if count != 1 else ''}")
                    lbl.setStyleSheet("color:#6FD99A;font-size:12px;background:transparent;border:none;")
        else:
            self.lbl_progress.setText(
                "No se encontraron ROMs en esta PC. Puedes copiar tus juegos a la carpeta roms/ en cualquier momento."
            )

    def show_scanning(self, msg: str):
        self.lbl_progress.setText(msg); self.prog_bar.show()

    def show_results(self, found: dict):
        self._on_scan_done(found)

    def get_selected_paths(self) -> list[str]:
        return [str(p) for p in self._detect_paths()]

    def scan_done(self) -> bool:
        return self._scan_done


# ── Wizard principal ──────────────────────────────────────────────────────────

STEPS_META = [
    ("1", "Bienvenida", "Conoce Manor Arcade"),
    ("2", "Controles",  "Detecta tu mando"),
    ("3", "BIOS",       "Archivos de sistema"),
    ("4", "Juegos",     "Estado de consolas"),
]


class SetupWizard(QWidget):
    finished = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background:{THEME['bg_main']};")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._current_step = 0
        self._build_ui()

    def _build_ui(self):
        self._bg = ThemeBackground(self)
        self._bg.lower()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)

        # ── Cabecera ──────────────────────────────────────────────────────
        hdr = QWidget(); hdr.setFixedHeight(76)
        hdr.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hdr.setStyleSheet(f"background:{THEME['bg_card']};border-bottom:1px solid rgba(255,255,255,0.06);")
        hl = QHBoxLayout(hdr); hl.setContentsMargins(48, 0, 48, 0)

        px = QPixmap("assets/logos/torres_logo.png")
        logo = QLabel()
        logo.setStyleSheet("background:transparent;")
        if not px.isNull():
            logo.setPixmap(px.scaled(200, 48, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("MANOR ARCADE")
            logo.setStyleSheet(f"color:{THEME['accent']};font-size:20px;font-weight:900;background:transparent;")
        hl.addWidget(logo); hl.addStretch()

        self._step_nums:  list[QLabel] = []
        self._step_lbls:  list[QLabel] = []
        steps_w = QWidget(); steps_w.setStyleSheet("background:transparent;")
        sl = QHBoxLayout(steps_w); sl.setSpacing(10); sl.setContentsMargins(0, 0, 0, 0)
        for i, (num, name, _) in enumerate(STEPS_META):
            n = QLabel(num); n.setFixedSize(34, 34); n.setAlignment(Qt.AlignmentFlag.AlignCenter)
            n.setStyleSheet(f"background:rgba(255,255,255,0.08);color:{THEME['text_dim']};"
                            "border-radius:17px;font-size:13px;font-weight:700;")
            lbl = QLabel(name)
            lbl.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;background:transparent;")
            self._step_nums.append(n); self._step_lbls.append(lbl)
            sl.addWidget(n); sl.addWidget(lbl)
            if i < len(STEPS_META) - 1:
                sep = QLabel("›")
                sep.setStyleSheet(f"color:{THEME['text_dim']};background:transparent;font-size:18px;")
                sl.addWidget(sep)
        hl.addWidget(steps_w)
        root.addWidget(hdr)

        # ── Contenido ─────────────────────────────────────────────────────
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:transparent;")

        self.step_welcome     = StepWelcome()
        self.step_controllers = StepControllers()
        self.step_bios        = StepBios()
        self.step_roms        = StepRoms()

        self._stack.addWidget(self.step_welcome)
        self._stack.addWidget(self.step_controllers)
        self._stack.addWidget(self.step_bios)
        self._stack.addWidget(self.step_roms)
        root.addWidget(self._stack, stretch=1)

        # ── Footer ────────────────────────────────────────────────────────
        footer = QWidget(); footer.setFixedHeight(84)
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setStyleSheet(f"background:{THEME['bg_card']};border-top:1px solid rgba(255,255,255,0.06);")
        fl = QHBoxLayout(footer); fl.setContentsMargins(72, 0, 72, 0); fl.setSpacing(12)

        self.btn_back = QPushButton("◀  Atrás")
        self.btn_back.setFixedSize(160, 52)
        self.btn_back.setVisible(False)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setStyleSheet(f"""
            QPushButton{{background:rgba(255,255,255,0.07);border-radius:16px;
                color:{THEME['text_secondary']};font-size:15px;font-weight:600;border:none;}}
            QPushButton:hover{{background:rgba(255,255,255,0.12);color:#fff;}}
        """)
        self.btn_back.clicked.connect(self._go_back)
        fl.addWidget(self.btn_back); fl.addStretch()

        self.lbl_step = QLabel("Paso 1 de 4")
        self.lbl_step.setStyleSheet(f"color:{THEME['text_dim']};font-size:14px;background:transparent;")
        fl.addWidget(self.lbl_step); fl.addStretch()

        self.btn_next = QPushButton("Siguiente  ▶")
        self.btn_next.setFixedSize(220, 52)
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setStyleSheet(f"""
            QPushButton{{background:{THEME['accent']};border-radius:16px;
                color:#000;font-size:16px;font-weight:900;letter-spacing:1px;border:none;}}
            QPushButton:hover{{background:{THEME['accent_hover']};}}
        """)
        self.btn_next.clicked.connect(self._go_next)
        fl.addWidget(self.btn_next)
        root.addWidget(footer)

        self._update_step_ui()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_bg"):
            self._bg.setGeometry(0, 0, self.width(), self.height())
            self._bg.lower()

    def _update_step_ui(self):
        s = self._current_step
        total = len(STEPS_META)
        self._stack.setCurrentIndex(s)
        self.lbl_step.setText(f"Paso {s + 1} de {total}")
        self.btn_back.setVisible(s > 0)
        self.btn_next.setText("¡Comenzar!  ✓" if s == total - 1 else "Siguiente  ▶")

        for i, (n, lbl) in enumerate(zip(self._step_nums, self._step_lbls)):
            if i < s:
                n.setStyleSheet(f"background:{THEME['accent']};color:#000;border-radius:17px;"
                                "font-size:13px;font-weight:900;")
                n.setText("✓")
                lbl.setStyleSheet(f"color:{THEME['text_secondary']};font-size:13px;background:transparent;")
            elif i == s:
                n.setStyleSheet(f"background:{THEME['accent_dim']};color:{THEME['accent']};"
                                "border-radius:17px;font-size:13px;font-weight:900;border:2px solid " + THEME['accent'] + ";")
                n.setText(str(i + 1))
                lbl.setStyleSheet(f"color:#fff;font-size:13px;background:transparent;font-weight:700;")
            else:
                n.setStyleSheet("background:rgba(255,255,255,0.08);color:rgba(255,255,255,0.3);"
                                "border-radius:17px;font-size:13px;font-weight:700;")
                n.setText(str(i + 1))
                lbl.setStyleSheet(f"color:{THEME['text_dim']};font-size:13px;background:transparent;")

    def _go_back(self):
        if self._current_step > 0:
            self._current_step -= 1
            self._update_step_ui()

    def _go_next(self):
        total = len(STEPS_META)
        if self._current_step == total - 1:
            self._finish(); return
        self._current_step += 1
        self._update_step_ui()

    def _finish(self):
        mark_setup_done()
        self.finished.emit({
            "kiosk":     self.step_controllers.kiosk_enabled(),
            "scan_done": self.step_roms.scan_done(),
            "bios_ok":   self.step_bios.all_required_present(),
        })
