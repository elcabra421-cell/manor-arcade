"""
game_grid.py
Grid virtual de juegos con carga lazy y búsqueda/filtro.
Solo renderiza las tarjetas visibles — maneja 1000+ juegos sin lag.
"""
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QScrollArea, QLineEdit, QPushButton, QLabel, QSizePolicy,
    QGraphicsOpacityEffect
)
from PyQt6.QtCore import (
    Qt, pyqtSignal, QTimer, pyqtSlot,
    QPropertyAnimation, QEasingCurve
)
from PyQt6.QtGui import QPixmap
from game_card import GameCard
from image_loader import ImageLoader, get_cached
from virtual_keyboard import VirtualKeyboard


COLUMNS = 5   # más columnas para vista de cuadrícula

# Singleton del loader — compartido por todos los GameGrid
_image_loader: ImageLoader | None = None

def _get_loader() -> ImageLoader:
    global _image_loader
    if _image_loader is None:
        _image_loader = ImageLoader()
        _image_loader.start()
    return _image_loader


class GameGrid(QWidget):
    """
    Grid de juegos con:
    - Barra de búsqueda
    - Carga lazy de portadas en background (no bloquea la UI)
    - Navegación con mando
    """
    game_selected   = pyqtSignal(object, str)   # card, system_display
    game_launched   = pyqtSignal(str, str)       # rom_path, system_display

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._all_games: list[dict] = []
        self._filtered:  list[dict] = []
        self._system_display = ""
        self._system_folder  = ""
        self._cards: list[list[GameCard]] = []
        self._current_row = 0
        self._current_col = 0
        self._load_timer  = QTimer()
        self._load_timer.setSingleShot(True)
        self._load_timer.timeout.connect(self._do_filter)
        # Mapeo rom_path → GameCard para recibir imágenes del loader
        self._pending_covers: dict[str, GameCard] = {}
        # Metadatos de portadas pre-cargados (evita leer JSON por cada juego)
        self._metadata_cache: dict = {}
        # Buffer de imágenes listas: las procesamos de a 15 por tick
        # para no saturar el event loop y bloquear animaciones/menús
        self._image_buffer: list[tuple[str, object]] = []
        self._img_timer = QTimer()
        self._img_timer.setInterval(16)   # ~60 fps
        self._img_timer.timeout.connect(self._flush_image_buffer)
        loader = _get_loader()
        loader.image_ready.connect(self._buffer_image)
        self._build_ui()
        self._kb = VirtualKeyboard(self)
        self._kb.text_entered.connect(self._on_kb_text)
        self._kb.text_changed.connect(self._on_kb_text)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # ── Barra superior: badge sistema + búsqueda ──────────────────────────
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(10)

        self.system_badge = QLabel()
        self.system_badge.setStyleSheet("""
            color: #D4AF37; font-size: 11px; font-weight: 700;
            letter-spacing: 3px; padding: 4px 14px;
            background: rgba(212,175,55,0.1);
            border: 1px solid rgba(212,175,55,0.25);
            border-radius: 20px;
        """)

        self.count_label = QLabel()
        self.count_label.setStyleSheet(
            "color: rgba(255,255,255,0.2); font-size: 12px; background: transparent;")

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("🔍  Buscar juego...")
        self.search_box.setFixedHeight(40)
        self.search_box.setMaximumWidth(380)
        self.search_box.setMinimumWidth(220)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background: rgba(255,255,255,0.07);
                border: 1.5px solid rgba(212,175,55,0.28);
                border-radius: 20px;
                color: white;
                font-size: 14px;
                font-weight: 500;
                padding: 0 16px 0 16px;
            }
            QLineEdit:focus {
                border: 2px solid rgba(212,175,55,0.75);
                background: rgba(212,175,55,0.07);
            }
        """)
        self.search_box.textChanged.connect(self._on_search_changed)

        _orig_mouse_press = QLineEdit.mousePressEvent
        def _search_click(e):
            _orig_mouse_press(self.search_box, e)  # foco normal -> teclado físico funciona
            self._open_kb()                         # además abre teclado en pantalla
        self.search_box.mousePressEvent = _search_click

        self.clear_btn = QPushButton("✕")
        self.clear_btn.setFixedSize(28, 28)
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.08);
                border: none; border-radius: 14px;
                color: rgba(255,255,255,0.4); font-size: 13px;
            }
            QPushButton:hover { background: rgba(255,255,255,0.15); color: white; }
        """)
        self.clear_btn.clicked.connect(lambda: self.search_box.clear())
        self.clear_btn.hide()
        self._clear_toggle = lambda t: self.clear_btn.setVisible(bool(t))
        self.search_box.textChanged.connect(self._clear_toggle)

        top_bar.addWidget(self.system_badge)
        top_bar.addWidget(self.count_label)
        top_bar.addStretch()
        top_bar.addWidget(self.search_box)
        top_bar.addWidget(self.clear_btn)
        root.addLayout(top_bar)

        # ── Grid con scroll ───────────────────────────────────────────────────
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("background: transparent; border: none;")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # El viewport de QScrollArea tiene fondo blanco por defecto —
        # sin esto, tarjetas con background:transparent muestran blanco.
        self.scroll.viewport().setStyleSheet("background: transparent;")
        self.scroll.viewport().setAutoFillBackground(False)

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background: transparent;")
        self.cards_container.setAutoFillBackground(False)
        self.grid = QGridLayout(self.cards_container)
        self.grid.setSpacing(16)
        self.grid.setContentsMargins(2, 2, 10, 10)
        self.scroll.setWidget(self.cards_container)
        root.addWidget(self.scroll, stretch=1)

        # ── Estado vacío ──────────────────────────────────────────────────────
        from theme_manager import THEME as _T
        empty_container = QWidget()
        empty_container.setStyleSheet("background: transparent;")
        empty_lay = QVBoxLayout(empty_container)
        empty_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_lay.setSpacing(12)

        self._empty_icon = QLabel("📂")
        self._empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_icon.setStyleSheet("font-size: 56px; background: transparent;")

        self.loading_lbl = QLabel("No hay juegos aquí todavía")
        self.loading_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_lbl.setStyleSheet(
            "color: rgba(255,255,255,0.55); font-size: 16px; "
            "font-weight: 700; background: transparent;")

        self._empty_hint = QLabel("")
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_hint.setWordWrap(True)
        self._empty_hint.setMaximumWidth(360)
        self._empty_hint.setStyleSheet(
            "color: rgba(255,255,255,0.28); font-size: 12px; "
            "line-height: 1.6; background: transparent;")

        self._btn_open_folder = QPushButton("📂  Abrir carpeta de juegos")
        self._btn_open_folder.setFixedSize(240, 42)
        self._btn_open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_open_folder.setStyleSheet(f"""
            QPushButton {{
                background: {_T['accent_dim']};
                border: 1px solid {_T['accent']};
                border-radius: 21px;
                color: {_T['accent']};
                font-size: 13px; font-weight: 700;
            }}
            QPushButton:hover {{
                background: {_T['accent']};
                color: #000;
            }}
        """)
        self._btn_open_folder.clicked.connect(self._open_rom_folder)
        self._btn_open_folder.hide()

        empty_lay.addWidget(self._empty_icon)
        empty_lay.addWidget(self.loading_lbl)
        empty_lay.addWidget(self._empty_hint)
        empty_lay.addSpacing(8)
        empty_lay.addWidget(self._btn_open_folder, alignment=Qt.AlignmentFlag.AlignCenter)

        self._empty_container = empty_container
        self._empty_container.hide()
        root.addWidget(self._empty_container)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_kb"):
            self._kb.setGeometry(0, 0, self.width(), self.height())

    def _open_kb(self):
        self._kb.setGeometry(0, 0, self.width(), self.height())
        self._kb.open(self.search_box.text(), "Buscar juego...")
        # Mantener sincronizado el display del teclado con lo que el usuario
        # escriba directamente con el teclado físico mientras está abierto
        try:
            self.search_box.textChanged.disconnect(self._sync_kb_display)
        except TypeError:
            pass
        self.search_box.textChanged.connect(self._sync_kb_display)

    def _sync_kb_display(self, text: str):
        if hasattr(self, "_kb") and self._kb.isVisible():
            self._kb._text = text
            self._kb.display.setText(text)

    def _on_kb_text(self, text: str):
        self.search_box.blockSignals(True)
        self.search_box.setText(text)
        self.search_box.blockSignals(False)
        self._do_filter()  # aplicar filtro manualmente ya que bloqueamos la señal

    def open_keyboard(self):
        """Llamado desde main cuando se presiona un botón del mando en la búsqueda."""
        self._open_kb()

    def _open_rom_folder(self):
        """Abre la carpeta de ROMs del sistema actual en el Explorador de Windows."""
        import subprocess
        folder = Path("roms") / self._system_folder
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.Popen(["explorer", str(folder.absolute())])

    def set_search_focused(self, focused: bool):
        """Resalta visualmente la barra de búsqueda cuando el mando la selecciona."""
        from theme_manager import THEME
        if focused:
            self.search_box.setStyleSheet(f"""
                QLineEdit {{
                    background: {THEME['accent_dim']};
                    border: 2px solid {THEME['accent']};
                    border-radius: 20px;
                    color: white;
                    font-size: 14px;
                    font-weight: 500;
                    padding: 0 16px;
                }}
            """)
        else:
            self.search_box.setStyleSheet("""
                QLineEdit {
                    background: rgba(255,255,255,0.07);
                    border: 1.5px solid rgba(212,175,55,0.28);
                    border-radius: 20px;
                    color: white;
                    font-size: 14px;
                    font-weight: 500;
                    padding: 0 16px;
                }
                QLineEdit:focus {
                    border: 2px solid rgba(212,175,55,0.75);
                    background: rgba(212,175,55,0.07);
                }
            """)

    # ── API pública ───────────────────────────────────────────────────────────

    def load_games(self, games: list[dict], system_folder: str,
                   system_display: str):
        # Cancelar portadas pendientes de la consola anterior
        _get_loader().cancel_all()
        self._pending_covers.clear()
        self._all_games     = games
        self._system_folder = system_folder
        self._system_display = system_display
        self.search_box.blockSignals(True)
        self.search_box.clear()
        self.search_box.blockSignals(False)
        self._current_row = 0
        self._current_col = 0
        self.system_badge.setText(system_display.upper())
        # Pre-cargar metadatos una sola vez para esta consola
        try:
            from scraper import load_metadata
            self._metadata_cache = load_metadata()
        except Exception:
            self._metadata_cache = {}
        self._do_filter()

    def get_matrix(self) -> list[list[GameCard]]:
        return self._cards

    def get_current_card(self) -> GameCard | None:
        if self._cards and self._current_row < len(self._cards):
            row = self._cards[self._current_row]
            if self._current_col < len(row):
                return row[self._current_col]
        return None

    def select_card(self, row: int, col: int):
        card = self.get_current_card()
        if card:
            if hasattr(card, "desmarcar"):
                card.desmarcar()
            elif hasattr(card, "set_selected"):
                card.set_selected(False)
        self._current_row = row
        self._current_col = col
        new = self.get_current_card()
        if new:
            if hasattr(new, "marcar_como_seleccionado"):
                new.marcar_como_seleccionado()
            elif hasattr(new, "set_selected"):
                new.set_selected(True)
            self.scroll.ensureWidgetVisible(new)
            self.game_selected.emit(new, self._system_display)

    def focus_first(self):
        if self._cards and self._cards[0]:
            self.select_card(0, 0)

    # ── Búsqueda ──────────────────────────────────────────────────────────────

    def hide_search(self):
        """Oculta la barra superior completa cuando el header tiene búsqueda propia."""
        self.search_box.textChanged.disconnect(self._clear_toggle)
        self.search_box.hide()
        self.clear_btn.hide()
        self.system_badge.hide()
        self.count_label.hide()

    def set_filter(self, text: str):
        """API para búsqueda externa (e.g. barra del header)."""
        self.search_box.setText(text)

    def _on_search_changed(self, text: str):
        self._load_timer.stop()
        self._load_timer.start(200)   # debounce 200ms

    def _do_filter(self):
        query = self.search_box.text().strip().lower()
        if query:
            self._filtered = [
                g for g in self._all_games
                if query in g["title"].lower()
            ]
        else:
            self._filtered = self._all_games

        n = len(self._filtered)
        total = len(self._all_games)
        if query:
            self.count_label.setText(f"{n} resultado{'s' if n!=1 else ''} de {total}")
        else:
            self.count_label.setText(f"{total} juego{'s' if total!=1 else ''}")

        # Notificar al teclado virtual para mostrar contador en vivo
        if hasattr(self, "_kb") and self._kb.isVisible():
            self._kb.set_result_count(n if query else -1)

        self._populate()

    # ── Población en lotes ────────────────────────────────────────────────────

    def _populate(self):
        # Cancelar portadas pendientes del filtro/sistema anterior
        _get_loader().cancel_all()
        self._pending_covers.clear()
        self._image_buffer.clear()
        self._img_timer.stop()

        # Limpiar grid actual
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._cards = []
        self._current_row = 0
        self._current_col = 0

        if not self._filtered:
            if self.search_box.text():
                self._empty_icon.setText("🔍")
                self.loading_lbl.setText("Sin resultados")
                self._empty_hint.setText(
                    f'No se encontró ningún juego para\n"{self.search_box.text().strip()}"')
                self._btn_open_folder.hide()
            else:
                self._empty_icon.setText("📂")
                self.loading_lbl.setText("No hay juegos aquí todavía")
                folder_path = str((Path("roms") / self._system_folder).absolute())
                self._empty_hint.setText(
                    f"Copia tus juegos en:\n{folder_path}")
                self._btn_open_folder.show()
            self._empty_container.show()
            return

        self._empty_container.hide()
        self._batch_index = 0
        self._batch_size  = 30   # Primeros 30 rápido
        self._render_batch()

    def _resolve_cover(self, game: dict) -> str | None:
        """Encuentra la ruta de portada sin cargar la imagen (operación rápida)."""
        folder = self._system_folder
        cover = game.get("cover")
        if cover:
            return cover
        title = game["title"]
        for ext in (".jpg", ".png"):
            p = Path(f"assets/covers/{folder}/{title}{ext}")
            if p.exists():
                return str(p)
        meta_entry = self._metadata_cache.get(game["rom"], {})
        c = meta_entry.get("cover")
        if c and Path(c).exists():
            return c
        return None

    def _render_batch(self):
        games  = self._filtered
        start  = self._batch_index
        end    = min(start + self._batch_size, len(games))
        is_first_batch = (start == 0)
        loader = _get_loader()

        for i in range(start, end):
            game    = games[i]
            row_idx = i // COLUMNS
            col_idx = i %  COLUMNS

            # Crear tarjeta SIN cargar imagen — instantáneo
            card = GameCard(game["title"], game["rom"], system=self._system_folder)
            card.cover_path = None
            card.mouseDoubleClickEvent = (
                lambda e, rom=game["rom"], sys=self._system_display:
                self.game_launched.emit(rom, sys))
            card.mousePressEvent = (
                lambda e, r=row_idx, c=col_idx:
                self.select_card(r, c))

            while len(self._cards) <= row_idx:
                self._cards.append([])
            self._cards[row_idx].append(card)
            self.grid.addWidget(card, row_idx, col_idx)

            if is_first_batch and i < 24:
                self._animate_card_entry(card, i)

            # Resolver la ruta de portada (solo stat/dict, rápido)
            cover = self._resolve_cover(game)
            if cover:
                card.cover_path = cover
                cached_img = get_cached(cover)
                if cached_img is not None:
                    # Cache hit: crear QPixmap en main thread, sin bloquear
                    card.set_pixmap(QPixmap.fromImage(cached_img))
                else:
                    # Cache miss: delegar carga al background thread
                    self._pending_covers[game["rom"]] = card
                    loader.enqueue(game["rom"], cover)

        self._batch_index = end

        if end < len(games):
            self._batch_size = 50
            QTimer.singleShot(50, self._render_batch)

    @pyqtSlot(str, object)
    def _buffer_image(self, rom_key: str, img):
        """Acumula imágenes listas; el timer las aplica de a 15 por tick."""
        self._image_buffer.append((rom_key, img))
        if not self._img_timer.isActive():
            self._img_timer.start()

    def _flush_image_buffer(self):
        """Aplica hasta 15 portadas por tick — cede control entre lotes."""
        buf = self._image_buffer
        applied = 0
        while buf and applied < 15:
            rom_key, img = buf.pop(0)
            applied += 1
            card = self._pending_covers.pop(rom_key, None)
            if card is None:
                continue
            try:
                card.set_pixmap(QPixmap.fromImage(img))
            except RuntimeError:
                pass
        if not buf:
            self._img_timer.stop()

    def _animate_card_entry(self, card, index):
        """Fade-in + desplazamiento sutil en cascada al aparecer cada
        tarjeta, con un pequeño retraso escalonado por posición."""
        effect = QGraphicsOpacityEffect(card)
        effect.setOpacity(0.0)
        card.setGraphicsEffect(effect)

        delay = min(index * 25, 400)  # ms, tope para no demorar demasiado

        def _safe_clear_effect():
            try:
                card.setGraphicsEffect(None)
            except RuntimeError:
                pass

        def _start():
            try:
                anim = QPropertyAnimation(effect, b"opacity")
                anim.setDuration(220)
                anim.setStartValue(0.0)
                anim.setEndValue(1.0)
                anim.setEasingCurve(QEasingCurve.Type.OutCubic)
                anim.finished.connect(_safe_clear_effect)
                anim.start()
                card._entry_anim = anim  # mantener referencia viva
            except RuntimeError:
                # La tarjeta/efecto fue eliminado (cambio de sistema rápido)
                pass

        QTimer.singleShot(delay, _start)