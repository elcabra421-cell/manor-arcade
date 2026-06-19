"""
system_carousel.py — Carrusel de consolas premium.
Tarjetas con gradiente por sistema, logo, contador y glow al seleccionar.
"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QScrollArea, QFrame, QGraphicsDropShadowEffect
)
from PyQt6.QtGui import (
    QPixmap, QPainter, QColor, QLinearGradient, QRadialGradient,
    QBrush, QPainterPath, QPen
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QRectF
from theme_manager import THEME

# ── Paleta por sistema ────────────────────────────────────────────────────────

SYSTEM_ICONS = {
    "favorites": "★",   "recent":    "⏱",
    "ps2":  "PS2",      "ps1":       "PS1",
    "n64":  "N64",      "snes":      "SNES",
    "nes":  "NES",      "gamecube":  "GCN",
    "wii":  "WII",      "psp":       "PSP",
    "gba":  "GBA",      "nds":       "NDS",
    "genesis": "GEN",   "dreamcast": "DC",
}

# (color_primario, color_secundario) para gradiente de fondo de cada tarjeta
SYSTEM_GRADIENTS = {
    "favorites": ("#C49B20", "#7A5F10"),
    "recent":    ("#2E7D32", "#1B5E20"),
    "ps2":       ("#1565C0", "#0D3B80"),
    "ps1":       ("#5C6BC0", "#303F9F"),
    "n64":       ("#B71C1C", "#7F0000"),
    "snes":      ("#6A1B9A", "#4A148C"),
    "nes":       ("#C62828", "#8E0000"),
    "gamecube":  ("#4527A0", "#311B92"),
    "wii":       ("#546E7A", "#37474F"),
    "psp":       ("#00838F", "#004D40"),
    "gba":       ("#7B1FA2", "#4A0072"),
    "nds":       ("#E65100", "#BF360C"),
    "genesis":   ("#1565C0", "#0A237E"),
    "dreamcast": ("#E65100", "#BF360C"),
}

SYSTEM_ACCENT = {k: v[0] for k, v in SYSTEM_GRADIENTS.items()}


class SystemCard(QFrame):
    """Tarjeta individual con gradiente por consola y efecto glow al seleccionar."""

    def __init__(self, display_name: str, folder: str, count: int, logo_path: str):
        super().__init__()
        self.display_name = display_name
        self.folder       = folder
        self.game_count   = count
        self._selected    = False
        self._logo_pixmap: QPixmap | None = None

        self.setFixedSize(158, 148)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("background: transparent;")

        # Logo
        if Path(logo_path).exists():
            px = QPixmap(logo_path)
            if not px.isNull():
                self._logo_pixmap = px.scaled(
                    120, 52,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )

        # Sombra (se activa al seleccionar)
        self._shadow = QGraphicsDropShadowEffect()
        self._shadow.setBlurRadius(0)
        self._shadow.setColor(QColor(0, 0, 0, 0))
        self._shadow.setOffset(0, 0)
        self.setGraphicsEffect(self._shadow)

        self._build_labels()

    def _build_labels(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 14, 10, 10)
        lay.setSpacing(5)

        self._icon_lbl = QLabel()
        self._icon_lbl.setFixedHeight(54)
        self._icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_lbl.setStyleSheet("background: transparent;")
        self._refresh_icon(False)

        self._name_lbl = QLabel(self.display_name.upper())
        self._name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._count_lbl = QLabel(self._count_str(self.game_count))
        self._count_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lay.addWidget(self._icon_lbl)
        lay.addWidget(self._name_lbl)
        lay.addWidget(self._count_lbl)

        self._refresh_labels(False)

    def _count_str(self, n: int) -> str:
        return f"{n} juego{'s' if n != 1 else ''}"

    def _refresh_icon(self, active: bool):
        if self._logo_pixmap:
            self._icon_lbl.setPixmap(self._logo_pixmap)
        else:
            icon  = SYSTEM_ICONS.get(self.folder, self.folder[:3].upper())
            color = SYSTEM_ACCENT.get(self.folder, "#8B949E")
            alpha = "ff" if active else "bb"
            self._icon_lbl.setText(icon)
            self._icon_lbl.setStyleSheet(
                f"color: #{color.lstrip('#')}{alpha[0] if active else ''};"
                f" font-size: 22px; font-weight: 900;"
                f" background: transparent; letter-spacing: 1.5px;"
            )
            if active:
                self._icon_lbl.setStyleSheet(
                    f"color: #FFFFFF; font-size: 22px; font-weight: 900;"
                    f" background: transparent; letter-spacing: 1.5px;"
                )
            else:
                self._icon_lbl.setStyleSheet(
                    f"color: {color}CC; font-size: 19px; font-weight: 900;"
                    f" background: transparent; letter-spacing: 1.5px;"
                )

    def _refresh_labels(self, active: bool):
        if active:
            self._name_lbl.setStyleSheet(
                "color: #FFFFFF; font-size: 9px; font-weight: 800;"
                " letter-spacing: 1.5px; background: transparent;"
            )
            self._count_lbl.setStyleSheet(
                "color: rgba(255,255,255,0.75); font-size: 10px;"
                " font-weight: 600; background: transparent;"
            )
        else:
            self._name_lbl.setStyleSheet(
                "color: rgba(255,255,255,0.50); font-size: 8px; font-weight: 700;"
                " letter-spacing: 1px; background: transparent;"
            )
            self._count_lbl.setStyleSheet(
                "color: rgba(255,255,255,0.28); font-size: 9px; background: transparent;"
            )

    def update_count(self, count: int):
        self.game_count = count
        self._count_lbl.setText(self._count_str(count))

    def set_selected(self, active: bool):
        self._selected = active
        self._refresh_icon(active)
        self._refresh_labels(active)
        # Sombra coloreada al seleccionar
        if active:
            color_hex = SYSTEM_ACCENT.get(self.folder, THEME["accent"])
            glow = QColor(color_hex)
            glow.setAlpha(160)
            self._shadow.setColor(glow)
            self._shadow.setBlurRadius(28)
            self._shadow.setOffset(0, 6)
        else:
            self._shadow.setBlurRadius(0)
            self._shadow.setColor(QColor(0, 0, 0, 0))
            self._shadow.setOffset(0, 0)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        r   = self.rect()
        rx  = 12.0
        c1h, c2h = SYSTEM_GRADIENTS.get(self.folder, ("#1A2030", "#0D1420"))

        # ── Fondo con gradiente diagonal ──────────────────────────────────
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(r), rx, rx)
        p.setClipPath(clip)

        grad = QLinearGradient(0, 0, r.width(), r.height())
        if self._selected:
            c1 = QColor(c1h); c1.setAlpha(220)
            c2 = QColor(c2h); c2.setAlpha(240)
        else:
            c1 = QColor(c1h); c1.setAlpha(60)
            c2 = QColor(c2h); c2.setAlpha(90)
        grad.setColorAt(0.0, c1)
        grad.setColorAt(1.0, c2)
        p.fillRect(r, QBrush(grad))

        # Capa oscura base para que el texto sea legible
        dark = QColor(0, 0, 0, 100 if self._selected else 155)
        p.fillRect(r, QBrush(dark))

        # Brillo esquina superior (shimmer)
        if self._selected:
            shimmer = QRadialGradient(r.width() * 0.5, 0, r.width() * 0.7)
            sh_c = QColor(255, 255, 255, 30)
            sh_e = QColor(255, 255, 255, 0)
            shimmer.setColorAt(0.0, sh_c)
            shimmer.setColorAt(1.0, sh_e)
            p.fillRect(r, QBrush(shimmer))

        p.setClipping(False)

        # ── Borde ─────────────────────────────────────────────────────────
        border_path = QPainterPath()
        border_path.addRoundedRect(QRectF(r.adjusted(0, 0, -1, -1)), rx, rx)
        if self._selected:
            accent = QColor(SYSTEM_ACCENT.get(self.folder, THEME["accent"]))
            accent.setAlpha(220)
            pen = QPen(accent); pen.setWidth(2)
        else:
            pen = QPen(QColor(255, 255, 255, 18)); pen.setWidth(1)
        p.setPen(pen)
        p.drawPath(border_path)

        p.end()
        super().paintEvent(event)


# ─────────────────────────────────────────────────────────────────────────────

class SystemCarousel(QWidget):
    system_changed = pyqtSignal(str)

    SYSTEMS = [
        ("Favoritos",        "favorites",  "assets/system_logos/favorites.png"),
        ("Recientes",        "recent",     "assets/system_logos/recent.png"),
        ("PlayStation 2",    "ps2",        "assets/system_logos/ps2.png"),
        ("PlayStation",      "ps1",        "assets/system_logos/ps1.png"),
        ("Nintendo 64",      "n64",        "assets/system_logos/n64.png"),
        ("Super Nintendo",   "snes",       "assets/system_logos/snes.png"),
        ("Nintendo",         "nes",        "assets/system_logos/nes.png"),
        ("GameCube",         "gamecube",   "assets/system_logos/gamecube.png"),
        ("Wii",              "wii",        "assets/system_logos/wii.png"),
        ("PSP",              "psp",        "assets/system_logos/psp.png"),
        ("Game Boy Advance", "gba",        "assets/system_logos/gba.png"),
        ("Nintendo DS",      "nds",        "assets/system_logos/nds.png"),
        ("Sega Genesis",     "genesis",    "assets/system_logos/genesis.png"),
        ("Dreamcast",        "dreamcast",  "assets/system_logos/dreamcast.png"),
    ]

    def __init__(self, game_counts=None, active_folders=None):
        super().__init__()
        self.setFixedHeight(178)
        self.setStyleSheet("background: transparent;")
        self._current_index = 0
        self._cards: list[SystemCard] = []
        self._active_folders = active_folders or []
        self._build(game_counts or {})

    def _build(self, counts: dict):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 8, 0, 4)
        outer.setSpacing(4)

        self._scroll = QScrollArea()
        self._scroll.setFixedHeight(158)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollArea > QWidget > QWidget { background: transparent; }
        """)

        row = QWidget()
        row.setStyleSheet("background: transparent;")
        row_lay = QHBoxLayout(row)
        row_lay.setContentsMargins(28, 0, 28, 4)
        row_lay.setSpacing(10)

        always_show = {"favorites", "recent"}
        for display_name, folder, logo in self.SYSTEMS:
            if folder not in always_show and self._active_folders and folder not in self._active_folders:
                continue
            card = SystemCard(display_name, folder, counts.get(folder, 0), logo)
            card.mousePressEvent = lambda e, n=display_name: self._click_select(n)
            self._cards.append(card)
            row_lay.addWidget(card)

        row_lay.addStretch()
        self._scroll.setWidget(row)
        outer.addWidget(self._scroll)

        # Dots indicadores
        dots_w = QWidget(); dots_w.setStyleSheet("background: transparent;")
        dots_lay = QHBoxLayout(dots_w)
        dots_lay.setContentsMargins(0, 0, 0, 0); dots_lay.setSpacing(4)
        dots_lay.addStretch()
        self._dots: list[QLabel] = []
        for i in range(len(self._cards)):
            d = QLabel(); d.setFixedSize(6, 6)
            self._dots.append(d); dots_lay.addWidget(d)
        dots_lay.addStretch()
        outer.addWidget(dots_w)

        start = min(2, len(self._cards) - 1) if len(self._cards) > 2 else 0
        self._current_index = start
        self._select(self._current_index, emit=False)

    def _update_dots(self, index: int):
        for i, d in enumerate(self._dots):
            if i == index:
                d.setFixedWidth(16)
                d.setStyleSheet(f"background: {THEME['accent']}; border-radius: 3px;")
            else:
                d.setFixedWidth(6)
                d.setStyleSheet(f"background: {THEME['border_card']}; border-radius: 3px;")

    def move_left(self):
        if self._current_index > 0:
            self._select(self._current_index - 1)

    def move_right(self):
        if self._current_index < len(self._cards) - 1:
            self._select(self._current_index + 1)

    def current_system(self) -> str:
        return self._cards[self._current_index].display_name

    def current_folder(self) -> str:
        return self._cards[self._current_index].folder

    def set_game_count(self, folder: str, count: int):
        for card in self._cards:
            if card.folder == folder:
                card.update_count(count)
                break

    def _click_select(self, display_name: str):
        idx = next((i for i, c in enumerate(self._cards)
                    if c.display_name == display_name), None)
        if idx is not None and idx != self._current_index:
            self._select(idx)

    def _select(self, index: int, emit: bool = True):
        self._cards[self._current_index].set_selected(False)
        self._current_index = index
        self._cards[index].set_selected(True)
        self._update_dots(index)
        QTimer.singleShot(0, lambda: self._center_card(index))
        if emit:
            self.system_changed.emit(self._cards[index].display_name)

    def _center_card(self, index: int):
        card = self._cards[index]
        sb   = self._scroll.horizontalScrollBar()
        cx   = card.x() + card.width() // 2
        vw   = self._scroll.viewport().width()
        sb.setValue(cx - vw // 2)
