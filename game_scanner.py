"""
game_scanner.py
Escanea carpetas de ROMs por sistema.
Estructura esperada: roms/<sistema>/<archivos>
"""
from pathlib import Path

ROMS_FOLDER = Path("roms")

EXTENSIONS = {
    "ps2":      [".iso", ".bin", ".chd", ".zip"],
    "ps1":      [".bin", ".cue", ".iso", ".img", ".pbp", ".chd", ".zip"],
    "n64":      [".z64", ".n64", ".v64", ".zip", ".7z"],
    "snes":     [".sfc", ".smc", ".zip", ".7z"],
    "nes":      [".nes", ".zip", ".7z"],
    "gamecube": [".iso", ".gcm", ".rvz", ".wbfs", ".chd", ".zip"],
    "wii":      [".iso", ".wbfs", ".rvz", ".chd", ".zip"],
    "psp":      [".iso", ".cso", ".pbp", ".chd", ".zip"],
    "gba":      [".gba", ".zip", ".7z"],
    "gb":       [".gb", ".gbc", ".zip", ".7z"],
    "nds":      [".nds", ".zip", ".7z"],
    "genesis":  [".md", ".bin", ".smd", ".zip", ".7z", ".gen"],
    "dreamcast":[".cdi", ".gdi", ".chd", ".zip"],
}

# Nombre bonito para mostrar en la UI
DISPLAY_NAMES = {
    "ps2":      "PlayStation 2",
    "ps1":      "PlayStation",
    "n64":      "Nintendo 64",
    "snes":     "Super Nintendo",
    "nes":      "Nintendo",
    "gamecube": "GameCube",
    "wii":      "Wii",
    "psp":      "PSP",
    "gba":      "Game Boy Advance",
    "nds":      "Nintendo DS",
    "genesis":  "Sega Genesis",
    "dreamcast":"Dreamcast",
}


# ── Caché con invalidación por mtime ─────────────────────────────────────────
# Formato: system_name → (mtime_float, games_list)
# Si la carpeta no cambió (mismo mtime) devuelve el resultado anterior
# al instante sin tocar el disco. Invalida automáticamente cuando se
# añaden/quitan ROMs.
_scan_cache: dict[str, tuple[float, list[dict]]] = {}


def scan_games(system_name: str) -> list[dict]:
    """Escanea la carpeta del sistema y devuelve lista de juegos.
    Busca tanto en la carpeta raíz como en subcarpetas de un nivel
    (útil para juegos de PS2/GameCube/Wii que tienen su propio directorio).
    Resultados cacheados por mtime — segunda llamada es O(1)."""
    folder = ROMS_FOLDER / system_name

    if not folder.exists():
        return []

    # Intentar invalidar por mtime antes de escanear
    try:
        mtime = folder.stat().st_mtime
        cached = _scan_cache.get(system_name)
        if cached is not None and cached[0] == mtime:
            return cached[1]
    except OSError:
        pass

    games: list[dict] = []
    valid_ext = EXTENSIONS.get(system_name, [])
    seen: set[str] = set()

    def _add(file: Path):
        key = file.stem.lower()
        if key not in seen:
            seen.add(key)
            games.append({"title": file.stem, "rom": str(file)})

    for file in folder.iterdir():
        if file.is_file() and file.suffix.lower() in valid_ext:
            _add(file)
        elif file.is_dir():
            for sub in file.iterdir():
                if sub.is_file() and sub.suffix.lower() in valid_ext:
                    _add(sub)
                    break

    result = sorted(games, key=lambda x: x["title"].lower())
    try:
        _scan_cache[system_name] = (folder.stat().st_mtime, result)
    except OSError:
        pass
    return result


def invalidate_scan_cache(system_name: str | None = None):
    """Fuerza re-escaneo en la próxima llamada. Llamar tras añadir/quitar ROMs."""
    if system_name:
        _scan_cache.pop(system_name, None)
    else:
        _scan_cache.clear()


def get_all_systems() -> list[str]:
    """Retorna los sistemas que tienen al menos una ROM."""
    systems = []
    for system in EXTENSIONS:
        if scan_games(system):
            systems.append(system)
    return systems