"""
license_dialog.py — Pantalla de activación de licencia.
Se muestra al arrancar si no hay licencia válida.
"""
import sys
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QPixmap, QFont
from theme_manager import THEME


# ── Worker para no bloquear la UI ─────────────────────────────────────────────

class _ActivateWorker(QThread):
    done = pyqtSignal(bool, str)

    def __init__(self, key: str):
        super().__init__()
        self._key = key

    def run(self):
        import license_manager
        ok, msg = license_manager.activate(self._key)
        self.done.emit(ok, msg)


class _ValidateWorker(QThread):
    done = pyqtSignal(bool, str)

    def run(self):
        import license_manager
        ok, msg = license_manager.validate()
        self.done.emit(ok, msg)


# ── Pantalla principal ─────────────────────────────────────────────────────────

class LicenseDialog(QWidget):
    """
    Pantalla fullscreen de activación.
    Señal `accepted` → licencia válida, continuar.
    Señal `rejected` → usuario cerró o licencia inválida definitiva.
    """
    accepted = pyqtSignal()
    rejected = pyqtSignal()

    _STATUS_MSGS = {
        "activated":       ("✅  Licencia activada correctamente. Iniciando…",  "#6FD99A"),
        "already_mine":    ("✅  Licencia verificada. Bienvenido de vuelta.",    "#6FD99A"),
        "ok":              ("✅  Licencia válida.",                              "#6FD99A"),
        "offline_grace":   ("🌐  Sin conexión. Modo sin internet activo.",       "#E8A020"),
        "already_bound":   ("❌  Esta clave ya está activada en otra PC.\n"
                            "    Contacta a Torres Custom Manor para reasignarla.", "#FF6B6B"),
        "invalid":         ("❌  Clave inválida. Verifica que la escribiste bien.", "#FF6B6B"),
        "banned":          ("❌  Esta licencia ha sido revocada.\n"
                            "    Contacta a Torres Custom Manor.",               "#FF6B6B"),
        "wrong_machine":   ("❌  Esta clave está registrada en otra PC.",        "#FF6B6B"),
        "no_internet":     ("🌐  Sin conexión a internet.\n"
                            "    Conéctate para activar tu licencia.",           "#E8A020"),
        "offline_expired": ("❌  Período sin conexión expirado.\n"
                            "    Conéctate a internet para continuar.",          "#FF6B6B"),
        "rate_limited":    ("⏳  Demasiados intentos. Espera 1 hora e intenta de nuevo.", "#E8A020"),
        "no_license":      ("",                                                  ""),
        "error":           ("⚠️  Error del servidor. Intenta de nuevo.",        "#E8A020"),
    }

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"background:{THEME['bg_main']};")
        self._worker = None
        self._accepted_done = False  # guard against double-launch
        self._build_ui()

    # ── UI ─────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addStretch(2)

        # Tarjeta central
        card_wrap = QHBoxLayout()
        card_wrap.addStretch(1)

        card = QWidget()
        card.setFixedWidth(480)
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setStyleSheet(f"""
            QWidget {{
                background: {THEME['bg_card']};
                border-radius: 20px;
                border: 1px solid rgba(255,255,255,0.07);
            }}
        """)

        cl = QVBoxLayout(card)
        cl.setContentsMargins(44, 40, 44, 40)
        cl.setSpacing(0)

        # Logo
        px = QPixmap("assets/logos/torres_logo.png")
        logo = QLabel()
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("background:transparent;border:none;")
        if not px.isNull():
            logo.setPixmap(px.scaled(200, 50, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("MANOR ARCADE")
            logo.setStyleSheet(f"color:{THEME['accent']};font-size:20px;font-weight:900;"
                               "background:transparent;border:none;")
        cl.addWidget(logo)
        cl.addSpacing(28)

        # Título
        title = QLabel("Activar licencia")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color:#fff;font-size:22px;font-weight:800;"
                            "background:transparent;border:none;")
        cl.addWidget(title)
        cl.addSpacing(8)

        sub = QLabel("Introduce tu clave para activar Manor Arcade en esta PC.")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{THEME['text_secondary']};font-size:13px;"
                          "background:transparent;border:none;")
        cl.addWidget(sub)
        cl.addSpacing(28)

        # Input de clave
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("XXXXX-XXXXX-XXXXX-XXXXX")
        self.key_input.setMaxLength(23)
        self.key_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont("Consolas", 16)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        self.key_input.setFont(font)
        self.key_input.setStyleSheet(f"""
            QLineEdit {{
                background: rgba(255,255,255,0.05);
                border: 2px solid rgba(255,255,255,0.12);
                border-radius: 12px;
                color: {THEME['accent']};
                padding: 14px 18px;
                font-size: 18px;
                letter-spacing: 3px;
            }}
            QLineEdit:focus {{
                border-color: {THEME['accent']};
                background: rgba(212,175,55,0.06);
            }}
        """)
        self.key_input.textChanged.connect(self._format_key)
        self.key_input.returnPressed.connect(self._do_activate)
        cl.addWidget(self.key_input)
        cl.addSpacing(16)

        # Botón activar
        self.btn_activate = QPushButton("Activar")
        self.btn_activate.setFixedHeight(50)
        self.btn_activate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_activate.setStyleSheet(f"""
            QPushButton {{
                background: {THEME['accent']};
                border: none;
                border-radius: 14px;
                color: #000;
                font-size: 15px;
                font-weight: 800;
                letter-spacing: 1px;
            }}
            QPushButton:hover {{ background: {THEME['accent_hover']}; }}
            QPushButton:disabled {{ background: rgba(212,175,55,0.3); color: rgba(0,0,0,0.4); }}
        """)
        self.btn_activate.clicked.connect(self._do_activate)
        cl.addWidget(self.btn_activate)
        cl.addSpacing(14)

        # Mensaje de estado
        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setMinimumHeight(36)
        self.lbl_status.setStyleSheet("color:transparent;font-size:13px;"
                                      "background:transparent;border:none;")
        cl.addWidget(self.lbl_status)
        cl.addSpacing(8)

        # Contacto
        contact = QLabel("¿Necesitas una licencia?  •  Torres Custom Manor")
        contact.setAlignment(Qt.AlignmentFlag.AlignCenter)
        contact.setStyleSheet(f"color:{THEME['text_dim']};font-size:11px;"
                              "background:transparent;border:none;")
        cl.addWidget(contact)

        card_wrap.addWidget(card)
        card_wrap.addStretch(1)

        root.addLayout(card_wrap)
        root.addStretch(3)

    # ── Lógica ─────────────────────────────────────────────────────────────────

    def _format_key(self, text: str):
        # Auto-formato XXXXX-XXXXX-XXXXX-XXXXX
        clean = text.upper().replace("-", "").replace(" ", "")
        clean = ''.join(c for c in clean if c.isalnum())[:20]
        parts = [clean[i:i+5] for i in range(0, len(clean), 5)]
        formatted = '-'.join(parts)
        if formatted != text:
            self.key_input.blockSignals(True)
            self.key_input.setText(formatted)
            self.key_input.setCursorPosition(len(formatted))
            self.key_input.blockSignals(False)

    def _set_status(self, msg: str, color: str):
        self.lbl_status.setText(msg)
        self.lbl_status.setStyleSheet(f"color:{color};font-size:13px;line-height:1.5;"
                                      "background:transparent;border:none;")

    def _do_activate(self):
        key = self.key_input.text().strip()
        if len(key) < 23:
            self._set_status("Escribe la clave completa (XXXXX-XXXXX-XXXXX-XXXXX)", "#E8A020")
            return

        self.btn_activate.setEnabled(False)
        self.btn_activate.setText("Verificando…")
        self._set_status("Contactando servidor…", THEME['text_dim'])

        self._worker = _ActivateWorker(key)
        self._worker.done.connect(self._on_activate_done)
        self._worker.start()

    def _on_activate_done(self, ok: bool, status: str):
        self.btn_activate.setEnabled(True)
        self.btn_activate.setText("Activar")

        msg, color = self._STATUS_MSGS.get(status, ("Error desconocido", "#FF6B6B"))
        self._set_status(msg, color)

        if ok:
            QTimer.singleShot(1800, self._emit_accepted_once)

    # ── Validación silenciosa al arrancar ──────────────────────────────────────

    def validate_existing(self):
        """Llama a esto si ya hay una clave guardada — valida sin mostrar la UI."""
        self._worker = _ValidateWorker()
        self._worker.done.connect(self._on_validate_done)
        self._worker.start()

    def _emit_accepted_once(self):
        if not self._accepted_done:
            self._accepted_done = True
            self.accepted.emit()

    def _on_validate_done(self, ok: bool, status: str):
        if ok:
            self._emit_accepted_once()
        else:
            if self._accepted_done:
                return  # ya se lanzó la app, ignorar
            if status not in ("no_license",):
                msg, color = self._STATUS_MSGS.get(status, ("", "#FF6B6B"))
                if msg:
                    self._set_status(msg, color)
            self.show()
            self.showFullScreen()

    def keyPressEvent(self, event):
        # No permitir cerrar con Escape
        if event.key() == Qt.Key.Key_Escape:
            return
        super().keyPressEvent(event)
