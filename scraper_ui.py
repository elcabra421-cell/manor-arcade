"""
scraper_ui.py  —  Pantalla de scraping — diseño limpio con navegación por mando.
"""
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QTextEdit, QPushButton, QLineEdit, QScrollArea, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSlot, QSettings
from virtual_keyboard import VirtualKeyboard
from scraper import ScraperThread
from theme_manager import THEME

ALL_SYSTEMS = [
    ("PlayStation 2",    "ps2",      "󰋌"),
    ("PlayStation",      "ps1",      "󰋌"),
    ("Nintendo 64",      "n64",      "󱢮"),
    ("Super Nintendo",   "snes",     "󱢮"),
    ("Nintendo",         "nes",      "󱢮"),
    ("GameCube",         "gamecube", "󱢮"),
    ("PSP",              "psp",      "󰕺"),
    ("Game Boy Advance", "gba",      "󰕺"),
    ("Game Boy",         "gb",       "󰕺"),
    ("Nintendo DS",      "nds",      "󰕺"),
    ("Sega Genesis",     "genesis",  "󱢮"),
    ("Dreamcast",        "dreamcast","󱢮"),
]

PLATFORM_COLORS = {
    "ps2": "#003087", "ps1": "#003087",
    "n64": "#E60012", "snes": "#E60012", "nes": "#E60012",
    "gamecube": "#6A0DAD", "psp": "#003087",
    "gba": "#8B1A1A", "gb": "#306230", "nds": "#E60012",
    "genesis": "#1A1A2E", "dreamcast": "#FF6600",
}


class ConsoleToggle(QWidget):
    def __init__(self, name: str, folder: str, parent=None):
        super().__init__(parent)
        self.folder   = folder
        self._checked = True
        self._focused = False
        self.setFixedHeight(40)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # Necesario para que el fondo del QWidget se pinte correctamente
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 0, 12, 0)
        lay.setSpacing(10)

        color = PLATFORM_COLORS.get(folder, THEME['accent'])
        self._strip = QFrame()
        self._strip.setFixedSize(4, 22)
        self._strip.setStyleSheet(f"background:{color}; border-radius:2px;")
        lay.addWidget(self._strip)

        self._lbl = QLabel(name)
        lay.addWidget(self._lbl, stretch=1)

        self._check = QLabel()
        self._check.setFixedSize(20, 20)
        self._check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._check)

        self._refresh()

    def _refresh(self):
        acc = THEME['accent']
        # Siempre 2px de borde para evitar saltos de layout
        if self._focused:
            bg     = THEME['bg_card_hover']
            border = acc
            txt    = acc
            chk    = "▶"
            chk_c  = acc
        elif self._checked:
            bg     = "rgba(212,175,55,0.06)"
            border = "rgba(212,175,55,0.25)"
            txt    = THEME['text_primary']
            chk    = "✓"
            chk_c  = acc
        else:
            bg     = "transparent"
            border = "rgba(255,255,255,0.06)"
            txt    = THEME['text_dim']
            chk    = ""
            chk_c  = "transparent"

        self.setStyleSheet(f"""
            ConsoleToggle {{
                background: {bg};
                border: 2px solid {border};
                border-radius: 8px;
            }}
        """)
        self._lbl.setStyleSheet(
            f"color:{txt}; font-size:12px; font-weight:600;"
            f"background:transparent; border:none;")
        self._check.setText(chk)
        self._check.setStyleSheet(
            f"color:{chk_c}; font-size:13px; font-weight:bold;"
            f"background:transparent; border:none;")

    def is_checked(self): return self._checked
    def set_checked(self, v): self._checked = v; self._refresh()
    def toggle(self): self._checked = not self._checked; self._refresh()
    def set_focused(self, v): self._focused = v; self._refresh()
    def mousePressEvent(self, e): self.toggle()


class ScraperPage(QWidget):
    from PyQt6.QtCore import pyqtSignal as _sig
    scraping_bg   = _sig(bool)   # True = empezó en background, False = terminó
    scraping_done = _sig()       # scraping completado mientras estaba en BG

    def __init__(self, roms_root: Path, on_done_callback):
        super().__init__()
        self.roms_root  = roms_root
        self.on_done    = on_done_callback
        self._thread: ScraperThread | None = None
        self._in_bg     = False   # True mientras corre sin el overlay visible
        self._settings = QSettings("ManorArcade", "Scraper")
        self._active   = self._detect_active()
        self._section  = 0   # 0=user 1=pass 2=consolas 3=iniciar 4=volver
        self._con_idx  = 0

        self.setStyleSheet(f"background:{THEME['bg_main']};")
        self._build()
        self._load_creds()
        self._kb = VirtualKeyboard(self)
        self._kb.text_entered.connect(self._on_kb_text)
        self._kb_target = None
        self._refresh_focus()

    def _detect_active(self):
        try:
            from game_scanner import scan_games
            return [(n, f, ic) for n, f, ic in ALL_SYSTEMS if scan_games(f)]
        except Exception:
            return ALL_SYSTEMS

    # ─────────────────────────────────────────────────────────────────────────
    #  BUILD UI
    # ─────────────────────────────────────────────────────────────────────────

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._make_header())

        # Body
        body = QHBoxLayout()
        body.setContentsMargins(28, 22, 28, 16)
        body.setSpacing(22)
        body.addLayout(self._make_left(),  stretch=5)
        body.addWidget(self._make_divider())
        body.addLayout(self._make_right(), stretch=7)
        root.addLayout(body, stretch=1)

        root.addWidget(self._make_hints_bar())

    # ── Header ───────────────────────────────────────────────────────────────
    def _make_header(self):
        w = QWidget()
        w.setFixedHeight(64)
        w.setStyleSheet(f"""
            background: {THEME['bg_card']};
            border-bottom: 1px solid rgba(255,255,255,0.06);
        """)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(28, 0, 28, 0)

        # Izquierda: título
        col = QVBoxLayout(); col.setSpacing(1)
        t = QLabel("OBTENER PORTADAS Y VIDEOS")
        t.setStyleSheet(f"font-size:16px; font-weight:900; color:{THEME['accent']}; "
                        f"letter-spacing:3px; background:transparent;")
        s = QLabel("Descarga desde ScreenScraper.fr · la misma base de datos que RetroBat")
        s.setStyleSheet(f"font-size:10px; color:{THEME['text_dim']}; background:transparent;")
        col.addWidget(t); col.addWidget(s)
        lay.addLayout(col)
        lay.addStretch()

        self.btn_back = self._secondary_btn("✕  Volver")
        self.btn_back.setFixedWidth(110)
        self.btn_back.clicked.connect(self._close)
        lay.addWidget(self.btn_back)
        return w

    # ── Panel izquierdo ──────────────────────────────────────────────────────
    def _make_left(self):
        left = QVBoxLayout(); left.setSpacing(16)

        # ── Credenciales ──
        left.addWidget(self._section_label("🔑  CUENTA SCREENSCRAPER"))
        cred = self._card()
        cred_lay = QVBoxLayout(cred)
        cred_lay.setContentsMargins(16, 14, 16, 14)
        cred_lay.setSpacing(10)

        # Usuario
        cred_lay.addWidget(self._field_label("Usuario"))
        row_u = QHBoxLayout(); row_u.setSpacing(8)
        self._arrow_u = QLabel("▶")
        self._arrow_u.setFixedWidth(14)
        self._arrow_u.setStyleSheet(f"color:{THEME['accent']}; font-size:14px; font-weight:bold; background:transparent;")
        self.input_user = self._input_field("Tu usuario de screenscraper.fr")
        self.input_user.mousePressEvent = lambda e: self._open_kb(self.input_user, "Usuario")
        self._tip_u = QLabel("✕ escribir")
        self._tip_u.setStyleSheet(f"font-size:10px; color:{THEME['accent']}; background:transparent;")
        row_u.addWidget(self._arrow_u)
        row_u.addWidget(self.input_user, stretch=1)
        row_u.addWidget(self._tip_u)
        cred_lay.addLayout(row_u)

        # Contraseña
        cred_lay.addWidget(self._field_label("Contraseña"))
        row_p = QHBoxLayout(); row_p.setSpacing(8)
        self._arrow_p = QLabel("▶")
        self._arrow_p.setFixedWidth(14)
        self._arrow_p.setStyleSheet(f"color:{THEME['accent']}; font-size:14px; font-weight:bold; background:transparent;")
        self.input_pass = self._input_field("Contraseña", password=True)
        self.input_pass.mousePressEvent = lambda e: self._open_kb(self.input_pass, "Contraseña")
        self._tip_p = QLabel("✕ escribir")
        self._tip_p.setStyleSheet(f"font-size:10px; color:{THEME['accent']}; background:transparent;")
        row_p.addWidget(self._arrow_p)
        row_p.addWidget(self.input_pass, stretch=1)
        row_p.addWidget(self._tip_p)
        cred_lay.addLayout(row_p)

        link = QLabel(f'<a href="https://www.screenscraper.fr/index.php?action=register" '
                      f'style="color:{THEME["accent"]}; text-decoration:none;">→ Crear cuenta gratis</a>')
        link.setOpenExternalLinks(True)
        link.setStyleSheet("background:transparent; font-size:10px; padding-top:2px;")
        cred_lay.addWidget(link)
        left.addWidget(cred)

        # ── Consolas ──
        con_header = QHBoxLayout()
        con_header.addWidget(self._section_label(f"🎮  CONSOLAS  ·  {len(self._active)} activas"))
        con_header.addStretch()
        btn_all = QPushButton("Todas")
        btn_all.setFixedSize(60, 24)
        btn_all.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_all.setStyleSheet(f"""
            QPushButton {{
                background:transparent; border:1px solid {THEME['accent']};
                border-radius:6px; color:{THEME['accent']}; font-size:10px;
            }}
            QPushButton:hover {{ background:{THEME['accent']}; color:#000; }}
        """)
        btn_all.clicked.connect(lambda: [t.set_checked(True) for t in self._toggles])
        con_header.addWidget(btn_all)
        left.addLayout(con_header)

        self._toggles: list[ConsoleToggle] = []
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background:transparent; border:none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        con_w = QWidget(); con_w.setStyleSheet("background:transparent;")
        con_lay = QVBoxLayout(con_w)
        con_lay.setSpacing(4)
        con_lay.setContentsMargins(0, 0, 6, 0)
        for name, folder, _ in self._active:
            tog = ConsoleToggle(name, folder)
            self._toggles.append(tog)
            con_lay.addWidget(tog)
        con_lay.addStretch()
        scroll.setWidget(con_w)
        self._con_scroll = scroll
        left.addWidget(scroll, stretch=1)

        # ── Botones de acción ──
        self.btn_start = QPushButton("▶   INICIAR SCRAPING")
        self.btn_start.setFixedHeight(48)
        self.btn_start.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start.clicked.connect(self._start)
        left.addWidget(self.btn_start)

        self.btn_stop = self._secondary_btn("⏹   Detener")
        self.btn_stop.setFixedHeight(36)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop)
        left.addWidget(self.btn_stop)

        self._apply_btn_style(self.btn_start, focused=False)
        return left

    # ── Divider ──────────────────────────────────────────────────────────────
    def _make_divider(self):
        d = QFrame()
        d.setFrameShape(QFrame.Shape.VLine)
        d.setStyleSheet(f"color: rgba(255,255,255,0.06);")
        d.setFixedWidth(1)
        return d

    # ── Panel derecho ────────────────────────────────────────────────────────
    def _make_right(self):
        right = QVBoxLayout(); right.setSpacing(14)

        # Progreso
        right.addWidget(self._section_label("📊  PROGRESO"))
        prog = self._card()
        prog_lay = QVBoxLayout(prog)
        prog_lay.setContentsMargins(16, 14, 16, 14)
        prog_lay.setSpacing(10)

        top_row = QHBoxLayout()
        self.lbl_status = QLabel("Listo para iniciar")
        self.lbl_status.setStyleSheet(f"font-size:12px; color:{THEME['text_secondary']}; background:transparent;")
        top_row.addWidget(self.lbl_status)
        top_row.addStretch()
        self.lbl_pct = QLabel("0%")
        self.lbl_pct.setStyleSheet(f"font-size:12px; font-weight:bold; color:{THEME['accent']}; background:transparent;")
        top_row.addWidget(self.lbl_pct)
        prog_lay.addLayout(top_row)

        self.prog_bar = QProgressBar()
        self.prog_bar.setRange(0, 100)
        self.prog_bar.setValue(0)
        self.prog_bar.setFixedHeight(8)
        self.prog_bar.setTextVisible(False)
        self.prog_bar.setStyleSheet(f"""
            QProgressBar {{
                background: rgba(255,255,255,0.06); border:none; border-radius:4px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #B8960C, stop:1 {THEME['accent']});
                border-radius:4px;
            }}
        """)
        prog_lay.addWidget(self.prog_bar)

        self.lbl_game = QLabel(" ")
        self.lbl_game.setStyleSheet(f"font-size:11px; color:{THEME['text_dim']}; background:transparent;")
        self.lbl_game.setWordWrap(True)
        prog_lay.addWidget(self.lbl_game)
        right.addWidget(prog)

        # Stats row
        stats = QHBoxLayout(); stats.setSpacing(10)
        self._stat_found  = self._stat_card("Encontrados", "0")
        self._stat_covers = self._stat_card("Portadas",    "0")
        self._stat_videos = self._stat_card("Videos",      "0")
        self._stat_miss   = self._stat_card("Sin datos",   "0")
        for w in [self._stat_found, self._stat_covers, self._stat_videos, self._stat_miss]:
            stats.addWidget(w)
        right.addLayout(stats)

        # Log
        right.addWidget(self._section_label("📋  REGISTRO"))
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet(f"""
            QTextEdit {{
                background: {THEME['bg_card']};
                color: {THEME['text_secondary']};
                border: none; border-radius: 12px;
                font-family: 'Consolas','Courier New', monospace;
                font-size: 11px; padding: 12px;
                selection-background-color: {THEME['accent']};
            }}
        """)
        right.addWidget(self.log_text, stretch=1)
        return right

    # ── Hints bar ────────────────────────────────────────────────────────────
    def _make_hints_bar(self):
        bar = QWidget()
        bar.setFixedHeight(38)
        bar.setStyleSheet(f"""
            background: {THEME['bg_card']};
            border-top: 1px solid rgba(255,255,255,0.05);
        """)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(28, 0, 28, 0)
        lay.setSpacing(20)

        self._hint_pairs: list[tuple[QLabel,QLabel]] = []
        for _ in range(5):
            sym = QLabel()
            sym.setFixedSize(22, 18)
            sym.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sym.setStyleSheet(f"""
                background: {THEME['accent']}; color:#000;
                border-radius:5px; font-size:11px; font-weight:bold;
            """)
            txt = QLabel()
            txt.setStyleSheet(f"color:{THEME['text_dim']}; font-size:11px; background:transparent;")
            lay.addWidget(sym); lay.addWidget(txt)
            self._hint_pairs.append((sym, txt))

        lay.addStretch()
        return bar

    # ── Widget helpers ────────────────────────────────────────────────────────
    def _card(self):
        w = QWidget()
        w.setStyleSheet(f"""
            background: {THEME['bg_card']};
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.04);
        """)
        return w

    def _stat_card(self, label: str, value: str):
        w = QWidget()
        w.setStyleSheet(f"""
            background: {THEME['bg_card']};
            border-radius: 10px;
            border: 1px solid rgba(255,255,255,0.04);
        """)
        lay = QVBoxLayout(w); lay.setContentsMargins(12,10,12,10); lay.setSpacing(2)
        val_lbl = QLabel(value)
        val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val_lbl.setStyleSheet(f"font-size:20px; font-weight:bold; color:{THEME['accent']}; background:transparent;")
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet(f"font-size:10px; color:{THEME['text_dim']}; background:transparent;")
        lay.addWidget(val_lbl); lay.addWidget(lbl)
        w._val = val_lbl
        return w

    def _section_label(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(f"""
            color: {THEME['text_dim']};
            font-size: 10px; font-weight: 700;
            letter-spacing: 2px;
            background: transparent;
            padding: 0 2px;
        """)
        return l

    def _field_label(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(f"font-size:11px; color:{THEME['text_dim']}; background:transparent;")
        return l

    def _input_field(self, placeholder: str, password: bool = False) -> QLineEdit:
        w = QLineEdit()
        w.setPlaceholderText(placeholder)
        if password:
            w.setEchoMode(QLineEdit.EchoMode.Password)
        w.setFixedHeight(36)
        w.setStyleSheet(f"""
            QLineEdit {{
                background: {THEME['bg_main']};
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 8px;
                color: {THEME['text_primary']};
                font-size: 13px; padding: 0 10px;
            }}
        """)
        return w

    def _secondary_btn(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid rgba(255,255,255,0.12);
                border-radius: 8px;
                color: {THEME['text_dim']};
                font-size: 12px; font-weight:600; padding: 6px 14px;
            }}
            QPushButton:hover {{
                border-color: {THEME['accent']}; color: {THEME['accent']};
            }}
            QPushButton:disabled {{ opacity:0.35; }}
        """)
        return btn

    def _apply_btn_style(self, btn: QPushButton, focused: bool):
        if focused:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['accent']};
                    border: 3px solid #fff;
                    border-radius: 12px; color: #000;
                    font-size: 14px; font-weight:900; padding: 10px 20px;
                    letter-spacing: 1px;
                }}
                QPushButton:disabled {{
                    background: {THEME['bg_card']};
                    border: 2px solid rgba(255,255,255,0.15);
                    color: {THEME['text_dim']};
                }}
            """)
        else:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['accent']};
                    border: none; border-radius: 12px; color: #000;
                    font-size: 14px; font-weight:900; padding: 10px 20px;
                    letter-spacing: 1px;
                }}
                QPushButton:hover {{ background: {THEME['accent_hover']}; }}
                QPushButton:disabled {{
                    background: {THEME['bg_card']}; color: {THEME['text_dim']};
                }}
            """)

    # ─────────────────────────────────────────────────────────────────────────
    #  NAVEGACIÓN
    # ─────────────────────────────────────────────────────────────────────────

    def _refresh_focus(self):
        s = self._section

        # Inputs
        for inp, arrow, tip, active in [
            (self.input_user, self._arrow_u, self._tip_u, s == 0),
            (self.input_pass, self._arrow_p, self._tip_p, s == 1),
        ]:
            arrow.setText("▶" if active else "")
            tip.setVisible(active)
            bg     = THEME['bg_card_hover'] if active else THEME['bg_main']
            border = THEME['accent'] if active else "rgba(255,255,255,0.08)"
            inp.setStyleSheet(f"""
                QLineEdit {{
                    background: {bg}; border: 1px solid {border};
                    border-radius: 8px; color: {THEME['text_primary']};
                    font-size: 13px; padding: 0 10px;
                }}
            """)

        # Toggles
        for i, t in enumerate(self._toggles):
            t.set_focused(s == 2 and i == self._con_idx)
        if s == 2 and self._toggles:
            self._con_scroll.ensureWidgetVisible(self._toggles[self._con_idx])

        # Botón Iniciar
        self._apply_btn_style(self.btn_start, focused=(s == 3))

        # Botón Detener
        if s == 4:
            self.btn_stop.setStyleSheet(f"""
                QPushButton {{
                    background: #8B1A1A;
                    border: 2px solid #FF4444;
                    border-radius: 8px; color: #fff;
                    font-size: 12px; font-weight: 700; padding: 6px 14px;
                }}
                QPushButton:disabled {{ opacity:0.35; }}
            """)
        else:
            self.btn_stop.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    border: 1px solid rgba(255,255,255,0.12);
                    border-radius: 8px; color: {THEME['text_dim']};
                    font-size: 12px; font-weight:600; padding: 6px 14px;
                }}
                QPushButton:hover {{ border-color:#FF4444; color:#FF4444; }}
                QPushButton:disabled {{ opacity:0.35; }}
            """)

        # Botón Volver
        if s == 5:
            self.btn_back.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['bg_card_hover']};
                    border: 1px solid {THEME['accent']};
                    border-radius: 8px; color: {THEME['accent']};
                    font-size: 12px; font-weight:600; padding: 6px 14px;
                }}
            """)
        else:
            self.btn_back.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    border: 1px solid rgba(255,255,255,0.12);
                    border-radius: 8px; color: {THEME['text_dim']};
                    font-size: 12px; font-weight:600; padding: 6px 14px;
                }}
                QPushButton:hover {{ border-color:{THEME['accent']}; color:{THEME['accent']}; }}
            """)

        # Hints dinámicos
        hints_map = {
            0: [("↕","Cambiar campo"), ("✕","Escribir"),              ("○","Volver")],
            1: [("↕","Cambiar campo"), ("✕","Escribir"),              ("○","Volver")],
            2: [("↕","Navegar"),       ("✕","Activar/Desactivar"),    ("□","Sel. todo"), ("○","Volver")],
            3: [("↕","Navegar"),       ("✕","¡Iniciar Scraping!")],
            4: [("↕","Navegar"),       ("✕","⏹ Detener scraping")],
            5: [("↕","Navegar"),       ("✕","Volver al menú")],
        }
        hints = hints_map.get(s, [])
        for i, (sym_lbl, txt_lbl) in enumerate(self._hint_pairs):
            if i < len(hints):
                sym_lbl.setText(hints[i][0]); txt_lbl.setText(hints[i][1])
                sym_lbl.show(); txt_lbl.show()
            else:
                sym_lbl.hide(); txt_lbl.hide()

    def handle_gamepad_button(self, button: str):
        if hasattr(self, "_kb") and self._kb.isVisible():
            self._kb.handle_gamepad_button(button); return
        s = self._section
        if button == "BACK":
            self._close()
        elif button == "MENU":
            [t.set_checked(True) for t in self._toggles]
        elif button == "ACCEPT":
            if s == 0: self._open_kb(self.input_user, "Usuario")
            elif s == 1: self._open_kb(self.input_pass, "Contraseña")
            elif s == 2 and self._toggles:
                self._toggles[self._con_idx].toggle()
                self._refresh_focus()
            elif s == 3 and self.btn_start.isEnabled(): self._start()
            elif s == 4 and self.btn_stop.isEnabled():  self._stop()
            elif s == 5: self._close()

    def handle_gamepad_move(self, direction: str):
        if hasattr(self, "_kb") and self._kb.isVisible():
            self._kb.handle_gamepad_move(direction); return
        n = len(self._toggles)
        if direction == "DOWN":
            if self._section == 2:
                if self._con_idx < n - 1: self._con_idx += 1
                else: self._section = 3
            elif self._section < 5: self._section += 1
        elif direction == "UP":
            if self._section == 2:
                if self._con_idx > 0: self._con_idx -= 1
                else: self._section = 1
            elif self._section > 0:
                self._section -= 1
                if self._section == 2: self._con_idx = max(0, n - 1)
        self._refresh_focus()

    # ─────────────────────────────────────────────────────────────────────────
    #  TECLADO VIRTUAL
    # ─────────────────────────────────────────────────────────────────────────

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "_kb"):
            self._kb.setGeometry(0, 0, self.width(), self.height())

    def _open_kb(self, target, placeholder=""):
        self._kb_target = target
        self._kb.setGeometry(0, 0, self.width(), self.height())
        self._kb.open(target.text(), placeholder)

    def _on_kb_text(self, text: str):
        if self._kb_target:
            self._kb_target.setText(text)
            self._kb_target = None

    # ─────────────────────────────────────────────────────────────────────────
    #  CREDENCIALES
    # ─────────────────────────────────────────────────────────────────────────

    def _load_creds(self):
        self.input_user.setText(self._settings.value("ss_user", ""))
        self.input_pass.setText(self._settings.value("ss_pass", ""))

    def _save_creds(self):
        self._settings.setValue("ss_user", self.input_user.text().strip())
        self._settings.setValue("ss_pass", self.input_pass.text().strip())

    # ─────────────────────────────────────────────────────────────────────────
    #  SCRAPING
    # ─────────────────────────────────────────────────────────────────────────

    def _start(self):
        user = self.input_user.text().strip()
        pwd  = self.input_pass.text().strip()
        if not user or not pwd:
            self._log("❌  Ingresa tu usuario y contraseña de ScreenScraper.fr"); return
        selected = [t.folder for t in self._toggles if t.is_checked()]
        if not selected:
            self._log("❌  Selecciona al menos una consola"); return
        self._save_creds()
        self.log_text.clear(); self.prog_bar.setValue(0)
        self.lbl_game.setText("")
        self._counts = {"found":0,"covers":0,"videos":0,"miss":0}
        self._update_stats()
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_back.setEnabled(True)   # puede volver sin parar el scraping
        self._thread = ScraperThread(user, pwd, selected, self.roms_root)
        self._thread.progress.connect(self._on_progress)
        self._thread.log.connect(self._log)
        self._thread.finished_ok.connect(self._on_finished)
        self._thread.start()

    def _stop(self):
        if self._thread: self._thread.stop()

    def _close(self):
        if self._thread and self._thread.isRunning():
            # Sigue en background — notificar a main para mostrar badge
            self._in_bg = True
            self.scraping_bg.emit(True)
        self.on_done()

    def reattach_if_running(self):
        """Llamar cuando el usuario reabre el scraper. Reconecta la UI al thread en curso."""
        self._in_bg = False
        self.scraping_bg.emit(False)

    def _update_stats(self):
        c = getattr(self, "_counts", {"found":0,"covers":0,"videos":0,"miss":0})
        for w, key in [(self._stat_found,"found"),(self._stat_covers,"covers"),
                       (self._stat_videos,"videos"),(self._stat_miss,"miss")]:
            w._val.setText(str(c[key]))

    @pyqtSlot(int, int, str)
    def _on_progress(self, current, total, game):
        pct = int(current / total * 100)
        self.prog_bar.setValue(pct)
        self.lbl_status.setText(f"{current} de {total}")
        self.lbl_pct.setText(f"{pct}%")
        self.lbl_game.setText(f"↳  {game}")

    @pyqtSlot(str)
    def _log(self, msg):
        # Actualizar contadores según el mensaje
        if not hasattr(self, "_counts"):
            self._counts = {"found":0,"covers":0,"videos":0,"miss":0}
        if "✅ " in msg and "Completado" not in msg and "ya scrapeado" not in msg:
            self._counts["found"] += 1
        elif "Portada OK" in msg:
            self._counts["covers"] += 1
        elif "Video OK" in msg:
            self._counts["videos"] += 1
        elif "❌ No encontrado" in msg:
            self._counts["miss"] += 1
        self._update_stats()

        self.log_text.append(msg)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum())

    @pyqtSlot()
    def _on_finished(self):
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_back.setEnabled(True)
        self.lbl_status.setText("✅  Completado")
        self.lbl_game.setText("Portadas y videos descargados")
        self._refresh_focus()
        if self._in_bg:
            self._in_bg = False
            self.scraping_bg.emit(False)
            self.scraping_done.emit()

    def is_scraping(self) -> bool:
        return bool(self._thread and self._thread.isRunning())