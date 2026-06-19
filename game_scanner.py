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


def scan_games(system_name: str) -> list[dict]:
    """Escanea la carpeta del sistema y devuelve lista de juegos.
    Busca tanto en la carpeta raíz como en subcarpetas de un nivel
    (útil para juegos de PS2/GameCube/Wii que tienen su propio directorio)."""
    games = []
    folder = ROMS_FOLDER / system_name

    if not folder.exists():
        return games

    valid_ext = EXTENSIONS.get(system_name, [])
    seen = set()  # evitar duplicados si hay cue+bin del mismo juego

    def _add(file: Path):
        key = file.stem.lower()
        if key not in seen:
            seen.add(key)
            games.append({
                "title": file.stem,
                "rom":   str(file),
            })

    # Archivos directos en la carpeta del sistema
    for file in folder.iterdir():
        if file.is_file() and file.suffix.lower() in valid_ext:
            _add(file)
        # Subcarpeta de un nivel: buscar el ISO/BIN principal dentro
        elif file.is_dir():
            for sub in file.iterdir():
                if sub.is_file() and sub.suffix.lower() in valid_ext:
                    _add(sub)
                    break  # un archivo por carpeta (el primero válido)

    return sorted(games, key=lambda x: x["title"].lower())


def get_all_systems() -> list[str]:
    """Retorna los sistemas que tienen al menos una ROM."""
    systems = []
    for system in EXTENSIONS:
        if scan_games(system):
            systems.append(system)
    return systems