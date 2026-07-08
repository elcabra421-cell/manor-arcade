import sys
import os
from pathlib import Path

# Siempre trabajar desde la carpeta del exe — permite moverlo a cualquier ubicación
if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))


def _res(relative: str) -> str:
    """Resuelve rutas de recursos tanto en desarrollo como en el exe de PyInstaller."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative)

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QHBoxLayout, QVBoxLayout, QGridLayout,
    QScrollArea, QStackedWidget, QPushButton, QSlider,
    QGraphicsView, QGraphicsScene, QFrame, QMessageBox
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
    register_play, get_favorites, get_history,
    get_game_settings, has_game_settings
)
from game_settings_dialog import GameSettingsDialog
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
from stats_screen import StatsScreen
import stats_tracker
from cheat_screen import CheatScreen
import cheat_manager
from update_screen import UpdateScreen
import updater as _updater
from version import VERSION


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


class _SmoothScrollArea(QScrollArea):
    """QScrollArea con animación de scroll al usar la rueda del ratón."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._scroll_target = 0
        self._scroll_anim: QPropertyAnimation | None = None

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        bar = self.verticalScrollBar()
        step = max(bar.singleStep() * 3, 80)
        self._scroll_target = max(0, min(bar.maximum(),
            self._scroll_target + (-step if delta > 0 else step)))
        if self._scroll_anim and self._scroll_anim.state() == QPropertyAnimation.State.Running:
            self._scroll_anim.stop()
        self._scroll_anim = QPropertyAnimation(bar, b"value")
        self._scroll_anim.setDuration(250)
        self._scroll_anim.setStartValue(bar.value())
        self._scroll_anim.setEndValue(self._scroll_target)
        self._scroll_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._scroll_anim.start()
        event.accept()

    def reset_scroll(self):
        self._scroll_target = 0
        self.verticalScrollBar().setValue(0)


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
        click_path = Path(_res("sounds/click.wav"))
        if click_path.exists():
            self._sfx_player.setSource(QUrl.fromLocalFile(str(click_path.absolute())))
            self._audio_out.setVolume(0.4)

        # Música de fondo
        self._music = MusicPlayer()
        _settings = load_settings()
        _g = _settings.get("general", {})
        self._music.set_enabled(_g.get("music_enabled", True))
        self._music.set_volume(_g.get("music_volume", 0.5))
        self._intro_volume = _g.get("intro_volume", 0.7)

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
            * { font-family: 'Segoe UI', 'Segoe UI Emoji', 'Segoe UI Symbol', sans-serif; }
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
        self._build_stats_page()
        self._build_cheat_page()
        self._build_update_page()
        self._build_settings_page()
        self._build_console_settings_page()
        self.stacked.setCurrentIndex(0)

        # Diálogo de salida (encima de todo)
        self._exit_dialog = ExitDialog(self.main_page)
        self._exit_dialog.confirmed.connect(self._quit_app)
        self._exit_dialog.cancelled.connect(self._resume_from_exit)
        self._exit_dialog.minimized.connect(self._minimize_app)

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

        # Debounce para cambio de consola: espera 150ms de inactividad
        # antes de cargar juegos. Evita cargas intermedias al navegar
        # rápido por el carrusel con el mando.
        self._pending_system: str = "PlayStation 2"
        self._system_debounce = QTimer()
        self._system_debounce.setSingleShot(True)
        self._system_debounce.setInterval(150)
        self._system_debounce.timeout.connect(
            lambda: self._on_system_changed(self._pending_system))

        # Debounce para el panel de info: evita computar blur PIL en cada
        # movimiento de mando. Solo actualiza tras 80ms de pausa.
        self._info_pending: tuple | None = None
        self._info_debounce = QTimer()
        self._info_debounce.setSingleShot(True)
        self._info_debounce.setInterval(80)
        self._info_debounce.timeout.connect(self._flush_info_update)

        # Caché del fondo con blur (PIL es lento, cache = 0ms tras primer render)
        self._blur_cache: dict[str, "QPixmap"] = {}
        # Caché de portadas del panel de info (268×340)
        self._info_cover_cache: dict[str, "QPixmap"] = {}

        self._on_system_changed("PlayStation 2")

        self.gamepad_thread = GamepadReader()
        self.gamepad_thread.move_signal.connect(self.handle_gamepad_move)
        self.gamepad_thread.button_signal.connect(self.handle_gamepad_button)
        self.gamepad_thread.connected_signal.connect(self._on_gamepad_connected)
        self.gamepad_thread.disconnected_signal.connect(self._on_gamepad_disconnected)
        self.gamepad_thread.start()

        # Crear carpetas de ROMs/BIOS en el primer arranque
        from auto_detect import create_rom_folders
        create_rom_folders()

        # Mostrar wizard si es primera vez
        from setup_wizard import is_first_run
        if is_first_run():
            QTimer.singleShot(200, self._show_setup_wizard)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.showFullScreen()
        # Forzar que la ventana quede al frente tras un reinicio por cambio
        # de tema (Windows bloquea focus-stealing entre procesos por defecto).
        QTimer.singleShot(400, lambda: (self.raise_(), self.activateWindow()))
        self.intro.set_volume(self._intro_volume)
        QTimer.singleShot(100, self.intro.start)

        # Auto-check de actualizaciones: una vez al día, 12s después del arranque
        if _updater.should_auto_check():
            QTimer.singleShot(12000, self._auto_check_update)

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
        # Estado visual inicial: foco en el sidebar
        QTimer.singleShot(200, lambda: self._update_zone_ui("CAROUSEL"))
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
                stop:0   rgba(5,8,14,150),
                stop:0.3 rgba(5,8,14,120),
                stop:0.7 rgba(5,8,14,140),
                stop:1   rgba(5,8,14,210));
        """)
        self.bg_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        # UI
        self.ui_layer = QWidget(self.main_page)
        self.ui_layer.setStyleSheet("background: transparent;")
        root = QHBoxLayout(self.ui_layer)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._make_sidebar())   # sidebar izquierda

        content_w = QWidget()
        content_w.setStyleSheet("background: transparent;")
        content_lay = QVBoxLayout(content_w)
        content_lay.setContentsMargins(0, 0, 0, 0)
        content_lay.setSpacing(0)
        content_lay.addWidget(self._make_header())
        content_lay.addLayout(self._make_body(), stretch=1)
        content_lay.addWidget(self._make_hints_bar())

        root.addWidget(content_w, stretch=1)

        self.stacked.addWidget(self.main_page)   # 1

    def _make_header(self) -> QWidget:
        header = QWidget()
        header.setFixedHeight(56)
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        header.setStyleSheet(f"""
            background: rgba(8,11,20,0.98);
            border-bottom: 1px solid rgba(255,255,255,0.04);
        """)

        lay = QHBoxLayout(header)
        lay.setContentsMargins(20, 0, 16, 0)
        lay.setSpacing(0)

        # ── Logo ──────────────────────────────────────────────────────────
        px = QPixmap(_res("assets/logos/torres_logo.png"))
        logo_lbl = QLabel(); logo_lbl.setStyleSheet("background: transparent;")
        if not px.isNull():
            logo_lbl.setPixmap(px.scaled(
                220, 48,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        else:
            logo_lbl = QWidget(); logo_lbl.setStyleSheet("background:transparent;")
            _ll = QVBoxLayout(logo_lbl); _ll.setSpacing(1); _ll.setContentsMargins(0,0,0,0)
            t1 = QLabel("TORRES CUSTOM")
            t1.setStyleSheet(f"color:{THEME['accent']}; font-size:14px; font-weight:900;"
                             f" letter-spacing:3px; background:transparent;")
            t2 = QLabel("MANOR ARCADE")
            t2.setStyleSheet(f"color:rgba(212,175,55,0.45); font-size:8px; font-weight:700;"
                             f" letter-spacing:4px; background:transparent;")
            _ll.addWidget(t1); _ll.addWidget(t2)

        lay.addWidget(logo_lbl)
        lay.addSpacing(20)

        # ── Separador vertical ─────────────────────────────────────────────
        vsep = QWidget(); vsep.setFixedSize(1, 28)
        vsep.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        vsep.setStyleSheet(f"background: rgba(255,255,255,0.10);")
        lay.addWidget(vsep)
        lay.addSpacing(20)

        # ── Barra de búsqueda (centro) ─────────────────────────────────────
        from PyQt6.QtWidgets import QLineEdit
        self._hdr_search = QLineEdit()
        self._hdr_search.setPlaceholderText("  🔍  Buscar juego…")
        self._hdr_search.setFixedSize(280, 34)
        self._hdr_search.setStyleSheet("""
            QLineEdit {
                background: rgba(255,255,255,0.07);
                border: 1px solid rgba(255,255,255,0.12);
                border-radius: 17px;
                color: rgba(255,255,255,0.85);
                font-size: 12px;
                padding: 0 14px;
            }
            QLineEdit:focus {
                border: 1px solid rgba(212,175,55,0.50);
                background: rgba(255,255,255,0.10);
            }
        """)

        lay.addWidget(self._hdr_search)
        lay.addStretch()

        # ── Botones de acción (derecha) ────────────────────────────────────
        self.btn_scraper = QPushButton("⬇  Portadas")
        self.btn_scraper.setFixedSize(130, 40)
        self.btn_scraper.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header_btn_style(self.btn_scraper, False)
        self.btn_scraper.clicked.connect(self._open_scraper)

        # ── Widget de música (toggle + slider de volumen) ─────────────────
        music_pill = QWidget()
        music_pill.setFixedSize(210, 34)
        music_pill.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        music_pill.setStyleSheet("""
            background: rgba(255,255,255,0.07);
            border: none;
            border-radius: 17px;
        """)
        mp_lay = QHBoxLayout(music_pill)
        mp_lay.setContentsMargins(10, 0, 12, 0)
        mp_lay.setSpacing(7)

        self.btn_music_hdr = QPushButton("🎵")
        self.btn_music_hdr.setFixedSize(24, 24)
        self.btn_music_hdr.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_music_hdr.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; font-size: 14px; }}
            QPushButton:hover {{ color: {THEME['accent']}; }}
        """)
        self.btn_music_hdr.clicked.connect(self._toggle_music)

        _init_vol = int(self._music.get_volume() * 100)
        self.music_vol_hdr_slider = QSlider(Qt.Orientation.Horizontal)
        self.music_vol_hdr_slider.setRange(0, 100)
        self.music_vol_hdr_slider.setValue(_init_vol)
        self.music_vol_hdr_slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.music_vol_hdr_slider.setStyleSheet(f"""
            QSlider {{
                background: transparent;
            }}
            QSlider::groove:horizontal {{
                height: 3px; border-radius: 2px;
                background: rgba(255,255,255,0.12);
                border: none;
            }}
            QSlider::sub-page:horizontal {{
                background: {THEME['accent']};
                border-radius: 2px;
                border: none;
            }}
            QSlider::handle:horizontal {{
                width: 10px; height: 10px; margin: -4px 0;
                border-radius: 5px;
                background: {THEME['accent']};
                border: none;
            }}
            QSlider::handle:horizontal:hover {{
                background: #fff;
                width: 12px; height: 12px; margin: -5px 0;
                border-radius: 6px;
            }}
        """)
        self.music_vol_hdr_slider.valueChanged.connect(self._on_music_vol_hdr)

        self.music_vol_hdr_lbl = QLabel(f"{_init_vol}%")
        self.music_vol_hdr_lbl.setFixedWidth(28)
        self.music_vol_hdr_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.music_vol_hdr_lbl.setStyleSheet(
            f"color: {THEME['accent']}; font-size: 10px; font-weight: 700; background: transparent;")

        mp_lay.addWidget(self.btn_music_hdr)
        mp_lay.addWidget(self.music_vol_hdr_slider, stretch=1)
        mp_lay.addWidget(self.music_vol_hdr_lbl)

        self.btn_refresh_hdr = QPushButton("↻  Actualizar")
        self.btn_refresh_hdr.setFixedSize(130, 40)
        self.btn_refresh_hdr.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh_hdr.setToolTip(
            "Actualizar lista de juegos\n"
            "Si agregaste nuevos juegos a la carpeta roms/\n"
            "presiona aquí para que aparezcan sin reiniciar."
        )
        self._header_btn_style(self.btn_refresh_hdr, False)
        self.btn_refresh_hdr.clicked.connect(self._refresh_game_list)

        self.btn_settings_hdr = QPushButton("⚙  Ajustes")
        self.btn_settings_hdr.setFixedSize(112, 40)
        self.btn_settings_hdr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header_btn_style(self.btn_settings_hdr, False)
        self.btn_settings_hdr.clicked.connect(self._open_pause_menu)

        self.btn_exit = QPushButton("Salir")
        self.btn_exit.setFixedSize(90, 40)
        self.btn_exit.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header_btn_style(self.btn_exit, False, danger=True)
        self.btn_exit.clicked.connect(self._request_exit)

        # Badge de actualización (oculto hasta que se detecte una versión nueva)
        self.btn_update_badge = QPushButton("🔄")
        self.btn_update_badge.setFixedSize(40, 40)
        self.btn_update_badge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_update_badge.setToolTip("Actualización disponible")
        self.btn_update_badge.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent']};
                color: #000; border-radius: 20px;
                font-size: 16px; border: none; font-weight: 700;
            }}
            QPushButton:hover {{ background: #E8D060; }}
        """)
        self.btn_update_badge.hide()
        self.btn_update_badge.clicked.connect(self._open_updates)

        for w in [self.btn_scraper, self.btn_refresh_hdr, music_pill, self.btn_settings_hdr]:
            lay.addWidget(w); lay.addSpacing(8)
        lay.addWidget(self.btn_update_badge); lay.addSpacing(8)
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

    def _make_sidebar(self) -> QWidget:
        from game_scanner import scan_games
        from system_carousel import SystemSidebar as _SS
        _active = [f for _, f in [
            ("PlayStation 2","ps2"),("PlayStation","ps1"),("Nintendo 64","n64"),
            ("Super Nintendo","snes"),("Nintendo","nes"),("GameCube","gamecube"),
            ("PSP","psp"),("Game Boy Advance","gba"),("Game Boy","gb"),
            ("Nintendo DS","nds"),("Sega Genesis","genesis"),("Dreamcast","dreamcast")
        ] if scan_games(f)]
        _counts = {f: len(scan_games(f)) for f in _active}
        _counts["favorites"] = len(get_favorites())
        _counts["recent"]    = len(get_history())
        self.carousel = _SS(game_counts=_counts, active_folders=_active)
        self.carousel.system_changed.connect(self._queue_system_change)
        return self.carousel

    def _make_body(self) -> QHBoxLayout:
        body = QHBoxLayout()
        body.setContentsMargins(0, 8, 16, 14)
        body.setSpacing(14)

        # Panel central
        center = QWidget()
        center.setStyleSheet("background: transparent;")
        c_lay = QVBoxLayout(center)
        c_lay.setContentsMargins(14, 8, 8, 8)
        c_lay.setSpacing(10)

        # Hero banner — juego seleccionado destacado
        c_lay.addWidget(self._make_hero())

        # GameGrid con búsqueda y carga lazy
        self.game_grid = GameGrid()
        self.game_grid.hide_search()   # el header tiene su propia barra
        self.game_grid.game_selected.connect(self._queue_info_update)
        self.game_grid.game_launched.connect(self._launch_game)
        # Conectar búsqueda del header al grid
        if hasattr(self, '_hdr_search'):
            self._hdr_search.textChanged.connect(self.game_grid.set_filter)
        c_lay.addWidget(self.game_grid, stretch=1)

        body.addWidget(center, stretch=1)
        body.addWidget(self._make_info_panel())
        return body

    # ── Hints bar dinámica ────────────────────────────────────────────────────

    def _make_hints_bar(self) -> QWidget:
        from controller_hints import ControllerHints
        self._hints_bar = ControllerHints(self._hints_for("CAROUSEL"))
        return self._hints_bar

    def _hints_for(self, zone: str) -> list:
        if zone == "CAROUSEL":
            return [("↕",   "Consola"),
                    ("→",   "Ver juegos"),
                    ("L1",  "Anterior"),
                    ("R1",  "Siguiente"),
                    ("OPTIONS", "Menú")]
        elif zone == "GRID":
            return [("LS",  "Navegar"),
                    ("✕",   "Jugar"),
                    ("○",   "Volver"),
                    ("□",   "Buscar"),
                    ("L1",  "Consola ◀"),
                    ("R1",  "Consola ▶")]
        elif zone == "SEARCH_BAR":
            return [("✕",   "Abrir teclado"),
                    ("↕",   "Mover"),
                    ("○",   "Cancelar")]
        return []

    def _update_zone_ui(self, zone: str):
        """Actualiza indicadores visuales y hints al cambiar de zona."""
        # Sidebar: resalta cuando tiene foco
        if hasattr(self, "carousel"):
            self.carousel.set_focused(zone == "CAROUSEL")
        # Hints bar
        if hasattr(self, "_hints_bar"):
            self._hints_bar.update_hints(self._hints_for(zone))

    # ── Hero Banner ───────────────────────────────────────────────────────────

    def _make_hero(self) -> QWidget:
        """Banner superior que muestra el juego seleccionado."""
        self._hero = QWidget()
        self._hero.setFixedHeight(164)
        self._hero.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._hero.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 rgba(18,22,38,0.96),
                stop:1 rgba(8,11,20,0.96));
            border-radius: 14px;
            border: none;
        """)

        lay = QHBoxLayout(self._hero)
        lay.setContentsMargins(24, 0, 16, 0)
        lay.setSpacing(16)

        # ── Columna izquierda: texto + botón ──────────────────────────────
        left = QWidget(); left.setStyleSheet("background:transparent;")
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 20, 0, 16)
        left_lay.setSpacing(6)

        self._hero_badge = QLabel("")
        self._hero_badge.setFixedHeight(22)
        self._hero_badge.setStyleSheet("""
            background: rgba(212,175,55,0.18);
            color: #D4AF37;
            font-size: 9px; font-weight: 800;
            letter-spacing: 1.5px;
            border-radius: 6px;
            padding: 0 8px;
        """)
        self._hero_badge.hide()

        self._hero_title = QLabel("Selecciona un juego")
        self._hero_title.setWordWrap(True)
        self._hero_title.setStyleSheet(
            "color:#fff; font-size:20px; font-weight:800;"
            " letter-spacing:0.3px; background:transparent;")

        self._hero_sub = QLabel("")
        self._hero_sub.setStyleSheet(
            "color:rgba(255,255,255,0.42); font-size:11px; background:transparent;")

        self._hero_play = QPushButton("▶   Jugar ahora")
        self._hero_play.setFixedSize(148, 38)
        self._hero_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hero_play.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #E8C94A, stop:1 {THEME['accent']});
                border-radius: 19px;
                color: #0A0800; font-size: 12px; font-weight: 900;
                border: none; letter-spacing: 1px;
            }}
            QPushButton:hover {{ background: #EDD04F; }}
        """)
        self._hero_play.clicked.connect(self._launch_selected)

        _badge_row = QHBoxLayout()
        _badge_row.setContentsMargins(0, 0, 0, 0)
        _badge_row.setSpacing(0)
        _badge_row.addWidget(self._hero_badge)
        _badge_row.addStretch(1)
        left_lay.addLayout(_badge_row)
        left_lay.addWidget(self._hero_title)
        left_lay.addWidget(self._hero_sub)
        left_lay.addStretch()
        left_lay.addWidget(self._hero_play)

        lay.addWidget(left, stretch=1)

        # ── Portada del juego (derecha) ───────────────────────────────────
        self._hero_cover = QLabel()
        self._hero_cover.setFixedSize(116, 148)
        self._hero_cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hero_cover.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 rgba(30,36,56,0.9), stop:1 rgba(12,15,24,0.9));
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.06);
            color: rgba(255,255,255,0.0);
        """)
        lay.addWidget(self._hero_cover)

        return self._hero

    def _update_hero(self, title: str, system: str, cover_pixmap=None):
        """Actualiza el hero banner con el juego seleccionado."""
        if not hasattr(self, '_hero'):
            return
        self._hero_title.setText(title[:52] + ("…" if len(title) > 52 else ""))
        self._hero_sub.setText(system)
        self._hero_badge.setText(f"  {system.upper()}  ")
        self._hero_badge.show()
        if cover_pixmap and not cover_pixmap.isNull():
            scaled = cover_pixmap.scaled(
                116, 148,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation)
            if scaled.width() > 116 or scaled.height() > 148:
                x = (scaled.width()  - 116) // 2
                y = (scaled.height() - 148) // 2
                scaled = scaled.copy(x, y, 116, 148)
            self._hero_cover.setPixmap(scaled)
        else:
            self._hero_cover.setPixmap(QPixmap())

    def _make_info_panel(self) -> QWidget:
        self.info_panel = QWidget()
        self.info_panel.setFixedWidth(348)
        self.info_panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.info_panel.setStyleSheet(f"""
            QWidget {{
                background: rgba(10,13,21,0.97);
                border-radius: 14px;
                border: none;
            }}
        """)
        outer_lay = QVBoxLayout(self.info_panel)
        outer_lay.setContentsMargins(0, 0, 0, 0)
        outer_lay.setSpacing(0)

        scroll = _SmoothScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { width: 3px; background: transparent; margin:0; }
            QScrollBar::handle:vertical { background: rgba(212,175,55,0.3); border-radius: 1px; min-height:20px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
        """)
        self._info_scroll = scroll
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        self._info_content = content
        lay = QVBoxLayout(content)
        lay.setContentsMargins(16, 16, 16, 8)
        lay.setSpacing(10)

        # ── Portada ───────────────────────────────────────────────────────
        _CW, _CH = 316, 270
        cover_wrap = QWidget()
        cover_wrap.setFixedSize(_CW, _CH)
        cover_wrap.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        cover_wrap.setStyleSheet("background:#080B14; border-radius:14px;")

        self.info_cover = QLabel(cover_wrap)
        self.info_cover.setGeometry(0, 0, _CW, _CH)
        self.info_cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.info_cover.setStyleSheet("""
            background: transparent;
            color: rgba(255,255,255,0.1);
            font-size: 11px; letter-spacing: 2px;
            border-radius: 14px;
        """)
        self.info_cover.setText("SIN PORTADA")

        self.cover_video_scene = QGraphicsScene()
        self.cover_video_item = QGraphicsVideoItem()
        self.cover_video_item.setSize(QSizeF(_CW, _CH))
        self.cover_video_scene.addItem(self.cover_video_item)

        self.cover_video = QGraphicsView(self.cover_video_scene, cover_wrap)
        self.cover_video.setGeometry(0, 0, _CW, _CH)
        self.cover_video.setStyleSheet("background:#000; border:none; border-radius:14px;")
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
                border: none;
            }}
            QPushButton:hover {{
                color: {THEME['accent']};
                background: {THEME['accent_dim']};
            }}
        """)
        self.btn_fav.clicked.connect(self._toggle_favorite_current)

        self.btn_cheats = QPushButton("🎯")
        self.btn_cheats.setFixedSize(48, 48)
        self.btn_cheats.setToolTip("Trucos")
        self.btn_cheats.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255,255,255,0.05);
                border-radius: 22px;
                color: rgba(255,255,255,0.30);
                font-size: 18px;
                border: none;
            }}
            QPushButton:hover {{
                color: {THEME['accent']};
                background: {THEME['accent_dim']};
            }}
        """)
        self.btn_cheats.clicked.connect(self._open_cheats)

        btn_row.addWidget(self.btn_launch)
        btn_row.addWidget(self.btn_cheats)
        btn_row.addWidget(self.btn_fav)
        btn_outer.addLayout(btn_row)
        outer_lay.addWidget(btn_container)

        # Dialog de ajustes por juego (overlay sobre toda la ventana — se crea después)
        self._game_settings_dialog: GameSettingsDialog | None = None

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
        """Fade-in del grid al cambiar de sistema.
        Usa un overlay encima del grid en vez de QGraphicsOpacityEffect —
        QGraphicsOpacityEffect renderiza widgets transparentes sobre fondo blanco."""
        if hasattr(self, '_grid_anim'):
            self._grid_anim.stop()

        if not hasattr(self, '_grid_overlay'):
            self._grid_overlay = QWidget(self.game_grid)
            self._grid_overlay.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            self._grid_overlay.setStyleSheet("background: rgba(8,11,20,1);")
            self._grid_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._grid_overlay.resize(self.game_grid.size())
        self._grid_overlay.raise_()
        self._grid_overlay.show()

        effect = QGraphicsOpacityEffect(self._grid_overlay)
        effect.setOpacity(1.0)
        self._grid_overlay.setGraphicsEffect(effect)
        self._grid_ol_effect = effect

        anim = QPropertyAnimation(effect, b"opacity")
        anim.setDuration(220)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(self._grid_overlay.hide)
        anim.start()
        self._grid_anim = anim

    def _animate_panel_refresh(self):
        """Delegado a la animación de contenido — mantenido por compatibilidad."""
        pass

    def _make_blurred_bg(self, cover_path: str):
        """Versión para el fondo principal de la UI (usa dimensiones de bg_cover)."""
        w = max(self.bg_cover.width(), 1)
        h = max(self.bg_cover.height(), 1)
        return self._make_blurred_pixmap(cover_path, w, h)

    def _make_blurred_pixmap(self, cover_path: str, w: int, h: int):
        """Versión reutilizable del blur — acepta dimensiones explícitas.
        Resultado cacheado por ruta: segundo llamado es O(1)."""
        cache_key = f"{cover_path}:{w}:{h}"
        cached = self._blur_cache.get(cache_key)
        if cached is not None:
            return cached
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
            # Oscurecer siempre — evita que portadas blancas blanqueen la UI
            from PIL import ImageEnhance
            img = ImageEnhance.Brightness(img).enhance(0.42)
            data = img.tobytes("raw", "RGB")
            qimg = QImage(data, img.width, img.height, img.width * 3,
                          QImage.Format.Format_RGB888)
            px = QPixmap.fromImage(qimg.copy())
            # Mantener caché acotada (máx 80 entradas)
            if len(self._blur_cache) >= 80:
                try:
                    del self._blur_cache[next(iter(self._blur_cache))]
                except (StopIteration, KeyError):
                    pass
            self._blur_cache[cache_key] = px
            return px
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
        px_logo = QPixmap(_res("assets/logos/torres_logo.png"))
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
        self.scraper_page.scraping_bg.connect(self._on_scraping_bg)
        self.scraper_page.scraping_done.connect(self._on_scraping_done)

    def _build_stats_page(self):
        self.stats_page = StatsScreen()
        self.stats_page.close_requested.connect(self._close_stats)
        self.stats_overlay = OverlayPanel(self.stats_page, self.main_page)

    def _build_cheat_page(self):
        self.cheat_page = CheatScreen()
        self.cheat_page.close_requested.connect(self._close_cheats)
        self.cheat_overlay = OverlayPanel(self.cheat_page, self.main_page)

    def _build_update_page(self):
        self.update_page = UpdateScreen()
        self.update_page.close_requested.connect(self._close_updates)
        self.update_page.restart_now.connect(self._request_exit)
        self.update_overlay = OverlayPanel(self.update_page, self.main_page)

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
        for attr in ['settings_overlay', 'console_settings_overlay', 'scraper_overlay', 'stats_overlay', 'cheat_overlay', 'update_overlay']:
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
    def _queue_system_change(self, display_name: str):
        """Debounce: espera 150ms antes de cargar la consola seleccionada."""
        self._pending_system = display_name
        self._system_debounce.start()

    def _queue_info_update(self, card, sys_name: str):
        """Debounce: espera 80ms de pausa antes de actualizar el panel de info."""
        self._info_pending = (card, sys_name)
        self._info_debounce.start()

    def _flush_info_update(self):
        if not self._info_pending:
            return
        # Fade-out rápido → actualizar contenido → fade-in suave
        if not hasattr(self, '_content_opacity'):
            self._content_opacity = QGraphicsOpacityEffect(self._info_content)
            self._info_content.setGraphicsEffect(self._content_opacity)
            self._content_opacity.setOpacity(1.0)

        if hasattr(self, '_content_anim_out') and self._content_anim_out:
            self._content_anim_out.stop()

        fade_out = QPropertyAnimation(self._content_opacity, b"opacity")
        fade_out.setDuration(90)
        fade_out.setStartValue(self._content_opacity.opacity())
        fade_out.setEndValue(0.0)
        fade_out.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade_out.finished.connect(self._apply_info_panel_update)
        fade_out.start()
        self._content_anim_out = fade_out

    def _apply_info_panel_update(self):
        if self._info_pending:
            self._update_info_panel(*self._info_pending)
            self._info_pending = None
        # Scroll al inicio al cambiar de juego
        if hasattr(self, '_info_scroll'):
            self._info_scroll.reset_scroll()
        # Fade-in
        fade_in = QPropertyAnimation(self._content_opacity, b"opacity")
        fade_in.setDuration(200)
        fade_in.setStartValue(0.0)
        fade_in.setEndValue(1.0)
        fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade_in.start()
        self._content_anim_in = fade_in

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
        self._animate_grid_fade()
        if self.current_focus_area == "GRID":
            QTimer.singleShot(100, self.game_grid.focus_first)

    def _refresh_game_list(self):
        """Vuelve a escanear todas las carpetas de ROMs y recarga la lista actual."""
        ALL_SYSTEMS = [
            ("PlayStation 2", "ps2"), ("PlayStation", "ps1"),
            ("Nintendo 64", "n64"), ("Super Nintendo", "snes"),
            ("Nintendo", "nes"), ("GameCube", "gamecube"),
            ("PSP", "psp"), ("Game Boy Advance", "gba"),
            ("Game Boy", "gb"), ("Nintendo DS", "nds"),
            ("Sega Genesis", "genesis"), ("Dreamcast", "dreamcast"),
        ]
        self.btn_refresh_hdr.setEnabled(False)
        self.btn_refresh_hdr.setText("↻  …")

        nuevos = 0
        for display_name, folder in ALL_SYSTEMS:
            antes   = len(self.game_grid._all_games) if self.game_grid._system_folder == folder else 0
            count   = len(scan_games(folder))
            self.carousel.set_game_count(folder, count)
            if self.game_grid._system_folder == folder:
                nuevos = count - antes

        # Recargar la vista actual
        current = self.carousel.current_system()
        self._on_system_changed(current)

        self.btn_refresh_hdr.setEnabled(True)
        self.btn_refresh_hdr.setText("↻  Actualizar")

        if nuevos > 0:
            self._show_toast(f"✅  {nuevos} juego{'s' if nuevos != 1 else ''} nuevo{'s' if nuevos != 1 else ''} encontrado{'s' if nuevos != 1 else ''}")
        else:
            self._show_toast("↻  Lista de juegos actualizada")

    def _load_special(self, entries, display_name):
        self._stop_video()
        self._reset_info_panel()
        games  = [{"title": e["title"], "rom": e["rom"], "cover": e.get("cover")} for e in entries]
        folder = "favorites" if display_name == "Favoritos" else "recent"
        self.carousel.set_game_count(folder, len(games))
        self.game_grid.load_games(games, folder, display_name)
        self._animate_grid_fade()
        if self.current_focus_area == "GRID":
            QTimer.singleShot(100, self.game_grid.focus_first)

    def _reset_info_panel(self):
        self.info_cover.clear(); self.info_cover.setText("SIN PORTADA")
        self.info_cover.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                stop:0 #0D1117, stop:1 #141921);
            border: 1px solid rgba(255,255,255,0.07);
            border-radius: 14px; color: rgba(255,255,255,0.12);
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


        # Botón de trucos — actualizar conteo y guardar referencia
        self._current_cheat_rom    = card.rom_path
        self._current_cheat_title  = card.title_text
        self._current_cheat_system = self.SYSTEM_MAPPING.get(sys_name, sys_name.lower())
        active_cheats = cheat_manager.get_active_count(card.rom_path)
        if active_cheats > 0:
            self.btn_cheats.setText(f"🎯")
            self.btn_cheats.setToolTip(f"Trucos ({active_cheats} activos)")
            self.btn_cheats.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['accent_dim']};
                    border-radius: 22px; color: {THEME['accent']};
                    font-size: 18px; border: none;
                }}
                QPushButton:hover {{ background: rgba(212,175,55,0.25); }}
            """)
        else:
            self.btn_cheats.setText("🎯")
            self.btn_cheats.setToolTip("Trucos")
            self.btn_cheats.setStyleSheet(f"""
                QPushButton {{
                    background: rgba(255,255,255,0.05);
                    border-radius: 22px; color: rgba(255,255,255,0.30);
                    font-size: 18px; border: none;
                }}
                QPushButton:hover {{ color: {THEME['accent']}; background: {THEME['accent_dim']}; }}
            """)

        # Badge sistema en portada
        folder = self.SYSTEM_MAPPING.get(sys_name, "")
        self.sys_badge_lbl.setText(folder.upper() if folder else sys_name[:3].upper())

        # Portada
        cover = meta.get("cover") or getattr(card, "cover_path", None)
        if cover and Path(cover).exists():
            _CW, _CH = 316, 270
            cache_key = f"{cover}:{_CW}:{_CH}"
            px = self._info_cover_cache.get(cache_key)
            if px is None:
                src = QPixmap(cover)
                px = src.scaled(_CW, _CH,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation)
                if px.width() > _CW:
                    x = (px.width() - _CW) // 2
                    px = px.copy(x, 0, _CW, _CH)
                elif px.height() > _CH:
                    y = (px.height() - _CH) // 2
                    px = px.copy(0, y, _CW, _CH)
                if len(self._info_cover_cache) >= 80:
                    try:
                        del self._info_cover_cache[next(iter(self._info_cover_cache))]
                    except (StopIteration, KeyError):
                        pass
                self._info_cover_cache[cache_key] = px
            self.info_cover.setPixmap(px)
            self.info_cover.setStyleSheet("border-radius: 14px; background: transparent;")

            # Hero banner
            hero_px = QPixmap(cover)
            self._update_hero(card.title_text, sys_name, hero_px)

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
                border-radius: 14px;
                color: rgba(255,255,255,0.12);
                font-size: 12px; letter-spacing: 2px;
            """)
            self.bg_cover.clear()
            self.bg_cover.hide()
            self._update_hero(card.title_text, sys_name, None)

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

    def _system_for_rom(self, rom_path: str) -> str:
        """Extrae el nombre de carpeta del sistema desde la ruta de la ROM.
        Funciona cuando el sistema activo es 'favorites' o 'recent'."""
        from pathlib import Path
        parts = Path(rom_path).parts
        for i, part in enumerate(parts):
            if part.lower() == "roms" and i + 1 < len(parts):
                return parts[i + 1]
        return self.carousel.current_folder()

    def _open_game_settings(self):
        card = self.game_grid.get_current_card()
        if not card:
            return
        if self._game_settings_dialog is None:
            self._game_settings_dialog = GameSettingsDialog(self)
            self._game_settings_dialog.setGeometry(self.rect())
        self._game_settings_dialog.setGeometry(self.rect())
        self._game_settings_dialog.open_for(
            card.title_text,
            self._system_for_rom(card.rom_path),
            card.rom_path
        )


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
        if card:
            self._launch_game(card.rom_path)

    def _launch_game(self, rom_path, system_display=None):
        self._stop_video()
        self._music.pause_for_game()   # pausa inmediata al hacer clic en "Jugar"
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

        # Registrar en historial y estadísticas
        register_play(title, sys_name, rom_path, cover_path)
        self.carousel.set_game_count("recent", len(get_history()))
        self._current_session_id = stats_tracker.start_session(rom_path, title, sys_name)

        # Verificar BIOS antes de lanzar sistemas que la requieren
        if sys_folder == "ps2":
            from launcher import _base_dir as _lb
            bios_dir = _lb() / "bios" / "ps2"
            has_bios = bios_dir.exists() and (
                any(bios_dir.glob("*.bin")) or any(bios_dir.glob("*.BIN"))
            )
            if not has_bios:
                msg = QMessageBox(self)
                msg.setWindowTitle("BIOS de PS2 no encontrada")
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setText(
                    "<b>Se necesitan los archivos BIOS de PlayStation 2</b><br><br>"
                    "Copia los archivos <b>.bin</b> de BIOS a:<br>"
                    f"<code>{bios_dir}</code><br><br>"
                    "Contacta a <b>Torres Custom Manor</b> para obtener ayuda."
                )
                msg.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg.exec()
                return

        # Aplicar ajustes por juego si existen (mezclar sobre ajustes de consola)
        if sys_folder:
            self._apply_game_overrides(rom_path, sys_folder)

        self._update_loading_screen(title, cover_path, sys_name)
        self.pending_rom = rom_path; self._pending_sys = sys_folder
        self._pending_title = title
        self.stacked.setCurrentIndex(2)
        QTimer.singleShot(700, self._execute_emulator)

    def _apply_game_overrides(self, rom_path: str, sys_folder: str):
        """Mezcla ajustes por juego sobre los ajustes de consola y los escribe."""
        from console_settings import load_console_settings, CONSOLE_OPTIONS
        from config_writers import apply_settings
        overrides = get_game_settings(rom_path)
        if not overrides:
            return
        base = load_console_settings().get(sys_folder, {})
        # Rellenar defaults si la consola no tiene ajustes guardados
        for opt in CONSOLE_OPTIONS.get(sys_folder, {}).get("options", []):
            if opt["key"] not in base:
                base[opt["key"]] = opt.get("default")
        # Mapear resolution_override → resolution (quitar el prefijo _override)
        merged = dict(base)
        for key, val in overrides.items():
            real_key = key.replace("_override", "")
            # Normalizar valor de resolución a número si es posible
            if real_key == "resolution" and isinstance(val, str):
                num = val.split("x")[0].strip()
                try:
                    merged[real_key] = int(num)
                except ValueError:
                    merged[real_key] = val
            else:
                merged[real_key] = val
        apply_settings(sys_folder, merged)

    def _on_music_settings_changed(self, enabled: bool, volume: float):
        self._music.set_enabled(enabled)
        self._music.set_volume(volume)
        if enabled:
            self._music.start()  # no-op si ya hay algo sonando/pausado
        # Sincronizar slider del header sin disparar el slot de guardado
        if hasattr(self, "music_vol_hdr_slider"):
            self.music_vol_hdr_slider.blockSignals(True)
            self.music_vol_hdr_slider.setValue(int(volume * 100))
            self.music_vol_hdr_slider.blockSignals(False)
        if hasattr(self, "music_vol_hdr_lbl"):
            self.music_vol_hdr_lbl.setText(f"{int(volume * 100)}%")

    def _execute_emulator(self):
        if not self.pending_rom: return
        self._music.pause_for_game()
        process = launcher.launch_game(
            self._pending_sys or "ps2", self.pending_rom,
            getattr(self, "_pending_title", "")
        )
        if process:
            self.showMinimized()
            # Desconectar monitor anterior para evitar señales duplicadas
            if hasattr(self, "monitor") and self.monitor is not None:
                try:
                    self.monitor.process_finished.disconnect(self._on_game_closed)
                except Exception:
                    pass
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
        if getattr(self, "_game_closing", False):
            return
        self._game_closing = True
        # Desconectar inmediatamente para ignorar señales tardías del mismo monitor
        try:
            self.monitor.process_finished.disconnect(self._on_game_closed)
        except Exception:
            pass
        if hasattr(self, '_loading_dot_timer'):
            self._loading_dot_timer.stop()
        self.stacked.setCurrentIndex(1)
        QTimer.singleShot(200, self._restore_after_game)

    def _restore_after_game(self):
        self.showFullScreen()
        self.raise_()
        self.activateWindow()
        self._music.resume_after_game()
        self._game_closing = False
        stats_tracker.end_session(getattr(self, "_current_session_id", ""))
        self._current_session_id = ""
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
        elif action == "stats":
            self._open_stats()
        elif action == "updates":
            self._open_updates()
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
                    if self._sound_enabled:
                        btn.set_icon("🔇")
                        btn.setText("Sin sonido navegación")
                    else:
                        btn.set_icon("🔊")
                        btn.setText("Activar sonido navegación")
        elif action == "console_settings":
            self._open_console_settings(embed_in_pause=True)
        elif action == "settings":
            self._open_settings(embed_in_pause=False)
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

    @pyqtSlot(str)
    def _on_battery_low(self, level: str):
        if level == "EMPTY":
            self._show_battery_warning("🔴  Batería casi vacía — conecta el mando ahora", urgent=True)
        else:
            self._show_battery_warning("🔋  Batería baja del mando (menos del 20%)")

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

    def _show_battery_warning(self, message: str, urgent: bool = False):
        # Eliminar aviso anterior si existe
        if hasattr(self, "_battery_widget") and self._battery_widget:
            try:
                self._battery_widget.deleteLater()
            except Exception:
                pass

        w = QWidget(self.main_page)
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bg_color = "rgba(140,20,20,0.95)" if urgent else "rgba(120,80,0,0.95)"
        w.setStyleSheet(f"""
            background: {bg_color};
            border-radius: 12px;
        """)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(10)

        icon = QLabel("🪫" if urgent else "🔋")
        icon.setStyleSheet("font-size:18px; background:transparent;")
        lay.addWidget(icon)

        txt = QLabel(message)
        txt.setStyleSheet("color:#fff; font-size:12px; font-weight:700; background:transparent;")
        lay.addWidget(txt, stretch=1)

        close = QPushButton("✕")
        close.setFixedSize(22, 22)
        close.setStyleSheet(
            "QPushButton{background:transparent;border:none;color:rgba(255,255,255,0.5);"
            "font-size:12px;border-radius:11px;}"
            "QPushButton:hover{color:#fff;background:rgba(255,255,255,0.15);}")
        close.clicked.connect(w.deleteLater)
        lay.addWidget(close)

        w.adjustSize()
        w.setFixedWidth(360)
        w.move(self.main_page.width() - 376, self.main_page.height() - 80)
        w.show(); w.raise_()
        self._battery_widget = w

        # Auto-ocultar después de 8 segundos (urgente: 12)
        QTimer.singleShot(12000 if urgent else 8000, lambda: w.deleteLater() if w else None)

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
        self._restore_taskbar()
        self.gamepad_thread.stop()
        self.gamepad_thread.wait()
        QApplication.quit()

    def _restore_taskbar(self):
        if self._kiosk_enabled:
            self._disable_kiosk()
        try:
            from kiosk import show_taskbar
            show_taskbar()
        except Exception:
            pass
        self.showNormal()
        self.hide()
        QApplication.processEvents()

    def _restart_app(self):
        self._stop_video()

        # Liberar audio antes de salir
        if hasattr(self, "_music"):
            try: self._music.stop()
            except Exception: pass

        self._restore_taskbar()
        self.hide()
        QApplication.processEvents()

        self.gamepad_thread.stop()
        self.gamepad_thread.wait()

        # Lanzar nueva instancia ANTES de cerrar la actual
        import subprocess
        if getattr(sys, "frozen", False):
            # Exe compilado: sys.executable ya ES la app
            _cmd = [sys.executable] + sys.argv[1:]
        else:
            # Desarrollo: sys.executable es python.exe, argv[0] es el script
            _cmd = [sys.executable] + sys.argv
        subprocess.Popen(_cmd)

        # Salir limpiamente — libera todos los recursos (audio, video, handles)
        QApplication.quit()

    def _resume_from_exit(self):
        pass  # Solo cerrar el diálogo, ya lo hace ExitDialog

    def _minimize_app(self):
        """Minimiza Manor Arcade a la barra de tareas sin cerrarlo."""
        if self._kiosk_enabled:
            self._disable_kiosk()
        self.showMinimized()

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
        # btn_music_hdr es ahora un icono dentro del pill — no usa _header_btn_style
        self._header_btn_style(self.btn_exit,      f == 2, danger=True)

    def _on_music_vol_hdr(self, value: int):
        """Slider de volumen de música en el header."""
        v = value / 100.0
        self._music.set_volume(v)
        if hasattr(self, "music_vol_hdr_lbl"):
            self.music_vol_hdr_lbl.setText(f"{value}%")
        # Persistir en settings
        from settings_screen import load_settings, save_settings
        data = load_settings()
        data.setdefault("general", {})["music_volume"] = v
        save_settings(data)

    def _toggle_music(self):
        """Pausa o reanuda la música de fondo."""
        if not hasattr(self, "_music"): return
        from PyQt6.QtMultimedia import QMediaPlayer
        playing = self._music._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        if playing:
            self._music._player.pause()
            if hasattr(self, "btn_music_hdr"):
                self.btn_music_hdr.setText("⏸")
        else:
            self._music._player.play()
            if hasattr(self, "btn_music_hdr"):
                self.btn_music_hdr.setText("🎵")

    def _open_scraper(self):
        self._stop_video()
        if self.notif_bar: self._notif_dismiss()
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        # Si había un scraping en background, reconectar la UI
        if self.scraper_page.is_scraping():
            self.scraper_page.reattach_if_running()
        self.scraper_overlay.show_panel()

    def _close_scraper(self):
        self.scraper_overlay.hide_panel()
        self._on_system_changed(self.carousel.current_system())

    def _open_stats(self):
        self._stop_video()
        if self.notif_bar: self._notif_dismiss()
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        self.stats_page.refresh()
        self.stats_overlay.show_panel()

    def _close_stats(self):
        self.stats_overlay.hide_panel()

    def _open_cheats(self):
        rom    = getattr(self, "_current_cheat_rom", "")
        title  = getattr(self, "_current_cheat_title", "")
        system = getattr(self, "_current_cheat_system", "")
        if not rom:
            return
        self._stop_video()
        if self.notif_bar: self._notif_dismiss()
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        self.cheat_page.set_game(rom, title, system)
        self.cheat_overlay.show_panel()

    def _close_cheats(self):
        self.cheat_overlay.hide_panel()
        # Refrescar el botón de trucos con el nuevo conteo
        rom = getattr(self, "_current_cheat_rom", "")
        if rom:
            active = cheat_manager.get_active_count(rom)
            tip = f"Trucos ({active} activos)" if active else "Trucos"
            self.btn_cheats.setToolTip(tip)
            if active > 0:
                self.btn_cheats.setStyleSheet(f"""
                    QPushButton {{
                        background: {THEME['accent_dim']};
                        border-radius: 22px; color: {THEME['accent']};
                        font-size: 18px; border: none;
                    }}
                    QPushButton:hover {{ background: rgba(212,175,55,0.25); }}
                """)
            else:
                self.btn_cheats.setStyleSheet(f"""
                    QPushButton {{
                        background: rgba(255,255,255,0.05);
                        border-radius: 22px; color: rgba(255,255,255,0.30);
                        font-size: 18px; border: none;
                    }}
                    QPushButton:hover {{ color: {THEME['accent']}; background: {THEME['accent_dim']}; }}
                """)
    def _open_updates(self):
        self._stop_video()
        if self.notif_bar: self._notif_dismiss()
        if self._pause_menu and self._pause_menu.isVisible():
            self._pause_menu.hide_menu()
        # Si el auto-check ya encontró un update, precargarlo en la pantalla
        pending = getattr(self, "_pending_update_manifest", None)
        if pending:
            self.update_page.load_manifest(pending)
        self.update_overlay.show_panel()

    def _close_updates(self):
        self.update_overlay.hide_panel()

    def _auto_check_update(self):
        """Comprobación silenciosa en background. Solo muestra badge si hay update."""
        self._auto_checker = _updater.UpdateChecker()
        self._auto_checker.update_available.connect(self._on_auto_update_found)
        self._auto_checker.start()

    def _on_auto_update_found(self, manifest: dict):
        """Update disponible: muestra el badge dorado en el header."""
        self._pending_update_manifest = manifest
        if hasattr(self, "btn_update_badge"):
            self.btn_update_badge.show()
        version = manifest.get("version", "")
        self._show_toast(f"🔄  Nueva versión disponible: v {version}  — haz clic en 🔄 para instalar")

    def _on_scraper_overlay_closed(self):
        pass

    def _on_scraping_bg(self, running: bool):
        """Muestra u oculta el badge de scraping en el botón de portadas."""
        if not hasattr(self, "btn_scraper"):
            return
        if running:
            self.btn_scraper.setText("⟳  Scrapeando...")
            self.btn_scraper.setStyleSheet(self.btn_scraper.styleSheet() +
                "QPushButton { color: #D4AF37; }")
        else:
            self.btn_scraper.setText("⬇  Portadas")
            self._header_btn_style(self.btn_scraper, False)

    def _on_scraping_done(self):
        """Toast de notificación cuando el scraping termina en background."""
        toast = QLabel("✅  Scraping completado — portadas y videos descargados", self.main_page)
        toast.setStyleSheet(
            "background: rgba(20,160,80,0.93); border-radius: 10px; color: white; "
            "font-size: 13px; font-weight: bold; padding: 12px 24px;")
        toast.adjustSize()
        toast.move((self.main_page.width() - toast.width()) // 2,
                   self.main_page.height() - 90)
        toast.show(); toast.raise_()
        QTimer.singleShot(4000, toast.deleteLater)
        self._refresh_game_list()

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
                self._update_zone_ui("CAROUSEL")
                self.play_click_sound()
            return

        if self.current_focus_area == "CAROUSEL":
            if direction == "UP":
                # Subir en el sidebar vertical
                if self.carousel._current_index > 0:
                    self.carousel.move_left()
                    self.play_click_sound()
                else:
                    self.current_focus_area = "HEADER"
                    self._header_focus = 0
                    self._update_header_focus()
                    self._update_zone_ui("HEADER")
                    self.play_click_sound()
            elif direction == "DOWN":
                # Bajar en el sidebar vertical
                if self.carousel._current_index < len(self.carousel._items) - 1:
                    self.carousel.move_right()
                    self.play_click_sound()
                # Al final de la lista no hace nada (no cae al grid accidentalmente)
            elif direction == "RIGHT":
                # Derecha = entrar al grid de juegos
                matrix = self.game_grid.get_matrix()
                if matrix:
                    self.current_focus_area = "GRID"
                    self.game_grid.focus_first()
                    self._update_zone_ui("GRID")
                    self.play_click_sound()
            elif direction == "LEFT":
                # Izquierda en sidebar: no hace nada (ya estamos en el borde izq)
                pass

        elif self.current_focus_area == "SEARCH_BAR":
            if direction == "UP":
                self.game_grid.set_search_focused(False)
                self.current_focus_area = "CAROUSEL"
                self._update_zone_ui("CAROUSEL")
                self.play_click_sound()
            elif direction == "DOWN":
                self.game_grid.set_search_focused(False)
                matrix = self.game_grid.get_matrix()
                if matrix:
                    self.current_focus_area = "GRID"
                    self.game_grid.focus_first()
                    self._update_zone_ui("GRID")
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
                    # Subir desde fila 0 → volver al carousel (más intuitivo)
                    old = self.game_grid.get_current_card()
                    if old: old.set_selected(False)
                    self.current_focus_area = "CAROUSEL"
                    self._update_zone_ui("CAROUSEL")
                    self.play_click_sound(); return
            elif direction == "DOWN":
                if r+1 < len(matrix):
                    r += 1; c = min(c, len(matrix[r])-1); moved = True
            elif direction == "RIGHT":
                if c+1 < len(matrix[r]): c += 1; moved = True
                elif r+1 < len(matrix):  r += 1; c = 0; moved = True
            elif direction == "LEFT":
                if c > 0:
                    c -= 1; moved = True
                elif r > 0:
                    r -= 1; c = len(matrix[r])-1; moved = True
                else:
                    # Borde izquierdo de la primera tarjeta → volver al carousel
                    old = self.game_grid.get_current_card()
                    if old: old.set_selected(False)
                    self.current_focus_area = "CAROUSEL"
                    self._update_zone_ui("CAROUSEL")
                    self.play_click_sound(); return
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
            elif self.current_focus_area == "SEARCH_BAR":
                # Confirmar = abrir teclado virtual
                self.game_grid.open_keyboard()
            elif self.current_focus_area == "CAROUSEL":
                matrix = self.game_grid.get_matrix()
                if matrix:
                    self.current_focus_area = "GRID"
                    self.game_grid.focus_first()
                    self._update_zone_ui("GRID")
                    self.play_click_sound()
            elif self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card:
                    self._launch_game(card.rom_path)
        elif button == "BACK":
            if self.current_focus_area == "SEARCH_BAR":
                self.game_grid.set_search_focused(False)
                self.current_focus_area = "CAROUSEL"
                self._update_zone_ui("CAROUSEL")
                self.play_click_sound()
            elif self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card: card.set_selected(False)
                self.current_focus_area = "CAROUSEL"
                self._update_zone_ui("CAROUSEL")
                self._stop_video(); self.play_click_sound()
        elif button == "FAVORITE": self._toggle_favorite_current()
        elif button == "SEARCH":
            # □ abre el teclado en el grid; si ya está abierto lo cierra
            kb = getattr(self.game_grid, "_kb", None)
            if kb and kb.isVisible():
                kb.close_kb()
            elif self.current_focus_area in ("GRID", "CAROUSEL"):
                self.current_focus_area = "GRID"
                self.game_grid.open_keyboard()
        elif button == "PREV_SYSTEM":

            if self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card: card.set_selected(False)
            if self.current_focus_area == "SEARCH_BAR":
                self.game_grid.set_search_focused(False)
            self.carousel.move_left()
            self.current_focus_area = "CAROUSEL"
            self._update_zone_ui("CAROUSEL")
            self._stop_video()
            self.play_click_sound()
        elif button == "NEXT_SYSTEM":

            if self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card: card.set_selected(False)
            if self.current_focus_area == "SEARCH_BAR":
                self.game_grid.set_search_focused(False)
            self.carousel.move_right()
            self.current_focus_area = "CAROUSEL"
            self._update_zone_ui("CAROUSEL")
            self._stop_video()
            self.play_click_sound()
        elif button == "KILL_GAME": self._kill_current_game()
        elif button == "MENU":
            # START/OPTIONS: abrir/cerrar menu de pausa
            # No abrir si hay un juego corriendo (Manor Arcade minimizado)
            _game_running = (
                hasattr(self, "monitor") and self.monitor is not None
                and self.monitor.process is not None
                and self.monitor.process.poll() is None
            )
            if self._pause_menu and self._pause_menu.isVisible():
                self._pause_menu.hide_menu()
                if self._current_video_path and hasattr(self, "cover_video"):
                    self.cover_video.show()
            elif not _game_running:
                self._open_pause_menu()
        elif button == "BACK" and self._exit_dialog and self._exit_dialog.isVisible():
            self._exit_dialog._cancel()

    def play_click_sound(self):
        if self._sfx_player.source().isValid():
            self._sfx_player.stop(); self._sfx_player.play()

    def keyPressEvent(self, event):
        k = event.key()
        if k == Qt.Key.Key_F5:
            self._refresh_game_list(); return
        if k == Qt.Key.Key_Escape:
            if self._pause_menu and self._pause_menu.isVisible():
                self._pause_menu.hide_menu()
            elif self.settings_overlay.isVisible():
                self._close_settings()
            elif self.console_settings_overlay.isVisible():
                self._close_console_settings()
            elif self.scraper_overlay.isVisible():
                self._close_scraper()
            elif (self._game_settings_dialog and
                  self._game_settings_dialog.isVisible()):
                self._game_settings_dialog.hide_dialog()
            elif (self._exit_dialog and self._exit_dialog.isVisible()):
                pass  # el diálogo de salida maneja su propio Escape
            elif self.current_focus_area == "GRID":
                card = self.game_grid.get_current_card()
                if card:
                    card.set_selected(False)
                self.current_focus_area = "CAROUSEL"
                self._update_zone_ui("CAROUSEL")
            else:
                self._request_exit()
        elif k == Qt.Key.Key_F: self._toggle_favorite_current()
        elif k == Qt.Key.Key_Tab: self._open_scraper()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self._stop_video()
        self._restore_taskbar()
        self.gamepad_thread.stop(); self.gamepad_thread.wait()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Fuente global con fallbacks para emoji y símbolos Unicode
    from PyQt6.QtGui import QFont, QIcon
    _base_font = QFont()
    _base_font.setFamilies(["Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol",
                            "Apple Color Emoji", "Noto Color Emoji", "sans-serif"])
    _base_font.setPointSize(10)
    app.setFont(_base_font)

    # Icono de barra de tareas y título de ventana
    _icon_path = _res("assets/logos/icon.ico")
    if os.path.exists(_icon_path):
        app.setWindowIcon(QIcon(_icon_path))

    # ── Verificación de licencia ───────────────────────────────────────────────
    from license_dialog import LicenseDialog
    import license_manager

    _window_ref = [None]
    _launched   = [False]

    def _launch_main():
        if _launched[0]:
            return
        _launched[0] = True
        w = ManorArcade()
        w.setWindowIcon(app.windowIcon())
        w.show()
        _window_ref[0] = w

    _ok, _status = license_manager.validate()
    if _ok:
        _launch_main()
    else:
        _lic_dlg = LicenseDialog()
        _lic_dlg.accepted.connect(lambda: (_lic_dlg.hide(), _launch_main()))
        _lic_dlg.rejected.connect(app.quit)

        if _status == "no_license":
            _lic_dlg.showFullScreen()
        else:
            # Hay clave guardada pero falló — mostrar con mensaje de error
            _lic_dlg.validate_existing()

    sys.exit(app.exec())