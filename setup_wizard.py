"""
setup_wizard.py — Asistente de primera configuración de Manor Arcade.
Se muestra solo la primera vez o cuando el usuario lo solicita.
"""
import json
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QCheckBox, QScrollArea, QFrame, QProgressBar
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QThread, pyqtSlot
from PyQt6.QtGui import QPixmap
from theme_manager import THEME

WIZARD_FLAG = Path("data/setup_done.json")
ROM_EXTENSIONS = {".nes",".snes",".sfc",".n64",".z64",".v64",".gba",
                  ".gb",".gbc",".nds",".iso",".bin",".img",".chd",
                  ".rvz",".wbfs",".cso",".pbp",".smd",".md",".gen"}

SYSTEM_MAP = {
    ".nes":  "nes",  ".snes": "snes", ".sfc":  "snes",
    ".n64":  "n64",  ".z64":  "n64",  ".v64":  "n64",
    ".gba":  "gba",  ".gb":   "gb",   ".gbc":  "gb",
    ".nds":  "nds",  ".iso":  ("ps1","ps2","psp","gamecube","dreamcast"),
    ".bin":  ("ps1","dreamcast"), ".img": ("ps1","dreamcast"),
    ".chd":  ("ps1","ps2","dreamcast"), ".rvz": "gamecube",
    ".wbfs": "gamecube", ".cso": "psp", ".pbp": "psp",
    ".smd":  "genesis", ".md": "genesis", ".gen": "genesis",
}


def is_first_run() -> bool:
    return not WIZARD_FLAG.exists()


def mark_setup_done():
    WIZARD_FLAG.parent.mkdir(parents=True, exist_ok=True)
    WIZARD_FLAG.write_text(json.dumps({"done": True}))


# ── Scanner de ROMs ───────────────────────────────────────────────────────────

class RomScanner(QThread):
    found = pyqtSignal(str, str)      # carpeta_destino, ruta_rom
    progress = pyqtSignal(str)        # mensaje
    finished_scan = pyqtSignal(dict)  # {system: count}

    def __init__(self, search_paths: list[str]):
        super().__init__()
        self._paths = search_paths
        self._stop  = False

    def stop(self): self._stop = True

    def run(self):
        found: dict[str, int] = {}
        roms_root = Path("roms")
        roms_root.mkdir(exist_ok=True)

        for base in self._paths:
            if self._stop: break
            base_p = Path(base)
            if not base_p.exists(): continue
            self.progress.emit(f"Buscando en {base_p}...")
            try:
                for f in base_p.rglob("*"):
                    if self._stop: break
                    if f.suffix.lower() not in ROM_EXTENSIONS: continue
                    sys_key = SYSTEM_MAP.get(f.suffix.lower())
                    if not sys_key: continue
                    if isinstance(sys_key, tuple):
                        # Intentar inferir la consola por el tamaño del archivo
                        size_mb = f.stat().st_size / (1024*1024)
                        if size_mb > 1000: sys_key = "ps2"
                        elif size_mb > 600: sys_key = "gamecube"
                        elif size_mb > 100: sys_key = "ps1"
                        elif size_mb > 50:  sys_key = "psp"
                        else:               sys_key = sys_key[0]
                    dest = roms_root / sys_key
                    dest.mkdir(exist_ok=True)
                    link = dest / f.name
                    if not link.exists():
                        try:
                            os.symlink(f.absolute(), link)
                        except Exception:
                            pass  # symlink puede fallar en algunas configs
                    found[sys_key] = found.get(sys_key, 0) + 1
                    self.progress.emit(f"  {sys_key}: {found[sys_key]} juegos")
            except PermissionError:
                continue

        self.finished_scan.emit(found)


# ── Pasos del wizard ──────────────────────────────────────────────────────────

def _step_card() -> QWidget:
    w = QWidget()
    w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    w.setStyleSheet(f"QWidget {{ background: {THEME['bg_card']}; border-radius: 20px; }}")
    return w


class StepWelcome(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(48, 48, 48, 24)
        lay.setSpacing(20)
        lay.addStretch()

        badge = QLabel("✨  PRIMERA VEZ")
        badge.setStyleSheet(f"color:{THEME['accent']}; font-size:11px; font-weight:800; "
                            f"letter-spacing:3px; background:transparent;")
        lay.addWidget(badge)

        t = QLabel("¡Bienvenido a\nManor Arcade!")
        t.setStyleSheet("color:#fff; font-size:34px; font-weight:900; "
                        "line-height:1.15; background:transparent;")
        lay.addWidget(t)

        s = QLabel("Tu consola de entretenimiento retro personal.\n"
                   "En los siguientes pasos detectaremos tu mando\n"
                   "y encontraremos tus juegos automáticamente.")
        s.setWordWrap(True)
        s.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:14px; "
                        f"line-height:1.7; background:transparent;")
        lay.addWidget(s)
        lay.addSpacing(20)

        # Features
        for icon, text in [
            ("🎮", "Control automático — cualquier mando compatible"),
            ("🎨", "6 temas visuales personalizables"),
            ("🖼️", "Portadas y videos descargados automáticamente"),
            ("🔒", "Modo kiosco — solo tu consola en pantalla"),
        ]:
            row = QHBoxLayout(); row.setSpacing(14)
            ic = QLabel(icon); ic.setStyleSheet("font-size:18px; background:transparent;")
            tx = QLabel(text); tx.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:13px; background:transparent;")
            row.addWidget(ic); row.addWidget(tx); row.addStretch()
            w = QWidget(); w.setStyleSheet("background:transparent;"); w.setLayout(row)
            lay.addWidget(w)

        lay.addStretch()


class StepControllers(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(48, 48, 48, 24)
        lay.setSpacing(20)

        badge = QLabel("PASO 2")
        badge.setStyleSheet(f"color:{THEME['accent']}; font-size:11px; font-weight:800; "
                            f"letter-spacing:3px; background:transparent;")
        lay.addWidget(badge)

        t = QLabel("Controles\ndetectados")
        t.setStyleSheet("color:#fff; font-size:30px; font-weight:900; "
                        "line-height:1.15; background:transparent;")
        lay.addWidget(t)

        s = QLabel("Manor Arcade configura automáticamente el mapeo de botones "
                   "para cualquier control compatible con Windows (DualSense, Xbox, etc.)")
        s.setWordWrap(True)
        s.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:13px; background:transparent; line-height:1.5;")
        lay.addWidget(s)

        # Detectar controles
        self.controller_list = QWidget()
        self.controller_list.setStyleSheet("background: transparent;")
        self._ctrl_lay = QVBoxLayout(self.controller_list)
        self._ctrl_lay.setSpacing(8)
        lay.addWidget(self.controller_list)

        self._detect_controllers()

        # Modo kiosco
        kiosk_card = _step_card()
        kiosk_lay  = QHBoxLayout(kiosk_card)
        kiosk_lay.setContentsMargins(20, 16, 20, 16)
        self.chk_kiosk = QCheckBox()
        self.chk_kiosk.setChecked(True)
        self.chk_kiosk.setStyleSheet(f"""
            QCheckBox::indicator {{ width:22px; height:22px; border-radius:6px;
                background:rgba(255,255,255,0.08); border:none; }}
            QCheckBox::indicator:checked {{
                background:{THEME['accent']}; border:none;
                image: url(assets/icons/check.png);
            }}
        """)
        kiosk_lay.addWidget(self.chk_kiosk)
        kiosk_lay.addSpacing(12)
        col = QVBoxLayout(); col.setSpacing(2)
        kl = QLabel("Modo kiosco")
        kl.setStyleSheet(f"color:#fff; font-size:13px; font-weight:700; background:transparent;")
        ks = QLabel("Oculta la barra de Windows — solo Manor Arcade visible")
        ks.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
        col.addWidget(kl); col.addWidget(ks)
        kiosk_lay.addLayout(col, stretch=1)
        lay.addWidget(kiosk_card)
        lay.addStretch()

    def _detect_controllers(self):
        try:
            import pygame
            if not pygame.get_init(): pygame.init()
            if not pygame.joystick.get_init(): pygame.joystick.init()
            count = pygame.joystick.get_count()
            if count == 0:
                self._add_ctrl_row("⚠️", "Sin controles detectados",
                                   "Conecta un control y reinicia Manor Arcade", dim=True)
            else:
                for i in range(count):
                    js = pygame.joystick.Joystick(i)
                    self._add_ctrl_row("✅", js.get_name(), "Configurado automáticamente")
        except Exception:
            self._add_ctrl_row("⚠️", "No se pudo detectar controles", "", dim=True)

    def _add_ctrl_row(self, icon, name, sub, dim=False):
        card = _step_card()
        row = QHBoxLayout(card)
        row.setContentsMargins(16, 12, 16, 12)
        ico = QLabel(icon)
        ico.setStyleSheet("font-size:18px; background:transparent;")
        row.addWidget(ico)
        row.addSpacing(10)
        col = QVBoxLayout(); col.setSpacing(2)
        n = QLabel(name)
        n.setStyleSheet(f"color:{'rgba(255,255,255,0.4)' if dim else '#fff'}; "
                        f"font-size:13px; font-weight:600; background:transparent;")
        col.addWidget(n)
        if sub:
            s = QLabel(sub)
            s.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
            col.addWidget(s)
        row.addLayout(col, stretch=1)
        self._ctrl_lay.addWidget(card)

    def kiosk_enabled(self) -> bool:
        return self.chk_kiosk.isChecked()


class StepRoms(QWidget):
    scan_requested = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(48, 48, 48, 24)
        lay.setSpacing(16)

        badge = QLabel("PASO 3")
        badge.setStyleSheet(f"color:{THEME['accent']}; font-size:11px; font-weight:800; "
                            f"letter-spacing:3px; background:transparent;")
        lay.addWidget(badge)

        t = QLabel("Tus juegos")
        t.setStyleSheet("color:#fff; font-size:30px; font-weight:900; background:transparent;")
        lay.addWidget(t)

        s = QLabel("Buscamos ROMs en las ubicaciones más comunes de tu PC "
                   "y las organizamos automáticamente por consola.")
        s.setWordWrap(True)
        s.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:13px; background:transparent; line-height:1.5;")
        lay.addWidget(s)

        # Rutas a escanear
        self._paths = self._detect_paths()
        self._checks: list[tuple[QCheckBox, str]] = []

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { background:transparent; border:none; }")
        scroll.setFixedHeight(200)

        cw = QWidget(); cw.setStyleSheet("background:transparent;")
        cl = QVBoxLayout(cw); cl.setSpacing(6); cl.setContentsMargins(0, 0, 8, 0)

        for path in self._paths:
            card = _step_card()
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            chk = QCheckBox()
            chk.setChecked(True)
            chk.setStyleSheet(f"""
                QCheckBox::indicator {{ width:20px; height:20px; border-radius:5px;
                    background:rgba(255,255,255,0.08); border:none; }}
                QCheckBox::indicator:checked {{ background:{THEME['accent']}; }}
            """)
            lbl = QLabel(str(path))
            lbl.setStyleSheet(f"color:{THEME['text_primary']}; font-size:12px; background:transparent;")
            row.addWidget(chk); row.addSpacing(10); row.addWidget(lbl, stretch=1)
            cl.addWidget(card)
            self._checks.append((chk, str(path)))

        scroll.setWidget(cw)
        lay.addWidget(scroll)

        # Progreso
        self.lbl_progress = QLabel("")
        self.lbl_progress.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
        lay.addWidget(self.lbl_progress)

        self.prog_bar = QProgressBar()
        self.prog_bar.setRange(0, 0)  # modo indeterminado
        self.prog_bar.setFixedHeight(4)
        self.prog_bar.setTextVisible(False)
        self.prog_bar.hide()
        self.prog_bar.setStyleSheet(f"""
            QProgressBar {{ background:rgba(255,255,255,0.06); border:none; border-radius:2px; }}
            QProgressBar::chunk {{ background:{THEME['accent']}; border-radius:2px; }}
        """)
        lay.addWidget(self.prog_bar)

        self.result_lbl = QLabel("")
        self.result_lbl.setWordWrap(True)
        self.result_lbl.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:11px; background:transparent;")
        lay.addWidget(self.result_lbl)
        lay.addStretch()

    def _detect_paths(self) -> list[Path]:
        paths = []
        # Carpeta roms del propio Manor Arcade
        paths.append(Path("roms").absolute())
        # Rutas comunes
        for p in [
            Path.home() / "ROMs",
            Path.home() / "Roms",
            Path.home() / "Games",
            Path("D:/ROMs"), Path("D:/Roms"),
            Path("E:/ROMs"), Path("E:/Roms"),
            Path("F:/ROMs"), Path("F:/retrobat/roms"),
        ]:
            if p.exists(): paths.append(p)
        return paths[:8]

    def get_selected_paths(self) -> list[str]:
        return [p for chk, p in self._checks if chk.isChecked()]

    def show_scanning(self, msg: str):
        self.lbl_progress.setText(msg)
        self.prog_bar.show()

    def show_results(self, found: dict):
        self.prog_bar.hide()
        if found:
            lines = [f"✅  {sys}: {count} juegos" for sys, count in found.items()]
            self.result_lbl.setText("\n".join(lines[:8]))
        else:
            self.result_lbl.setText("No se encontraron ROMs en las rutas seleccionadas.")


# ── Wizard principal ──────────────────────────────────────────────────────────

class SetupWizard(QWidget):
    finished = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: {THEME['bg_main']};")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._scanner: RomScanner | None = None
        self._scan_done = False
        self._current_step = 0
        self._build_ui()

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Panel izquierdo — branding ────────────────────────────────────
        left = QWidget()
        left.setFixedWidth(380)
        left.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        left.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                    stop:0 #080D14, stop:1 #0D1520);
                border-right: 1px solid rgba(255,255,255,0.06);
            }}
        """)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(44, 48, 44, 40)
        ll.setSpacing(0)

        # Logo
        px = QPixmap("assets/logos/torres_logo.png")
        logo = QLabel()
        logo.setStyleSheet("background:transparent;")
        if not px.isNull():
            logo.setPixmap(px.scaled(260, 68, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("MANOR ARCADE")
            logo.setStyleSheet(f"color:{THEME['accent']}; font-size:24px; font-weight:900; "
                               f"letter-spacing:4px; background:transparent;")
        ll.addWidget(logo)
        ll.addSpacing(40)

        # Título grande
        t = QLabel("Configuración\ninicial")
        t.setStyleSheet("color:#fff; font-size:30px; font-weight:900; "
                        "line-height:1.2; background:transparent;")
        ll.addWidget(t)
        ll.addSpacing(12)

        sub = QLabel("Vamos a preparar todo para que\npuedas jugar de inmediato.")
        sub.setStyleSheet(f"color:{THEME['text_dim']}; font-size:13px; "
                          f"line-height:1.6; background:transparent;")
        ll.addWidget(sub)
        ll.addStretch()

        # Steps indicator vertical
        self._step_indicators: list[tuple] = []
        steps_data = [
            ("1", "Bienvenida",  "Conoce Manor Arcade"),
            ("2", "Controles",   "Detecta tu mando"),
            ("3", "Juegos",      "Encuentra tus ROMs"),
        ]
        for i, (num, title, desc) in enumerate(steps_data):
            row = QHBoxLayout(); row.setSpacing(14); row.setContentsMargins(0,0,0,0)

            num_lbl = QLabel(num)
            num_lbl.setFixedSize(32, 32)
            num_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num_lbl.setStyleSheet(f"background:rgba(255,255,255,0.08); color:{THEME['text_dim']}; "
                                  f"border-radius:16px; font-size:13px; font-weight:700;")

            col = QVBoxLayout(); col.setSpacing(1)
            tl = QLabel(title)
            tl.setStyleSheet(f"color:{THEME['text_dim']}; font-size:13px; font-weight:700; background:transparent;")
            dl = QLabel(desc)
            dl.setStyleSheet(f"color:rgba(255,255,255,0.25); font-size:11px; background:transparent;")
            col.addWidget(tl); col.addWidget(dl)

            row.addWidget(num_lbl)
            row.addLayout(col)
            row.addStretch()

            w = QWidget(); w.setStyleSheet("background:transparent;"); w.setLayout(row)
            ll.addWidget(w)
            self._step_indicators.append((num_lbl, tl, dl))

            if i < 2:
                line = QWidget()
                line.setFixedSize(2, 20)
                line.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                line.setStyleSheet("background:rgba(255,255,255,0.08);")
                lw = QHBoxLayout(); lw.setContentsMargins(15, 0, 0, 0)
                lw.addWidget(line); lw.addStretch()
                lw_w = QWidget(); lw_w.setStyleSheet("background:transparent;"); lw_w.setLayout(lw)
                ll.addWidget(lw_w)

        ll.addStretch()

        # Versión
        ver = QLabel("Manor Arcade · Torres Custom")
        ver.setStyleSheet(f"color:rgba(255,255,255,0.2); font-size:10px; background:transparent;")
        ll.addWidget(ver)

        root.addWidget(left)

        # ── Panel derecho — contenido ─────────────────────────────────────
        right = QWidget()
        right.setStyleSheet("background:transparent;")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        # Stack de pasos
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:transparent;")

        self.step_welcome     = StepWelcome()
        self.step_controllers = StepControllers()
        self.step_roms        = StepRoms()

        self._stack.addWidget(self.step_welcome)
        self._stack.addWidget(self.step_controllers)
        self._stack.addWidget(self.step_roms)
        rl.addWidget(self._stack, stretch=1)

        # Footer
        footer = QWidget()
        footer.setFixedHeight(76)
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setStyleSheet(f"background:rgba(255,255,255,0.02); border-top:1px solid rgba(255,255,255,0.05);")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(48, 0, 48, 0); fl.setSpacing(12)

        self.btn_back = QPushButton("◀  Atrás")
        self.btn_back.setFixedSize(130, 46)
        self.btn_back.setVisible(False)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setStyleSheet(f"""
            QPushButton {{ background:rgba(255,255,255,0.06); border-radius:14px;
                color:{THEME['text_dim']}; font-size:13px; font-weight:600; }}
            QPushButton:hover {{ background:rgba(255,255,255,0.10); color:#fff; }}
        """)
        self.btn_back.clicked.connect(self._go_back)
        fl.addWidget(self.btn_back)
        fl.addStretch()

        self.lbl_step = QLabel("Paso 1 de 3")
        self.lbl_step.setStyleSheet(f"color:{THEME['text_dim']}; font-size:12px; background:transparent;")
        fl.addWidget(self.lbl_step)
        fl.addStretch()

        self.btn_next = QPushButton("Siguiente  ▶")
        self.btn_next.setFixedSize(180, 46)
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setStyleSheet(f"""
            QPushButton {{ background:{THEME['accent']}; border-radius:14px;
                color:#000; font-size:14px; font-weight:900; letter-spacing:1px; }}
            QPushButton:hover {{ background:{THEME['accent_hover']}; }}
        """)
        self.btn_next.clicked.connect(self._go_next)
        fl.addWidget(self.btn_next)

        rl.addWidget(footer)
        root.addWidget(right, stretch=1)

        self._update_step_ui()

    def _update_step_ui(self):
        s = self._current_step
        self._stack.setCurrentIndex(s)
        self.lbl_step.setText(f"Paso {s+1} de 3")
        self.btn_back.setVisible(s > 0)
        self.btn_next.setText("¡Comenzar!  ✓" if s == 2 else "Siguiente  ▶")

        for i, (num, tl, dl) in enumerate(self._step_indicators):
            if i < s:
                num.setStyleSheet(f"background:{THEME['accent']}; color:#000; border-radius:16px; font-size:14px; font-weight:900;")
                num.setText("✓")
                tl.setStyleSheet(f"color:{THEME['text_secondary']}; font-size:13px; font-weight:700; background:transparent;")
            elif i == s:
                num.setStyleSheet(f"background:{THEME['accent_dim']}; color:{THEME['accent']}; border-radius:16px; font-size:13px; font-weight:900;")
                num.setText(str(i+1))
                tl.setStyleSheet(f"color:#fff; font-size:13px; font-weight:900; background:transparent;")
                dl.setStyleSheet(f"color:{THEME['accent']}; font-size:11px; background:transparent;")
            else:
                num.setStyleSheet(f"background:rgba(255,255,255,0.08); color:{THEME['text_dim']}; border-radius:16px; font-size:13px; font-weight:700;")
                num.setText(str(i+1))
                tl.setStyleSheet(f"color:{THEME['text_dim']}; font-size:13px; font-weight:700; background:transparent;")
                dl.setStyleSheet(f"color:rgba(255,255,255,0.25); font-size:11px; background:transparent;")

    def _go_back(self):
        if self._current_step > 0:
            self._current_step -= 1
            self._update_step_ui()

    def _go_next(self):
        if self._current_step == 2:
            self._finish(); return
        self._current_step += 1
        self._update_step_ui()
        if self._current_step == 2 and not self._scan_done:
            QTimer.singleShot(600, self._start_scan)

    def _start_scan(self):
        paths = self.step_roms.get_selected_paths()
        if not paths: return
        self._scanner = RomScanner(paths)
        self._scanner.progress.connect(self.step_roms.show_scanning)
        self._scanner.finished_scan.connect(self._on_scan_done)
        self._scanner.start()
        self.step_roms.show_scanning("Buscando ROMs...")

    @pyqtSlot(dict)
    def _on_scan_done(self, found: dict):
        self._scan_done = True
        self.step_roms.show_results(found)

    def _finish(self):
        mark_setup_done()
        config = {
            "kiosk":     self.step_controllers.kiosk_enabled(),
            "scan_done": self._scan_done,
        }
        self.finished.emit(config)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Fondo semitransparente
        from theme_background import ThemeBackground
        self._bg = ThemeBackground(self)
        self._bg.lower()

        # Panel central
        panel = QWidget()
        panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        panel.setStyleSheet(f"QWidget {{ background: rgba(6,10,15,0.92); }}")
        panel_lay = QVBoxLayout(panel)
        panel_lay.setContentsMargins(0, 0, 0, 0)
        panel_lay.setSpacing(0)
        root.addWidget(panel)

        # Cabecera
        hdr = QWidget()
        hdr.setFixedHeight(64)
        hdr.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        hdr.setStyleSheet(f"background:{THEME['bg_card']}; border-bottom:1px solid rgba(255,255,255,0.05);")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(28, 0, 28, 0)

        # Steps indicator
        self._step_labels: list[QLabel] = []
        steps_w = QWidget(); steps_w.setStyleSheet("background:transparent;")
        sl = QHBoxLayout(steps_w); sl.setSpacing(6); sl.setContentsMargins(0,0,0,0)
        for i, name in enumerate(["Bienvenida", "Controles", "ROMs"]):
            num = QLabel(str(i+1))
            num.setFixedSize(24, 24)
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num.setStyleSheet(f"background:rgba(255,255,255,0.08); color:{THEME['text_dim']}; "
                              f"border-radius:12px; font-size:11px; font-weight:700;")
            lbl = QLabel(name)
            lbl.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
            self._step_labels.append((num, lbl))
            sl.addWidget(num); sl.addWidget(lbl)
            if i < 2:
                sep = QLabel("›")
                sep.setStyleSheet(f"color:{THEME['text_dim']}; background:transparent; font-size:14px;")
                sl.addWidget(sep)
        hl.addWidget(steps_w); hl.addStretch()

        ver = QLabel("Manor Arcade")
        ver.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
        hl.addWidget(ver)
        panel_lay.addWidget(hdr)

        # Contenido
        content_wrap = QWidget(); content_wrap.setStyleSheet("background:transparent;")
        cw_lay = QHBoxLayout(content_wrap)
        cw_lay.setContentsMargins(60, 40, 60, 0)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:transparent;")

        self.step_welcome     = StepWelcome()
        self.step_controllers = StepControllers()
        self.step_roms        = StepRoms()

        self._stack.addWidget(self.step_welcome)
        self._stack.addWidget(self.step_controllers)
        self._stack.addWidget(self.step_roms)
        cw_lay.addWidget(self._stack)
        panel_lay.addWidget(content_wrap, stretch=1)

        # Footer
        footer = QWidget()
        footer.setFixedHeight(72)
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setStyleSheet(f"background:{THEME['bg_card']}; border-top:1px solid rgba(255,255,255,0.05);")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(60, 0, 60, 0); fl.setSpacing(12)

        self.btn_back = QPushButton("◀  Atrás")
        self.btn_back.setFixedSize(120, 42)
        self.btn_back.setVisible(False)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setStyleSheet(f"""
            QPushButton {{ background:transparent; border-radius:12px;
                color:{THEME['text_dim']}; font-size:13px; font-weight:600; }}
            QPushButton:hover {{ color:{THEME['accent']}; }}
        """)
        self.btn_back.clicked.connect(self._go_back)
        fl.addWidget(self.btn_back)
        fl.addStretch()

        self.lbl_step = QLabel("Paso 1 de 3")
        self.lbl_step.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
        fl.addWidget(self.lbl_step)
        fl.addStretch()

        self.btn_next = QPushButton("Siguiente  ▶")
        self.btn_next.setFixedSize(160, 42)
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setStyleSheet(f"""
            QPushButton {{ background:{THEME['accent']}; border-radius:12px;
                color:#000; font-size:13px; font-weight:900; }}
            QPushButton:hover {{ background:{THEME['accent_hover']}; }}
        """)
        self.btn_next.clicked.connect(self._go_next)
        fl.addWidget(self.btn_next)

        panel_lay.addWidget(footer)

        self._current_step = 0
        self._update_step_ui()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_bg"):
            self._bg.setGeometry(0, 0, self.width(), self.height())
            self._bg.lower()

    def _update_step_ui(self):
        s = self._current_step
        self._stack.setCurrentIndex(s)
        self.lbl_step.setText(f"Paso {s+1} de 3")
        self.btn_back.setVisible(s > 0)
        is_last = (s == 2)
        self.btn_next.setText("¡Comenzar!  ✓" if is_last else "Siguiente  ▶")

        # Actualizar indicadores de paso
        for i, (num, lbl) in enumerate(self._step_labels):
            if i < s:
                num.setStyleSheet(f"background:{THEME['accent']}; color:#000; border-radius:12px; font-size:11px; font-weight:900;")
                lbl.setStyleSheet(f"color:{THEME['accent']}; font-size:11px; background:transparent; font-weight:700;")
            elif i == s:
                num.setStyleSheet(f"background:{THEME['accent_dim']}; color:{THEME['accent']}; border-radius:12px; font-size:11px; font-weight:900;")
                lbl.setStyleSheet(f"color:#fff; font-size:11px; background:transparent; font-weight:700;")
            else:
                num.setStyleSheet(f"background:rgba(255,255,255,0.08); color:{THEME['text_dim']}; border-radius:12px; font-size:11px; font-weight:700;")
                lbl.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")

    def _go_back(self):
        if self._current_step > 0:
            self._current_step -= 1
            self._update_step_ui()

    def _go_next(self):
        if self._current_step == 2:
            self._finish()
            return
        self._current_step += 1
        self._update_step_ui()

        # En el paso de ROMs, iniciar escaneo automáticamente
        if self._current_step == 2 and not self._scan_done:
            QTimer.singleShot(600, self._start_scan)

    def _start_scan(self):
        paths = self.step_roms.get_selected_paths()
        if not paths: return
        self._scanner = RomScanner(paths)
        self._scanner.progress.connect(self.step_roms.show_scanning)
        self._scanner.finished_scan.connect(self._on_scan_done)
        self._scanner.start()
        self.step_roms.show_scanning("Buscando ROMs...")

    @pyqtSlot(dict)
    def _on_scan_done(self, found: dict):
        self._scan_done = True
        self.step_roms.show_results(found)

    def _finish(self):
        mark_setup_done()
        config = {
            "kiosk": self.step_controllers.kiosk_enabled(),
            "scan_done": self._scan_done,
        }
        self.finished.emit(config)