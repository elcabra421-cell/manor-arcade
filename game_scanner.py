from pathlib import Path

# Carpeta principal de ROMs
ROMS_FOLDER = Path("roms")

# Extensiones soportadas por sistema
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

    print("\n==============================")
    print(f"Sistema: {system_name}")
    print(f"Buscando en: {system_folder.resolve()}")
    print("==============================")

    # Verificar que exista la carpeta
    if not system_folder.exists():
        print("❌ La carpeta no existe")
        return games

    valid_extensions = EXTENSIONS.get(system_name, [])

    print("Extensiones válidas:", valid_extensions)

    # Recorrer archivos
    for file in system_folder.iterdir():

        print("Encontrado:", file.name)

        if file.is_file():

            if file.suffix.lower() in valid_extensions:

                print("✅ Juego agregado:", file.stem)
                games.append(file.stem)

            else:

                print("⚠ Extensión no soportada:", file.suffix)

    print(f"Total juegos encontrados: {len(games)}")

    return sorted(games)