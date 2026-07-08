"""
cheat_manager.py
Gestiona trucos por juego: almacenamiento, activación y escritura de archivos
en formato nativo para cada emulador (PNACH para PCSX2, CHT para RetroArch).
"""
import json
import uuid
from pathlib import Path

CHEATS_FILE = Path("data/cheats.json")

# Sistemas que se lanzan vía RetroArch y usan CHT
RA_SYSTEMS = {"nes", "snes", "n64", "genesis", "dreamcast", "gamecube",
              "gba", "gb", "nds", "ps1"}


# ── Persistencia ───────────────────────────────────────────────────────────────

def _load() -> dict:
    if CHEATS_FILE.exists():
        try:
            return json.loads(CHEATS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _save(data: dict):
    CHEATS_FILE.parent.mkdir(parents=True, exist_ok=True)
    CHEATS_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


# ── API pública ────────────────────────────────────────────────────────────────

def load_game_cheats(rom_path: str) -> dict:
    """Devuelve el dict completo de un juego: {title, system, crc, cheats:[]}."""
    return _load().get(rom_path, {"title": "", "system": "", "crc": "", "cheats": []})


def save_game_cheats(rom_path: str, data: dict):
    """Guarda el dict de trucos de un juego."""
    all_data = _load()
    all_data[rom_path] = data
    _save(all_data)


def add_cheat(rom_path: str, name: str, code: str) -> dict:
    """Añade un truco y devuelve el nuevo entry."""
    data = load_game_cheats(rom_path)
    entry = {
        "id":      str(uuid.uuid4()),
        "name":    name.strip(),
        "code":    _normalize_code(code),
        "enabled": True,
    }
    data.setdefault("cheats", []).append(entry)
    save_game_cheats(rom_path, data)
    return entry


def remove_cheat(rom_path: str, cheat_id: str):
    data = load_game_cheats(rom_path)
    data["cheats"] = [c for c in data.get("cheats", []) if c["id"] != cheat_id]
    save_game_cheats(rom_path, data)


def toggle_cheat(rom_path: str, cheat_id: str, enabled: bool):
    data = load_game_cheats(rom_path)
    for c in data.get("cheats", []):
        if c["id"] == cheat_id:
            c["enabled"] = enabled
            break
    save_game_cheats(rom_path, data)


def set_crc(rom_path: str, crc: str):
    """Guarda el CRC/Game-ID del juego (requerido para PS2 pnach)."""
    data = load_game_cheats(rom_path)
    data["crc"] = crc.strip().upper()
    save_game_cheats(rom_path, data)


def get_active_count(rom_path: str) -> int:
    data = load_game_cheats(rom_path)
    return sum(1 for c in data.get("cheats", []) if c.get("enabled"))


def get_active_cheats(rom_path: str) -> list:
    data = load_game_cheats(rom_path)
    return [c for c in data.get("cheats", []) if c.get("enabled")]


# ── Aplicación en el lanzamiento ──────────────────────────────────────────────

def apply_cheats_for_launch(rom_path: str, system_folder: str,
                            title: str, emulator_exe: str) -> bool:
    """
    Escribe archivos de trucos para el emulador antes de lanzar el juego.
    Devuelve True si se escribió algún archivo.
    system_folder: carpeta del emulador (ps2, nes, snes, …)
    emulator_exe:  ruta al ejecutable que se va a lanzar
    """
    active = get_active_cheats(rom_path)
    if not active:
        return False

    if system_folder == "ps2":
        return _write_pnach(rom_path, active, emulator_exe)
    elif system_folder in RA_SYSTEMS:
        return _write_retroarch_cht(active, title, rom_path, emulator_exe)
    return False


# ── Escritura de archivos ─────────────────────────────────────────────────────

def _write_pnach(rom_path: str, active_cheats: list, pcsx2_exe: str) -> bool:
    """Escribe {crc}.pnach en la carpeta cheats/ de PCSX2."""
    data = load_game_cheats(rom_path)
    crc  = data.get("crc", "").strip()
    if not crc:
        print("[CHEATS] PS2: CRC no configurado — trucos no aplicados")
        return False

    pnach_dir = Path(pcsx2_exe).parent / "cheats"
    pnach_dir.mkdir(parents=True, exist_ok=True)
    pnach_path = pnach_dir / f"{crc.upper()}.pnach"

    lines = [f"gametitle={data.get('title', 'Unknown')}",
             "comment=Manor Arcade", ""]

    for cheat in active_cheats:
        code = cheat["code"].replace(" ", "").replace("\n", "")
        # GameShark PS2: pares de 8 hex → "XXXXXXXX YYYYYYYY"
        pairs = [code[i:i+16] for i in range(0, len(code), 16) if len(code[i:i+16]) == 16]
        for pair in pairs:
            addr = pair[:8]
            val  = pair[8:]
            lines.append(f"// {cheat['name']}")
            lines.append(f"patch=1,EE,{addr},word,{val}")
        lines.append("")

    try:
        pnach_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"[CHEATS] PS2: escrito {pnach_path}")
        return True
    except Exception as e:
        print(f"[CHEATS] PS2: error escribiendo pnach: {e}")
        return False


def _write_retroarch_cht(active_cheats: list, title: str,
                         rom_path: str, ra_exe: str) -> bool:
    """Escribe {game_name}.cht en la carpeta cheats/ de RetroArch."""
    ra_dir    = Path(ra_exe).parent
    cheat_dir = ra_dir / "cheats"
    cheat_dir.mkdir(parents=True, exist_ok=True)

    # Nombre seguro: igual al ROM sin extensión
    rom_stem = Path(rom_path).stem
    cht_path = cheat_dir / f"{rom_stem}.cht"

    n = len(active_cheats)
    lines = [f"cheats = {n}", ""]

    for i, cheat in enumerate(active_cheats):
        lines.append(f'cheat{i}_desc = "{cheat["name"]}"')
        lines.append(f'cheat{i}_code = "{cheat["code"]}"')
        lines.append(f'cheat{i}_enable = true')
        lines.append("")

    try:
        cht_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"[CHEATS] RetroArch: escrito {cht_path}")
        return True
    except Exception as e:
        print(f"[CHEATS] RetroArch: error escribiendo cht: {e}")
        return False


# ── Utilidades ────────────────────────────────────────────────────────────────

def _normalize_code(code: str) -> str:
    """Normaliza un código de trucos: mayúsculas, un espacio a los 8 chars."""
    code = code.strip().upper()
    # Eliminar separadores y reagrupar en pares de 8
    raw = code.replace(" ", "").replace("-", "").replace("\n", "")
    parts = []
    for i in range(0, len(raw), 16):
        chunk = raw[i:i+16]
        if len(chunk) == 16:
            parts.append(f"{chunk[:8]} {chunk[8:]}")
        elif chunk:
            parts.append(chunk)
    return "\n".join(parts) if parts else code


def system_cheat_note(system_folder: str) -> str:
    """Devuelve una nota informativa sobre cómo se aplican los trucos."""
    if system_folder == "ps2":
        return ("Los trucos se escriben como archivo .pnach en la carpeta de PCSX2. "
                "Introduce el CRC del juego (lo ves en el título de PCSX2 al cargarlo).")
    if system_folder in RA_SYSTEMS:
        return ("Los trucos se guardan como archivo .cht en la carpeta de RetroArch "
                "y se cargan automáticamente al iniciar el juego.")
    return "Los trucos se guardan. La compatibilidad depende del emulador."
