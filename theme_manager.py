"""
theme_manager.py
Sistema central de temas visuales para Manor Arcade.
Permite cambiar entre 4 estilos: Dorado Elegante, Glassmorphism, Neon/Cyberpunk,
y Minimalista Premium. Todas las pantallas consultan THEME para sus colores.
"""
import json
from pathlib import Path
from PyQt6.QtCore import QObject, pyqtSignal

THEME_FILE = Path("data/theme.json")

# ── Definición de temas ────────────────────────────────────────────────────────

THEMES = {
    "gold": {
        "name": "Dorado Elegante",
        "description": "Negro profundo y dorado refinado — el clásico Manor Arcade",
        "bg_main": "#04060B",
        "bg_panel": "rgba(3,5,10,245)",
        "bg_card": "rgba(255,255,255,0.04)",
        "bg_card_hover": "rgba(212,175,55,0.10)",
        "accent": "#D4AF37",
        "accent_hover": "#EDD04F",
        "accent_dim": "rgba(212,175,55,0.14)",
        "text_primary": "#FFFFFF",
        "text_secondary": "rgba(255,255,255,0.62)",
        "text_dim": "rgba(255,255,255,0.28)",
        "border": "rgba(212,175,55,0.22)",
        "border_card": "rgba(255,255,255,0.07)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #090C14, stop:1 #04060B)",
        "selection_glow": "rgba(212,175,55,0.45)",
        "font_family": "Georgia, 'Times New Roman', serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "14px",
        "panel_radius": "18px",
        "blur": False,
    },
    "glass": {
        "name": "Cristal Premium",
        "description": "Glassmorphism translúcido con tonos azul-violeta",
        "bg_main": "#0E0E1A",
        "bg_panel": "rgba(20,22,40,180)",
        "bg_card": "rgba(255,255,255,0.06)",
        "bg_card_hover": "rgba(124,131,253,0.15)",
        "accent": "#8B9CFF",
        "accent_hover": "#A5B4FF",
        "accent_dim": "rgba(139,156,255,0.18)",
        "text_primary": "#F5F6FF",
        "text_secondary": "rgba(245,246,255,0.65)",
        "text_dim": "rgba(245,246,255,0.35)",
        "border": "rgba(139,156,255,0.25)",
        "border_card": "rgba(255,255,255,0.1)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #161830, stop:0.5 #0E0E1A, stop:1 #1A1430)",
        "selection_glow": "rgba(139,156,255,0.5)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "16px",
        "panel_radius": "24px",
        "blur": True,
    },
    "minimal": {
        "name": "Minimalista Premium",
        "description": "Gris carbón y blanco — estilo Apple TV / PS5",
        "bg_main": "#1C1C1E",
        "bg_panel": "rgba(28,28,30,235)",
        "bg_card": "rgba(255,255,255,0.05)",
        "bg_card_hover": "rgba(255,255,255,0.1)",
        "accent": "#FFFFFF",
        "accent_hover": "#E0E0E0",
        "accent_dim": "rgba(255,255,255,0.12)",
        "text_primary": "#FFFFFF",
        "text_secondary": "rgba(255,255,255,0.55)",
        "text_dim": "rgba(255,255,255,0.3)",
        "border": "rgba(255,255,255,0.12)",
        "border_card": "rgba(255,255,255,0.06)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #232325, stop:1 #1C1C1E)",
        "selection_glow": "rgba(255,255,255,0.35)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "14px",
        "panel_radius": "20px",
        "blur": False,
    },
    "sunset": {
        "name": "Atardecer",
        "description": "Naranja cálido y violeta profundo — un cielo al anochecer",
        "bg_main": "#1A0E1F",
        "bg_panel": "rgba(26,14,31,235)",
        "bg_card": "rgba(255,140,90,0.06)",
        "bg_card_hover": "rgba(255,140,90,0.14)",
        "accent": "#FF8C5A",
        "accent_hover": "#FFA978",
        "accent_dim": "rgba(255,140,90,0.18)",
        "text_primary": "#FFF3EC",
        "text_secondary": "rgba(255,243,236,0.6)",
        "text_dim": "rgba(255,243,236,0.3)",
        "border": "rgba(255,140,90,0.22)",
        "border_card": "rgba(255,255,255,0.06)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #3A1B45, stop:0.5 #2A1430, stop:1 #1A0E1F)",
        "selection_glow": "rgba(255,140,90,0.45)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "16px",
        "panel_radius": "20px",
        "blur": False,
    },
    "forest": {
        "name": "Bosque",
        "description": "Verde esmeralda y madera oscura — naturaleza y calma",
        "bg_main": "#0C1611",
        "bg_panel": "rgba(12,22,17,235)",
        "bg_card": "rgba(120,200,150,0.06)",
        "bg_card_hover": "rgba(120,200,150,0.14)",
        "accent": "#6FD99A",
        "accent_hover": "#8EE6B2",
        "accent_dim": "rgba(111,217,154,0.18)",
        "text_primary": "#F0FAF4",
        "text_secondary": "rgba(240,250,244,0.6)",
        "text_dim": "rgba(240,250,244,0.3)",
        "border": "rgba(111,217,154,0.2)",
        "border_card": "rgba(255,255,255,0.06)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #16261D, stop:0.5 #101D16, stop:1 #0C1611)",
        "selection_glow": "rgba(111,217,154,0.4)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "16px",
        "panel_radius": "20px",
        "blur": False,
    },
    "ocean": {
        "name": "Océano",
        "description": "Azul profundo y turquesa — calma submarina",
        "bg_main": "#071420",
        "bg_panel": "rgba(7,20,32,235)",
        "bg_card": "rgba(80,180,220,0.06)",
        "bg_card_hover": "rgba(80,180,220,0.14)",
        "accent": "#4FC3E8",
        "accent_hover": "#76D6F2",
        "accent_dim": "rgba(79,195,232,0.18)",
        "text_primary": "#EAF7FC",
        "text_secondary": "rgba(234,247,252,0.6)",
        "text_dim": "rgba(234,247,252,0.3)",
        "border": "rgba(79,195,232,0.22)",
        "border_card": "rgba(255,255,255,0.06)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0E2A40, stop:0.5 #0A1E30, stop:1 #071420)",
        "selection_glow": "rgba(79,195,232,0.45)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "16px",
        "panel_radius": "20px",
        "blur": False,
    },
    "castle": {
        "name": "Castle",
        "description": "Castillo medieval de noche — piedra oscura y oro antiguo",
        "bg_main": "#080610",
        "bg_panel": "rgba(10,8,20,245)",
        "bg_card": "rgba(200,164,74,0.06)",
        "bg_card_hover": "rgba(200,164,74,0.14)",
        "accent": "#C8A44A",
        "accent_hover": "#E0BF6A",
        "accent_dim": "rgba(200,164,74,0.16)",
        "text_primary": "#F0E8D0",
        "text_secondary": "rgba(240,232,208,0.62)",
        "text_dim": "rgba(240,232,208,0.32)",
        "border": "rgba(200,164,74,0.24)",
        "border_card": "rgba(200,164,74,0.08)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #12101E, stop:0.5 #0C0A18, stop:1 #080610)",
        "selection_glow": "rgba(200,164,74,0.45)",
        "font_family": "Georgia, 'Times New Roman', serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "14px",
        "panel_radius": "20px",
        "blur": False,
    },
    "vicecity": {
        "name": "Vice City",
        "description": "Miami de noche — neón rosa y violeta oscuro estilo años 80",
        "bg_main": "#0D0A1E",
        "bg_panel": "rgba(13,10,30,242)",
        "bg_card": "rgba(255,26,140,0.07)",
        "bg_card_hover": "rgba(255,26,140,0.17)",
        "accent": "#FF1A8C",
        "accent_hover": "#FF45A8",
        "accent_dim": "rgba(255,26,140,0.18)",
        "text_primary": "#FFE8F8",
        "text_secondary": "rgba(255,232,248,0.62)",
        "text_dim": "rgba(255,232,248,0.30)",
        "border": "rgba(255,26,140,0.28)",
        "border_card": "rgba(255,26,140,0.10)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #2A0A35, stop:0.5 #180618, stop:1 #0D0A1E)",
        "selection_glow": "rgba(255,26,140,0.52)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "16px",
        "panel_radius": "20px",
        "blur": False,
    },
    "coaster": {
        "name": "Coaster",
        "description": "Parque de diversiones de noche — luces de feria y fuegos artificiales",
        "bg_main": "#07091A",
        "bg_panel": "rgba(7,9,26,242)",
        "bg_card": "rgba(255,210,0,0.06)",
        "bg_card_hover": "rgba(255,210,0,0.15)",
        "accent": "#FFD100",
        "accent_hover": "#FFE040",
        "accent_dim": "rgba(255,209,0,0.16)",
        "text_primary": "#FFF8E0",
        "text_secondary": "rgba(255,248,224,0.62)",
        "text_dim": "rgba(255,248,224,0.30)",
        "border": "rgba(255,209,0,0.26)",
        "border_card": "rgba(255,248,224,0.07)",
        "gradient_bg": "qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #0E0C28, stop:0.5 #09091E, stop:1 #07091A)",
        "selection_glow": "rgba(255,209,0,0.45)",
        "font_family": "'Segoe UI', sans-serif",
        "font_family_ui": "'Segoe UI', sans-serif",
        "card_radius": "16px",
        "panel_radius": "20px",
        "blur": False,
    },
}

DEFAULT_THEME = "gold"


class ThemeManager(QObject):
    """Singleton-like manager. Emite theme_changed cuando el tema cambia."""
    theme_changed = pyqtSignal(str)

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        super().__init__()
        self._current = self._load()

    def _load(self) -> str:
        if THEME_FILE.exists():
            try:
                data = json.loads(THEME_FILE.read_text(encoding="utf-8"))
                key = data.get("theme", DEFAULT_THEME)
                if key in THEMES:
                    return key
            except Exception:
                pass
        return DEFAULT_THEME

    def _save(self):
        THEME_FILE.parent.mkdir(parents=True, exist_ok=True)
        THEME_FILE.write_text(
            json.dumps({"theme": self._current}, indent=2), encoding="utf-8")

    @property
    def current_key(self) -> str:
        return self._current

    @property
    def colors(self) -> dict:
        return THEMES[self._current]

    def set_theme(self, key: str):
        if key in THEMES and key != self._current:
            self._current = key
            self._save()
            self.theme_changed.emit(key)

    def __getitem__(self, key: str):
        return THEMES[self._current][key]


# Instancia global accesible desde cualquier módulo
THEME = ThemeManager()