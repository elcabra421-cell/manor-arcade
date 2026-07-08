"""
license_manager.py — Validación de licencias contra torrescustommanor.com
"""
import hashlib
import json
import os
import platform
import ssl
import subprocess
import sys
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE

# ── Configuración ──────────────────────────────────────────────────────────────
_API_BASE   = "https://torrescustommanor.com/manor/api"
_API_SECRET = "TCM_MANOR_2025_SECRET_XK9"   # debe coincidir con config.php
_LICENSE_FILE = Path("data/license.dat")
_GRACE_DAYS   = 7    # días sin internet antes de bloquear
_TIMEOUT      = 6    # segundos de timeout por petición

# Clave XOR para ofuscar el archivo local (no es cifrado fuerte, dificulta edición manual)
_XOR_KEY = b"TorresCustomManor2025_MA"


# ── Utilidades internas ────────────────────────────────────────────────────────

def _xor(data: bytes) -> bytes:
    k = _XOR_KEY
    return bytes(data[i] ^ k[i % len(k)] for i in range(len(data)))



def _post(endpoint: str, params: dict) -> dict:
    params["secret"] = _API_SECRET
    body = json.dumps(params).encode()
    req  = urllib.request.Request(
        f"{_API_BASE}/{endpoint}",
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "User-Agent": "ManorArcade/1.0",
            "Accept": "application/json",
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT, context=_SSL_CTX) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError:
        raise
    except Exception:
        raise


# ── Machine ID ────────────────────────────────────────────────────────────────

def get_machine_id() -> str:
    """Genera un ID único de la máquina basado en hardware."""
    try:
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        cpu_out = subprocess.check_output(
            "wmic cpu get ProcessorId /value", shell=True,
            creationflags=flags, stderr=subprocess.DEVNULL
        ).decode(errors="ignore")
        cpu_id = next(
            (l.split("=")[1].strip() for l in cpu_out.splitlines() if "ProcessorId=" in l), ""
        )
        board_out = subprocess.check_output(
            "wmic baseboard get SerialNumber /value", shell=True,
            creationflags=flags, stderr=subprocess.DEVNULL
        ).decode(errors="ignore")
        board_id = next(
            (l.split("=")[1].strip() for l in board_out.splitlines() if "SerialNumber=" in l), ""
        )
        raw = f"{cpu_id}|{board_id}"
    except Exception:
        raw = platform.node()
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


# ── Almacenamiento local ───────────────────────────────────────────────────────

def _save(key: str, status: str):
    data = json.dumps({
        "key":        key,
        "machine_id": get_machine_id(),
        "last_ok":    int(time.time()),
        "status":     status,
    }).encode()
    _LICENSE_FILE.parent.mkdir(parents=True, exist_ok=True)
    _LICENSE_FILE.write_bytes(_xor(data))


def _load() -> dict | None:
    if not _LICENSE_FILE.exists():
        return None
    try:
        return json.loads(_xor(_LICENSE_FILE.read_bytes()).decode())
    except Exception:
        return None


# ── API pública ────────────────────────────────────────────────────────────────

def activate(key: str) -> tuple[bool, str]:
    """
    Activa una clave nueva.
    Retorna (éxito, mensaje_clave).
    Mensajes: activated | already_mine | already_bound | invalid | banned | no_internet | error
    """
    key = key.strip().upper()
    try:
        result = _post("activate.php", {
            "key":        key,
            "machine_id": get_machine_id(),
        })
        status = result.get("status", "error")
        if status in ("activated", "already_mine"):
            _save(key, "ok")
            return True, "activated"
        if status == "rate_limited":
            return False, "rate_limited"
        return False, status
    except Exception:
        return False, "no_internet"


def validate() -> tuple[bool, str]:
    """
    Valida la licencia guardada.
    Retorna (válida, mensaje_clave).
    Mensajes: ok | offline_grace | no_license | invalid | banned | wrong_machine |
              offline_expired | error
    """
    local = _load()
    if not local:
        return False, "no_license"

    key        = local.get("key", "")
    machine_id = get_machine_id()

    try:
        result = _post("validate.php", {
            "key":        key,
            "machine_id": machine_id,
        })
        status = result.get("status", "error")
        if status == "ok":
            _save(key, "ok")
            return True, "ok"
        return False, status

    except urllib.error.HTTPError as e:
        if e.code == 429:
            # Rate limited — tratar como sin internet, aplicar gracia si hay licencia válida
            days_offline = (time.time() - local.get("last_ok", 0)) / 86400
            if local.get("status") == "ok" and days_offline <= _GRACE_DAYS:
                return True, "offline_grace"
            return False, "rate_limited"
        # Otro error HTTP del servidor (500, etc.) — no activar gracia
        return False, "error"
    except Exception:
        # Sin internet o timeout real — modo gracia
        days_offline = (time.time() - local.get("last_ok", 0)) / 86400
        if local.get("status") == "ok" and days_offline <= _GRACE_DAYS:
            return True, "offline_grace"
        return False, "offline_expired"


def get_saved_key() -> str:
    local = _load()
    return local.get("key", "") if local else ""
