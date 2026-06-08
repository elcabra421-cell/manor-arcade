from pathlib import Path

ROMS_FOLDER = Path("roms")

EXTENSIONS = {
    "ps2": [".iso"],
    "ps1": [".bin", ".cue", ".iso"],
    "n64": [".z64", ".n64", ".v64"],
    "snes": [".sfc", ".smc"],
    "gamecube": [".iso", ".gcm"],
    "psp": [".iso", ".cso"]
}


def scan_games(system_name):

    games = []

    system_folder = ROMS_FOLDER / system_name

    if not system_folder.exists():
        return games

    valid_extensions = EXTENSIONS.get(system_name, [])

    for file in system_folder.iterdir():

        if file.is_file():

            if file.suffix.lower() in valid_extensions:

                games.append({
                    "title": file.stem,
                    "rom": str(file)
                })

    return sorted(games, key=lambda x: x["title"])