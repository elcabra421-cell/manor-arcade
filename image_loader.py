"""
image_loader.py
Carga asíncrona de portadas de juegos.

QImage se escala en el thread background; QPixmap.fromImage() se crea
en el main thread cuando llega la señal — nunca bloquea la UI.
"""
import queue
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImageReader, QImage
from PyQt6.QtCore import Qt

from game_card import CARD_W, CARD_H

# ── Caché global: cover_path → QImage ya escalada ────────────────────────────
# Escrita desde el thread background, leída desde cualquier thread.
# Las operaciones de dict de CPython son atómicas (GIL), así que es safe.
_cache: dict[str, QImage] = {}
MAX_CACHE = 300


def get_cached(path: str) -> QImage | None:
    return _cache.get(path)


def _put_cache(path: str, img: QImage):
    _cache[path] = img
    if len(_cache) > MAX_CACHE:
        try:
            del _cache[next(iter(_cache))]
        except (StopIteration, KeyError):
            pass


def clear_cache():
    _cache.clear()


class ImageLoader(QThread):
    """
    Worker thread que carga imágenes del disco sin bloquear la UI.

    Uso:
        loader.enqueue(rom_key, cover_path)
        loader.image_ready.connect(mi_slot)   # slot(rom_key: str, img: QImage)
        loader.start()
    """
    image_ready = pyqtSignal(str, object)   # (rom_key, QImage)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._q: queue.SimpleQueue = queue.SimpleQueue()
        self._gen = 0

    # ── API pública ───────────────────────────────────────────────────────────

    def enqueue(self, rom_key: str, cover_path: str):
        """Solicita cargar una imagen. No bloquea."""
        self._q.put((rom_key, cover_path, self._gen))

    def cancel_all(self):
        """
        Cancela todas las solicitudes pendientes.
        Llamar al cambiar de sistema para que el loader no siga
        procesando imágenes de la consola anterior.
        """
        self._gen += 1
        while True:
            try:
                self._q.get_nowait()
            except Exception:
                break

    def stop(self):
        self._q.put(None)
        self.wait(500)

    # ── Loop del thread ───────────────────────────────────────────────────────

    def run(self):
        while True:
            item = self._q.get()
            if item is None:
                return
            rom_key, cover_path, gen = item
            if gen != self._gen:
                continue
            try:
                # Si ya está en caché, emitir directamente
                cached = _cache.get(cover_path)
                if cached is not None:
                    if gen == self._gen:
                        self.image_ready.emit(rom_key, cached)
                    continue

                reader = QImageReader(cover_path)
                reader.setAutoTransform(True)
                img = reader.read()
                if img.isNull() or gen != self._gen:
                    continue

                # Escalar en background — aquí va la operación costosa
                scaled = img.scaled(
                    CARD_W, CARD_H,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                if scaled.width() > CARD_W or scaled.height() > CARD_H:
                    x = (scaled.width()  - CARD_W) // 2
                    y = (scaled.height() - CARD_H) // 2
                    scaled = scaled.copy(x, y, CARD_W, CARD_H)

                if gen == self._gen:
                    _put_cache(cover_path, scaled)
                    self.image_ready.emit(rom_key, scaled)

            except Exception:
                pass
