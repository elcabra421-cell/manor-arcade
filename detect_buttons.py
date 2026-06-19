"""
detect_buttons.py — Detecta el número de cada botón del mando.
Corre: py detect_buttons.py
Presiona los botones y anota los números.
"""
import pygame
import sys

pygame.init()
pygame.joystick.init()

if pygame.joystick.get_count() == 0:
    print("No se detectó ningún mando. Conecta el mando y vuelve a correr.")
    sys.exit()

joy = pygame.joystick.Joystick(0)
joy.init()
print(f"Mando: {joy.get_name()}")
print(f"Botones totales: {joy.get_numbuttons()}")
print()
print("Presiona botones para ver su numero. Ctrl+C para salir.")
print("-" * 40)

try:
    while True:
        for event in pygame.event.get():
            if event.type == pygame.JOYBUTTONDOWN:
                print(f"  Boton presionado: {event.button}")
            if event.type == pygame.JOYHATMOTION:
                print(f"  Cruceta: {event.value}")
        pygame.time.Clock().tick(60)
except KeyboardInterrupt:
    print("\nListo.")
    pygame.quit()