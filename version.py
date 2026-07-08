"""
version.py — Versión actual y URL de actualización de Manor Arcade.
Edita UPDATE_MANIFEST_URL para apuntar a tu servidor de actualizaciones.
"""

# ── Versión de esta instalación ────────────────────────────────────────────────
VERSION = "0.3"

# ── URL del manifiesto JSON de actualizaciones ─────────────────────────────────
# Deja vacío ("") para desactivar las actualizaciones automáticas.
#
# Formato esperado del JSON en esa URL:
#   {
#     "version":      "0.4",
#     "download_url": "https://tu-servidor.com/ManorArcade-0.4.zip",
#     "changelog":    "- Novedad 1\n- Novedad 2",
#     "checksum":     "sha256:abc123..."   <- opcional
#   }
#
# También se admite la API de GitHub Releases (detectado automáticamente):
#   https://api.github.com/repos/USUARIO/REPOSITORIO/releases/latest
#
UPDATE_MANIFEST_URL = ""
