"""
updater.py — Verificación y descarga de actualizaciones de Manor Arcade.
Soporta manifiestos JSON propios y GitHub Releases API.

Flujo:
  1. UpdateChecker (QThread) → compara versiones → emite update_available(manifest)
  2. UpdateDownloader (QThread) → descarga con progreso → emite finished(path)
  3. apply_update(zip_path) → escribe helper .bat + cierra la app
"""
import hashlib
import json
import re
import shutil
import sys
import os
import tempfile
from pathlib import Path

import requests
from PyQt6.QtCore import QThread, pyqtSignal

from version import VERSION, UPDATE_MANIFEST_URL

TIMEOUT          = 15       # segundos para la petición de manifiesto
DOWNLOAD_TIMEOUT = 120      # segundos para la descarga completa
CHECK_INTERVAL   = 86400    # 24 h entre comprobaciones automáticas

_LAST_CHECK_FILE = Path("data/last_update_check.txt")
_UPDATE_DIR      = Path("data/update_cache")


# ── Comparación semántica de versiones ────────────────────────────────────────

def _parse(v: str) -> tuple:
    """'1.2.3' → (1, 2, 3)  |  '0.4' → (0, 4, 0)"""
    parts = re.split(r"[.\-]", str(v).strip().lstrip("v"))
    result = []
    for p in parts[:3]:
        try:
            result.append(int(p))
        except ValueError:
            result.append(0)
    while len(result) < 3:
        result.append(0)
    return tuple(result)


def is_newer(remote: str, local: str = VERSION) -> bool:
    return _parse(remote) > _parse(local)


# ── Resolución del manifiesto ─────────────────────────────────────────────────

def _fetch_manifest(url: str) -> dict:
    """Descarga y normaliza el manifiesto desde la URL dada."""
    r = requests.get(url, timeout=TIMEOUT,
                     headers={"User-Agent": f"ManorArcade/{VERSION}"})
    r.raise_for_status()
    data = r.json()

    # GitHub Releases API: campos distintos
    if "tag_name" in data:
        version  = data["tag_name"].lstrip("v")
        changelog = data.get("body", "")
        # Buscar asset .zip en la lista de assets
        assets = data.get("assets", [])
        zip_asset = next(
            (a for a in assets if a["name"].lower().endswith(".zip")), None
        )
        download_url = zip_asset["browser_download_url"] if zip_asset else ""
        return {"version": version, "changelog": changelog,
                "download_url": download_url, "checksum": ""}

    # Formato propio
    return {
        "version":      str(data.get("version", "")),
        "changelog":    str(data.get("changelog", "")),
        "download_url": str(data.get("download_url", "")),
        "checksum":     str(data.get("checksum", "")),
    }


# ── Hilo de verificación ──────────────────────────────────────────────────────

class UpdateChecker(QThread):
    """Verifica si hay una actualización disponible en background."""

    update_available = pyqtSignal(dict)   # emitido si hay versión más nueva
    up_to_date       = pyqtSignal(str)    # emitido con la versión remota actual
    check_failed     = pyqtSignal(str)    # emitido con mensaje de error

    def __init__(self, url: str = "", parent=None):
        super().__init__(parent)
        self._url = url or UPDATE_MANIFEST_URL

    def run(self):
        if not self._url:
            self.check_failed.emit("URL de actualización no configurada.")
            return
        try:
            manifest = _fetch_manifest(self._url)
            remote   = manifest.get("version", "")
            if not remote:
                self.check_failed.emit("El servidor no devolvió una versión válida.")
                return
            _save_last_check()
            if is_newer(remote):
                self.update_available.emit(manifest)
            else:
                self.up_to_date.emit(remote)
        except requests.exceptions.ConnectionError:
            self.check_failed.emit("Sin conexión a internet.")
        except requests.exceptions.Timeout:
            self.check_failed.emit("Tiempo de espera agotado al verificar actualizaciones.")
        except Exception as e:
            self.check_failed.emit(f"Error: {str(e)[:80]}")


# ── Hilo de descarga ──────────────────────────────────────────────────────────

class UpdateDownloader(QThread):
    """Descarga el ZIP de la actualización con progreso."""

    progress    = pyqtSignal(int)    # 0-100
    speed_label = pyqtSignal(str)    # "1.2 MB/s  (4.5 / 12.0 MB)"
    finished_ok = pyqtSignal(str)    # ruta local del ZIP descargado
    failed      = pyqtSignal(str)    # mensaje de error

    def __init__(self, url: str, checksum: str = "", parent=None):
        super().__init__(parent)
        self._url      = url
        self._checksum = checksum
        self._stop     = False

    def stop(self):
        self._stop = True

    def run(self):
        _UPDATE_DIR.mkdir(parents=True, exist_ok=True)
        dest = _UPDATE_DIR / _filename_from_url(self._url)

        try:
            r = requests.get(self._url, stream=True, timeout=DOWNLOAD_TIMEOUT,
                             headers={"User-Agent": f"ManorArcade/{VERSION}"})
            r.raise_for_status()

            total = int(r.headers.get("content-length", 0))
            done  = 0
            import time
            t0 = time.time()

            with open(dest, "wb") as f:
                for chunk in r.iter_content(65536):
                    if self._stop:
                        dest.unlink(missing_ok=True)
                        self.failed.emit("Descarga cancelada.")
                        return
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        self.progress.emit(int(done / total * 100))
                    elapsed = time.time() - t0 or 0.001
                    speed   = done / elapsed
                    self.speed_label.emit(
                        f"{_fmt_size(speed)}/s  "
                        f"({_fmt_size(done)} / {_fmt_size(total)})"
                    )

            self.progress.emit(100)

            # Verificar checksum opcional
            if self._checksum and ":" in self._checksum:
                algo, expected = self._checksum.split(":", 1)
                if not _verify_checksum(dest, algo, expected):
                    dest.unlink(missing_ok=True)
                    self.failed.emit("Error de integridad: el archivo descargado está corrupto.")
                    return

            self.finished_ok.emit(str(dest))

        except requests.exceptions.ConnectionError:
            self.failed.emit("Conexión perdida durante la descarga.")
        except Exception as e:
            self.failed.emit(f"Error de descarga: {str(e)[:80]}")


# ── Aplicar actualización ─────────────────────────────────────────────────────

def apply_update(zip_path: str) -> bool:
    """
    Escribe un script PowerShell que:
      1. Espera a que ManorArcade.exe se cierre
      2. Extrae el ZIP sobre el directorio actual
      3. Reinicia ManorArcade.exe

    Luego lanza el script en background y devuelve True para que la app se cierre.
    """
    if getattr(sys, "frozen", False):
        app_dir  = Path(sys.executable).parent
        exe_name = Path(sys.executable).name
    else:
        app_dir  = Path(os.path.abspath(__file__)).parent
        exe_name = "ManorArcade.exe"

    script_path = app_dir / "_manor_update_helper.ps1"
    zip_abs     = str(Path(zip_path).absolute())

    ps_script = f"""
$ErrorActionPreference = 'Stop'
$appDir  = '{str(app_dir).replace("'", "''")}'
$zipFile = '{zip_abs.replace("'", "''")}'
$exeName = '{exe_name}'

# Esperar a que el proceso principal termine (máximo 30 s)
$deadline = (Get-Date).AddSeconds(30)
while ((Get-Process -Name ([System.IO.Path]::GetFileNameWithoutExtension($exeName)) -ErrorAction SilentlyContinue) -and (Get-Date) -lt $deadline) {{
    Start-Sleep -Milliseconds 500
}}

# Extraer ZIP sobre el directorio de la app
try {{
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::OpenRead($zipFile)
    foreach ($entry in $zip.Entries) {{
        $destPath = Join-Path $appDir $entry.FullName
        if ($entry.Name -eq '') {{
            # Directorio
            [System.IO.Directory]::CreateDirectory($destPath) | Out-Null
        }} else {{
            $destDir = [System.IO.Path]::GetDirectoryName($destPath)
            [System.IO.Directory]::CreateDirectory($destDir) | Out-Null
            [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $destPath, $true)
        }}
    }}
    $zip.Dispose()
}} catch {{
    Write-Error "Error extrayendo ZIP: $_"
    exit 1
}}

# Limpiar ZIP temporal
Remove-Item -Force $zipFile -ErrorAction SilentlyContinue

# Reiniciar la app
$exePath = Join-Path $appDir $exeName
if (Test-Path $exePath) {{
    Start-Process -FilePath $exePath -WorkingDirectory $appDir
}}
"""

    try:
        script_path.write_text(ps_script, encoding="utf-8")
        import subprocess
        subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-ExecutionPolicy", "Bypass", "-File", str(script_path)],
            cwd=str(app_dir),
            creationflags=subprocess.CREATE_NO_WINDOW
            if sys.platform == "win32" else 0
        )
        return True
    except Exception as e:
        print(f"[UPDATER] Error aplicando actualización: {e}")
        return False


# ── Comprobación automática (periodicidad) ────────────────────────────────────

def should_auto_check() -> bool:
    """Devuelve True si han pasado más de CHECK_INTERVAL segundos desde la última comprobación."""
    if not UPDATE_MANIFEST_URL:
        return False
    if not _LAST_CHECK_FILE.exists():
        return True
    try:
        import time
        last = float(_LAST_CHECK_FILE.read_text(encoding="utf-8").strip())
        return (time.time() - last) > CHECK_INTERVAL
    except Exception:
        return True


def _save_last_check():
    import time
    _LAST_CHECK_FILE.parent.mkdir(parents=True, exist_ok=True)
    _LAST_CHECK_FILE.write_text(str(time.time()), encoding="utf-8")


# ── Utilidades ────────────────────────────────────────────────────────────────

def _filename_from_url(url: str) -> str:
    name = url.split("/")[-1].split("?")[0]
    return name if name.endswith(".zip") else "ManorArcade_update.zip"


def _fmt_size(b: float) -> str:
    if b >= 1024 ** 3:
        return f"{b/(1024**3):.1f} GB"
    if b >= 1024 ** 2:
        return f"{b/(1024**2):.1f} MB"
    if b >= 1024:
        return f"{b/1024:.0f} KB"
    return f"{b:.0f} B"


def _verify_checksum(path: Path, algo: str, expected: str) -> bool:
    try:
        h = hashlib.new(algo.lower())
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest().lower() == expected.lower()
    except Exception:
        return False
