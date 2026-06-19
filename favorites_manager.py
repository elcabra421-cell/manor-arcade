"""
favorites_manager.py
Gestiona favoritos e historial de juegos con persistencia en JSON.
"""

import json
from pathlib import Path
from datetime import datetime

DATA_FILE = Path("data/user_data.json")


def _load() -> dict:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {"favorites": [], "history": []}


def _save(data: dict):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ── FAVORITOS ──────────────────────────────────────────────────────────────────

def is_favorite(rom_path: str) -> bool:
    return any(f["rom"] == rom_path for f in _load()["favorites"])


def toggle_favorite(title: str, system: str, rom_path: str, cover_path: str | None = None) -> bool:
    """Agrega o quita de favoritos. Retorna True si quedó como favorito."""
    data = _load()
    existing = next((i for i, f in enumerate(data["favorites"]) if f["rom"] == rom_path), None)

    if existing is not None:
        data["favorites"].pop(existing)
        _save(data)
        return False
    else:
        data["favorites"].append({
            "title": title,
            "system": system,
            "rom": rom_path,
            "cover": cover_path,
            "added": datetime.now().isoformat()
        })
        _save(data)
        return True


def get_favorites() -> list[dict]:
    return _load()["favorites"]


# ── HISTORIAL ─────────────────────────────────────────────────────────────────

MAX_HISTORY = 30


def register_play(title: str, system: str, rom_path: str, cover_path: str | None = None):
    """Registra una partida. Mueve al inicio si ya existía."""
    data = _load()
    history = data["history"]

    # Quita entrada duplicada si existe
    history = [h for h in history if h["rom"] != rom_path]

    history.insert(0, {
        "title": title,
        "system": system,
        "rom": rom_path,
        "cover": cover_path,
        "last_played": datetime.now().isoformat()
    })

    data["history"] = history[:MAX_HISTORY]
    _save(data)


def get_history() -> list[dict]:
    return _load()["history"]


def clear_history():
    data = _load()
    data["history"] = []
    _save(data)