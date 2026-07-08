"""
gamepad_reader.py
Lector de mando con reconexión automática en caliente.
Si no hay mando al iniciar, sigue intentando cada 2 segundos.
Si se desconecta, intenta reconectar automáticamente.
"""
import time
from PyQt6.QtCore import QThread, pyqtSignal


class GamepadReader(QThread):
    move_signal   = pyqtSignal(str)   # "UP","DOWN","LEFT","RIGHT"
    button_signal = pyqtSignal(str)   # "ACCEPT","BACK","FAVORITE","SELECT","MENU"
    connected_signal    = pyqtSignal(str)   # nombre del mando conectado
    disconnected_signal = pyqtSignal()

    DEADZONE              = 0.5
    DELAY_ENTRE_MOVS      = 0.20
    RECONNECT_INTERVAL    = 2.0   # segundos entre intentos de reconexión

    def __init__(self):
        super().__init__()
        self.running        = True
        self.last_move_time = 0
        self._kill_combo_active = False   # evita disparar kill en bucle

    def stop(self):
        self.running = False

    def run(self):
        import pygame
        pygame.init()
        pygame.joystick.init()

        joystick = None
        clock    = pygame.time.Clock()
        last_reconnect = 0

        while self.running:
            clock.tick(60)

            # ── Intentar conectar mando si no hay uno ─────────────────────────
            if joystick is None:
                now = time.time()
                if now - last_reconnect >= self.RECONNECT_INTERVAL:
                    last_reconnect = now
                    pygame.joystick.quit()
                    pygame.joystick.init()
                    if pygame.joystick.get_count() > 0:
                        joystick = pygame.joystick.Joystick(0)
                        joystick.init()
                        self.connected_signal.emit(joystick.get_name())
                        print(f"[MANDO] Conectado: {joystick.get_name()}")
                continue   # Sin mando, seguir esperando

            # ── Procesar eventos ──────────────────────────────────────────────
            try:
                for event in pygame.event.get():
                    if not self.running:
                        break

                    # Desconexión del mando
                    if event.type == pygame.JOYDEVICEREMOVED:
                        print("[MANDO] Desconectado.")
                        joystick.quit()
                        joystick = None
                        self.disconnected_signal.emit()
                        break

                    if event.type == pygame.JOYBUTTONDOWN:
                        print(f"[MANDO] Botón presionado: {event.button}")
                        if   event.button == 0:  self.button_signal.emit("ACCEPT")
                        elif event.button == 1:  self.button_signal.emit("BACK")
                        elif event.button == 3:  self.button_signal.emit("FAVORITE")
                        elif event.button == 6:  self.button_signal.emit("MENU")
                        elif event.button == 9:  self.button_signal.emit("PREV_SYSTEM")
                        elif event.button == 10: self.button_signal.emit("NEXT_SYSTEM")

                    # OPTIONS (6) + SELECT (4) simultáneos = cerrar juego
                    # Solo se dispara UNA vez por pulsación (flanco de subida)
                    if joystick and joystick.get_numbuttons() > 6:
                        combo_held = joystick.get_button(4) and joystick.get_button(6)
                        if combo_held and not self._kill_combo_active:
                            self._kill_combo_active = True
                            self.button_signal.emit("KILL_GAME")
                            try:
                                import subprocess
                                EMULATORS = [
                                    "PPSSPPWindows64.exe", "pcsx2-qt.exe",
                                    "duckstation-qt-x64-ReleaseLTCG.exe",
                                    "Project64.exe", "snes9x-x64.exe",
                                    "Mesen.exe", "Dolphin.exe",
                                    "melonDS.exe", "mGBA.exe", "flycast.exe"
                                ]
                                _NO_WIN = 0x08000000  # CREATE_NO_WINDOW
                                for exe in EMULATORS:
                                    subprocess.run(
                                        ["taskkill", "/F", "/IM", exe],
                                        capture_output=True,
                                        creationflags=_NO_WIN
                                    )
                            except Exception as e:
                                print(f"[MANDO] Error al cerrar emulador: {e}")
                        elif not combo_held:
                            self._kill_combo_active = False  # reset al soltar

                if joystick is None:
                    continue

                # ── Movimiento con cooldown ───────────────────────────────────
                current_time = time.time()
                if current_time - self.last_move_time > self.DELAY_ENTRE_MOVS:
                    direction = None

                    # Palanca izquierda
                    ax = joystick.get_axis(0)
                    ay = joystick.get_axis(1)
                    if   ay < -self.DEADZONE: direction = "UP"
                    elif ay >  self.DEADZONE: direction = "DOWN"
                    elif ax < -self.DEADZONE: direction = "LEFT"
                    elif ax >  self.DEADZONE: direction = "RIGHT"

                    # Cruceta hat
                    if not direction and joystick.get_numhats() > 0:
                        hx, hy = joystick.get_hat(0)
                        if   hy ==  1: direction = "UP"
                        elif hy == -1: direction = "DOWN"
                        elif hx == -1: direction = "LEFT"
                        elif hx ==  1: direction = "RIGHT"

                    # Cruceta como botones (DualSense/DS4 raw: D-pad en 11-14)
                    if not direction and joystick.get_numbuttons() >= 15:
                        if   joystick.get_button(11): direction = "UP"
                        elif joystick.get_button(12): direction = "DOWN"
                        elif joystick.get_button(13): direction = "LEFT"
                        elif joystick.get_button(14): direction = "RIGHT"

                    if direction:
                        self.move_signal.emit(direction)
                        self.last_move_time = current_time

            except Exception as e:
                print(f"[MANDO] Error: {e}")
                joystick = None
                self.disconnected_signal.emit()

        try:
            pygame.joystick.quit()
            pygame.quit()
        except Exception:
            pass