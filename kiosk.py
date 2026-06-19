"""
kiosk.py — Modo kiosco para Manor Arcade.
Oculta la barra de tareas de Windows y bloquea teclas de sistema
para que solo Manor Arcade sea visible.
"""
import ctypes
import ctypes.wintypes
import sys
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QApplication

# WinAPI
user32  = ctypes.windll.user32
shell32 = ctypes.windll.shell32

# Constantes Windows
SPI_SETWORKAREA       = 0x002F
SPI_GETWORKAREA       = 0x0030
ABM_SETSTATE          = 0x0000000A
ABS_AUTOHIDE          = 0x0000001
ABS_ALWAYSONTOP       = 0x0000002
HWND_TOPMOST          = -1
SWP_NOMOVE            = 0x0002
SWP_NOSIZE            = 0x0001
SWP_SHOWWINDOW        = 0x0040
SPIF_SENDCHANGE       = 0x0002
SPIF_UPDATEINIFILE    = 0x0001

_taskbar_hidden  = False
_taskbar_hwnd    = None
_hook_id         = None


# ── Barra de tareas ───────────────────────────────────────────────────────────

def _get_taskbar_hwnd() -> int | None:
    global _taskbar_hwnd
    if _taskbar_hwnd:
        return _taskbar_hwnd
    _taskbar_hwnd = user32.FindWindowW("Shell_TrayWnd", None)
    return _taskbar_hwnd if _taskbar_hwnd else None


def hide_taskbar():
    """Oculta la barra de tareas de Windows."""
    global _taskbar_hidden
    hwnd = _get_taskbar_hwnd()
    if hwnd:
        user32.ShowWindow(hwnd, 0)   # SW_HIDE
        _taskbar_hidden = True


def show_taskbar():
    """Muestra la barra de tareas de Windows."""
    global _taskbar_hidden
    hwnd = _get_taskbar_hwnd()
    if hwnd:
        user32.ShowWindow(hwnd, 5)   # SW_SHOW
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
        _taskbar_hidden = False


# ── Hook de teclado (bloquea Win, Alt+F4, Alt+Tab) ───────────────────────────

WH_KEYBOARD_LL = 13
WM_KEYDOWN     = 0x0100
WM_SYSKEYDOWN  = 0x0104

VK_LWIN  = 0x5B
VK_RWIN  = 0x5C
VK_F4    = 0x73
VK_TAB   = 0x09
VK_ESC   = 0x1B

BLOCKED_KEYS = {VK_LWIN, VK_RWIN}   # solo bloqueamos Win; Alt+F4/Tab los dejamos

LowLevelKeyboardProc = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM)

_proc_ref = None  # evitar GC


def _ll_keyboard_proc(nCode, wParam, lParam):
    if nCode >= 0 and wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
        vk = ctypes.cast(lParam, ctypes.POINTER(ctypes.c_ulong))[0]
        if vk in BLOCKED_KEYS:
            return 1   # consumir evento
    return user32.CallNextHookEx(None, nCode, wParam, lParam)


def install_keyboard_hook():
    """Instala el hook de teclado para bloquear la tecla Windows."""
    global _proc_ref, _hook_id
    _proc_ref = LowLevelKeyboardProc(_ll_keyboard_proc)
    _hook_id = user32.SetWindowsHookExW(
        WH_KEYBOARD_LL, _proc_ref,
        ctypes.windll.kernel32.GetModuleHandleW(None), 0)


def uninstall_keyboard_hook():
    """Elimina el hook de teclado."""
    global _hook_id
    if _hook_id:
        user32.UnhookWindowsHookEx(_hook_id)
        _hook_id = None


# ── API pública ───────────────────────────────────────────────────────────────

def enable_kiosk(window):
    """
    Activa el modo kiosco:
    - Ventana a pantalla completa
    - Oculta la barra de tareas
    - Bloquea la tecla Windows
    """
    try:
        hide_taskbar()
        install_keyboard_hook()
        window.showFullScreen()
        # Mantener siempre encima
        hwnd = int(window.winId())
        user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
        print("[KIOSK] Modo kiosco activado")
    except Exception as e:
        print(f"[KIOSK] Error al activar: {e}")


def disable_kiosk(window):
    """Desactiva el modo kiosco."""
    try:
        show_taskbar()
        uninstall_keyboard_hook()
        window.showNormal()
        print("[KIOSK] Modo kiosco desactivado")
    except Exception as e:
        print(f"[KIOSK] Error al desactivar: {e}")