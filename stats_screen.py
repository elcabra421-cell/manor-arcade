"""
stats_screen.py — Pantalla de estadísticas de Manor Arcade.
Diseño oscuro-dorado, consistente con el resto de la UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QFrame, QSizePolicy, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from theme_manager import THEME
import stats_tracker


# ── Componentes internos ───────────────────────────────────────────────────────

class _StatCard(QWidget):
    """Tarjeta pequeña con valor grande + etiqueta debajo."""
    def __init__(self, value: str, label: str, icon: str = "", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            _StatCard {{
                background: rgba(212,175,55,0.07);
                border: 1px solid rgba(212,175,55,0.25);
                border-radius: 14px;
            }}
        """)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(88)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)

        if icon:
            ico = QLabel(icon)
            ico.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            ico.setStyleSheet("font-size:20px; color: rgba(212,175,55,0.7);")
            lay.addWidget(ico)

        self._val_lbl = QLabel(value)
        self._val_lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._val_lbl.setStyleSheet(
            f"font-size:26px; font-weight:700; color:{THEME['accent']}; letter-spacing:1px;"
        )
        lay.addWidget(self._val_lbl)

        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("font-size:11px; color:rgba(255,255,255,0.55); font-weight:500;")
        lay.addWidget(lbl)

    def set_value(self, value: str):
        self._val_lbl.setText(value)


class _Divider(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet("background: rgba(212,175,55,0.18); border:none;")


class _SectionTitle(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(
            f"font-size:13px; font-weight:700; color:{THEME['accent']};"
            "letter-spacing:2px; text-transform:uppercase;"
        )


class _GameRow(QWidget):
    """Fila de un juego en la lista de más jugados."""
    def __init__(self, rank: int, title: str, system: str,
                 total_time: str, play_count: int, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("""
            _GameRow {
                background: rgba(255,255,255,0.03);
                border-radius: 10px;
            }
            _GameRow:hover {
                background: rgba(212,175,55,0.07);
            }
        """)
        self.setFixedHeight(52)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 14, 0)
        lay.setSpacing(12)

        rank_lbl = QLabel(f"#{rank}")
        rank_lbl.setFixedWidth(28)
        rank_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rank_lbl.setStyleSheet(
            f"font-size:13px; font-weight:700; "
            f"color: {'#D4AF37' if rank <= 3 else 'rgba(255,255,255,0.35)'};"
        )
        lay.addWidget(rank_lbl)

        info = QVBoxLayout()
        info.setSpacing(1)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size:13px; font-weight:600; color:rgba(255,255,255,0.88);")
        title_lbl.setMaximumWidth(320)
        sys_lbl = QLabel(system.upper())
        sys_lbl.setStyleSheet("font-size:10px; color:rgba(255,255,255,0.4); font-weight:500;")
        info.addWidget(title_lbl)
        info.addWidget(sys_lbl)
        lay.addLayout(info, stretch=1)

        time_lbl = QLabel(total_time)
        time_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        time_lbl.setStyleSheet(
            f"font-size:14px; font-weight:700; color:{THEME['accent']};"
        )
        lay.addWidget(time_lbl)

        count_lbl = QLabel(f"{play_count}×")
        count_lbl.setFixedWidth(34)
        count_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        count_lbl.setStyleSheet("font-size:11px; color:rgba(255,255,255,0.4);")
        lay.addWidget(count_lbl)


class _SessionRow(QWidget):
    """Fila de una sesión reciente."""
    def __init__(self, title: str, system: str,
                 duration: str, date_str: str, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("""
            _SessionRow {
                background: rgba(255,255,255,0.03);
                border-radius: 10px;
            }
            _SessionRow:hover {
                background: rgba(212,175,55,0.07);
            }
        """)
        self.setFixedHeight(52)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 14, 0)
        lay.setSpacing(12)

        dot = QLabel("●")
        dot.setFixedWidth(16)
        dot.setStyleSheet(f"font-size:8px; color:{THEME['accent']}; opacity:0.7;")
        lay.addWidget(dot)

        info = QVBoxLayout()
        info.setSpacing(1)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size:13px; font-weight:600; color:rgba(255,255,255,0.85);")
        title_lbl.setMaximumWidth(280)
        sys_lbl = QLabel(system.upper())
        sys_lbl.setStyleSheet("font-size:10px; color:rgba(255,255,255,0.38); font-weight:500;")
        info.addWidget(title_lbl)
        info.addWidget(sys_lbl)
        lay.addLayout(info, stretch=1)

        dur_lbl = QLabel(duration)
        dur_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        dur_lbl.setStyleSheet(f"font-size:13px; font-weight:600; color:{THEME['accent']};")
        lay.addWidget(dur_lbl)

        date_lbl = QLabel(date_str)
        date_lbl.setFixedWidth(60)
        date_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        date_lbl.setStyleSheet("font-size:11px; color:rgba(255,255,255,0.38);")
        lay.addWidget(date_lbl)


def _make_scroll(content: QWidget) -> QScrollArea:
    """Scroll area transparente sin borde."""
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setWidget(content)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    sa.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    sa.setStyleSheet("""
        QScrollArea { border:none; background:transparent; }
        QScrollBar:vertical {
            background: rgba(255,255,255,0.04); width:5px; border-radius:2px;
        }
        QScrollBar::handle:vertical {
            background: rgba(212,175,55,0.45); border-radius:2px;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
    """)
    return sa


# ── Pantalla principal ────────────────────────────────────────────────────────

class StatsScreen(QWidget):
    """Pantalla de estadísticas: se embebe en un OverlayPanel."""

    close_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._build_ui()

    # ── Construcción de la UI ─────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 24)
        root.setSpacing(18)

        # ── Cabecera ──────────────────────────────────────────────────────
        header = QHBoxLayout()
        header.setSpacing(12)

        title = QLabel("📊  Estadísticas")
        title.setStyleSheet(
            f"font-size:20px; font-weight:700; color:{THEME['accent']}; letter-spacing:1px;"
        )
        header.addWidget(title)
        header.addStretch()

        back_btn = QPushButton("← Cerrar")
        back_btn.setFixedSize(96, 34)
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(212,175,55,0.12);
                color: {THEME['accent']};
                border: 1px solid rgba(212,175,55,0.35);
                border-radius: 8px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: rgba(212,175,55,0.25);
            }}
            QPushButton:pressed {{
                background: rgba(212,175,55,0.35);
            }}
        """)
        back_btn.clicked.connect(self.close_requested)
        header.addWidget(back_btn)

        root.addLayout(header)
        root.addWidget(_Divider())

        # ── Tarjetas de resumen ───────────────────────────────────────────
        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)

        self._card_time    = _StatCard("—",  "Tiempo total",   "⏱")
        self._card_today   = _StatCard("—",  "Tiempo hoy",     "📅")
        self._card_sessions = _StatCard("—", "Sesiones",       "🕹")
        self._card_games   = _StatCard("—",  "Juegos únicos",  "🎮")
        self._card_console = _StatCard("—",  "Consola favorita","🏆")

        for card in [self._card_time, self._card_today,
                     self._card_sessions, self._card_games, self._card_console]:
            cards_row.addWidget(card)

        root.addLayout(cards_row)

        # ── Listas (dos columnas) ────────────────────────────────────────
        cols = QHBoxLayout()
        cols.setSpacing(20)

        cols.addLayout(self._build_most_played_col(), stretch=1)
        cols.addLayout(self._build_recent_col(), stretch=1)

        root.addLayout(cols, stretch=1)

    def _build_most_played_col(self) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(8)
        col.addWidget(_SectionTitle("🏅  Más jugados"))

        self._most_played_container = QWidget()
        self._most_played_container.setStyleSheet("background:transparent;")
        self._most_played_layout = QVBoxLayout(self._most_played_container)
        self._most_played_layout.setContentsMargins(0, 0, 0, 0)
        self._most_played_layout.setSpacing(4)

        self._empty_most = QLabel("Aún no hay partidas registradas.")
        self._empty_most.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_most.setStyleSheet(
            "font-size:12px; color:rgba(255,255,255,0.35); padding:24px 0;"
        )
        self._most_played_layout.addWidget(self._empty_most)
        self._most_played_layout.addStretch()

        scroll = _make_scroll(self._most_played_container)
        col.addWidget(scroll, stretch=1)
        return col

    def _build_recent_col(self) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(8)
        col.addWidget(_SectionTitle("🕐  Últimas sesiones"))

        self._recent_container = QWidget()
        self._recent_container.setStyleSheet("background:transparent;")
        self._recent_layout = QVBoxLayout(self._recent_container)
        self._recent_layout.setContentsMargins(0, 0, 0, 0)
        self._recent_layout.setSpacing(4)

        self._empty_recent = QLabel("Aún no hay sesiones registradas.")
        self._empty_recent.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_recent.setStyleSheet(
            "font-size:12px; color:rgba(255,255,255,0.35); padding:24px 0;"
        )
        self._recent_layout.addWidget(self._empty_recent)
        self._recent_layout.addStretch()

        scroll = _make_scroll(self._recent_container)
        col.addWidget(scroll, stretch=1)
        return col

    # ── Carga de datos ────────────────────────────────────────────────────

    def refresh(self):
        """Recarga todas las estadísticas desde disco."""
        data = stats_tracker.get_stats()

        # Tarjetas resumen
        self._card_time.set_value(stats_tracker.fmt_time(data["total_seconds"]))
        self._card_today.set_value(stats_tracker.fmt_time(data["today_seconds"]))
        self._card_sessions.set_value(str(data["total_sessions"]))
        self._card_games.set_value(str(data["unique_games"]))
        self._card_console.set_value(
            (data["favorite_console"] or "—").upper()
        )

        # Lista: más jugados
        self._clear_layout(self._most_played_layout)
        most = data["most_played"]
        if most:
            for i, g in enumerate(most, 1):
                row = _GameRow(
                    rank=i,
                    title=g["title"] or g["rom"].split("/")[-1],
                    system=g["system"],
                    total_time=stats_tracker.fmt_time(g["total_seconds"]),
                    play_count=g["play_count"],
                )
                self._most_played_layout.addWidget(row)
            self._most_played_layout.addStretch()
        else:
            self._most_played_layout.addWidget(self._empty_most)
            self._most_played_layout.addStretch()

        # Lista: sesiones recientes
        self._clear_layout(self._recent_layout)
        recent = data["recent_sessions"]
        if recent:
            for s in recent:
                row = _SessionRow(
                    title=s["title"] or s["rom"].split("/")[-1],
                    system=s["system"],
                    duration=stats_tracker.fmt_time(s["duration"]),
                    date_str=stats_tracker.fmt_date(s["start"]),
                )
                self._recent_layout.addWidget(row)
            self._recent_layout.addStretch()
        else:
            self._recent_layout.addWidget(self._empty_recent)
            self._recent_layout.addStretch()

    def _clear_layout(self, layout: QVBoxLayout):
        """Elimina todos los widgets del layout sin destruir los reutilizables."""
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w and w not in (self._empty_most, self._empty_recent):
                w.deleteLater()

    # ── Gamepad ──────────────────────────────────────────────────────────

    def handle_gamepad_button(self, btn: str) -> bool:
        """Maneja B/BACK para cerrar. Devuelve True si se consumió el evento."""
        if btn in ("B", "BACK", "SELECT"):
            self.close_requested.emit()
            return True
        return False
