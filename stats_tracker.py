"""
stats_tracker.py
Registra y consulta estadísticas de sesiones de juego.
Datos persistidos en data/stats.json
"""
import json
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

STATS_FILE = Path("data/stats.json")


# ── Persistencia ───────────────────────────────────────────────────────────────

def _load() -> dict:
    if STATS_FILE.exists():
        try:
            return json.loads(STATS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"sessions": []}


def _save(data: dict):
    STATS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATS_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


# ── API de sesiones ────────────────────────────────────────────────────────────

def start_session(rom: str, title: str, system: str) -> str:
    """Inicia una sesión. Devuelve el ID (timestamp) para pasarlo a end_session."""
    now = time.time()
    session_id = f"{now:.3f}"
    data = _load()
    data["sessions"].append({
        "id":       session_id,
        "rom":      rom,
        "title":    title,
        "system":   system,
        "start":    now,
        "duration": 0,
        "finished": False,
    })
    _save(data)
    return session_id


def end_session(session_id: str):
    """Finaliza la sesión registrando la duración real."""
    if not session_id:
        return
    data = _load()
    now = time.time()
    for s in data["sessions"]:
        if s.get("id") == session_id and not s.get("finished"):
            s["duration"] = max(0.0, now - s["start"])
            s["finished"] = True
            break
    _save(data)


# ── Estadísticas ───────────────────────────────────────────────────────────────

def get_stats() -> dict:
    """Devuelve un dict con todas las estadísticas calculadas."""
    data = _load()
    # Solo sesiones terminadas con al menos 10 segundos de juego
    sessions = [
        s for s in data.get("sessions", [])
        if s.get("finished") and s.get("duration", 0) >= 10
    ]

    total_seconds  = sum(s["duration"] for s in sessions)
    total_sessions = len(sessions)

    # Tiempo de hoy
    today = datetime.now().date()
    today_seconds = sum(
        s["duration"] for s in sessions
        if datetime.fromtimestamp(s["start"]).date() == today
    )

    # Juegos únicos
    unique_games = len({s["rom"] for s in sessions})

    # Más jugados (por tiempo total)
    game_acc: dict = defaultdict(lambda: {
        "title": "", "system": "", "total_seconds": 0.0, "play_count": 0
    })
    for s in sessions:
        key = s["rom"]
        game_acc[key]["title"]         = s["title"]
        game_acc[key]["system"]        = s["system"]
        game_acc[key]["total_seconds"] += s["duration"]
        game_acc[key]["play_count"]    += 1

    most_played = sorted(
        [{"rom": k, **v} for k, v in game_acc.items()],
        key=lambda x: x["total_seconds"], reverse=True
    )[:8]

    # Sesiones recientes (más nueva primero)
    recent = sorted(sessions, key=lambda x: x["start"], reverse=True)[:10]

    # Consola favorita (por tiempo)
    console_time: dict = defaultdict(float)
    for s in sessions:
        console_time[s["system"]] += s["duration"]
    favorite_console = (
        max(console_time, key=console_time.__getitem__)
        if console_time else None
    )

    return {
        "total_seconds":    total_seconds,
        "total_sessions":   total_sessions,
        "unique_games":     unique_games,
        "today_seconds":    today_seconds,
        "most_played":      most_played,
        "recent_sessions":  recent,
        "favorite_console": favorite_console,
        "console_times":    dict(console_time),
    }


# ── Helpers de formato ─────────────────────────────────────────────────────────

def fmt_time(seconds: float) -> str:
    """2h 34m / 45m / <1m"""
    s = int(seconds)
    if s < 60:
        return "<1m"
    h = s // 3600
    m = (s % 3600) // 60
    if h > 0:
        return f"{h}h {m}m" if m else f"{h}h"
    return f"{m}m"


def fmt_date(timestamp: float) -> str:
    """Hoy / Ayer / DD/MM/YYYY"""
    dt   = datetime.fromtimestamp(timestamp).date()
    today = datetime.now().date()
    diff = (today - dt).days
    if diff == 0:
        return "Hoy"
    if diff == 1:
        return "Ayer"
    return dt.strftime("%d/%m/%Y")
