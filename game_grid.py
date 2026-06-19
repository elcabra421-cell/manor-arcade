from virtual_keyboard import VirtualKeyboard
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
    Qt, pyqtSignal, QTimer, QThread, pyqtSlot,
    QPropertyAnimation, QEasingCurve
)
from game_card import GameCard
from scraper import get_game_metadata


COLUMNS = 5   # más columnas para vista de cuadrícula


class GameGrid(QWidget):
    """
    Grid de juegos con:
    - Barra de búsqueda
    - Carga en lotes (no bloquea la UI)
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
        self.search_box.setFixedHeight(34)
        self.search_box.setMaximumWidth(300)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background: rgba(255,255,255,0.06);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 17px;
                color: white;
                font-size: 13px;
                padding: 0 14px 0 14px;
            }
            QLineEdit:focus {
                border-color: rgba(212,175,55,0.5);
                background: rgba(255,255,255,0.09);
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
        self.search_box.textChanged.connect(
            lambda t: self.clear_btn.setVisible(bool(t)))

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

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background: transparent;")
        self.grid = QGridLayout(self.cards_container)
        self.grid.setSpacing(14)
        self.grid.setContentsMargins(0, 0, 8, 8)
        self.scroll.setWidget(self.cards_container)
        root.addWidget(self.scroll, stretch=1)

        # ── Estado vacío ──────────────────────────────────────────────────────
        empty_container = QWidget()
        empty_container.setStyleSheet("background: transparent;")
        empty_lay = QVBoxLayout(empty_container)
        empty_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_lay.setSpacing(8)

        self._empty_icon = QLabel("🎮")
        self._empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_icon.setStyleSheet("font-size: 48px; background: transparent;")

        self.loading_lbl = QLabel("Cargando juegos...")
        self.loading_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loading_lbl.setStyleSheet(
            "color: rgba(255,255,255,0.45); font-size: 15px; "
            "font-weight: 600; background: transparent;")

        self._empty_hint = QLabel("")
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_hint.setStyleSheet(
            "color: rgba(255,255,255,0.22); font-size: 12px; background: transparent;")

        empty_lay.addWidget(self._empty_icon)
        empty_lay.addWidget(self.loading_lbl)
        empty_lay.addWidget(self._empty_hint)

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

    # ── API pública ───────────────────────────────────────────────────────────

    def load_games(self, games: list[dict], system_folder: str,
                   system_display: str):
        self._all_games     = games
        self._system_folder = system_folder
        self._system_display = system_display
        self.search_box.blockSignals(True)
        self.search_box.clear()
        self.search_box.blockSignals(False)
        self._current_row = 0
        self._current_col = 0
        self.system_badge.setText(system_display.upper())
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

        self._populate()

    # ── Población en lotes ────────────────────────────────────────────────────

    def _populate(self):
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
                    f'No se encontraron juegos para "{self.search_box.text().strip()}"')
            else:
                self._empty_icon.setText("📂")
                self.loading_lbl.setText("No hay juegos en este sistema")
                self._empty_hint.setText("Agrega ROMs en la carpeta correspondiente")
            self._empty_container.show()
            return

        self._empty_container.hide()
        self._batch_index = 0
        self._batch_size  = 30   # Primeros 30 rápido
        self._render_batch()

    def _render_batch(self):
        games  = self._filtered
        start  = self._batch_index
        end    = min(start + self._batch_size, len(games))
        folder = self._system_folder
        is_first_batch = (start == 0)

        for i in range(start, end):
            game  = games[i]
            cover = game.get("cover")

            if not cover:
                # Buscar portada en assets
                for ext in (".jpg", ".png"):
                    p = Path(f"assets/covers/{folder}/{game['title']}{ext}")
                    if p.exists():
                        cover = str(p)
                        break
            if not cover:
                meta = get_game_metadata(game["rom"])
                c = meta.get("cover")
                if c and Path(c).exists():
                    cover = c

            row_idx = i // COLUMNS
            col_idx = i %  COLUMNS

            card = GameCard(game["title"], game["rom"], cover)
            card.cover_path = cover
            card.mouseDoubleClickEvent = (
                lambda e, rom=game["rom"], sys=self._system_display:
                self.game_launched.emit(rom, sys))
            card.mousePressEvent = (
                lambda e, r=row_idx, c=col_idx:
                self.select_card(r, c))

            # Asegurar que la matriz tenga espacio
            while len(self._cards) <= row_idx:
                self._cards.append([])
            self._cards[row_idx].append(card)

            self.grid.addWidget(card, row_idx, col_idx)

            # Animación de entrada en cascada (solo primeras tarjetas visibles)
            if is_first_batch and i < 24:
                self._animate_card_entry(card, i)

        self._batch_index = end

        # Si quedan juegos, cargar el siguiente lote en 50ms
        if end < len(games):
            self._batch_size = 50   # Lotes más grandes después del primero
            QTimer.singleShot(50, self._render_batch)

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