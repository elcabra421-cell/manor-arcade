"""
update_screen.py — Pantalla de actualizaciones de Manor Arcade.
Diseño oscuro-dorado consistente con el resto de la UI.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QProgressBar, QScrollArea, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont

from theme_manager import THEME
from version import VERSION
import updater as _upd


# ── Helpers ────────────────────────────────────────────────────────────────────

class _Divider(QFrame):
    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet("background:rgba(212,175,55,0.18); border:none;")


def _vbadge(value: str, label: str, accent: bool = False) -> QWidget:
    w = QWidget()
    w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    color  = THEME['accent'] if accent else "rgba(255,255,255,0.85)"
    border = f"rgba(212,175,55,0.35)" if accent else "rgba(255,255,255,0.1)"
    w.setStyleSheet(f"""
        QWidget {{
            background: {"rgba(212,175,55,0.1)" if accent else "rgba(255,255,255,0.04)"};
            border: 1px solid {border};
            border-radius: 14px;
        }}
    """)
    w.setFixedHeight(80)
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    lay = QVBoxLayout(w)
    lay.setContentsMargins(16, 10, 16, 10)
    lay.setSpacing(4)
    v = QLabel(value)
    v.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    v.setStyleSheet(f"font-size:24px; font-weight:800; color:{color}; background:transparent;")
    l = QLabel(label)
    l.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    l.setStyleSheet("font-size:10px; color:rgba(255,255,255,0.45); background:transparent;")
    lay.addWidget(v)
    lay.addWidget(l)
    w._value_lbl = v
    return w


# ── Pantalla principal ─────────────────────────────────────────────────────────

class UpdateScreen(QWidget):
    close_requested = pyqtSignal()
    restart_now     = pyqtSignal()   # emitido cuando se aplica el update

    # Estados internos
    _ST_IDLE       = "idle"
    _ST_CHECKING   = "checking"
    _ST_UP_TO_DATE = "up_to_date"
    _ST_AVAILABLE  = "available"
    _ST_DOWNLOADING= "downloading"
    _ST_READY      = "ready"
    _ST_ERROR      = "error"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background:transparent;")
        self._state    = self._ST_IDLE
        self._manifest: dict = {}
        self._zip_path  = ""
        self._checker:  _upd.UpdateChecker | None   = None
        self._downloader: _upd.UpdateDownloader | None = None
        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 24)
        root.setSpacing(16)

        # Cabecera
        header = QHBoxLayout()
        title = QLabel("🔄  Actualizaciones")
        title.setStyleSheet(
            f"font-size:20px; font-weight:700; color:{THEME['accent']};"
        )
        header.addWidget(title)
        header.addStretch()
        back_btn = QPushButton("← Cerrar")
        back_btn.setFixedSize(96, 34)
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background:rgba(212,175,55,0.12); color:{THEME['accent']};
                border:1px solid rgba(212,175,55,0.35); border-radius:8px;
                font-size:12px; font-weight:600;
            }}
            QPushButton:hover {{ background:rgba(212,175,55,0.25); }}
        """)
        back_btn.clicked.connect(self.close_requested)
        header.addWidget(back_btn)
        root.addLayout(header)
        root.addWidget(_Divider())

        # Versiones
        ver_row = QHBoxLayout()
        ver_row.setSpacing(20)
        self._badge_current = _vbadge(f"v {VERSION}", "Versión instalada")
        self._badge_remote  = _vbadge("—",            "Última versión",  accent=True)
        ver_row.addWidget(self._badge_current)

        arrow = QLabel("→")
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow.setStyleSheet(
            f"color:{THEME['accent']}; font-size:22px; background:transparent;"
        )
        ver_row.addWidget(arrow)
        ver_row.addWidget(self._badge_remote)
        root.addLayout(ver_row)

        # Estado
        self._status_lbl = QLabel("Haz clic en 'Verificar' para comprobar si hay actualizaciones.")
        self._status_lbl.setWordWrap(True)
        self._status_lbl.setStyleSheet(
            "font-size:12px; color:rgba(255,255,255,0.55); background:transparent;"
        )
        root.addWidget(self._status_lbl)

        root.addWidget(_Divider())

        # Novedades
        changes_title = QLabel("NOVEDADES")
        changes_title.setStyleSheet(
            f"font-size:10px; font-weight:700; color:{THEME['accent']}; "
            "letter-spacing:2px; background:transparent;"
        )
        root.addWidget(changes_title)

        self._changelog_lbl = QLabel("—")
        self._changelog_lbl.setWordWrap(True)
        self._changelog_lbl.setStyleSheet(
            "font-size:12px; color:rgba(255,255,255,0.65); "
            "line-height:1.7; background:transparent;"
        )
        self._changelog_lbl.setAlignment(Qt.AlignmentFlag.AlignTop)

        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setWidget(self._changelog_lbl)
        sa.setMinimumHeight(80)
        sa.setStyleSheet("""
            QScrollArea { border:none; background:transparent; }
            QScrollBar:vertical { background:rgba(255,255,255,0.04); width:5px; border-radius:2px; }
            QScrollBar::handle:vertical { background:rgba(212,175,55,0.45); border-radius:2px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
        """)
        root.addWidget(sa, stretch=1)

        # Progreso de descarga
        self._progress_wrap = QWidget()
        self._progress_wrap.setStyleSheet("background:transparent;")
        prog_lay = QVBoxLayout(self._progress_wrap)
        prog_lay.setContentsMargins(0, 0, 0, 0)
        prog_lay.setSpacing(4)

        self._progress_bar = QProgressBar()
        self._progress_bar.setFixedHeight(8)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background: rgba(255,255,255,0.08);
                border: none; border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #B8880F, stop:0.5 {THEME['accent']}, stop:1 #E8C94A);
                border-radius: 4px;
            }}
        """)
        self._speed_lbl = QLabel("")
        self._speed_lbl.setStyleSheet(
            "font-size:10px; color:rgba(255,255,255,0.45); background:transparent;"
        )
        prog_lay.addWidget(self._progress_bar)
        prog_lay.addWidget(self._speed_lbl)
        self._progress_wrap.hide()
        root.addWidget(self._progress_wrap)

        # Botones
        root.addWidget(_Divider())
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self._btn_check = QPushButton("🔍  Verificar ahora")
        self._btn_check.setFixedHeight(42)
        self._btn_check.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_check.setStyleSheet(self._btn_secondary_style())
        self._btn_check.clicked.connect(self._do_check)
        btn_row.addWidget(self._btn_check)

        self._btn_install = QPushButton("⬇  Descargar e instalar")
        self._btn_install.setFixedHeight(42)
        self._btn_install.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_install.setStyleSheet(self._btn_primary_style())
        self._btn_install.setEnabled(False)
        self._btn_install.clicked.connect(self._do_download_or_apply)
        btn_row.addWidget(self._btn_install)

        root.addLayout(btn_row)

    # ── Verificar ─────────────────────────────────────────────────────────────

    def _do_check(self):
        if self._state in (self._ST_CHECKING, self._ST_DOWNLOADING):
            return
        self._set_state(self._ST_CHECKING)
        self._checker = _upd.UpdateChecker()
        self._checker.update_available.connect(self._on_update_available)
        self._checker.up_to_date.connect(self._on_up_to_date)
        self._checker.check_failed.connect(self._on_check_failed)
        self._checker.start()

    def _on_update_available(self, manifest: dict):
        self._manifest = manifest
        remote = manifest.get("version", "?")
        self._badge_remote._value_lbl.setText(f"v {remote}")
        changelog = manifest.get("changelog", "Sin notas de versión.")
        self._changelog_lbl.setText(changelog)
        self._set_state(self._ST_AVAILABLE)

    def _on_up_to_date(self, remote: str):
        self._badge_remote._value_lbl.setText(f"v {remote}")
        self._changelog_lbl.setText("Estás usando la versión más reciente. ¡Todo al día!")
        self._set_state(self._ST_UP_TO_DATE)

    def _on_check_failed(self, msg: str):
        self._set_state(self._ST_ERROR, msg)

    # ── Descargar / Instalar ──────────────────────────────────────────────────

    def _do_download_or_apply(self):
        if self._state == self._ST_READY:
            self._apply()
            return
        if self._state == self._ST_DOWNLOADING:
            # Cancelar
            if self._downloader:
                self._downloader.stop()
            return
        # Iniciar descarga
        url      = self._manifest.get("download_url", "")
        checksum = self._manifest.get("checksum", "")
        if not url:
            self._set_state(self._ST_ERROR, "El manifiesto no incluye URL de descarga.")
            return
        self._set_state(self._ST_DOWNLOADING)
        self._downloader = _upd.UpdateDownloader(url, checksum)
        self._downloader.progress.connect(self._progress_bar.setValue)
        self._downloader.speed_label.connect(self._speed_lbl.setText)
        self._downloader.finished_ok.connect(self._on_download_done)
        self._downloader.failed.connect(self._on_download_failed)
        self._downloader.start()

    def _on_download_done(self, zip_path: str):
        self._zip_path = zip_path
        self._set_state(self._ST_READY)

    def _on_download_failed(self, msg: str):
        self._set_state(self._ST_ERROR, msg)

    def _apply(self):
        ok = _upd.apply_update(self._zip_path)
        if ok:
            self._set_state(self._ST_READY,
                            "✅  Actualización lista. La app se reiniciará ahora...")
            QTimer.singleShot(1500, self.restart_now)
        else:
            self._set_state(self._ST_ERROR,
                            "No se pudo aplicar la actualización automáticamente.")

    # ── Máquina de estados ────────────────────────────────────────────────────

    def _set_state(self, state: str, extra: str = ""):
        self._state = state
        self._progress_wrap.setVisible(state == self._ST_DOWNLOADING)

        if state == self._ST_IDLE:
            self._status_lbl.setText(
                "Haz clic en 'Verificar' para comprobar si hay actualizaciones."
            )
            self._btn_check.setEnabled(True)
            self._btn_check.setText("🔍  Verificar ahora")
            self._btn_install.setEnabled(False)
            self._btn_install.setText("⬇  Descargar e instalar")

        elif state == self._ST_CHECKING:
            self._status_lbl.setText("⏳  Verificando actualizaciones...")
            self._btn_check.setEnabled(False)
            self._btn_check.setText("Verificando...")
            self._btn_install.setEnabled(False)

        elif state == self._ST_UP_TO_DATE:
            self._status_lbl.setText("✅  Ya tienes la versión más reciente instalada.")
            self._btn_check.setEnabled(True)
            self._btn_check.setText("🔍  Verificar ahora")
            self._btn_install.setEnabled(False)

        elif state == self._ST_AVAILABLE:
            v = self._manifest.get("version", "nueva")
            self._status_lbl.setText(
                f"🆕  ¡Nueva versión disponible: v {v}!  "
                f"Haz clic en 'Descargar e instalar' para actualizar."
            )
            self._status_lbl.setStyleSheet(
                f"font-size:12px; color:{THEME['accent']}; background:transparent;"
            )
            self._btn_check.setEnabled(True)
            self._btn_check.setText("🔍  Verificar ahora")
            self._btn_install.setEnabled(True)
            self._btn_install.setText("⬇  Descargar e instalar")

        elif state == self._ST_DOWNLOADING:
            self._status_lbl.setText("⬇  Descargando actualización...")
            self._status_lbl.setStyleSheet(
                "font-size:12px; color:rgba(255,255,255,0.55); background:transparent;"
            )
            self._btn_check.setEnabled(False)
            self._btn_install.setEnabled(True)
            self._btn_install.setText("✕  Cancelar descarga")

        elif state == self._ST_READY:
            msg = extra or "✅  Descarga completa. Haz clic en 'Instalar y reiniciar'."
            self._status_lbl.setText(msg)
            self._status_lbl.setStyleSheet(
                f"font-size:12px; color:{THEME['accent']}; background:transparent;"
            )
            self._btn_check.setEnabled(False)
            self._btn_install.setEnabled(True)
            self._btn_install.setText("🔄  Instalar y reiniciar")

        elif state == self._ST_ERROR:
            self._status_lbl.setText(f"❌  {extra or 'Error desconocido.'}")
            self._status_lbl.setStyleSheet(
                "font-size:12px; color:rgba(255,100,100,0.85); background:transparent;"
            )
            self._btn_check.setEnabled(True)
            self._btn_check.setText("🔍  Reintentar")
            self._btn_install.setEnabled(False)

    # ── Entrada pública (auto-check pasó, ya hay manifiesto) ────────────────

    def load_manifest(self, manifest: dict):
        """Carga un manifiesto pre-descargado (del auto-check en background)."""
        self._on_update_available(manifest)

    # ── Gamepad ──────────────────────────────────────────────────────────────

    def handle_gamepad_button(self, btn: str) -> bool:
        if btn in ("B", "BACK"):
            self.close_requested.emit()
            return True
        return False

    # ── Estilos ──────────────────────────────────────────────────────────────

    @staticmethod
    def _btn_primary_style() -> str:
        return f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #C49B20, stop:1 {THEME['accent']});
                color: #0A0800; border-radius: 10px;
                font-size: 13px; font-weight: 800;
                letter-spacing: 0.5px; border: none;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #D4AF37, stop:1 #E8C94A);
            }}
            QPushButton:disabled {{
                background: rgba(255,255,255,0.07);
                color: rgba(255,255,255,0.25);
            }}
        """

    @staticmethod
    def _btn_secondary_style() -> str:
        return f"""
            QPushButton {{
                background: rgba(212,175,55,0.12);
                color: {THEME['accent']};
                border: 1px solid rgba(212,175,55,0.35);
                border-radius: 10px; font-size: 13px; font-weight: 600;
            }}
            QPushButton:hover {{ background: rgba(212,175,55,0.22); }}
            QPushButton:disabled {{
                color: rgba(255,255,255,0.25);
                border-color: rgba(255,255,255,0.1);
                background: rgba(255,255,255,0.04);
            }}
        """
