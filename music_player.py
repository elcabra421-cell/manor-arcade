"""
music_player.py
Reproductor de música de fondo para Manor Arcade.
Reproduce archivos de assets/music/ en orden aleatorio, en bucle continuo.
Configurable desde Ajustes: activar/desactivar y volumen.
"""

import random
from pathlib import Path
from PyQt6.QtCore import QUrl
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput

MUSIC_DIR = Path("assets/music")
SUPPORTED_EXT = (".mp3", ".ogg", ".wav", ".m4a", ".flac")


class MusicPlayer:
    """Gestiona la reproducción aleatoria de música de fondo."""

    def __init__(self):
        self._audio_out = QAudioOutput()
        self._player = QMediaPlayer()
        self._player.setAudioOutput(self._audio_out)
        self._player.mediaStatusChanged.connect(self._on_status_changed)

        self._playlist: list[Path] = []
        self._history: list[Path] = []
        self._enabled = True
        self._volume = 0.5
        self._was_playing_before_pause = False

        self._load_playlist()
        self._audio_out.setVolume(self._volume)

    # ── Playlist ─────────────────────────────────────────────────────────

    def _load_playlist(self):
        self._playlist = []
        if MUSIC_DIR.exists():
            for f in MUSIC_DIR.iterdir():
                if f.is_file() and f.suffix.lower() in SUPPORTED_EXT:
                    self._playlist.append(f)

    def has_tracks(self) -> bool:
        return len(self._playlist) > 0

    # ── Reproducción ─────────────────────────────────────────────────────

    def start(self):
        """Inicia la reproducción aleatoria si está habilitada."""
        if not self._enabled or not self.has_tracks():
            return
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            return
        self._play_random()

    def _play_random(self):
        if not self._playlist:
            return
        # Evitar repetir la última pista si hay más de una disponible
        choices = self._playlist
        if len(self._playlist) > 1 and self._history:
            choices = [t for t in self._playlist if t != self._history[-1]]

        track = random.choice(choices)
        self._history.append(track)
        if len(self._history) > 10:
            self._history.pop(0)

        self._player.setSource(QUrl.fromLocalFile(str(track.absolute())))
        self._player.play()

    def _on_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._play_random()

    def stop(self):
        self._player.stop()

    def pause_for_game(self):
        """Pausa la música al lanzar un juego/emulador. Idempotente — safe si se llama varias veces."""
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._was_playing_before_pause = True
            self._player.pause()
        # Si ya está pausada/detenida no sobrescribe el flag

    def resume_after_game(self):
        """Reanuda la música al volver del emulador, si estaba sonando."""
        if not self._enabled:
            return
        if self._was_playing_before_pause:
            self._player.play()
        elif self.has_tracks() and self._player.playbackState() == QMediaPlayer.PlaybackState.StoppedState:
            self._play_random()

    # ── Configuración ────────────────────────────────────────────────────

    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        if enabled:
            # Si ya había una pista cargada (pausada), reanudarla.
            # NO inicia una pista nueva aquí — eso lo hace start(),
            # llamado explícitamente cuando corresponde (ej. tras la intro).
            if self._player.playbackState() == QMediaPlayer.PlaybackState.PausedState:
                self._player.play()
        else:
            self._player.pause()

    def is_enabled(self) -> bool:
        return self._enabled

    def set_volume(self, volume: float):
        """volume: 0.0 a 1.0"""
        self._volume = max(0.0, min(1.0, volume))
        self._audio_out.setVolume(self._volume)

    def get_volume(self) -> float:
        return self._volume