"""
config_writers.py
Escribe los ajustes directamente en los archivos de configuración de cada emulador.
"""
import json
import re
import sys
import os
from pathlib import Path
from configparser import ConfigParser


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(os.path.dirname(os.path.abspath(__file__)))

BASE = _base_dir() / "emulators"


def _monitor_index(settings: dict) -> int:
    """Extrae el índice de monitor (0-based) de la opción guardada.
    El valor guardado es como 'Monitor 2  (1920×1080)' → índice 1."""
    val = settings.get("monitor", "Monitor 1")
    try:
        return max(0, int(val.split()[1]) - 1)
    except Exception:
        return 0


# ── PCSX2 (PS2) ───────────────────────────────────────────────────────────────

def write_ps2(settings: dict):
    ini = BASE / "pcsx2" / "inis" / "PCSX2.ini"
    ini.parent.mkdir(parents=True, exist_ok=True)

    cfg = ConfigParser(strict=False)
    cfg.optionxform = str
    if ini.exists():
        cfg.read(ini, encoding="utf-8")

    def ensure(section):
        if not cfg.has_section(section):
            cfg.add_section(section)

    ensure("EmuCore/GS")
    ensure("EmuCore")
    ensure("UI")

    # Limpiar posibles duplicados en PascalCase de escrituras previas
    for sec, dup_keys in [
        ("EmuCore/GS", ["AspectRatio", "MaxAnisotropy", "VsyncEnable",
                        "Upscale_Multiplier", "Linear_Present_Mode"]),
        ("UI", ["FullscreenMode", "HideMainWindowWhenRunning"]),
        ("EmuCore", ["EnableFastBoot"]),
        ("Folders", ["Bios", "bios"]),   # limpiar antes de re-escribir con minúscula
    ]:
        for k in dup_keys:
            if cfg.has_option(sec, k):
                cfg.remove_option(sec, k)

    # Resolución interna (clave real: upscale_multiplier)
    scale = settings.get("resolution", "3")
    cfg.set("EmuCore/GS", "upscale_multiplier", str(scale))

    # Aspecto (clave real: aspectratio — 0=Auto 4:3/3:2, 1=4:3, 2=16:9, 3=Stretch)
    if settings.get("stretch", False):
        cfg.set("EmuCore/GS", "aspectratio", "3")
    else:
        aspect_map = {"Auto": "0", "4:3": "1", "16:9": "2"}
        cfg.set("EmuCore/GS", "aspectratio",
                aspect_map.get(settings.get("aspect", "Auto"), "0"))

    # Filtros
    cfg.set("EmuCore/GS", "linear_present_mode",
            "1" if settings.get("bilinear", True) else "0")
    aniso_map = {"Off": "0", "2x": "2", "4x": "4", "8x": "8", "16x": "16"}
    aniso_val = settings.get("anisotropic", "8x")
    if isinstance(aniso_val, str) and aniso_val in aniso_map:
        cfg.set("EmuCore/GS", "maxanisotropy", aniso_map[aniso_val])
    else:
        cfg.set("EmuCore/GS", "maxanisotropy", str(aniso_val))

    # VSync
    cfg.set("EmuCore/GS", "vsyncenable",
            "1" if settings.get("vsync", False) else "0")

    # Pantalla completa
    cfg.set("UI", "fullscreenmode",
            "1" if settings.get("fullscreen", True) else "0")
    # Ocultar ventana principal de PCSX2 al correr un juego — sin esto
    # la ventana principal queda visible encima del render y recorta la imagen
    cfg.set("UI", "hidemainwindowwhenrunning", "true")

    # Quitar el hotkey shutdownvm de PCSX2 — si está asignado, PCSX2 intenta
    # un cierre "educado" (con diálogo de memoria) antes de que Manor Arcade
    # lo cierre con taskkill /F, causando el aviso de tarjeta de memoria.
    ensure("Hotkeys")
    cfg.set("Hotkeys", "shutdownvm", "")

    # Monitor: PCSX2-Qt no tiene una clave ini para seleccionar monitor en fullscreen.
    # El cambio de monitor se maneja vía _relocate_window_to_monitor en launcher.py.
    # Sí limpiamos claves inútiles que escribimos en sesiones anteriores.
    for stale in ("FullscreenMonitor", "MainWindowPosX", "MainWindowPosY"):
        if cfg.has_option("UI", stale):
            cfg.remove_option("UI", stale)

    # Skip BIOS (Fast Boot) — también reforzado con --fastboot en launcher.py
    cfg.set("EmuCore", "enablefastboot",
            "true" if settings.get("skip_bios", True) else "false")

    # Ruta de BIOS — siempre apunta a la carpeta portable
    ensure("Folders")
    cfg.set("Folders", "bios", str(_base_dir() / "bios" / "ps2"))

    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)

    # portable.ini junto al exe fuerza a PCSX2-QT a usar este directorio
    # en vez de %APPDATA%\PCSX2\ — sin esto ignora nuestro PCSX2.ini
    portable = BASE / "pcsx2" / "portable.ini"
    if not portable.exists():
        portable.write_text("", encoding="utf-8")


# ── DuckStation (PS1) ─────────────────────────────────────────────────────────

def write_ps1(settings: dict):
    inis = [
        BASE / "ps1" / "settings.ini",
        Path.home() / "AppData" / "Local" / "duckstation" / "settings.ini",
    ]

    for ini in inis:
        if not ini.parent.exists():
            continue  # No tocar si la carpeta AppData no existe

        ini.parent.mkdir(parents=True, exist_ok=True)

        cfg = ConfigParser()
        cfg.optionxform = str
        if ini.exists():
            cfg.read(ini, encoding="utf-8")

        for sec in ["GPU", "Display", "BIOS"]:
            if not cfg.has_section(sec):
                cfg.add_section(sec)

        # Limpiar duplicados de mayúsculas previos
        for sec, dup_keys in [
            ("GPU", ["ResolutionScale", "TextureFilter", "TrueColor"]),
            ("Display", ["AspectRatio", "VSync", "Fullscreen"]),
            ("BIOS", ["PatchFastBoot", "SearchDirectory"]),
        ]:
            for k in dup_keys:
                if cfg.has_option(sec, k):
                    cfg.remove_option(sec, k)

        cfg.set("GPU", "resolutionscale", str(settings.get("resolution", "2")))
        cfg.set("GPU", "texturefilter",
                "Nearest" if not settings.get("bilinear", True) else "Bilinear")
        cfg.set("GPU", "truecolor",
                "true" if settings.get("true_color", True) else "false")

        aspect_map = {"Auto": "Auto", "4:3": "4:3", "16:9": "16:9"}
        cfg.set("Display", "aspectratio",
                aspect_map.get(settings.get("aspect", "Auto"), "Auto"))
        cfg.set("Display", "vsync",
                "true" if settings.get("vsync", False) else "false")
        cfg.set("Display", "fullscreen",
                "true" if settings.get("fullscreen", True) else "false")
        cfg.set("Display", "ExclusiveFullscreenControl", "-1")

        # Posición de ventana en el monitor correcto.
        # DuckStation fullscreenea en el monitor donde está su ventana principal.
        # Escribe en [UI] que es donde DuckStation guarda la posición real.
        mon = _monitor_index(settings)
        try:
            from PyQt6.QtWidgets import QApplication
            screens = QApplication.screens()
            if mon < len(screens):
                g = screens[mon].geometry()
                if not cfg.has_section("UI"):
                    cfg.add_section("UI")
                x = str(g.x() + 40)
                y = str(g.y() + 40)
                # DuckStation escribe ambos formatos según versión; cubrimos los dos
                cfg.set("UI", "MainWindowX", x)
                cfg.set("UI", "MainWindowY", y)
                cfg.set("UI", "mainwindowx", x)
                cfg.set("UI", "mainwindowy", y)
        except Exception:
            pass

        cfg.set("BIOS", "patchfastboot",
                "true" if settings.get("skip_bios", True) else "false")

        bios_path = str(_base_dir() / "bios" / "ps1")
        cfg.set("BIOS", "searchdirectory", bios_path)

        with open(ini, "w", encoding="utf-8") as f:
            cfg.write(f)

    # Configura RetroArch + opciones de Beetle PSX HW
    _write_retroarch_cfg(settings)
    _write_beetle_psx_options(settings)


def _write_beetle_psx_options(settings: dict):
    """Escribe las opciones del core Beetle PSX HW en retroarch-core-options.cfg."""
    opts_file = BASE / "retroarch" / "retroarch-core-options.cfg"
    opts_file.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    if opts_file.exists():
        lines = opts_file.read_text(encoding="utf-8", errors="ignore").splitlines()

    def set_opt(key, value):
        for i, line in enumerate(lines):
            if line.startswith(key + " = "):
                lines[i] = f'{key} = "{value}"'
                return
        lines.append(f'{key} = "{value}"')

    res_map = {"1": "1x(native)", "2": "2x", "3": "3x", "4": "4x"}
    set_opt("beetle_psx_hw_internal_resolution",
            res_map.get(str(settings.get("resolution", "2")), "2x"))

    set_opt("beetle_psx_hw_filter",
            "bilinear" if settings.get("bilinear", True) else "nearest")

    aspect_map = {"Auto": "corrected", "4:3": "4/3", "16:9": "16/9"}
    set_opt("beetle_psx_hw_aspect_ratio",
            aspect_map.get(settings.get("aspect", "Auto"), "corrected"))

    opts_file.write_text("\n".join(lines), encoding="utf-8")


# ── Snes9x (SNES) ────────────────────────────────────────────────────────────

def write_snes(settings: dict):
    conf = BASE / "snes" / "snes9x.conf"
    if not conf.exists():
        return

    content = conf.read_text(encoding="utf-8", errors="ignore")

    def set_val(key: str, value: str) -> str:
        pattern = rf"({re.escape(key)}\s*=\s*)(\S+)"
        replacement = rf"\g<1>{value}"
        return re.sub(pattern, replacement, content)

    content = set_val("Fullscreen:Enabled",
                      "TRUE" if settings.get("fullscreen", True) else "FALSE")
    content = set_val("Fullscreen:FullscreenOnOpen",
                      "TRUE" if settings.get("fullscreen", True) else "FALSE")
    content = set_val("HideMenu",
                      "TRUE" if settings.get("fullscreen", True) else "FALSE")
    content = set_val("Stretch:MaintainAspectRatio",
                      "TRUE" if settings.get("aspect", "4:3") == "4:3" else "FALSE")
    content = set_val("Stretch:BilinearFilter",
                      "TRUE" if settings.get("bilinear", True) else "FALSE")
    content = set_val("MessagesInImage",
                      "FALSE")

    conf.write_text(content, encoding="utf-8")
    # También aplica ajustes de RetroArch (cuando se usa como backend)
    _write_retroarch_cfg(settings)


def _write_retroarch_cfg(settings: dict):
    """Escribe ajustes generales de RetroArch en retroarch.cfg.
    Se llama desde todos los sistemas que usan RetroArch como backend."""
    ra_cfg = BASE / "retroarch" / "retroarch.cfg"
    ra_cfg.parent.mkdir(parents=True, exist_ok=True)
    if not ra_cfg.exists():
        ra_cfg.write_text("", encoding="utf-8")
    try:
        content = ra_cfg.read_text(encoding="utf-8", errors="ignore")

        mon = _monitor_index(settings)

        def _set(key: str, value: str) -> str:
            pattern = rf'^({re.escape(key)}\s*=\s*).*$'
            replacement = rf'\g<1>"{value}"'
            new, n = re.subn(pattern, replacement, content, flags=re.MULTILINE)
            if n == 0:
                return content + f'\n{key} = "{value}"'
            return new

        def _set_num(key: str, value) -> str:
            pattern = rf'^({re.escape(key)}\s*=\s*).*$'
            replacement = rf'\g<1>{value}'
            new, n = re.subn(pattern, replacement, content, flags=re.MULTILINE)
            if n == 0:
                return content + f'\n{key} = {value}'
            return new

        content = _set_num("video_monitor_index", mon)
        content = _set_num("video_fullscreen",
                           "true" if settings.get("fullscreen", True) else "false")
        content = _set_num("video_smooth",
                           "true" if settings.get("bilinear", True) else "false")

        # Relación de aspecto
        aspect = settings.get("aspect", "Auto")
        if aspect == "4:3":
            content = _set_num("video_aspect_ratio_auto", "false")
            content = _set_num("video_aspect_ratio", "1.333333")
        elif aspect == "16:9":
            content = _set_num("video_aspect_ratio_auto", "false")
            content = _set_num("video_aspect_ratio", "1.777778")
        else:
            content = _set_num("video_aspect_ratio_auto", "true")
            content = _set_num("video_aspect_ratio", "-1")

        base = _base_dir()
        content = _set("savefile_directory",  str(base / "saves").replace("\\", "/"))
        content = _set("savestate_directory", str(base / "saves").replace("\\", "/"))
        content = _set("system_directory",    str(base / "bios" / "ps1").replace("\\", "/"))

        ra_cfg.write_text(content, encoding="utf-8")
    except Exception as e:
        print(f"[CONFIG] Error escribiendo retroarch.cfg: {e}")


# ── Project64 (N64) ───────────────────────────────────────────────────────────

def write_n64(settings: dict):
    cfg_path = BASE / "n64" / "Config" / "Project64.cfg"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)

    cfg = ConfigParser()
    cfg.optionxform = str  # preservar mayúsculas/minúsculas y espacios
    if cfg_path.exists():
        cfg.read(cfg_path, encoding="utf-8")

    if not cfg.has_section("Settings"):
        cfg.add_section("Settings")

    cfg.set("Settings", "Auto Full Screen",
            "1" if settings.get("fullscreen", True) else "0")

    with open(cfg_path, "w", encoding="utf-8") as f:
        cfg.write(f)
    _write_retroarch_cfg(settings)


# ── Mesen (NES) ───────────────────────────────────────────────────────────────

# Códigos de botones DualSense en Mesen
_MESEN_DS = {
    "up":     4097, "down":   4098, "left":  4099, "right": 4100,
    "start":  4101, "select": 4102,
    "l1":     4105, "r1":     4106, "l2":    4107, "r2":    4108,
    "circle": 4109, "cross":  4110, "square":4111, "tri":   4112,
    "l3":     4113, "r3":     4114,
}

_NES_MAPPING = {
    "A":      _MESEN_DS["cross"],   # ✕
    "B":      _MESEN_DS["circle"],  # ○
    "Start":  _MESEN_DS["start"],
    "Select": _MESEN_DS["select"],
    "Up":     _MESEN_DS["up"],
    "Down":   _MESEN_DS["down"],
    "Left":   _MESEN_DS["left"],
    "Right":  _MESEN_DS["right"],
    "TurboA": _MESEN_DS["tri"],     # △
    "TurboB": _MESEN_DS["square"],  # □
}


def write_nes(settings: dict):
    json_path = BASE / "nes" / "settings.json"
    json_path.parent.mkdir(parents=True, exist_ok=True)

    data = {}
    if json_path.exists():
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    if "VideoConfig" not in data:
        data["VideoConfig"] = {}
    if "Preferences" not in data:
        data["Preferences"] = {}

    data["VideoConfig"]["FullscreenMode"] = settings.get("fullscreen", True)
    data["VideoConfig"]["VideoFilter"] = settings.get("filter", 0)

    scale_map = {"1x": 1, "2x": 2, "3x": 3, "4x": 4}
    data["VideoConfig"]["VideoScale"] = scale_map.get(
        settings.get("resolution", "2x"), 2)

    # ── Mapeo de controles NES (Puerto 1, Mapping 1) ─────────────────────────
    try:
        nes = data.get("Nes", {})

        # Desactivar auto-configuración para que respete nuestro mapeo
        nes["AutoConfigureInput"] = False

        port1 = nes.get("Port1", {})
        port1["Type"] = "NesController"

        mapping1 = port1.get("Mapping1", {})
        for btn, code in _NES_MAPPING.items():
            mapping1[btn] = code

        port1["Mapping1"] = mapping1
        nes["Port1"] = port1
        data["Nes"] = nes
    except Exception as e:
        print(f"[CONFIG] Error mapeando NES: {e}")

    json_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_retroarch_cfg(settings)


# ── Dolphin (GameCube / Wii) ──────────────────────────────────────────────────

def write_gamecube(settings: dict):
    ini = BASE / "gamecube" / "User" / "Config" / "Dolphin.ini"
    ini.parent.mkdir(parents=True, exist_ok=True)

    cfg = ConfigParser()
    if ini.exists():
        cfg.read(ini, encoding="utf-8")

    for sec in ["Display", "Core", "Interface"]:
        if not cfg.has_section(sec):
            cfg.add_section(sec)

    cfg.set("Display", "Fullscreen",
            "True" if settings.get("fullscreen", True) else "False")
    cfg.set("Display", "RenderToMain", "False")

    # Monitor de salida: Dolphin respeta RenderWindowGeometry
    mon = _monitor_index(settings)
    cfg.set("Display", "FullscreenDisplayRes", "")
    try:
        from PyQt6.QtWidgets import QApplication
        screens = QApplication.screens()
        if mon < len(screens):
            g = screens[mon].geometry()
            cfg.set("Display", "RenderWindowXPos", str(g.x() + 40))
            cfg.set("Display", "RenderWindowYPos", str(g.y() + 40))
    except Exception:
        pass
    cfg.set("Interface", "ConfirmStop", "False")
    cfg.set("Interface", "OnScreenDisplayMessages",
            "False" if not settings.get("osd", False) else "True")

    # Modo Wiimote: 1 = Emulado (necesario para juegos de Wii)
    if not cfg.has_section("Wiimote"):
        cfg.add_section("Wiimote")
    cfg.set("Wiimote", "WiimoteSource0", "1")
    cfg.set("Wiimote", "WiimoteSource1", "0")
    cfg.set("Wiimote", "WiimoteSource2", "0")
    cfg.set("Wiimote", "WiimoteSource3", "0")
    cfg.set("Core", "SkipIPL",
            "True" if settings.get("skip_bios", True) else "False")
    cfg.set("Core", "FastDiscSpeed",
            "True" if settings.get("fast_disc", True) else "False")

    # GFX settings
    gfx_ini = BASE / "gamecube" / "User" / "Config" / "GFX.ini"
    gfx = ConfigParser()
    if gfx_ini.exists():
        gfx.read(gfx_ini, encoding="utf-8")
    for sec in ["Settings", "Enhancements"]:
        if not gfx.has_section(sec):
            gfx.add_section(sec)

    res_map = {"Auto": "0", "1x": "1", "2x": "2", "3x": "3", "4x": "4"}
    gfx.set("Settings", "InternalResolution",
            res_map.get(settings.get("resolution", "2x"), "2"))
    gfx.set("Enhancements", "ForceFiltering",
            "True" if settings.get("bilinear", True) else "False")
    aniso_map = {"1x": "0", "2x": "1", "4x": "2", "8x": "3", "16x": "4"}
    gfx.set("Enhancements", "MaxAnisotropy",
            aniso_map.get(settings.get("anisotropic", "8x"), "3"))
    gfx.set("Enhancements", "PostProcessingShader", "")

    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)
    with open(gfx_ini, "w", encoding="utf-8") as f:
        gfx.write(f)

    # Mapeo de controles — detecta automáticamente el tipo de mando
    gcpad_ini = BASE / "gamecube" / "User" / "Config" / "GCPadNew.ini"

    # Intentar detectar el nombre del mando via pygame
    device_name = "XInput/0/Gamepad"  # fallback para Xbox/XInput
    try:
        import pygame
        if not pygame.get_init():
            pygame.init()
        if not pygame.joystick.get_init():
            pygame.joystick.init()
        if pygame.joystick.get_count() > 0:
            js = pygame.joystick.Joystick(0)
            js_name = js.get_name()
            device_name = f"SDL/0/{js_name}"
            print(f"[CONFIG] Dolphin — mando detectado: {device_name}")
    except Exception as e:
        print(f"[CONFIG] No se pudo detectar mando: {e}")

    # Mapeo según tipo de dispositivo
    if "XInput" in device_name or "Xbox" in device_name.lower():
        # Mapeo XInput (Xbox, DualSense con DS4Windows, etc.)
        btn_a, btn_b, btn_x, btn_y = "`Button A`", "`Button B`", "`Button X`", "`Button Y`"
        btn_z    = "`Button RB`"
        btn_start = "`Button Start`"
        btn_lb   = "`Button LB`"
        btn_rb   = "`Button RB`"
        trig_l   = "`Left Trigger`"
        trig_r   = "`Right Trigger`"
        lx_pos, lx_neg = "`Left X+`",  "`Left X-`"
        ly_pos, ly_neg = "`Left Y+`",  "`Left Y-`"
        rx_pos, rx_neg = "`Right X+`", "`Right X-`"
        ry_pos, ry_neg = "`Right Y+`", "`Right Y-`"
        dp_n, dp_s, dp_w, dp_e = "`Pad N`", "`Pad S`", "`Pad W`", "`Pad E`"
    else:
        # Mapeo SDL directo (DualSense nativo, DInput, etc.)
        btn_a    = "`Button 0`"   # Cross  ✕
        btn_b    = "`Button 1`"   # Circle ○
        btn_x    = "`Button 2`"   # Square □
        btn_y    = "`Button 3`"   # Triangle △
        btn_z    = "`Button 5`"   # R1
        btn_start = "`Button 9`"  # Options
        btn_lb   = "`Button 4`"   # L1
        btn_rb   = "`Button 5`"   # R1
        trig_l   = "`Axis 4+`"   # L2 analógico
        trig_r   = "`Axis 5+`"   # R2 analógico
        lx_pos, lx_neg = "`Axis 0+`", "`Axis 0-`"
        ly_pos, ly_neg = "`Axis 1+`", "`Axis 1-`"
        rx_pos, rx_neg = "`Axis 2+`", "`Axis 2-`"
        ry_pos, ry_neg = "`Axis 3+`", "`Axis 3-`"
        dp_n, dp_s, dp_w, dp_e = "`Button 12`", "`Button 13`", "`Button 14`", "`Button 15`"

    gcpad_content = f"""\
[GCPad1]
Device = {device_name}
Buttons/A = {btn_a}
Buttons/B = {btn_b}
Buttons/X = {btn_x}
Buttons/Y = {btn_y}
Buttons/Z = {btn_z}
Buttons/Start = {btn_start}
Main Stick/Up = {ly_neg}
Main Stick/Down = {ly_pos}
Main Stick/Left = {lx_neg}
Main Stick/Right = {lx_pos}
C-Stick/Up = {ry_neg}
C-Stick/Down = {ry_pos}
C-Stick/Left = {rx_neg}
C-Stick/Right = {rx_pos}
Triggers/L = {trig_l}
Triggers/R = {trig_r}
Triggers/L-Digital = {btn_lb}
Triggers/R-Digital = {btn_rb}
D-Pad/Up = {dp_n}
D-Pad/Down = {dp_s}
D-Pad/Left = {dp_w}
D-Pad/Right = {dp_e}
Main Stick/Calibration = 100.00 141.42 100.00 141.42 100.00 141.42 100.00 141.42
C-Stick/Calibration = 100.00 141.42 100.00 141.42 100.00 141.42 100.00 141.42
Main Stick/Dead Zone = 12.
C-Stick/Dead Zone = 12.

[GCPad2]
Device = DInput/0/Keyboard Mouse

[GCPad3]
Device = DInput/0/Keyboard Mouse

[GCPad4]
Device = DInput/0/Keyboard Mouse
"""
    gcpad_ini.write_text(gcpad_content, encoding="utf-8")

    # ── Wiimote (para juegos de Wii) ─────────────────────────────────────────
    wiimote_ini = BASE / "gamecube" / "User" / "Config" / "WiimoteNew.ini"

    if "XInput" in device_name or "Xbox" in device_name.lower():
        w_a, w_b       = "`Button A`",   "`Button B`"
        w_1, w_2       = "`Button X`",   "`Button Y`"
        w_plus, w_minus = "`Button Start`", "`Button Back`"
        w_home         = "`Button Guide`"
        w_dp_n, w_dp_s = "`Pad N`", "`Pad S`"
        w_dp_w, w_dp_e = "`Pad W`", "`Pad E`"
        nc_z           = "`Left Trigger`"
        nc_c           = "`Button LB`"
        nc_lx_p, nc_lx_n = "`Left X+`",  "`Left X-`"
        nc_ly_p, nc_ly_n = "`Left Y+`",  "`Left Y-`"
        ir_x_p, ir_x_n   = "`Right X+`", "`Right X-`"
        ir_y_p, ir_y_n   = "`Right Y+`", "`Right Y-`"
    else:
        # SDL — DualSense
        w_a, w_b       = "`Button 0`",  "`Button 1`"   # ✕ ○
        w_1, w_2       = "`Button 2`",  "`Button 3`"   # □ △
        w_plus, w_minus = "`Button 9`", "`Button 8`"   # Options, Create
        w_home         = "`Button 12`"
        w_dp_n, w_dp_s = "`Button 12`", "`Button 13`"
        w_dp_w, w_dp_e = "`Button 14`", "`Button 15`"
        nc_z           = "`Axis 4+`"    # L2 analógico
        nc_c           = "`Button 4`"   # L1
        nc_lx_p, nc_lx_n = "`Axis 0+`", "`Axis 0-`"
        nc_ly_p, nc_ly_n = "`Axis 1+`", "`Axis 1-`"
        ir_x_p, ir_x_n   = "`Axis 2+`", "`Axis 2-`"
        ir_y_p, ir_y_n   = "`Axis 3+`", "`Axis 3-`"

    wiimote_content = f"""\
[Wiimote1]
Source = 1
Device = {device_name}
Buttons/A = {w_a}
Buttons/B = {w_b}
Buttons/1 = {w_1}
Buttons/2 = {w_2}
Buttons/- = {w_minus}
Buttons/+ = {w_plus}
Buttons/Home = {w_home}
D-Pad/Up = {w_dp_n}
D-Pad/Down = {w_dp_s}
D-Pad/Left = {w_dp_w}
D-Pad/Right = {w_dp_e}
IR/Up = {ir_y_n}
IR/Down = {ir_y_p}
IR/Left = {ir_x_n}
IR/Right = {ir_x_p}
IR/Total Yaw = 19.
IR/Total Pitch = 22.
IR/Calibration = 100.00 101.96 100.00 101.96 100.00 101.96 100.00 101.96
Extension = Nunchuk
Nunchuk/Buttons/C = {nc_c}
Nunchuk/Buttons/Z = {nc_z}
Nunchuk/Stick/Up = {nc_ly_n}
Nunchuk/Stick/Down = {nc_ly_p}
Nunchuk/Stick/Left = {nc_lx_n}
Nunchuk/Stick/Right = {nc_lx_p}
Nunchuk/Stick/Calibration = 100.00 141.42 100.00 141.42 100.00 141.42 100.00 141.42
Nunchuk/Stick/Dead Zone = 12.
Rumble/Motor = Strong

[Wiimote2]
Device = DInput/0/Keyboard Mouse
Source = 0

[Wiimote3]
Device = DInput/0/Keyboard Mouse
Source = 0

[Wiimote4]
Device = DInput/0/Keyboard Mouse
Source = 0

[BalanceBoard]
Source = 0
"""
    wiimote_ini.write_text(wiimote_content, encoding="utf-8")

write_wii = write_gamecube


# ── PPSSPP (PSP) ──────────────────────────────────────────────────────────────

def write_psp(settings: dict):
    ini = BASE / "ppsspp" / "PSP" / "SYSTEM" / "ppsspp.ini"
    ini.parent.mkdir(parents=True, exist_ok=True)

    cfg = ConfigParser()
    if ini.exists():
        cfg.read(ini, encoding="utf-8")

    for sec in ["Graphics", "General"]:
        if not cfg.has_section(sec):
            cfg.add_section(sec)

    res_raw = str(settings.get("resolution", 2))
    res_num = res_raw.split("x")[0].strip()
    cfg.set("Graphics", "InternalResolution",
            res_num if res_num.isdigit() else "2")
    cfg.set("Graphics", "FullScreen",
            "True" if settings.get("fullscreen", True) else "False")
    cfg.set("Graphics", "VSync",
            "True" if settings.get("vsync", False) else "False")
    cfg.set("Graphics", "AnisotropyLevel",
            str(settings.get("anisotropic", 4)))

    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)


# ── melonDS (NDS) ─────────────────────────────────────────────────────────────

def write_nds(settings: dict):
    ini = BASE / "nds" / "melonDS.ini"
    ini.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    if ini.exists():
        lines = ini.read_text(encoding="utf-8").splitlines()

    def set_key(key, value):
        for i, line in enumerate(lines):
            if line.startswith(key + "="):
                lines[i] = f"{key}={value}"
                return
        lines.append(f"{key}={value}")

    set_key("ScreenFilter",
            "1" if settings.get("bilinear", True) else "0")

    # Rutas de BIOS portables
    bios_dir = _base_dir() / "bios" / "nds"
    set_key("BIOS9Path",     str(bios_dir / "bios9.bin"))
    set_key("BIOS7Path",     str(bios_dir / "bios7.bin"))
    set_key("FirmwarePath",  str(bios_dir / "firmware.bin"))

    ini.write_text("\n".join(lines), encoding="utf-8")
    _write_retroarch_cfg(settings)


# ── mGBA (GBA) ────────────────────────────────────────────────────────────────

def write_gba(settings: dict):
    ini = BASE / "gba" / "config.ini"
    ini.parent.mkdir(parents=True, exist_ok=True)

    cfg = ConfigParser()
    if ini.exists():
        cfg.read(ini, encoding="utf-8")

    if not cfg.has_section("ports.qt"):
        cfg.add_section("ports.qt")

    cfg.set("ports.qt", "fullscreen",
            "1" if settings.get("fullscreen", True) else "0")
    cfg.set("ports.qt", "resampleVideo",
            "1" if settings.get("bilinear", True) else "0")
    cfg.set("ports.qt", "lockAspectRatio", "1")
    cfg.set("ports.qt", "skipBios",
            "1" if settings.get("skip_bios", False) else "0")

    scale_map = {"1x": "1", "2x": "2", "3x": "3", "4x": "4"}
    cfg.set("ports.qt", "videoScale",
            scale_map.get(settings.get("resolution", "2x"), "2"))

    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)
    _write_retroarch_cfg(settings)


def _write_retroarch_only(settings: dict):
    """Writer para sistemas que solo usan RetroArch (sin emulador standalone)."""
    _write_retroarch_cfg(settings)


# ── Dispatcher ────────────────────────────────────────────────────────────────

WRITERS = {
    "ps2":      write_ps2,
    "ps1":      write_ps1,
    "snes":     write_snes,       # escribe snes9x.conf + retroarch.cfg
    "n64":      write_n64,        # escribe Project64.cfg (por si acaso)
    "nes":      write_nes,        # escribe Mesen settings.json
    "gamecube": write_gamecube,
    "wii":      write_gamecube,
    "psp":      write_psp,
    "nds":      write_nds,
    "gba":      write_gba,
    "genesis":  _write_retroarch_only,
    "dreamcast":_write_retroarch_only,
}


def apply_settings(system_folder: str, settings: dict) -> bool:
    writer = WRITERS.get(system_folder)
    if not writer:
        return False
    try:
        writer(settings)
        skip = settings.get("skip_bios", "N/A")
        mon  = settings.get("monitor",   "N/A")
        print(f"[CONFIG] {system_folder}: skip_bios={skip}  monitor={mon}")
        return True
    except Exception as e:
        import traceback
        print(f"[CONFIG] Error escribiendo config de {system_folder}: {e}")
        traceback.print_exc()
        return False