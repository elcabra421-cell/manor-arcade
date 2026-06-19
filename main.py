import sys
import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QHBoxLayout, QVBoxLayout, QGridLayout,
    QScrollArea, QStackedWidget, QPushButton,
    QGraphicsView, QGraphicsScene, QFrame
)
from PyQt6.QtGui import QPixmap, QColor, QFont
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, pyqtSlot, QTimer, QUrl,
    QPropertyAnimation, QEasingCurve, QSizeF
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget, QGraphicsVideoItem
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QGraphicsBlurEffect, QGraphicsDropShadowEffect

from game_scanner import scan_games
from game_card import GameCard
from game_grid import GameGrid
import launcher
from gamepad_reader import GamepadReader
from system_carousel import SystemCarousel
from favorites_manager import (
    toggle_favorite, is_favorite,
    register_play, get_favorites, get_history
)
from scraper import get_game_metadata, load_metadata
from scraper_ui import ScraperPage
from system_backgrounds import get_system_background
from intro_screen import IntroScreen
from exit_dialog import ExitDialog
from pause_menu import PauseMenu
from settings_screen import SettingsScreen, load_settings
from music_player import MusicPlayer
from overlay_panel import OverlayPanel
from console_settings import ConsoleSettingsScreen
from controller_hints import ControllerHints
from theme_manager import THEME
from theme_background import ThemeBackground


class ProcessMonitor(QThread):
    process_finished = pyqtSignal()
    def __init__(self, process):
        super().__init__(); self.process = process
    def run(self):
        if self.process: self.process.wait()
        self.process_finished.emit()


class BgVideoWidget(QVideoWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        self.lower(); self.hide()


class ManorArcade(QMainWindow):

    COLUMNS_COUNT = 5

    SYSTEM_MAPPING = {
        "PlayStation 2":    "ps2",
        "PlayStation":      "ps1",
        "Nintendo 64":      "n64",
        "Super Nintendo":   "snes",
        "Nintendo":         "nes",
        "GameCube":         "gamecube",
        "Wii":              "wii",
        "PSP":              "psp",
        "Game Boy Advance": "gba",
        "Nintendo DS":      "nds",
        "Sega Genesis":     "genesis",
        "Dreamcast":        "dreamcast",
    }

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Manor Arcade")

        # Sonido UI
        self._audio_out  = QAudioOutput()
        self._sfx_player = QMediaPlayer()
        self._sfx_player.setAudioOutput(self._audio_out)
        click_path = Path("sounds/click.wav")
        if click_path.exists():
            self._sfx_player.setSource(QUrl.fromLocalFile(str(click_path.absolute())))
            self._audio_out.setVolume(0.4)

        # Música de fondo
        self._music = MusicPlayer()
        _settings = load_settings()
        _g = _settings.get("general", {})
        self._music.set_enabled(_g.get("music_enabled", True))
        self._music.set_volume(_g.get("music_volume", 0.5))

        # Video de fondo
        self._video_audio  = QAudioOutput()
        self._video_audio.setVolume(0.55)
        self._video_player = QMediaPlayer()
        self._video_player.setAudioOutput(self._video_audio)
        self._video_timer  = QTimer()
        self._video_timer.setSingleShot(True)
        self._video_timer.timeout.connect(self._play_bg_video)
        self._current_video_path = None

        # Diálogo de salida
        self._exit_dialog = None       # se crea tras build de main_page

        self.setStyleSheet("""
            QMainWindow  { background: #060A0F; }
            QLabel       { color: white; }
            QScrollArea  { background: transparent; border: none; }
            QWidget      { background: transparent; }
            QScrollBar:vertical {
                background: rgba(0,0,0,60); width: 4px; border-radius: 2px;
            }
            QScrollBar::handle:vertical {
                background: rgba(212,175,55,120); border-radius: 2px; min-height: 20px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical { height: 0px; }
        """)

        self.stacked = QStackedWidget()
        self.setCentralWidget(self.stacked)

        self._build_intro_page()
        self._build_main_page()
        self._build_loading_page()
        self._build_scraper_page()
        self._build_settings_page()
        self._build_console_settings_page()
        self.stacked.setCurrentIndex(0)

        # Diálogo de salida (encima de todo)
        self._exit_dialog = ExitDialog(self.main_page)
        self._exit_dialog.confirmed.connect(self._quit_app)
        self._exit_dialog.cancelled.connect(self._resume_from_exit)

        # Menú de pausa
        self._pause_menu = PauseMenu(self.main_page)
        self._pause_menu.action.connect(self._on_pause_action)
        self._sound_enabled = True

        self.current_focus_area = "CAROUSEL"
        self.game_matrix = []
        self.current_row = 0
        self.current_col = 0
        self.pending_rom = None
        self.notif_bar   = None
        self._header_focus = None
        self._kiosk_enabled = False

        self._on_system_changed("PlayStation 2")

        self.gamepad_thread = GamepadReader()
        self.gamepad_thread.move_signal.connect(self.handle_gamepad_move)
        self.gamepad_thread.button_signal.connect(self.handle_gamepad_button)
        self.gamepad_thread.connected_signal.connect(self._on_gamepad_connected)
        self.gamepad_thread.disconnected_signal.connect(self._on_gamepad_disconnected)
        self.gamepad_thread.start()

        # Mostrar wizard si es primera vez
        from setup_wizard import is_first_run
        if is_first_run():
            QTimer.singleShot(200, self._show_setup_wizard)

        self.showFullScreen()
        QTimer.singleShot(100, self.intro.start)

    # ══════════════════════════════════════════════════════════════════════════
    # PÁGINAS
    # ══════════════════════════════════════════════════════════════════════════

    def _build_intro_page(self):
        self.intro = IntroScreen()
        self.intro.finished.connect(self._intro_done)
        self.stacked.addWidget(self.intro)   # 0

    def _build_settings_page(self):
        self.settings_page = SettingsScreen()
        self.settings_page.closed.connect(self._close_settings)
        self.settings_page.restart_requested.connect(self._restart_app)
        self.settings_page.music_settings_changed.connect(self._on_music_settings_changed)
        self.settings_overlay = OverlayPanel(self.settings_page, self.main_page, margin=32)
        self.settings_overlay.closed.connect(self._on_settings_overlay_closed)

    def _build_console_settings_page(self):
        self.console_settings_page = ConsoleSettingsScreen()
        self.console_settings_page.closed.connect(self._close_console_settings)
        self.console_settings_overlay = OverlayPanel(self.console_settings_page, self.main_page)
        self.console_settings_overlay.closed.connect(self._on_console_settings_overlay_closed)

    def _open_console_settings(self, embed_in_pause: bool = False):
        self._stop_video()
        if embed_in_pause and self._pause_menu:
            self._pause_menu.show_content_view(self.console_settings_page)
            return
        # Si estaba embebido en el menú de pausa, devolverlo al overlay grande
        if self._pause_menu and self._pause_menu._embedded_widget is self.console_settings_page:
            self._pause_menu.show_menu_view()
            self.console_settings_overlay.content_layout_add(self.console_settings_page)
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        self.console_settings_overlay.show_panel()

    def _close_console_settings(self):
        if self._pause_menu and self._pause_menu._embedded_widget is self.console_settings_page:
            self._pause_menu.show_menu_view()
            return
        self.console_settings_overlay.hide_panel()

    def _on_console_settings_overlay_closed(self):
        pass

    def _open_settings(self, embed_in_pause: bool = False):
        self._stop_video()
        if embed_in_pause and self._pause_menu:
            self.settings_page.set_general_only(True)
            self._pause_menu.show_content_view(self.settings_page)
            return
        if self._pause_menu and self._pause_menu._embedded_widget is self.settings_page:
            self._pause_menu.show_menu_view()
            self.settings_overlay.content_layout_add(self.settings_page)
        self.settings_page.set_general_only(False)
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        self.settings_overlay.show_panel()

    def _close_settings(self):
        if self._pause_menu and self._pause_menu._embedded_widget is self.settings_page:
            self._pause_menu.show_menu_view()
            return
        self.settings_overlay.hide_panel()

    def _on_settings_overlay_closed(self):
        pass

    def _switch_page(self, index: int):
        """Transición con fade entre páginas del QStackedWidget
        (estilo macOS), sin animar geometría para evitar conflictos
        de QPainter con fondos personalizados."""
        if self.stacked.currentIndex() == index:
            return

        effect = QGraphicsOpacityEffect(self.stacked)
        self.stacked.setGraphicsEffect(effect)

        fade_out = QPropertyAnimation(effect, b"opacity")
        fade_out.setDuration(120)
        fade_out.setStartValue(1.0)
        fade_out.setEndValue(0.0)
        fade_out.setEasingCurve(QEasingCurve.Type.InCubic)

        def _on_fade_out_done():
            self.stacked.setCurrentIndex(index)
            fade_in = QPropertyAnimation(effect, b"opacity")
            fade_in.setDuration(160)
            fade_in.setStartValue(0.0)
            fade_in.setEndValue(1.0)
            fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)
            fade_in.finished.connect(lambda: self.stacked.setGraphicsEffect(None))
            fade_in.start()
            self._page_fade_in = fade_in

        fade_out.finished.connect(_on_fade_out_done)
        fade_out.start()
        self._page_fade_out = fade_out

    def _intro_done(self):
        self.stacked.setCurrentIndex(1)
        self._music.start()
        # Si hay juegos recientes, mostrarlos primero para acceso rápido
        if get_history():
            for i, c in enumerate(self.carousel._cards):
                if c.folder == "recent":
                    self.carousel._select(i); break
        QTimer.singleShot(600, self._check_auto_scrape)

    def _build_main_page(self):
        self.main_page = QWidget()
        self.main_page.setStyleSheet(f"background: {THEME['bg_main']};")

        # Fondo temático animado (capa más baja)
        self.theme_bg = ThemeBackground(self.main_page)
        self.theme_bg.lower()

        # Fondo: portada del juego seleccionado, ampliada y con blur
        # (el blur se aplica con PIL al cargar la imagen, no como efecto
        # en vivo, para evitar conflictos de QPainter con ThemeBackground)
        self.bg_cover = QLabel(self.main_page)
        self.bg_cover.setScaledContents(True)
        self.bg_cover.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.bg_cover.lower()

        # Fondo estático
        self.bg_static = QLabel(self.main_page)
        self.bg_static.setScaledContents(True)
        self.bg_static.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.bg_static.lower()

        # Video
        self.bg_video = BgVideoWidget(self.main_page)
        self._video_player.setVideoOutput(self.bg_video)

        # Overlay — oscurecer portada de fondo para que la UI resalte
        self.bg_overlay = QWidget(self.main_page)
        self.bg_overlay.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0   rgba(5,8,14,180),
                stop:0.3 rgba(5,8,14,140),
                stop:0.7 rgba(5,8,14,160),
                stop:1   rgba(5,8,14,240));
        """)
        self.bg_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        # UI
        self.ui_layer = QWidget(self.main_page)
        self.ui_layer.setStyleSheet("background: transparent;")
        root = QVBoxLayout(self.ui_layer)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._make_header())
        root.addWidget(self._make_carousel())
        root.addLayout(self._make_body(), stretch=1)

        self.stacked.addWidget(self.main_page)   # 1

    def _make_header(self) -> QWidget:
        header = QWidget()
        header.setFixedHeight(82)
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        header.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 rgba(8,12,20,0.98),
                stop:1 rgba(4,6,12,0.96));
            border-bottom: 1px solid rgba(212,175,55,0.18);
        """)

        lay = QHBoxLayout(header)
        lay.setContentsMargins(24, 0, 20, 0)
        lay.setSpacing(0)

        # ── Bloque logo (izquierda) ────────────────────────────────────────
        logo_block = QWidget(); logo_block.setStyleSheet("background:transparent;")
        logo_block_lay = QVBoxLayout(logo_block)
        logo_block_lay.setContentsMargins(0, 0, 0, 0)
        logo_block_lay.setSpacing(0)
        logo_block_lay.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        px = QPixmap("assets/logos/torres_logo.png")
        logo_lbl = QLabel(); logo_lbl.setStyleSheet("background: transparent;")
        if not px.isNull():
            logo_lbl.setPixmap(px.scaled(
                270, 62,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            # Fallback tipográfico premium
            txt_lbl = QWidget(); txt_lbl.setStyleSheet("background:transparent;")
            txt_lay = QVBoxLayout(txt_lbl); txt_lay.setSpacing(2); txt_lay.setContentsMargins(0,0,0,0)
            t1 = QLabel("TORRES CUSTOM")
            t1.setStyleSheet(
                f"color:{THEME['accent']}; font-size:17px; font-weight:900;"
                f" letter-spacing:4px; background:transparent;")
            t2 = QLabel("M A N O R   A R C A D E")
            t2.setStyleSheet(
                f"color:rgba(212,175,55,0.45); font-size:9px; font-weight:700;"
                f" letter-spacing:5px; background:transparent;")
            txt_lay.addWidget(t1); txt_lay.addWidget(t2)
            logo_lbl = txt_lbl

        logo_block_lay.addWidget(logo_lbl)

        # Línea dorada bajo el logo
        accent_line = QWidget(); accent_line.setFixedHeight(2)
        accent_line.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        accent_line.setStyleSheet(
            "background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            f" stop:0 {THEME['accent']}, stop:0.6 rgba(212,175,55,0.2), stop:1 transparent);")
        logo_block_lay.addWidget(accent_line)

        lay.addWidget(logo_block)

        # Separador vertical
        sep = QWidget(); sep.setFixedSize(1, 42)
        sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sep.setStyleSheet("background: rgba(212,175,55,0.18);")
        lay.addSpacing(20); lay.addWidget(sep); lay.addSpacing(20)

        # ── Hints de controles (centro) — sin cajas, solo texto ───────────
        hints_w = QWidget(); hints_w.setStyleSheet("background:transparent;")
        hints_lay = QHBoxLayout(hints_w)
        hints_lay.setContentsMargins(0, 0, 0, 0); hints_lay.setSpacing(22)

        hints_data = [("L1·R1", "Sistema"), ("↕↔", "Navegar"),
                      ("✕", "Lanzar"), ("□", "Favorito"), ("START", "Menú")]
        for sym, lbl in hints_data:
            row = QWidget(); row.setStyleSheet("background:transparent;")
            row_lay = QHBoxLayout(row); row_lay.setContentsMargins(0,0,0,0); row_lay.setSpacing(5)

            sym_lbl = QLabel(sym)
            sym_lbl.setStyleSheet(
                f"color:{THEME['accent']}; font-size:11px; font-weight:800;"
                f" background:transparent;")

            txt_lbl = QLabel(lbl)
            txt_lbl.setStyleSheet(
                "color:rgba(255,255,255,0.32); font-size:11px; background:transparent;")

            row_lay.addWidget(sym_lbl); row_lay.addWidget(txt_lbl)
            hints_lay.addWidget(row)

        lay.addWidget(hints_w)
        lay.addStretch()

        # ── Botones de acción (derecha) ────────────────────────────────────
        self.btn_scraper = QPushButton("⬇  Portadas")
        self.btn_scraper.setFixedSize(130, 40)
        self.btn_scraper.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header_btn_style(self.btn_scraper, False)
        self.btn_scraper.clicked.connect(self._open_scraper)

        self.btn_music_hdr = QPushButton("🎵  Música")
        self.btn_music_hdr.setFixedSize(112, 40)
        self.btn_music_hdr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header_btn_style(self.btn_music_hdr, False)
        self.btn_music_hdr.clicked.connect(self._toggle_music)

        self.btn_exit = QPushButton("⏻  Salir")
        self.btn_exit.setFixedSize(90, 40)
        self.btn_exit.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header_btn_style(self.btn_exit, False, danger=True)
        self.btn_exit.clicked.connect(self._request_exit)

        for btn in [self.btn_scraper, self.btn_music_hdr]:
            lay.addWidget(btn); lay.addSpacing(8)
        lay.addWidget(self.btn_exit)

        self._header_focus: int | None = None
        return header

    def _header_btn_style(self, btn: QPushButton, active: bool, danger: bool = False):
        radius = "20px"  # pill shape
        if danger:
            if active:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                            stop:0 rgba(210,50,50,0.85), stop:1 rgba(170,20,20,0.85));
                        border-radius: {radius}; color: #fff;
                        font-size: 12px; font-weight: 700;
                        border: 1px solid rgba(255,80,80,0.4);
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(180,30,30,0.10);
                        border-radius: {radius};
                        color: rgba(255,100,100,0.65);
                        font-size: 12px; font-weight: 700;
                        border: 1px solid rgba(200,50,50,0.18);
                    }}
                    QPushButton:hover {{
                        background: rgba(200,50,50,0.30);
                        color: #fff;
                        border-color: rgba(255,80,80,0.5);
                    }}
                """)
        else:
            if active:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                            stop:0 {THEME['accent']}, stop:1 #C49B20);
                        border-radius: {radius}; color: #000;
                        font-size: 12px; font-weight: 800;
                        border: none;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(212,175,55,0.08);
                        border-radius: {radius};
                        color: rgba(212,175,55,0.75);
                        font-size: 12px; font-weight: 700;
                        border: 1px solid rgba(212,175,55,0.20);
                    }}
                    QPushButton:hover {{
                        background: rgba(212,175,55,0.18);
                        color: {THEME['accent']};
                        border-color: rgba(212,175,55,0.45);
                    }}
                """)

    def _make_carousel(self) -> QWidget:
        # Solo sistemas con ROMs
        from game_scanner import scan_games
        from system_carousel import SystemCarousel as _SC
        _active = [f for _, f in [
            ("PlayStation 2","ps2"),("PlayStation","ps1"),("Nintendo 64","n64"),
            ("Super Nintendo","snes"),("Nintendo","nes"),("GameCube","gamecube"),
            ("PSP","psp"),("Game Boy Advance","gba"),("Game Boy","gb"),
            ("Nintendo DS","nds"),("Sega Genesis","genesis"),("Dreamcast","dreamcast")
        ] if scan_games(f)]
        _counts = {f: len(scan_games(f)) for f in _active}
        self.carousel = SystemCarousel(game_counts=_counts, active_folders=_active)
        self.carousel.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 rgba(4,7,14,0.82),
                stop:1 rgba(2,4,8,0.90));
        """)
        self.carousel.system_changed.connect(self._on_system_changed)
        return self.carousel

    def _make_body(self) -> QHBoxLayout:
        body = QHBoxLayout()
        body.setContentsMargins(0, 14, 20, 14)
        body.setSpacing(20)

        # Panel central
        center = QWidget()
        center.setStyleSheet("background: transparent;")
        c_lay = QVBoxLayout(center)
        c_lay.setContentsMargins(28, 14, 14, 14)
        c_lay.setSpacing(0)

        # GameGrid con búsqueda y carga lazy
        self.game_grid = GameGrid()
        self.game_grid.game_selected.connect(
            lambda card, sys: self._update_info_panel(card, sys))
        self.game_grid.game_launched.connect(self._launch_game)
        c_lay.addWidget(self.game_grid)

        body.addWidget(center, stretch=1)
        body.addWidget(self._make_info_panel())
        return body

    def _make_info_panel(self) -> QWidget:
        self.info_panel = QWidget()
        self.info_panel.setFixedWidth(368)
        self.info_panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.info_panel.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                    stop:0 rgba(10,15,24,0.94),
                    stop:1 rgba(5,8,14,0.97));
                border-radius: 18px;
            }}
        """)
        outer_lay = QVBoxLayout(self.info_panel)
        outer_lay.setContentsMargins(0, 0, 0, 0)
        outer_lay.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { width: 3px; background: transparent; margin:0; }
            QScrollBar::handle:vertical { background: rgba(212,175,55,0.3); border-radius: 1px; min-height:20px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
        """)
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(content)
        lay.setContentsMargins(16, 16, 16, 8)
        lay.setSpacing(10)

        # ── Portada ───────────────────────────────────────────────────────
        cover_wrap = QWidget()
        cover_wrap.setFixedSize(328, 200)
        cover_wrap.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        cover_wrap.setStyleSheet("background:#0D1117; border-radius:12px;")

        self.info_cover = QLabel(cover_wrap)
        self.info_cover.setGeometry(0, 0, 328, 200)
        self.info_cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.info_cover.setStyleSheet("""
            background: transparent;
            color: rgba(255,255,255,0.1);
            font-size: 11px; letter-spacing: 2px;
            border-radius: 12px;
        """)
        self.info_cover.setText("SIN PORTADA")

        self.cover_video_scene = QGraphicsScene()
        self.cover_video_item = QGraphicsVideoItem()
        self.cover_video_item.setSize(QSizeF(328, 200))
        self.cover_video_scene.addItem(self.cover_video_item)

        self.cover_video = QGraphicsView(self.cover_video_scene, cover_wrap)
        self.cover_video.setGeometry(0, 0, 328, 200)
        self.cover_video.setStyleSheet("background:#000; border:none; border-radius:12px;")
        self.cover_video.setFrameShape(QFrame.Shape.NoFrame)
        self.cover_video.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.cover_video.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.cover_video.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.cover_video.hide()

        # Badge sistema (esquina superior izquierda)
        self.sys_badge_lbl = QLabel("", cover_wrap)
        self.sys_badge_lbl.setGeometry(8, 8, 56, 20)
        self.sys_badge_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sys_badge_lbl.setStyleSheet(f"""
            background: {THEME['accent']};
            color: #000; font-size: 9px; font-weight: 900;
            border-radius: 5px; letter-spacing: 1px;
        """)

        lay.addWidget(cover_wrap, alignment=Qt.AlignmentFlag.AlignCenter)

        # ── Título ────────────────────────────────────────────────────────
        self.info_title = QLabel("Selecciona un juego")
        self.info_title.setWordWrap(True)
        self.info_title.setStyleSheet(
            "color:#fff; font-size:15px; font-weight:800; "
            "background:transparent; line-height:1.3; letter-spacing:0.2px;")
        lay.addWidget(self.info_title)

        # ── Rating ────────────────────────────────────────────────────────
        self.rating_row = QWidget(); self.rating_row.setStyleSheet("background:transparent;")
        rating_lay = QHBoxLayout(self.rating_row)
        rating_lay.setContentsMargins(0,0,0,0); rating_lay.setSpacing(2)
        self.star_labels = []
        for _ in range(5):
            star = QLabel("☆")
            star.setStyleSheet(f"color:{THEME['text_dim']}; font-size:14px; background:transparent;")
            self.star_labels.append(star); rating_lay.addWidget(star)
        self.rating_text = QLabel("")
        self.rating_text.setStyleSheet(f"color:{THEME['text_dim']}; font-size:10px; background:transparent; margin-left:4px;")
        rating_lay.addWidget(self.rating_text); rating_lay.addStretch()
        self.lbl_fav = QLabel("")
        self.lbl_fav.setStyleSheet(f"color:{THEME['accent']}; font-size:10px; background:transparent; font-weight:700;")
        rating_lay.addWidget(self.lbl_fav)
        lay.addWidget(self.rating_row)

        # ── Filas de metadatos — sin contenedor, completamente transparente ──
        chips_card = QWidget()
        chips_card.setStyleSheet("background: transparent;")
        self.chips_lay = QVBoxLayout(chips_card)
        self.chips_lay.setContentsMargins(0, 2, 0, 2)
        self.chips_lay.setSpacing(0)

        self.chip_system  = self._make_chip("🕹", "Sistema")
        self.chip_year    = self._make_chip("📅", "Año")
        self.chip_genre   = self._make_chip("🎮", "Género")
        self.chip_players = self._make_chip("👥", "Jugadores")
        self.chip_dev     = self._make_chip("🏢", "Desarrollador")
        self.chip_size    = self._make_chip("💾", "Tamaño")

        chip_list = [self.chip_system, self.chip_year, self.chip_genre,
                     self.chip_players, self.chip_dev, self.chip_size]
        for idx, chip in enumerate(chip_list):
            self.chips_lay.addWidget(chip)
            if idx < len(chip_list) - 1:
                sep = QWidget(); sep.setFixedHeight(1)
                sep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                sep.setStyleSheet("background:rgba(255,255,255,0.04);")
                self.chips_lay.addWidget(sep)
                chip._separator = sep
        lay.addWidget(chips_card)

        # ── Sinopsis ──────────────────────────────────────────────────────
        desc_title = QLabel("SINOPSIS")
        desc_title.setStyleSheet(
            f"color:{THEME['text_dim']}; font-size:9px; font-weight:800; "
            f"letter-spacing:2px; background:transparent; margin-top:2px;")
        lay.addWidget(desc_title)

        self.info_desc = QLabel("")
        self.info_desc.setWordWrap(True)
        self.info_desc.setStyleSheet(
            f"color:{THEME['text_secondary']}; font-size:11px; "
            f"line-height:1.6; background:transparent;")
        lay.addWidget(self.info_desc)

        lay.addStretch()
        scroll.setWidget(content)
        outer_lay.addWidget(scroll, stretch=1)

        # ── Botones ───────────────────────────────────────────────────────
        btn_container = QWidget()
        btn_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        btn_container.setStyleSheet("""
            QWidget {
                background: transparent;
                border-radius: 0 0 18px 18px;
            }
        """)
        btn_outer = QVBoxLayout(btn_container)
        btn_outer.setContentsMargins(16, 12, 16, 12)

        btn_row = QHBoxLayout(); btn_row.setSpacing(8)

        self.btn_launch = QPushButton("▶   JUGAR AHORA")
        self.btn_launch.setFixedHeight(48)
        self.btn_launch.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #E8C94A, stop:0.5 {THEME['accent']}, stop:1 #B8880F);
                border-radius: 22px;
                color: #0A0800; font-size: 13px; font-weight: 900;
                letter-spacing: 2.5px;
                border: none;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #F5D55C, stop:0.5 #E8C94A, stop:1 #C49B20);
            }}
            QPushButton:pressed {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #C49B20, stop:1 #9A7810);
            }}
        """)
        self.btn_launch.clicked.connect(self._launch_selected)

        self.btn_fav = QPushButton("♡")
        self.btn_fav.setFixedSize(48, 48)
        self.btn_fav.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255,255,255,0.05);
                border-radius: 22px;
                color: rgba(255,255,255,0.30);
                font-size: 20px;
                border: 1px solid rgba(255,255,255,0.10);
            }}
            QPushButton:hover {{
                color: {THEME['accent']};
                background: {THEME['accent_dim']};
                border-color: rgba(212,175,55,0.35);
            }}
        """)
        self.btn_fav.clicked.connect(self._toggle_favorite_current)

        btn_row.addWidget(self.btn_launch)
        btn_row.addWidget(self.btn_fav)
        btn_outer.addLayout(btn_row)
        outer_lay.addWidget(btn_container)

        return self.info_panel

    def _make_chip(self, icon: str, label: str) -> QWidget:
        chip = QWidget()
        chip.setStyleSheet("background: transparent;")
        chip.setFixedHeight(32)
        lay = QHBoxLayout(chip)
        lay.setContentsMargins(4, 0, 4, 0)
        lay.setSpacing(8)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(18)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size:12px; background:transparent;")

        label_lbl = QLabel(label)
        label_lbl.setFixedWidth(80)
        label_lbl.setStyleSheet(
            f"color:rgba(255,255,255,0.28); font-size:10px; font-weight:500;"
            f" background:transparent; letter-spacing:0.2px;")

        value_lbl = QLabel("—")
        value_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        value_lbl.setStyleSheet(
            f"color:rgba(255,255,255,0.82); font-size:11px; font-weight:600;"
            f" background:transparent;")
        value_lbl.setWordWrap(False)

        lay.addWidget(icon_lbl)
        lay.addWidget(label_lbl)
        lay.addStretch()
        lay.addWidget(value_lbl)

        chip._value_lbl = value_lbl
        chip.setVisible(False)
        return chip

    def _animate_grid_fade(self):
        """Fade del grid de juegos al cambiar de sistema (estilo macOS)."""
        if not hasattr(self, '_grid_opacity'):
            self._grid_opacity = QGraphicsOpacityEffect(self.game_grid)
            self.game_grid.setGraphicsEffect(self._grid_opacity)

        anim = QPropertyAnimation(self._grid_opacity, b"opacity")
        anim.setDuration(220)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._grid_anim = anim

    def _animate_panel_refresh(self):
        """Fade sutil del panel de info al cambiar de juego (estilo macOS)."""
        if not hasattr(self, '_panel_opacity'):
            self._panel_opacity = QGraphicsOpacityEffect(self.info_panel)
            self.info_panel.setGraphicsEffect(self._panel_opacity)

        anim = QPropertyAnimation(self._panel_opacity, b"opacity")
        anim.setDuration(180)
        anim.setStartValue(0.55)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._panel_anim = anim  # mantener referencia viva

    def _make_blurred_bg(self, cover_path: str):
        """Versión para el fondo principal de la UI (usa dimensiones de bg_cover)."""
        w = max(self.bg_cover.width(), 1)
        h = max(self.bg_cover.height(), 1)
        return self._make_blurred_pixmap(cover_path, w, h)

    def _make_blurred_pixmap(self, cover_path: str, w: int, h: int):
        """Versión reutilizable del blur — acepta dimensiones explícitas."""
        try:
            from PIL import Image, ImageFilter
            from PyQt6.QtGui import QImage
            w, h = max(w, 1), max(h, 1)
            img = Image.open(cover_path).convert("RGB")
            src_ratio = img.width / img.height
            dst_ratio = w / h
            if src_ratio > dst_ratio:
                new_h = h; new_w = int(h * src_ratio)
            else:
                new_w = w; new_h = int(w / src_ratio)
            img = img.resize((new_w, new_h), Image.LANCZOS)
            left = (new_w - w) // 2; top = (new_h - h) // 2
            img = img.crop((left, top, left + w, top + h))
            img = img.filter(ImageFilter.GaussianBlur(radius=30))
            data = img.tobytes("raw", "RGB")
            qimg = QImage(data, img.width, img.height, img.width * 3,
                          QImage.Format.Format_RGB888)
            return QPixmap.fromImage(qimg.copy())
        except Exception:
            return None

    # ── Pantalla de carga ─────────────────────────────────────────────────────

    def _update_loading_screen(self, title: str, cover_path, system_name: str):
        """Rellena la pantalla de carga con los datos del juego antes de mostrarla."""
        self._loading_title.setText(title or "Cargando juego...")
        self._loading_system.setText(system_name.upper() if system_name else "")

        if cover_path and Path(cover_path).exists():
            bg_px = self._make_blurred_pixmap(cover_path, self.width(), self.height())
            if bg_px:
                self._loading_bg.setPixmap(bg_px)
                self._loading_bg.setGeometry(0, 0, self.width(), self.height())
                self._loading_bg_overlay.setGeometry(0, 0, self.width(), self.height())
                self._loading_bg_overlay.setStyleSheet("background: rgba(0,0,0,200);")
                self._loading_bg.show()
                self._loading_bg_overlay.show()
            else:
                self._loading_bg.hide()
                self._loading_bg_overlay.hide()
        else:
            self._loading_bg.hide()
            self._loading_bg_overlay.hide()

        self._loading_dot_state = 0
        self._loading_status.setText("Preparando emulador")
        self._loading_dot_timer.start()

    def _animate_loading_dots(self):
        estados = [
            "Preparando emulador",
            "Preparando emulador.",
            "Preparando emulador..",
            "Preparando emulador...",
        ]
        self._loading_dot_state = (self._loading_dot_state + 1) % len(estados)
        self._loading_status.setText(estados[self._loading_dot_state])

    def _show_error_toast(self, title: str, subtitle: str = ""):
        """Toast de error con fondo rojo — más visible que el toast normal."""
        toast = QWidget(self.main_page)
        toast.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        toast.setStyleSheet("""
            background: rgba(160,30,30,0.97);
            border: 1px solid rgba(255,90,90,0.55);
            border-radius: 14px;
        """)
        lay = QHBoxLayout(toast)
        lay.setContentsMargins(16, 12, 18, 12)
        lay.setSpacing(12)

        icon = QLabel("⚠")
        icon.setStyleSheet("font-size:20px; background:transparent; color:#fff;")
        lay.addWidget(icon)

        col = QVBoxLayout(); col.setSpacing(3); col.setContentsMargins(0, 0, 0, 0)
        t_lbl = QLabel(title)
        t_lbl.setStyleSheet(
            "color:#fff; font-size:13px; font-weight:800; background:transparent;")
        col.addWidget(t_lbl)
        if subtitle:
            s_lbl = QLabel(subtitle)
            s_lbl.setStyleSheet(
                "color:rgba(255,255,255,0.72); font-size:11px; background:transparent;")
            col.addWidget(s_lbl)
        lay.addLayout(col, stretch=1)

        toast.adjustSize()
        toast.setMinimumWidth(380)
        toast.adjustSize()
        mp = self.main_page
        toast.move((mp.width() - toast.width()) // 2, mp.height() - 140)
        toast.show(); toast.raise_()
        QTimer.singleShot(5500, toast.deleteLater)

    def _set_chip(self, chip: QWidget, value: str):
        """Actualiza el valor de un chip y lo muestra/oculta según haya dato."""
        if value:
            chip._value_lbl.setText(value)
            chip.setVisible(True)
            if hasattr(chip, "_separator"):
                chip._separator.setVisible(True)
        else:
            chip.setVisible(False)
            if hasattr(chip, "_separator"):
                chip._separator.setVisible(False)

    def _set_rating(self, rating: float):
        """Actualiza las 5 estrellas según un rating de 0-20 (ScreenScraper) o 0-5."""
        # ScreenScraper devuelve notas de 0-20, normalizar a 0-5
        stars_value = rating / 4 if rating > 5 else rating
        full_stars = round(stars_value)

        if rating <= 0:
            for star in self.star_labels:
                star.setText("☆")
                star.setStyleSheet(
                    f"color: {THEME['text_dim']}; font-size: 16px; background: transparent;")
            self.rating_text.setText("")
            return

        for i, star in enumerate(self.star_labels):
            if i < full_stars:
                star.setText("★")
                star.setStyleSheet(
                    f"color: {THEME['accent']}; font-size: 16px; background: transparent;")
            else:
                star.setText("☆")
                star.setStyleSheet(
                    f"color: {THEME['text_dim']}; font-size: 16px; background: transparent;")
        self.rating_text.setText(f"{stars_value:.1f}/5")

    def _build_loading_page(self):
        self._loading_page_w = QWidget()
        self._loading_page_w.setStyleSheet("background: #000;")

        # Fondo borroso (portada del juego) — posicionado de forma absoluta
        self._loading_bg = QLabel(self._loading_page_w)
        self._loading_bg.setScaledContents(True)
        self._loading_bg.hide()
        self._loading_bg_overlay = QWidget(self._loading_page_w)
        self._loading_bg_overlay.setStyleSheet("background: rgba(0,0,0,175);")
        self._loading_bg_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._loading_bg_overlay.hide()

        # Layout central — sin card, elementos flotantes sobre el fondo
        root = QVBoxLayout(self._loading_page_w)
        root.setContentsMargins(60, 0, 60, 0)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Logo Torres grande — centrado
        logo_lbl = QLabel()
        px_logo = QPixmap("assets/logos/torres_logo.png")
        if not px_logo.isNull():
            logo_lbl.setPixmap(px_logo.scaled(
                320, 80, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_lbl.setStyleSheet("background: transparent;")
        root.addWidget(logo_lbl)

        root.addSpacing(48)

        # Badge sistema
        self._loading_system = QLabel("")
        self._loading_system.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._loading_system.setStyleSheet(
            f"color:{THEME['accent']}; font-size:10px; font-weight:900; "
            f"background:transparent; letter-spacing:4px;")
        root.addWidget(self._loading_system)

        root.addSpacing(8)

        # Título del juego
        self._loading_title = QLabel("Cargando juego...")
        self._loading_title.setWordWrap(True)
        self._loading_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._loading_title.setStyleSheet(
            "color:#ffffff; font-size:22px; font-weight:800; "
            "background:transparent; letter-spacing:0.3px;")
        root.addWidget(self._loading_title)

        root.addSpacing(32)

        # Estado con puntos animados
        self._loading_status = QLabel("Preparando emulador")
        self._loading_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._loading_status.setStyleSheet(
            "color:rgba(255,255,255,0.40); font-size:12px; background:transparent;"
            " letter-spacing:1px;")
        root.addWidget(self._loading_status)

        # _loading_cover se mantiene como atributo (sin mostrar) para no romper _update_loading_screen
        self._loading_cover = QLabel()
        self._loading_cover.hide()

        self._loading_dot_state = 0
        self._loading_dot_timer = QTimer()
        self._loading_dot_timer.setInterval(480)
        self._loading_dot_timer.timeout.connect(self._animate_loading_dots)

        self.stacked.addWidget(self._loading_page_w)   # 2

    def _build_scraper_page(self):
        self.scraper_page = ScraperPage(
            roms_root=Path("roms"),
            on_done_callback=self._close_scraper)
        self.scraper_overlay = OverlayPanel(self.scraper_page, self.main_page)
        self.scraper_overlay.closed.connect(self._on_scraper_overlay_closed)

    # ── Resize ────────────────────────────────────────────────────────────────

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_wizard") and self._wizard.isVisible():
            self._wizard.setGeometry(0, 0, self.main_page.width(), self.main_page.height())
        w, h = self.width(), self.height()
        for attr in ['theme_bg', 'bg_cover', 'bg_static', 'bg_video', 'bg_overlay', 'ui_layer']:
            if hasattr(self, attr):
                getattr(self, attr).setGeometry(0, 0, w, h)
        for attr in ['_loading_bg', '_loading_bg_overlay']:
            if hasattr(self, attr):
                getattr(self, attr).setGeometry(0, 0, w, h)
        self._position_notif()
        if hasattr(self, '_exit_dialog') and self._exit_dialog:
            mp = self.main_page
            self._exit_dialog.setGeometry(0, 0, mp.width(), mp.height())
        if hasattr(self, '_pause_menu') and self._pause_menu:
            mp = self.main_page
            self._pause_menu.setGeometry(0, 0, mp.width(), mp.height())
        mp = self.main_page
        for attr in ['settings_overlay', 'console_settings_overlay', 'scraper_overlay']:
            if hasattr(self, attr):
                getattr(self, attr).setGeometry(0, 0, mp.width(), mp.height())

    # ══════════════════════════════════════════════════════════════════════════
    # AUTO SCRAPER
    # ══════════════════════════════════════════════════════════════════════════

    def _check_auto_scrape(self):
        meta = load_metadata()
        missing = sum(
            1 for folder in self.SYSTEM_MAPPING.values()
            for game in scan_games(folder)
            if not meta.get(game["rom"], {}).get("cover")
        )
        if missing > 0:
            self._show_notif(missing)

    def _show_notif(self, count):
        self.notif_bar = QWidget(self.main_page)
        self.notif_bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.notif_bar.setStyleSheet("""
            background: rgba(12,16,26,0.97);
            border-radius: 16px;
        """)

        from PyQt6.QtWidgets import QGraphicsDropShadowEffect as _DSE
        from PyQt6.QtGui import QColor as _QC
        sh = _DSE(); sh.setBlurRadius(28); sh.setOffset(0, 6)
        sh.setColor(_QC(0, 0, 0, 140))
        self.notif_bar.setGraphicsEffect(sh)

        lay = QHBoxLayout(self.notif_bar)
        lay.setContentsMargins(18, 14, 14, 14)
        lay.setSpacing(14)

        # Ícono — sin fondo bordeado, solo el emoji grande
        icon_lbl = QLabel("🖼")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("background:transparent; font-size:22px;")
        lay.addWidget(icon_lbl)

        # Texto
        text_col = QVBoxLayout()
        text_col.setSpacing(2); text_col.setContentsMargins(0, 0, 0, 0)

        title_lbl = QLabel("Portadas sin descargar")
        title_lbl.setStyleSheet(
            "color:#ffffff; font-size:13px; font-weight:700; background:transparent;")
        sub_lbl = QLabel(f"{count} juegos sin portada")
        sub_lbl.setStyleSheet(
            "color:rgba(255,255,255,0.40); font-size:11px; background:transparent;")
        text_col.addWidget(title_lbl); text_col.addWidget(sub_lbl)
        lay.addLayout(text_col, stretch=1)

        btn_yes = QPushButton("Descargar")
        btn_yes.setFixedHeight(36)
        btn_yes.setMinimumWidth(100)
        btn_yes.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent']}; color: #000; border: none;
                border-radius: 16px; font-size: 12px; font-weight: 700;
                padding: 0 16px;
            }}
            QPushButton:hover {{ background: {THEME['accent_hover']}; }}
        """)
        btn_yes.clicked.connect(lambda: (self._notif_dismiss(), self._open_scraper()))
        lay.addWidget(btn_yes)

        btn_no = QPushButton("✕")
        btn_no.setFixedSize(30, 30)
        btn_no.setStyleSheet("""
            QPushButton {
                background: transparent; color: rgba(255,255,255,0.28);
                border: none; font-size: 14px; border-radius: 14px;
            }
            QPushButton:hover { color: rgba(255,255,255,0.7); background: rgba(255,255,255,0.08); }
        """)
        btn_no.clicked.connect(self._notif_dismiss)
        lay.addWidget(btn_no)

        self._position_notif()
        self.notif_bar.show()
        self.notif_bar.raise_()

    def _position_notif(self):
        if hasattr(self, 'notif_bar') and self.notif_bar:
            h  = self.main_page.height()
            nw = 420
            nh = 70
            margin = 28
            x = margin
            y = h - nh - margin
            self.notif_bar.setGeometry(x, y, nw, nh)

    def _notif_dismiss(self):
        if self.notif_bar:
            self.notif_bar.hide()
            self.notif_bar.deleteLater()
            self.notif_bar = None

    # ══════════════════════════════════════════════════════════════════════════
    # SISTEMA / JUEGOS
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def _on_system_changed(self, display_name):
        self._stop_video()
        folder = self.SYSTEM_MAPPING.get(display_name)

        # Fondo con fade
        px = get_system_background(folder or display_name.lower(),
                                   self.width() or 1920, self.height() or 1080)
        self.bg_static.setPixmap(px)
        self.bg_static.show()

        # (animación de fade del grid removida - causaba que el grid
        # quedara invisible tras cambio de sistema)

        # Badge sistema
        # system_badge is inside game_grid
        # sys_badge handled in _update_info_panel

        # Cargar juegos directamente (sin fade que bloquea hijos)
        if display_name == "Favoritos":
            self._load_special(get_favorites(), display_name)
        elif display_name == "Recientes":
            self._load_special(get_history(), display_name)
        else:
            self._load_from_folder(display_name, folder)

    def _load_from_folder(self, display_name, folder):
        self._stop_video()
        self._reset_info_panel()
        if not folder: return
        games = scan_games(folder)
        self.carousel.set_game_count(folder, len(games))
        self.game_grid.load_games(games, folder, display_name)
        if self.current_focus_area == "GRID":
            QTimer.singleShot(100, self.game_grid.focus_first)

    def _load_special(self, entries, display_name):
        self._stop_video()
        self._reset_info_panel()
        games  = [{"title": e["title"], "rom": e["rom"], "cover": e.get("cover")} for e in entries]
        folder = "favorites" if display_name == "Favoritos" else "recent"
        self.carousel.set_game_count(folder, len(games))
        self.game_grid.load_games(games, folder, display_name)
        if self.current_focus_area == "GRID":
            QTimer.singleShot(100, self.game_grid.focus_first)

    def _reset_info_panel(self):
        self.info_cover.clear(); self.info_cover.setText("SIN PORTADA")
        self.info_cover.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                stop:0 #0D1117, stop:1 #141921);
            border: 1px solid rgba(255,255,255,0.07);
            border-radius: 10px; color: rgba(255,255,255,0.12);
            font-size: 12px; letter-spacing: 2px;
        """)
        self.info_title.setText("Selecciona un juego")
        for chip in [self.chip_system, self.chip_year, self.chip_genre,
                      self.chip_players, self.chip_dev, self.chip_size]:
            chip.setVisible(False)
        self.lbl_fav.setText("")
        self.info_desc.setText("")
        self.sys_badge_lbl.setText("")
        self._set_rating(0)

    # ══════════════════════════════════════════════════════════════════════════
    # PANEL INFO + VIDEO
    # ══════════════════════════════════════════════════════════════════════════

    def _update_info_panel(self, card, system_display=None):
        if not card: return
        self._stop_video(); self._video_timer.stop()
        sys_name = system_display or self.carousel.current_system()
        meta = get_game_metadata(card.rom_path)

        # (animación de fade del panel removida - causaba conflictos
        # de QPainter en bucle junto con ThemeBackground)

        self.info_title.setText(card.title_text)
        self.info_desc.setText(
            meta.get("description") or "No hay sinopsis disponible para este juego.")

        # Chips de metadatos
        self._set_chip(self.chip_system, sys_name)
        self._set_chip(self.chip_year, meta.get("year", ""))
        self._set_chip(self.chip_genre, meta.get("genre", ""))
        self._set_chip(self.chip_players, meta.get("players", ""))
        self._set_chip(self.chip_dev, meta.get("developer", ""))

        rom = Path(card.rom_path)
        if rom.exists():
            b = rom.stat().st_size; gb = b / (1024**3)
            size_text = f"{gb:.2f} GB" if gb >= 0.1 else f"{b/(1024**2):.2f} MB"
            self._set_chip(self.chip_size, size_text)
        else:
            self._set_chip(self.chip_size, "")

        # Rating con estrellas
        try:
            rating_val = float(meta.get("rating", 0) or 0)
        except (ValueError, TypeError):
            rating_val = 0
        self._set_rating(rating_val)

        fav = is_favorite(card.rom_path)
        self.lbl_fav.setText("⭐  En favoritos" if fav else "")
        self.btn_fav.setText("★" if fav else "♡")
        if fav:
            self.btn_fav.setStyleSheet(
                f"QPushButton{{background:{THEME['accent_dim']};border:none;"
                f"border-radius:22px;color:{THEME['accent']};font-size:20px;}}")
        else:
            self.btn_fav.setStyleSheet(
                "QPushButton{background:rgba(255,255,255,0.05);border:none;"
                "border-radius:22px;color:rgba(255,255,255,0.35);font-size:20px;}"
                f"QPushButton:hover{{background:rgba(212,175,55,0.12);color:{THEME['accent']};}}")

        # Badge sistema en portada
        folder = self.SYSTEM_MAPPING.get(sys_name, "")
        self.sys_badge_lbl.setText(folder.upper() if folder else sys_name[:3].upper())

        # Portada
        cover = meta.get("cover") or getattr(card, "cover_path", None)
        if cover and Path(cover).exists():
            px = QPixmap(cover).scaled(
                268, 340, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation)
            if px.width() > 268:
                x = (px.width() - 268) // 2
                px = px.copy(x, 0, 268, 340)
            self.info_cover.setPixmap(px)
            self.info_cover.setStyleSheet("border-radius: 10px; background: transparent;")

            # Fondo de pantalla: misma portada, ampliada y con blur (PIL)
            bg_px = self._make_blurred_bg(cover)
            if bg_px:
                self.bg_cover.setPixmap(bg_px)
                self.bg_cover.show()
            else:
                self.bg_cover.hide()
        else:
            self.info_cover.clear(); self.info_cover.setText("SIN PORTADA")
            self.info_cover.setStyleSheet("""
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                    stop:0 #0D1117, stop:1 #141921);
                border: 1px solid rgba(255,255,255,0.07);
                border-radius: 10px;
                color: rgba(255,255,255,0.12);
                font-size: 12px; letter-spacing: 2px;
            """)
            self.bg_cover.clear()
            self.bg_cover.hide()

        # Video
        video = meta.get("video")
        if video and Path(video).exists():
            self._current_video_path = video
            self._video_timer.start(2000)

    def _play_bg_video(self):
        if not self._current_video_path: return
        self._video_player.setVideoOutput(self.cover_video_item)
        self._video_player.setSource(
            QUrl.fromLocalFile(str(Path(self._current_video_path).absolute())))
        self._video_player.setLoops(QMediaPlayer.Loops.Infinite)
        self._video_player.play()
        self.info_cover.hide()
        self.sys_badge_lbl.hide()

        view_w = self.cover_video.width() or 268
        view_h = self.cover_video.height() or 340
        self.cover_video_item.setSize(QSizeF(view_w, view_h))
        self.cover_video_scene.setSceneRect(0, 0, view_w, view_h)
        self.cover_video.fitInView(self.cover_video_item, Qt.AspectRatioMode.KeepAspectRatio)
        self.cover_video.show()

    def _stop_video(self):
        self._video_timer.stop()
        self._video_player.stop()
        self._video_player.setSource(QUrl())
        self._current_video_path = None
        if hasattr(self, 'cover_video'):
            self.cover_video.hide()
        if hasattr(self, 'info_cover'):
            self.info_cover.show()
        if hasattr(self, 'sys_badge_lbl'):
            self.sys_badge_lbl.show()
        if hasattr(self, 'bg_video'):
            self.bg_video.hide()
        if hasattr(self, 'bg_overlay'):
            self.bg_overlay.setStyleSheet("background: rgba(6,10,15,120);")

    # ══════════════════════════════════════════════════════════════════════════
    # FAVORITOS / LANZADOR / SCRAPER
    # ══════════════════════════════════════════════════════════════════════════

    def _toggle_favorite_current(self):
        card = self.game_grid.get_current_card()
        if not card:
            return
        toggle_favorite(card.title_text, self.carousel.current_system(),
                        card.rom_path, getattr(card, "cover_path", None))
        self._update_info_panel(card, self.carousel.current_system())
        self.play_click_sound()
        self.carousel.set_game_count("favorites", len(get_favorites()))
        fav_now = is_favorite(card.rom_path)
        msg = f"⭐  Añadido a favoritos" if fav_now else "Eliminado de favoritos"
        self._show_toast(msg)

    def _launch_selected(self):
        card = self.game_grid.get_current_card()
        if self.current_focus_area == "GRID" and card:
            self._launch_game(card.rom_path)

    def _launch_game(self, rom_path, system_display=None):
        self._stop_video()
        sys_name   = system_display or self.carousel.current_system()
        sys_folder = self.SYSTEM_MAPPING.get(sys_name)

        # Obtener portada y título del juego actual
        cover_path = None
        title      = Path(rom_path).stem

        card = self.game_grid.get_current_card()
        # Verificar que el card corresponde al rom que se va a lanzar
        if card and getattr(card, "rom_path", None) == rom_path:
            title      = card.title_text
            cover_path = getattr(card, "cover_path", None)

        # Metadata del scraper (puede mejorar la portada o el título)
        meta = get_game_metadata(rom_path)
        if meta.get("cover") and Path(meta["cover"]).exists():
            cover_path = meta["cover"]
        if meta.get("title"):
            title = meta["title"]

        # Registrar en historial
        register_play(title, sys_name, rom_path, cover_path)
        self.carousel.set_game_count("recent", len(get_history()))

        self._update_loading_screen(title, cover_path, sys_name)
        self.pending_rom = rom_path; self._pending_sys = sys_folder
        self.stacked.setCurrentIndex(2)
        QTimer.singleShot(700, self._execute_emulator)

    def _on_music_settings_changed(self, enabled: bool, volume: float):
        self._music.set_enabled(enabled)
        self._music.set_volume(volume)
        if enabled:
            self._music.start()  # no-op si ya hay algo sonando/pausado

    def _execute_emulator(self):
        if not self.pending_rom: return
        self._music.pause_for_game()
        process = launcher.launch_game(self._pending_sys or "ps2", self.pending_rom)
        if process:
            self.showMinimized()
            self.monitor = ProcessMonitor(process)
            self.monitor.process_finished.connect(self._on_game_closed)
            self.monitor.start()
        else:
            if hasattr(self, '_loading_dot_timer'):
                self._loading_dot_timer.stop()
            self._music.resume_after_game()
            self.stacked.setCurrentIndex(1)
            sys_display = next(
                (k for k, v in self.SYSTEM_MAPPING.items() if v == self._pending_sys),
                self._pending_sys or "este sistema"
            )
            self._show_error_toast(
                f"No se pudo iniciar el emulador — {sys_display}",
                "Verifica la ruta del emulador en  ⚙  Ajustes"
            )

    def _on_game_closed(self):
        if hasattr(self, '_loading_dot_timer'):
            self._loading_dot_timer.stop()
        self.stacked.setCurrentIndex(1); self.showFullScreen()
        self.raise_(); self.activateWindow()
        self._music.resume_after_game()
        if self.current_focus_area == "GRID" and self.game_matrix:
            card = self.game_matrix[self.current_row][self.current_col]
            card.setFocus(); card.set_selected(True)
            self._update_info_panel(card)


    # ══════════════════════════════════════════════════════════════════════════
    # MENU DE PAUSA
    # ══════════════════════════════════════════════════════════════════════════

    def _open_pause_menu(self):
        if not self._pause_menu: return
        # Ocultar video de portada para que no se vea encima del menú
        if hasattr(self, "cover_video"):
            self.cover_video.hide()
        mp = self.main_page
        self._pause_menu.setGeometry(0, 0, mp.width(), mp.height())
        self._pause_menu.show_menu()
        self._pause_menu.raise_()

    def _on_pause_action(self, action: str):
        if action == "resume":
            pass
        elif action == "scraper":
            self._open_scraper()
        elif action == "favorites":
            for card in self.carousel._cards:
                if card.folder == "favorites":
                    self.carousel._select(self.carousel._cards.index(card))
                    break
        elif action == "recent":
            for card in self.carousel._cards:
                if card.folder == "recent":
                    self.carousel._select(self.carousel._cards.index(card))
                    break
        elif action == "sound":
            self._sound_enabled = not self._sound_enabled
            vol = 0.4 if self._sound_enabled else 0.0
            self._audio_out.setVolume(vol)
            self._video_audio.setVolume(0.55 if self._sound_enabled else 0.0)
            for btn in self._pause_menu._buttons:
                if btn.action == "sound":
                    label = "ON" if self._sound_enabled else "OFF"
                    btn.setText(f"  Sonido: {label}")
        elif action == "console_settings":
            self._open_console_settings(embed_in_pause=True)
        elif action == "settings":
            self._open_settings(embed_in_pause=True)
        elif action == "quit":
            self._request_exit()

    # ══════════════════════════════════════════════════════════════════════════
    # GAMEPAD HOTPLUG
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def _on_gamepad_connected(self, name: str):
        self._show_toast(f"Mando conectado: {name}")

    @pyqtSlot()
    def _on_gamepad_disconnected(self):
        self._show_toast("Mando desconectado - reconectando...")

    def _show_toast(self, message: str):
        toast = QLabel(message, self.main_page)
        toast.setStyleSheet(
            "background: rgba(20,28,40,230);"
            "border: 1px solid rgba(212,175,55,0.4);"
            "border-radius: 10px; color: white;"
            "font-size: 13px; font-weight: 600; padding: 10px 20px;"
        )
        toast.adjustSize()
        toast.move(
            (self.main_page.width() - toast.width()) // 2,
            self.main_page.height() - 120
        )
        toast.show(); toast.raise_()
        QTimer.singleShot(3000, toast.deleteLater)

    def _kill_current_game(self):
        """Mata el emulador activo y vuelve a Manor Arcade (START+SELECT)."""
        if hasattr(self, 'monitor') and self.monitor and self.monitor.process:
            try:
                self.monitor.process.terminate()
                print("[MANOR] Juego cerrado por combo START+SELECT")
            except Exception as e:
                print(f"[MANOR] Error al cerrar juego: {e}")

    def _request_exit(self):
        """Mostrar diálogo de confirmación de salida."""
        if self._exit_dialog and self.stacked.currentIndex() == 1:
            self._exit_dialog.setGeometry(0, 0,
                self.main_page.width(), self.main_page.height())
            self._exit_dialog.show_dialog()
            self._exit_dialog.raise_()

    def _quit_app(self):
        self._stop_video()
        self.gamepad_thread.stop()
        self.gamepad_thread.wait()
        QApplication.quit()

    def _restart_app(self):
        """Relanza Manor Arcade (usado tras cambiar de tema, ya que un
        cambio en caliente de todos los widgets es propenso a errores
        de estilos superpuestos)."""
        self._stop_video()
        self.gamepad_thread.stop()
        self.gamepad_thread.wait()
        python = sys.executable
        os.execl(python, python, *sys.argv)

    def _resume_from_exit(self):
        pass  # Solo cerrar el diálogo, ya lo hace ExitDialog

    def _show_setup_wizard(self):
        from setup_wizard import SetupWizard
        self._wizard = SetupWizard(self.main_page)
        self._wizard.setGeometry(0, 0, self.main_page.width(), self.main_page.height())
        self._wizard.finished.connect(self._on_wizard_done)
        self._wizard.show()
        self._wizard.raise_()

    def _on_wizard_done(self, config: dict):
        if hasattr(self, "_wizard"):
            self._wizard.hide()
            self._wizard.deleteLater()
            del self._wizard
        # Aplicar modo kiosco si el usuario lo eligió
        if config.get("kiosk"):
            self._enable_kiosk()

    def _enable_kiosk(self):
        try:
            from kiosk import enable_kiosk
            enable_kiosk(self)
            self._kiosk_enabled = True
            # Agregar botón para salir del kiosco en ajustes
        except Exception as e:
            print(f"[KIOSK] {e}")

    def _disable_kiosk(self):
        try:
            from kiosk import disable_kiosk
            disable_kiosk(self)
            self._kiosk_enabled = False
        except Exception as e:
            print(f"[KIOSK] {e}")

    def _update_header_focus(self):
        """Actualiza el estilo de los botones del header según el foco."""
        if not hasattr(self, "btn_scraper") or not hasattr(self, "btn_exit"):
            return
        f = self._header_focus
        self._header_btn_style(self.btn_scraper,   f == 0)
        self._header_btn_style(self.btn_music_hdr, f == 1)
        self._header_btn_style(self.btn_exit,      f == 2, danger=True)

    def _toggle_music(self):
        """Pausa o reanuda la música de fondo."""
        if not hasattr(self, "_music"): return
        from PyQt6.QtMultimedia import QMediaPlayer
        playing = self._music._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        if playing:
            self._music._player.pause()
            if hasattr(self, "btn_music_hdr"):
                self.btn_music_hdr.setText("▶  Música")
        else:
            self._music._player.play()
            if hasattr(self, "btn_music_hdr"):
                self.btn_music_hdr.setText("🎵  Música")

    def _open_scraper(self):
        self._stop_video()
        if self.notif_bar: self._notif_dismiss()
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        self.scraper_overlay.show_panel()

    def _close_scraper(self):
        self.scraper_overlay.hide_panel()
        self._on_system_changed(self.carousel.current_system())

    def _on_scraper_overlay_closed(self):
        pass

    # ══════════════════════════════════════════════════════════════════════════
    # GAMEPAD
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def handle_gamepad_move(self, direction):
        if self.stacked.currentIndex() == 0:
            self.intro.skip(); return
        # Teclado virtual tiene prioridad máxima
        if hasattr(self, "game_grid") and hasattr(self.game_grid, "_kb") and self.game_grid._kb.isVisible():
            self.game_grid._kb.handle_gamepad_move(direction); return
        # Pause menu tiene prioridad
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.navigate(direction); return
        # Settings overlay
        if self.settings_overlay.isVisible():
            self.settings_page.handle_gamepad_move(direction); return
        # Console settings overlay
        if self.console_settings_overlay.isVisible():
            self.console_settings_page.handle_gamepad_move(direction); return
        # Scraper overlay
        if self.scraper_overlay.isVisible():
            self.scraper_page.handle_gamepad_move(direction); return
        if self.stacked.currentIndex() != 1: return

        if self.current_focus_area == "HEADER":
            if direction == "LEFT":
                self._header_focus = max(0, (self._header_focus or 1) - 1)
                self._update_header_focus()
            elif direction == "RIGHT":
                self._header_focus = min(2, (self._header_focus or 0) + 1)
                self._update_header_focus()
            elif direction == "DOWN":
                self.current_focus_area = "CAROUSEL"
                self._header_focus = None
                self._update_header_focus()
                self.play_click_sound()
            return

        if self.current_focus_area == "CAROUSEL":
            if direction == "LEFT":  self.carousel.move_left();  self.play_click_sound()
            elif direction == "RIGHT": self.carousel.move_right(); self.play_click_sound()
            elif direction == "UP":
                self.current_focus_area = "HEADER"
                self._header_focus = 0
                self._update_header_focus()
                self.play_click_sound()
            elif direction == "DOWN":
                matrix = self.game_grid.get_matrix()
                if matrix:
                    self.current_focus_area = "GRID"
                    self.game_grid.focus_first()
                    self.play_click_sound()

        elif self.current_focus_area == "GRID":
            matrix = self.game_grid.get_matrix()
            if not matrix: return
            r, c = self.game_grid._current_row, self.game_grid._current_col
            moved = False
            if direction == "UP":
                if r > 0:
                    r -= 1; c = min(c, len(matrix[r])-1); moved = True
                else:
                    self.current_focus_area = "CAROUSEL"
                    old = self.game_grid.get_current_card()
                    if old: old.set_selected(False)
                    self._stop_video(); self.play_click_sound(); return
            elif direction == "DOWN":
                if r+1 < len(matrix):
                    r += 1; c = min(c, len(matrix[r])-1); moved = True
            elif direction == "RIGHT":
                if c+1 < len(matrix[r]): c += 1; moved = True
                elif r+1 < len(matrix):  r += 1; c = 0; moved = True
            elif direction == "LEFT":
                if c > 0: c -= 1; moved = True
                elif r > 0: r -= 1; c = len(matrix[r])-1; moved = True
            if moved:
                self.game_grid.select_card(r, c)
                self.play_click_sound()

    @pyqtSlot(str)
    def handle_gamepad_button(self, button):
        if self.stacked.currentIndex() == 0:
            self.intro.skip(); return
        # Teclado virtual tiene prioridad máxima
        if hasattr(self, "game_grid") and hasattr(self.game_grid, "_kb") and self.game_grid._kb.isVisible():
            self.game_grid._kb.handle_gamepad_button(button); return
        # Pause menu tiene prioridad
        if self._pause_menu and self._pause_menu.isVisible():
            if self._pause_menu._views.currentIndex() == 1:
                # En vista de contenido embebido (Ajustes / Ajustes de consola).
                # BACK se delega primero al widget embebido para que maneje su
                # propia navegación interna (ej. de "ajustes de PS2" -> lista
                # de consolas); solo si el widget emite su señal "closed"/"back"
                # de nivel superior, _close_settings/_close_console_settings
                # detectan que está embebido y llaman a show_menu_view().
                if button == "ACCEPT":
                    self._pause_menu.accept()
                elif self._pause_menu._embedded_widget:
                    self._pause_menu._embedded_widget.handle_gamepad_button(button)
                return
            if button == "ACCEPT": self._pause_menu.accept()
            elif button in ("BACK", "MENU"): self._pause_menu.hide_menu()
            return
        # Exit dialog
        if self._exit_dialog and self._exit_dialog.isVisible():
            self._exit_dialog.handle_gamepad_button(button); return
        # Settings overlay
        if self.settings_overlay.isVisible():
            self.settings_page.handle_gamepad_button(button); return
        # Console settings overlay
        if self.console_settings_overlay.isVisible():
            self.console_settings_page.handle_gamepad_button(button); return
        # Scraper overlay — B para volver, A para iniciar
        if self.scraper_overlay.isVisible():
            self.scraper_page.handle_gamepad_button(button); return
        if self.stacked.currentIndex() != 1: return

        if button == "ACCEPT":
            if self.current_focus_area == "HEADER":
                if self._header_focus == 0: self._open_scraper()
                elif self._header_focus == 1: self._toggle_music()
                elif self._header_focus == 2: self._request_exit()
                return
            elif self.current_focus_area == "CAROUSEL":
                matrix = self.game_grid.get_matrix()
                if matrix:
                    self.current_focus_area = "GRID"
                    self.game_grid.focus_first()
                    self.play_click_sound()
            elif self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card:
                    self._launch_game(card.rom_path)
        elif button == "BACK":
            if self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card: card.set_selected(False)
                self.current_focus_area = "CAROUSEL"
                self._stop_video(); self.play_click_sound()
        elif button == "FAVORITE": self._toggle_favorite_current()
        elif button == "SEARCH":
            if self.current_focus_area == "GRID":
                self.game_grid.open_keyboard()
        elif button == "PREV_SYSTEM":
            if self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card: card.set_selected(False)
            self.carousel.move_left()
            self.current_focus_area = "CAROUSEL"
            self._stop_video()
            self.play_click_sound()
        elif button == "NEXT_SYSTEM":
            if self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card: card.set_selected(False)
            self.carousel.move_right()
            self.current_focus_area = "CAROUSEL"
            self._stop_video()
            self.play_click_sound()
        elif button == "KILL_GAME": self._kill_current_game()
        elif button == "MENU":
            # START/OPTIONS: abrir/cerrar menu de pausa
            if self._pause_menu and self._pause_menu.isVisible():
                self._pause_menu.hide_menu()
                # Restaurar video si había uno
                if self._current_video_path and hasattr(self, "cover_video"):
                    self.cover_video.show()
            else:
                self._open_pause_menu()
        elif button == "BACK" and self._exit_dialog and self._exit_dialog.isVisible():
            self._exit_dialog._cancel()

    def play_click_sound(self):
        if self._sfx_player.source().isValid():
            self._sfx_player.stop(); self._sfx_player.play()

    def keyPressEvent(self, event):
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self._request_exit()
        elif k == Qt.Key.Key_F: self._toggle_favorite_current()
        elif k == Qt.Key.Key_Tab: self._open_scraper()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self._stop_video()
        self.gamepad_thread.stop(); self.gamepad_thread.wait()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ManorArcade()
    window.show()
    sys.exit(app.exec())