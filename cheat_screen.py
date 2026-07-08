"""
cheat_screen.py — Pantalla de gestión de trucos por juego.
Diseño oscuro-dorado consistente con Manor Arcade.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QScrollArea, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor

from theme_manager import THEME
import cheat_manager


# ── Fila de un truco ──────────────────────────────────────────────────────────

class _CheatRow(QWidget):
    toggled = pyqtSignal(str, bool)   # (cheat_id, enabled)
    deleted = pyqtSignal(str)          # cheat_id

    def __init__(self, cheat: dict, parent=None):
        super().__init__(parent)
        self._id      = cheat["id"]
        self._enabled = cheat.get("enabled", True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._refresh_bg()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(56)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(12)

        # Toggle button
        self._toggle_btn = QPushButton()
        self._toggle_btn.setFixedSize(30, 30)
        self._toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._toggle_btn.clicked.connect(self._on_toggle)
        lay.addWidget(self._toggle_btn)

        # Info
        info = QVBoxLayout()
        info.setSpacing(2)
        self._name_lbl = QLabel(cheat["name"])
        self._name_lbl.setStyleSheet(
            "font-size:13px; font-weight:600; color:rgba(255,255,255,0.88);"
        )
        code_display = cheat["code"].replace("\n", "  |  ")
        self._code_lbl = QLabel(code_display)
        self._code_lbl.setStyleSheet(
            "font-size:10px; font-family:monospace; color:rgba(255,255,255,0.38);"
        )
        info.addWidget(self._name_lbl)
        info.addWidget(self._code_lbl)
        lay.addLayout(info, stretch=1)

        # Delete
        del_btn = QPushButton("🗑")
        del_btn.setFixedSize(30, 30)
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: rgba(255,80,80,0.5);
                border: none; font-size: 14px;
            }
            QPushButton:hover { color: rgba(255,80,80,0.9); }
        """)
        del_btn.clicked.connect(lambda: self.deleted.emit(self._id))
        lay.addWidget(del_btn)

        self._update_toggle_style()

    def _on_toggle(self):
        self._enabled = not self._enabled
        self._update_toggle_style()
        self._refresh_bg()
        self.toggled.emit(self._id, self._enabled)

    def _update_toggle_style(self):
        if self._enabled:
            self._toggle_btn.setText("●")
            self._toggle_btn.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['accent']};
                    color: #000; border-radius: 15px;
                    font-size: 14px; font-weight: 700;
                    border: none;
                }}
                QPushButton:hover {{ background: #E8D060; }}
            """)
            self._name_lbl.setStyleSheet(
                "font-size:13px; font-weight:600; color:rgba(255,255,255,0.9);"
            )
        else:
            self._toggle_btn.setText("○")
            self._toggle_btn.setStyleSheet("""
                QPushButton {
                    background: rgba(255,255,255,0.08);
                    color: rgba(255,255,255,0.3); border-radius: 15px;
                    font-size: 14px; font-weight: 700;
                    border: none;
                }
                QPushButton:hover { background: rgba(255,255,255,0.14); }
            """)
            self._name_lbl.setStyleSheet(
                "font-size:13px; font-weight:600; color:rgba(255,255,255,0.45);"
            )

    def _refresh_bg(self):
        if self._enabled:
            self.setStyleSheet(
                "_CheatRow { background: rgba(212,175,55,0.06); border-radius: 10px; }"
            )
        else:
            self.setStyleSheet(
                "_CheatRow { background: rgba(255,255,255,0.03); border-radius: 10px; }"
            )

    def matches(self, query: str) -> bool:
        return query.lower() in self._name_lbl.text().lower()

    def set_visible_by_query(self, query: str):
        self.setVisible(not query or self.matches(query))


# ── Separador ─────────────────────────────────────────────────────────────────

class _Divider(QFrame):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet("background:rgba(212,175,55,0.18); border:none;")


# ── Pantalla principal ─────────────────────────────────────────────────────────

class CheatScreen(QWidget):
    close_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        self._rom_path  = ""
        self._system    = ""
        self._rows: list[_CheatRow] = []
        self._build_ui()

    # ── Construcción ─────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 24)
        root.setSpacing(14)

        # ── Cabecera ─────────────────────────────────────────────────────
        header = QHBoxLayout()
        self._title_lbl = QLabel("🎯  Trucos")
        self._title_lbl.setStyleSheet(
            f"font-size:20px; font-weight:700; color:{THEME['accent']};"
        )
        header.addWidget(self._title_lbl)
        header.addStretch()

        self._count_lbl = QLabel("")
        self._count_lbl.setStyleSheet(
            f"font-size:12px; font-weight:600; color:{THEME['accent']};"
            "background:rgba(212,175,55,0.15); border-radius:10px; padding:3px 10px;"
        )
        self._count_lbl.hide()
        header.addWidget(self._count_lbl)

        back_btn = QPushButton("← Cerrar")
        back_btn.setFixedSize(96, 34)
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(212,175,55,0.12);
                color: {THEME['accent']};
                border: 1px solid rgba(212,175,55,0.35);
                border-radius: 8px; font-size: 12px; font-weight: 600;
            }}
            QPushButton:hover {{ background: rgba(212,175,55,0.25); }}
        """)
        back_btn.clicked.connect(self.close_requested)
        header.addWidget(back_btn)
        root.addLayout(header)
        root.addWidget(_Divider())

        # ── Info del sistema (CRC PS2) ───────────────────────────────────
        self._sys_row = QWidget()
        self._sys_row.setStyleSheet("background:transparent;")
        sys_lay = QHBoxLayout(self._sys_row)
        sys_lay.setContentsMargins(0, 0, 0, 0)
        sys_lay.setSpacing(10)

        self._sys_lbl = QLabel("")
        self._sys_lbl.setStyleSheet(
            "font-size:11px; color:rgba(255,255,255,0.45);"
        )
        sys_lay.addWidget(self._sys_lbl)

        # CRC field (solo visible para PS2)
        self._crc_wrap = QWidget()
        self._crc_wrap.setStyleSheet("background:transparent;")
        crc_lay = QHBoxLayout(self._crc_wrap)
        crc_lay.setContentsMargins(0, 0, 0, 0)
        crc_lay.setSpacing(6)
        crc_label = QLabel("CRC:")
        crc_label.setStyleSheet("font-size:11px; color:rgba(255,255,255,0.45);")
        self._crc_edit = QLineEdit()
        self._crc_edit.setPlaceholderText("Ej: F0A6D880")
        self._crc_edit.setMaximumWidth(130)
        self._crc_edit.setFixedHeight(28)
        self._crc_edit.setStyleSheet(self._input_style())
        self._crc_edit.textChanged.connect(self._on_crc_changed)
        crc_tooltip = QLabel("ⓘ")
        crc_tooltip.setStyleSheet(f"color:{THEME['accent']}; font-size:13px;")
        crc_tooltip.setToolTip(
            "Carga el juego en PCSX2 sin trucos.\n"
            "El CRC aparece en el título de la ventana entre corchetes.\n"
            "Ejemplo: [F0A6D880]"
        )
        crc_lay.addWidget(crc_label)
        crc_lay.addWidget(self._crc_edit)
        crc_lay.addWidget(crc_tooltip)
        self._crc_wrap.hide()

        sys_lay.addStretch()
        sys_lay.addWidget(self._crc_wrap)
        root.addWidget(self._sys_row)

        # ── Nota informativa ─────────────────────────────────────────────
        self._note_lbl = QLabel("")
        self._note_lbl.setWordWrap(True)
        self._note_lbl.setStyleSheet(
            "font-size:10px; color:rgba(255,255,255,0.38); "
            "background:rgba(255,255,255,0.03); border-radius:8px; padding:8px 12px;"
        )
        root.addWidget(self._note_lbl)

        # ── Búsqueda ─────────────────────────────────────────────────────
        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Buscar trucos...")
        self._search.setFixedHeight(36)
        self._search.setStyleSheet(self._input_style(font_size=12))
        self._search.textChanged.connect(self._on_search)
        root.addWidget(self._search)

        # ── Lista de trucos ──────────────────────────────────────────────
        self._list_container = QWidget()
        self._list_container.setStyleSheet("background:transparent;")
        self._list_lay = QVBoxLayout(self._list_container)
        self._list_lay.setContentsMargins(0, 0, 0, 0)
        self._list_lay.setSpacing(4)

        self._empty_lbl = QLabel("No hay trucos añadidos.\nUsa el formulario de abajo para añadir el primero.")
        self._empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_lbl.setWordWrap(True)
        self._empty_lbl.setStyleSheet(
            "font-size:12px; color:rgba(255,255,255,0.3); padding:28px 0;"
        )
        self._list_lay.addWidget(self._empty_lbl)
        self._list_lay.addStretch()

        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setWidget(self._list_container)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setStyleSheet("""
            QScrollArea { border:none; background:transparent; }
            QScrollBar:vertical {
                background:rgba(255,255,255,0.04); width:5px; border-radius:2px;
            }
            QScrollBar::handle:vertical {
                background:rgba(212,175,55,0.45); border-radius:2px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
        """)
        root.addWidget(sa, stretch=1)

        # ── Formulario añadir ────────────────────────────────────────────
        root.addWidget(_Divider())
        add_title = QLabel("AÑADIR TRUCO")
        add_title.setStyleSheet(
            f"font-size:10px; font-weight:700; color:{THEME['accent']}; letter-spacing:2px;"
        )
        root.addWidget(add_title)

        form_row = QHBoxLayout()
        form_row.setSpacing(8)

        self._new_name = QLineEdit()
        self._new_name.setPlaceholderText("Nombre del truco")
        self._new_name.setFixedHeight(36)
        self._new_name.setStyleSheet(self._input_style())
        form_row.addWidget(self._new_name, stretch=2)

        self._new_code = QLineEdit()
        self._new_code.setPlaceholderText("Código  (ej: 2042F940 000F000F)")
        self._new_code.setFixedHeight(36)
        self._new_code.setStyleSheet(self._input_style(font="monospace"))
        form_row.addWidget(self._new_code, stretch=3)

        add_btn = QPushButton("+ Añadir")
        add_btn.setFixedHeight(36)
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent']};
                color: #000; border-radius: 8px;
                font-size: 12px; font-weight: 700;
                padding: 0 16px; border: none;
            }}
            QPushButton:hover {{ background: #E8D060; }}
            QPushButton:pressed {{ background: #C9A020; }}
        """)
        add_btn.clicked.connect(self._on_add)
        form_row.addWidget(add_btn)
        root.addLayout(form_row)

    # ── Carga de datos ────────────────────────────────────────────────────────

    def set_game(self, rom_path: str, title: str, system: str):
        """Configura la pantalla para el juego seleccionado."""
        self._rom_path = rom_path
        self._system   = system

        self._title_lbl.setText(f"🎯  Trucos — {title}")
        self._sys_lbl.setText(f"Sistema: {system.upper()}")
        self._note_lbl.setText(cheat_manager.system_cheat_note(system))

        # CRC solo para PS2
        self._crc_wrap.setVisible(system == "ps2")
        if system == "ps2":
            data = cheat_manager.load_game_cheats(rom_path)
            self._crc_edit.blockSignals(True)
            self._crc_edit.setText(data.get("crc", ""))
            self._crc_edit.blockSignals(False)

        # Guardar title en el dict
        data = cheat_manager.load_game_cheats(rom_path)
        data["title"]  = title
        data["system"] = system
        cheat_manager.save_game_cheats(rom_path, data)

        self._search.clear()
        self._reload_list()

    def _reload_list(self):
        """Reconstruye la lista de filas desde disco."""
        # Eliminar filas anteriores
        for row in self._rows:
            self._list_lay.removeWidget(row)
            row.deleteLater()
        self._rows.clear()
        # Eliminar stretch
        while self._list_lay.count():
            self._list_lay.takeAt(0)

        data   = cheat_manager.load_game_cheats(self._rom_path)
        cheats = data.get("cheats", [])

        if not cheats:
            self._list_lay.addWidget(self._empty_lbl)
            self._empty_lbl.show()
            self._list_lay.addStretch()
            self._update_count(0, 0)
            return

        self._empty_lbl.hide()
        for cheat in cheats:
            row = _CheatRow(cheat)
            row.toggled.connect(self._on_toggle)
            row.deleted.connect(self._on_delete)
            self._rows.append(row)
            self._list_lay.addWidget(row)
        self._list_lay.addStretch()

        active = sum(1 for c in cheats if c.get("enabled"))
        self._update_count(active, len(cheats))
        self._apply_search(self._search.text())

    def _update_count(self, active: int, total: int):
        if total == 0:
            self._count_lbl.hide()
        else:
            self._count_lbl.setText(f"{active}/{total} activos")
            self._count_lbl.show()

    # ── Señales internas ──────────────────────────────────────────────────────

    def _on_toggle(self, cheat_id: str, enabled: bool):
        cheat_manager.toggle_cheat(self._rom_path, cheat_id, enabled)
        data   = cheat_manager.load_game_cheats(self._rom_path)
        cheats = data.get("cheats", [])
        active = sum(1 for c in cheats if c.get("enabled"))
        self._update_count(active, len(cheats))

    def _on_delete(self, cheat_id: str):
        cheat_manager.remove_cheat(self._rom_path, cheat_id)
        self._reload_list()

    def _on_add(self):
        name = self._new_name.text().strip()
        code = self._new_code.text().strip()
        if not name or not code:
            return
        cheat_manager.add_cheat(self._rom_path, name, code)
        self._new_name.clear()
        self._new_code.clear()
        self._reload_list()

    def _on_search(self, query: str):
        self._apply_search(query)

    def _apply_search(self, query: str):
        for row in self._rows:
            row.set_visible_by_query(query)

    def _on_crc_changed(self, text: str):
        cheat_manager.set_crc(self._rom_path, text)

    # ── Gamepad ──────────────────────────────────────────────────────────────

    def handle_gamepad_button(self, btn: str) -> bool:
        if btn in ("B", "BACK", "SELECT"):
            self.close_requested.emit()
            return True
        return False

    # ── Estilos ──────────────────────────────────────────────────────────────

    @staticmethod
    def _input_style(font_size: int = 11, font: str = "") -> str:
        ff = f"font-family:{font};" if font else ""
        return f"""
            QLineEdit {{
                background: rgba(255,255,255,0.06);
                color: rgba(255,255,255,0.85);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 8px;
                font-size: {font_size}px; {ff}
                padding: 0 10px;
            }}
            QLineEdit:focus {{
                border: 1px solid rgba(212,175,55,0.5);
                background: rgba(255,255,255,0.08);
            }}
        """
