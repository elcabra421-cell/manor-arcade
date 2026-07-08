"""
gen_manual.py — Genera el Manual Completo de Manor Arcade en PDF.
Ejecutar: python gen_manual.py
Salida:   Manual_Manor_Arcade.pdf (junto al exe)
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.platypus.flowables import Flowable
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
import os, sys

# ── Paleta de colores ─────────────────────────────────────────────────────────
GOLD        = HexColor("#D4AF37")
GOLD_LIGHT  = HexColor("#EDD04F")
GOLD_DIM    = HexColor("#8B7120")
BLACK_DEEP  = HexColor("#04060B")
BLACK_PANEL = HexColor("#0A0C14")
DARK_GRAY   = HexColor("#1A1D26")
MED_GRAY    = HexColor("#2C3040")
LIGHT_GRAY  = HexColor("#8A8FA8")
WHITE       = HexColor("#FFFFFF")
WHITE_DIM   = HexColor("#C8CCDD")
RED_SOFT    = HexColor("#E84040")
GREEN_SOFT  = HexColor("#4FC87A")
BLUE_SOFT   = HexColor("#4A90D9")

W, H = A4   # 595 × 842 pt

OUTPUT = "Manual_Manor_Arcade.pdf"


# ── Fondo y decoración de página ─────────────────────────────────────────────
def _page_bg(canv: canvas.Canvas, doc):
    canv.saveState()
    # fondo oscuro
    canv.setFillColor(BLACK_PANEL)
    canv.rect(0, 0, W, H, fill=1, stroke=0)
    # línea dorada superior
    canv.setStrokeColor(GOLD)
    canv.setLineWidth(2)
    canv.line(1.5*cm, H - 1.2*cm, W - 1.5*cm, H - 1.2*cm)
    # línea dorada inferior
    canv.line(1.5*cm, 1.1*cm, W - 1.5*cm, 1.1*cm)
    # número de página
    canv.setFillColor(GOLD_DIM)
    canv.setFont("Helvetica", 8)
    canv.drawCentredString(W/2, 0.6*cm, f"— {doc.page} —")
    # cabecera
    if doc.page > 1:
        canv.setFillColor(GOLD_DIM)
        canv.setFont("Helvetica-Bold", 7.5)
        canv.drawString(1.5*cm, H - 0.9*cm, "MANOR ARCADE")
        canv.setFont("Helvetica", 7.5)
        canv.drawRightString(W - 1.5*cm, H - 0.9*cm, "Manual de Usuario")
    canv.restoreState()


# ── Estilos de texto ──────────────────────────────────────────────────────────
def _styles():
    s = {}
    base = ParagraphStyle

    s["cover_title"] = base("cover_title",
        fontName="Helvetica-Bold", fontSize=38, textColor=GOLD,
        alignment=TA_CENTER, spaceAfter=6, leading=44)

    s["cover_subtitle"] = base("cover_subtitle",
        fontName="Helvetica", fontSize=16, textColor=WHITE_DIM,
        alignment=TA_CENTER, spaceAfter=4)

    s["cover_version"] = base("cover_version",
        fontName="Helvetica", fontSize=11, textColor=GOLD_DIM,
        alignment=TA_CENTER)

    s["h1"] = base("h1",
        fontName="Helvetica-Bold", fontSize=19, textColor=GOLD,
        spaceBefore=14, spaceAfter=8, leading=24,
        borderPad=(0,0,4,0))

    s["h2"] = base("h2",
        fontName="Helvetica-Bold", fontSize=13, textColor=GOLD_LIGHT,
        spaceBefore=12, spaceAfter=5, leading=17)

    s["h3"] = base("h3",
        fontName="Helvetica-Bold", fontSize=11, textColor=WHITE,
        spaceBefore=8, spaceAfter=3, leading=14)

    s["body"] = base("body",
        fontName="Helvetica", fontSize=10, textColor=WHITE_DIM,
        spaceBefore=2, spaceAfter=4, leading=15, alignment=TA_JUSTIFY)

    s["body_left"] = base("body_left",
        fontName="Helvetica", fontSize=10, textColor=WHITE_DIM,
        spaceBefore=2, spaceAfter=4, leading=15, alignment=TA_LEFT)

    s["bullet"] = base("bullet",
        fontName="Helvetica", fontSize=10, textColor=WHITE_DIM,
        spaceBefore=1, spaceAfter=1, leading=14,
        leftIndent=16, bulletIndent=0)

    s["bullet_gold"] = base("bullet_gold",
        fontName="Helvetica-Bold", fontSize=10, textColor=GOLD_LIGHT,
        spaceBefore=1, spaceAfter=1, leading=14,
        leftIndent=16, bulletIndent=0)

    s["note"] = base("note",
        fontName="Helvetica-Oblique", fontSize=9, textColor=LIGHT_GRAY,
        spaceBefore=2, spaceAfter=2, leading=13, leftIndent=12)

    s["code"] = base("code",
        fontName="Courier-Bold", fontSize=9, textColor=GOLD_LIGHT,
        spaceBefore=2, spaceAfter=2, leading=13,
        backColor=MED_GRAY, borderPad=4, leftIndent=8)

    s["toc_entry"] = base("toc_entry",
        fontName="Helvetica", fontSize=11, textColor=WHITE_DIM,
        spaceBefore=4, spaceAfter=4, leading=15)

    s["toc_num"] = base("toc_num",
        fontName="Helvetica-Bold", fontSize=11, textColor=GOLD,
        spaceBefore=4, spaceAfter=4, leading=15)

    return s


# ── Flowable: línea divisoria dorada ─────────────────────────────────────────
def gold_rule(width=None):
    return HRFlowable(
        width=width or "100%", thickness=1,
        color=GOLD_DIM, spaceAfter=6, spaceBefore=4)


# ── Flowable: caja de aviso ───────────────────────────────────────────────────
class InfoBox(Flowable):
    def __init__(self, text, icon="ℹ", bg=MED_GRAY, border=GOLD_DIM, text_color=WHITE_DIM):
        super().__init__()
        self.text = text
        self.icon = icon
        self.bg = bg
        self.border = border
        self.text_color = text_color
        self._h = 0

    def wrap(self, aw, ah):
        self._aw = aw
        from reportlab.platypus import Paragraph
        p = Paragraph(self.text,
            ParagraphStyle("ib", fontName="Helvetica", fontSize=9.5,
                           textColor=self.text_color, leading=14))
        _, self._h = p.wrap(aw - 1.2*cm, ah)
        self._h += 18
        return aw, self._h

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(self.bg)
        c.setStrokeColor(self.border)
        c.setLineWidth(1.2)
        c.roundRect(0, 0, self._aw, self._h, 6, fill=1, stroke=1)
        # icono
        c.setFillColor(GOLD)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(8, self._h - 20, self.icon)
        # texto
        from reportlab.platypus import Paragraph
        p = Paragraph(self.text,
            ParagraphStyle("ib", fontName="Helvetica", fontSize=9.5,
                           textColor=self.text_color, leading=14))
        p.wrap(self._aw - 1.2*cm, self._h)
        p.drawOn(c, 1.2*cm, 8)
        c.restoreState()


# ── Tabla de controles ────────────────────────────────────────────────────────
def ctrl_table(rows, st):
    data = [[
        Paragraph("<b>Acción</b>", ParagraphStyle("th", fontName="Helvetica-Bold",
            fontSize=9, textColor=GOLD, alignment=TA_CENTER)),
        Paragraph("<b>Teclado</b>", ParagraphStyle("th", fontName="Helvetica-Bold",
            fontSize=9, textColor=GOLD, alignment=TA_CENTER)),
        Paragraph("<b>Gamepad</b>", ParagraphStyle("th", fontName="Helvetica-Bold",
            fontSize=9, textColor=GOLD, alignment=TA_CENTER)),
    ]]
    for accion, tecla, gpad in rows:
        data.append([
            Paragraph(accion, ParagraphStyle("td", fontName="Helvetica", fontSize=9,
                textColor=WHITE_DIM, leading=12)),
            Paragraph(f"<font color='#{GOLD_LIGHT.hexval()[2:]}'>{tecla}</font>",
                ParagraphStyle("td2", fontName="Courier-Bold", fontSize=9,
                    textColor=GOLD_LIGHT, leading=12, alignment=TA_CENTER)),
            Paragraph(gpad, ParagraphStyle("td3", fontName="Helvetica", fontSize=9,
                textColor=WHITE_DIM, leading=12, alignment=TA_CENTER)),
        ])
    t = Table(data, colWidths=[5.8*cm, 4.5*cm, 5.5*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,0),  DARK_GRAY),
        ("BACKGROUND",  (0,1), (-1,-1), BLACK_PANEL),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [BLACK_PANEL, MED_GRAY]),
        ("GRID",        (0,0), (-1,-1), 0.5, GOLD_DIM),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",  (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 7),
    ]))
    return t


# ── Tabla genérica ────────────────────────────────────────────────────────────
def simple_table(headers, rows, col_widths=None):
    def p(txt, bold=False, color=WHITE_DIM, size=9, center=False):
        return Paragraph(txt, ParagraphStyle("_",
            fontName="Helvetica-Bold" if bold else "Helvetica",
            fontSize=size, textColor=color, leading=13,
            alignment=TA_CENTER if center else TA_LEFT))

    data = [[p(h, bold=True, color=GOLD, center=True) for h in headers]]
    for row in rows:
        data.append([p(str(c)) for c in row])

    cw = col_widths or [W*0.45 - 2*cm] * len(headers)
    t = Table(data, colWidths=cw)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0),  DARK_GRAY),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [BLACK_PANEL, MED_GRAY]),
        ("GRID",          (0,0), (-1,-1), 0.4, GOLD_DIM),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0),(-1,-1),  5),
        ("LEFTPADDING",   (0,0), (-1,-1), 7),
    ]))
    return t


# ── Portada especial ──────────────────────────────────────────────────────────
def draw_cover(canv: canvas.Canvas, doc):
    canv.saveState()
    # fondo degradado (simulado con rectángulos)
    canv.setFillColor(BLACK_DEEP)
    canv.rect(0, 0, W, H, fill=1, stroke=0)
    # franjas decorativas
    for i, alpha in enumerate([0.04, 0.07, 0.04]):
        y = H * (0.35 + i*0.08)
        canv.setFillColorRGB(0.83, 0.69, 0.22, alpha=alpha)
        canv.rect(0, y, W, H*0.07, fill=1, stroke=0)
    # líneas doradas horizontales
    canv.setStrokeColor(GOLD)
    canv.setLineWidth(2)
    canv.line(2*cm, H*0.82, W-2*cm, H*0.82)
    canv.line(2*cm, H*0.30, W-2*cm, H*0.30)
    # línea delgada superior / inferior
    canv.setLineWidth(0.6)
    canv.setStrokeColor(GOLD_DIM)
    canv.line(2*cm, H*0.83, W-2*cm, H*0.83)
    canv.line(2*cm, H*0.29, W-2*cm, H*0.29)
    # nombre del producto — grande
    canv.setFillColor(GOLD)
    canv.setFont("Helvetica-Bold", 52)
    canv.drawCentredString(W/2, H*0.68, "MANOR")
    canv.setFont("Helvetica-Bold", 52)
    canv.drawCentredString(W/2, H*0.57, "ARCADE")
    # subtítulo
    canv.setFillColor(WHITE_DIM)
    canv.setFont("Helvetica", 16)
    canv.drawCentredString(W/2, H*0.50, "Manual Completo de Usuario")
    # versión
    canv.setFillColor(GOLD_DIM)
    canv.setFont("Helvetica", 10)
    canv.drawCentredString(W/2, H*0.46, "Versión 0.3  ·  Frontend de Emulación Retro")
    # tagline abajo
    canv.setFillColor(LIGHT_GRAY)
    canv.setFont("Helvetica-Oblique", 10)
    canv.drawCentredString(W/2, H*0.34, "Activación · Configuración · Uso · Solución de Problemas")
    # pie
    canv.setFillColor(GOLD_DIM)
    canv.setFont("Helvetica-Bold", 8)
    canv.drawCentredString(W/2, 1.5*cm, "CONFIDENCIAL — USO EXCLUSIVO DEL OPERADOR")
    canv.restoreState()


# ═════════════════════════════════════════════════════════════════════════════
# CONTENIDO
# ═════════════════════════════════════════════════════════════════════════════
def build():
    st = _styles()

    doc = SimpleDocTemplate(
        OUTPUT, pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm,
        topMargin=1.8*cm, bottomMargin=1.6*cm,
        title="Manual Manor Arcade",
        author="Manor Arcade",
    )

    story = []

    # ── PORTADA ───────────────────────────────────────────────────────────────
    story.append(PageBreak())   # la primera página usa draw_cover

    # ── ÍNDICE ────────────────────────────────────────────────────────────────
    story.append(Paragraph("Índice de Contenido", st["h1"]))
    story.append(gold_rule())
    toc = [
        ("1", "Qué es Manor Arcade"),
        ("2", "Activación y Primer Arranque"),
        ("3", "Estructura de Carpetas"),
        ("4", "Cómo Agregar ROMs (Juegos)"),
        ("5", "La Interfaz Principal"),
        ("6", "Navegación y Controles"),
        ("7", "Lanzar un Juego"),
        ("8", "Menú de Pausa"),
        ("9", "Favoritos e Historial"),
        ("10", "Ajustes Generales"),
        ("11", "Ajustes de Consola"),
        ("12", "Temas Visuales"),
        ("13", "Scraper de Portadas"),
        ("14", "Modo Kiosco"),
        ("15", "Consolas y Formatos Soportados"),
        ("16", "Solución de Problemas"),
    ]
    for num, titulo in toc:
        row_data = [
            Paragraph(f"<b>{num}</b>", ParagraphStyle("n", fontName="Helvetica-Bold",
                fontSize=11, textColor=GOLD)),
            Paragraph(titulo, ParagraphStyle("t", fontName="Helvetica",
                fontSize=11, textColor=WHITE_DIM)),
        ]
        t = Table([row_data], colWidths=[1.2*cm, 14*cm])
        t.setStyle(TableStyle([
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("TOPPADDING", (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LINEBELOW", (0,0), (-1,-1), 0.3, GOLD_DIM),
        ]))
        story.append(t)

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 1 — QUÉ ES MANOR ARCADE
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("1  ·  Qué es Manor Arcade", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Manor Arcade es un <b>frontend de emulación retro</b> diseñado para ser "
        "utilizado en consolas de sala de juegos o en el hogar. Su objetivo es "
        "reunir todos tus juegos de distintas plataformas en una sola interfaz "
        "elegante, fácil de navegar con un gamepad o un teclado, sin necesidad "
        "de conocimientos técnicos.", st["body"]))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "Soporta <b>12 sistemas de juego clásicos</b> y utiliza los mejores "
        "emuladores disponibles para garantizar la máxima compatibilidad y calidad "
        "de imagen. Las portadas de los juegos se descargan automáticamente desde "
        "ScreenScraper, y los ajustes por consola permiten personalizar la "
        "resolución, la relación de aspecto y el monitor de destino.", st["body"]))
    story.append(Spacer(1, 0.4*cm))
    story.append(InfoBox(
        "Manor Arcade <b>no incluye ROMs ni BIOS</b>. El usuario es responsable "
        "de obtener legalmente las copias de seguridad de los juegos que posee.",
        icon="⚠", bg=HexColor("#1C1000"), border=HexColor("#8B6000"),
        text_color=HexColor("#FFD580")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 2 — ACTIVACIÓN Y PRIMER ARRANQUE
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("2  ·  Activación y Primer Arranque", st["h1"]))
    story.append(gold_rule())

    story.append(Paragraph("2.1  Requisitos del sistema", st["h2"]))
    reqs = [
        ["Sistema operativo", "Windows 10 / 11  (64 bits)"],
        ["RAM mínima", "8 GB  (16 GB recomendado para PS2 / Wii)"],
        ["Almacenamiento", "SSD recomendado — mínimo 20 GB libres para ROMs"],
        ["GPU", "Compatible con DirectX 11 o superior"],
        ["Gamepad (opcional)", "Control USB o Bluetooth compatible con XInput / DirectInput"],
    ]
    story.append(simple_table(["Componente", "Especificación"],
        reqs, [5*cm, 10.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("2.2  Activación de la licencia", st["h2"]))
    story.append(Paragraph(
        "La primera vez que ejecutes <b>ManorArcade.exe</b> se mostrará la pantalla "
        "de activación de licencia. Ingresa la clave de activación que recibiste "
        "al adquirir el producto.", st["body"]))
    story.append(Spacer(1, 0.2*cm))
    steps = [
        "Ejecuta ManorArcade.exe haciendo doble clic.",
        "En la pantalla de licencia escribe tu <b>clave de activación</b> "
            "y presiona <b>Activar</b>.",
        "Si la clave es válida, Manor Arcade arrancará directamente.",
        "Si hay algún problema con la clave, contacta al proveedor con el mensaje "
            "de error exacto que aparece en pantalla.",
    ]
    for i, s in enumerate(steps, 1):
        story.append(Paragraph(f"<b>{i}.</b>  {s}", st["bullet"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("2.3  Video de introducción", st["h2"]))
    story.append(Paragraph(
        "Al arrancar por primera vez (o si no hay historial de juego) se reproducirá "
        "el video de introducción de Manor Arcade. Puedes omitirlo presionando "
        "<b>cualquier tecla</b> o el botón <b>A / ✕</b> del gamepad. "
        "Si el historial contiene partidas previas, Manor Arcade abrirá "
        "directamente la sección <b>Recientes</b>.", st["body"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("2.4  Contraseña de administrador", st["h2"]))
    story.append(Paragraph(
        "Para acceder a los <b>Ajustes</b> desde la pantalla principal es necesario "
        "ingresar la contraseña de administrador. Esta contraseña fue configurada "
        "durante la instalación. Consúltala con el operador o proveedor del sistema.",
        st["body"]))
    story.append(InfoBox(
        "Guarda la contraseña de administrador en un lugar seguro. "
        "Sin ella no podrás cambiar configuraciones avanzadas.",
        icon="🔒", bg=HexColor("#0A0A1A"), border=BLUE_SOFT,
        text_color=HexColor("#A8C8FF")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 3 — ESTRUCTURA DE CARPETAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("3  ·  Estructura de Carpetas", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Manor Arcade espera encontrar los archivos en una estructura de carpetas "
        "específica, <b>junto al ejecutable</b> (ManorArcade.exe).", st["body"]))
    story.append(Spacer(1, 0.3*cm))

    folder_tree = [
        ("ManorArcade.exe",               "Ejecutable principal"),
        ("roms/",                          "Carpeta raíz de todos los juegos"),
        ("  roms/ps2/",                    "ROMs de PlayStation 2"),
        ("  roms/ps1/",                    "ROMs de PlayStation 1"),
        ("  roms/n64/",                    "ROMs de Nintendo 64"),
        ("  roms/snes/",                   "ROMs de Super Nintendo"),
        ("  roms/nes/",                    "ROMs de Nintendo NES"),
        ("  roms/gamecube/",               "ROMs de GameCube"),
        ("  roms/wii/",                    "ROMs de Wii"),
        ("  roms/psp/",                    "ROMs de PSP"),
        ("  roms/gba/",                    "ROMs de Game Boy Advance"),
        ("  roms/nds/",                    "ROMs de Nintendo DS"),
        ("  roms/genesis/",                "ROMs de Sega Genesis / Mega Drive"),
        ("  roms/dreamcast/",              "ROMs de Dreamcast"),
        ("emulators/",                     "Emuladores (no modificar)"),
        ("assets/",                        "Portadas e imágenes del sistema"),
        ("data/",                          "Configuración y caché (no borrar)"),
    ]
    story.append(simple_table(["Ruta / Carpeta", "Descripción"],
        folder_tree, [6.5*cm, 9*cm]))

    story.append(Spacer(1, 0.4*cm))
    story.append(InfoBox(
        "Las carpetas de ROMs se crean automáticamente la primera vez que "
        "arranques Manor Arcade. Si no aparecen, cierra la aplicación y "
        "vuelve a abrirla.", icon="ℹ"))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 4 — CÓMO AGREGAR ROMS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("4  ·  Cómo Agregar ROMs (Juegos)", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Agregar un juego a Manor Arcade es tan sencillo como copiar el archivo "
        "a la carpeta correcta. La aplicación detecta los cambios automáticamente.",
        st["body"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Pasos para agregar un juego:", st["h2"]))
    add_steps = [
        "Cierra Manor Arcade si está abierto.",
        "Copia el archivo del juego (ROM) en la carpeta del sistema correspondiente. "
            "Por ejemplo, un juego de PS2 va en <b>roms/ps2/</b>.",
        "Si el juego viene en carpeta propia (como algunos juegos de PS2 o GameCube), "
            "copia <b>la carpeta entera</b> dentro de la carpeta del sistema.",
        "Abre Manor Arcade. El juego aparecerá automáticamente en la lista.",
        "Si ya tienes Manor Arcade abierto, presiona <b>F5</b> o ve a "
            "<b>Ajustes → Escanear juegos</b> para actualizar la lista sin reiniciar.",
    ]
    for i, s in enumerate(add_steps, 1):
        story.append(Paragraph(f"<b>{i}.</b>  {s}", st["bullet"]))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Formatos de archivo aceptados por sistema:", st["h2"]))

    formats = [
        ("PlayStation 2",     ".iso  .bin  .chd  .zip"),
        ("PlayStation 1",     ".bin  .cue  .iso  .img  .pbp  .chd"),
        ("Nintendo 64",       ".z64  .n64  .v64  .zip  .7z"),
        ("Super Nintendo",    ".sfc  .smc  .zip  .7z"),
        ("Nintendo NES",      ".nes  .zip  .7z"),
        ("GameCube",          ".iso  .gcm  .rvz  .wbfs  .chd"),
        ("Wii",               ".iso  .wbfs  .rvz  .chd"),
        ("PSP",               ".iso  .cso  .pbp  .chd"),
        ("Game Boy Advance",  ".gba  .zip  .7z"),
        ("Nintendo DS",       ".nds  .zip  .7z"),
        ("Sega Genesis",      ".md  .bin  .smd  .gen  .zip  .7z"),
        ("Dreamcast",         ".cdi  .gdi  .chd"),
    ]
    story.append(simple_table(["Consola", "Formatos aceptados"],
        formats, [5.5*cm, 10*cm]))

    story.append(Spacer(1, 0.3*cm))
    story.append(InfoBox(
        "<b>Consejo:</b> El formato <b>.chd</b> es recomendado para PS1, PS2 y "
        "Dreamcast porque comprime el juego sin pérdida de calidad y ocupa "
        "significativamente menos espacio en disco.", icon="💡",
        bg=HexColor("#0A1500"), border=GREEN_SOFT, text_color=HexColor("#A8F0C0")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 5 — LA INTERFAZ PRINCIPAL
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("5  ·  La Interfaz Principal", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "La pantalla principal de Manor Arcade se divide en tres áreas:", st["body"]))
    story.append(Spacer(1, 0.2*cm))

    areas = [
        ("Barra superior (Header)",
         "Muestra el logo de Manor Arcade, el sistema activo, el número de juegos, "
         "el estado del gamepad y los botones de Ajustes y Salir. "
         "También incluye el control de volumen de la música de fondo."),
        ("Carrusel de consolas",
         "Fila horizontal con las tarjetas de cada sistema. "
         "Navega con las flechas ◀ ▶ o el D-pad del gamepad para cambiar de consola. "
         "Cada tarjeta muestra el nombre de la consola y el número de juegos disponibles."),
        ("Cuadrícula de juegos",
         "Muestra todos los juegos del sistema seleccionado en una cuadrícula de 5 columnas, "
         "con la portada de cada juego. En la parte superior hay una barra de búsqueda "
         "y filtros por categoría (Todos / Recientes / Favoritos)."),
    ]
    for titulo, desc in areas:
        story.append(KeepTogether([
            Paragraph(f"▶  {titulo}", st["h3"]),
            Paragraph(desc, st["body"]),
            Spacer(1, 0.2*cm),
        ]))

    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph("Barra de búsqueda y filtros:", st["h2"]))
    story.append(Paragraph(
        "Encima de la cuadrícula de juegos encontrarás:", st["body_left"]))
    filtros = [
        "Barra de búsqueda — escribe el nombre del juego para filtrarlo en tiempo real.",
        "Botón <b>Todos</b> — muestra todos los juegos del sistema.",
        "Botón <b>Recientes</b> — muestra los últimos juegos que abriste.",
        "Botón <b>Favoritos</b> — muestra solo los juegos marcados como favoritos.",
    ]
    for f in filtros:
        story.append(Paragraph(f"• {f}", st["bullet"]))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 6 — NAVEGACIÓN Y CONTROLES
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("6  ·  Navegación y Controles", st["h1"]))
    story.append(gold_rule())

    story.append(Paragraph("6.1  Pantalla principal", st["h2"]))
    main_ctrls = [
        ("Navegar juegos",          "Flechas ↑ ↓ ← →",    "D-pad / Stick izquierdo"),
        ("Seleccionar / Lanzar",    "Enter / Space",       "A / ✕  (botón derecho)"),
        ("Cambiar consola",         "Tab / Shift+Tab",     "LB / RB  o  ← → (carrusel)"),
        ("Marcar Favorito",         "F",                   "Y / △  (botón arriba)"),
        ("Buscar",                  "Ctrl+F  o  /",        "Botón Select / Back"),
        ("Ajustes (requiere clave)","S",                   "☰ Start"),
        ("Salir / Menú de salida",  "Esc",                 "B / ○  (botón izq.)"),
        ("Rescanear juegos",        "F5",                  "—"),
        ("Abrir Scraper",           "Tab",                 "—"),
    ]
    story.append(ctrl_table(main_ctrls, st))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("6.2  Menú de salida", st["h2"]))
    exit_ctrls = [
        ("Cerrar Manor Arcade",  "Enter / A",  "A  (confirmar)"),
        ("Minimizar a taskbar",  "M",           "☰  (Start / Menu)"),
        ("Cancelar y volver",    "Esc / B",     "B / ○"),
    ]
    story.append(ctrl_table(exit_ctrls, st))
    story.append(Spacer(1, 0.2*cm))
    story.append(InfoBox(
        "El botón <b>Minimizar</b> oculta Manor Arcade en la barra de tareas de Windows "
        "sin cerrarlo. Útil cuando los clientes necesitan acceder temporalmente al escritorio.",
        icon="ℹ"))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("6.3  Pantalla de ajustes", st["h2"]))
    settings_ctrls = [
        ("Navegar secciones",         "↑ ↓",              "D-pad ↑ ↓"),
        ("Cambiar pestaña",           "← →  o  Tab",       "D-pad ← →  o  LB/RB"),
        ("Guardar ajustes",           "Enter",             "A  (botón Y / △ también guarda)"),
        ("Volver / Cerrar ajustes",   "Esc",               "B / ○"),
    ]
    story.append(ctrl_table(settings_ctrls, st))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 7 — LANZAR UN JUEGO
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("7  ·  Lanzar un Juego", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Para iniciar un juego sigue estos pasos:", st["body"]))
    story.append(Spacer(1, 0.2*cm))
    launch_steps = [
        "Selecciona la consola en el <b>carrusel de sistemas</b> (fila superior).",
        "Navega por la cuadrícula hasta el juego que deseas.",
        "Presiona <b>Enter</b> (teclado) o <b>A / ✕</b> (gamepad) para seleccionarlo.",
        "Aparecerá la <b>pantalla de carga</b> con la portada del juego y su título. "
            "Espera unos segundos a que el emulador arranque.",
        "Manor Arcade se minimizará automáticamente una vez que el emulador esté listo.",
        "Cuando termines de jugar, <b>cierra el emulador</b> normalmente (Alt+F4 o "
            "desde el menú del emulador). Manor Arcade volverá a primer plano "
            "automáticamente.",
    ]
    for i, s in enumerate(launch_steps, 1):
        story.append(Paragraph(f"<b>{i}.</b>  {s}", st["bullet"]))
    story.append(Spacer(1, 0.3*cm))
    story.append(InfoBox(
        "<b>Si el emulador no abre</b> o aparece un mensaje de error en rojo, "
        "verifica que los archivos del emulador estén en la carpeta "
        "<b>emulators/</b> junto al ejecutable y que el archivo de la ROM "
        "no esté dañado o en un formato incorrecto.", icon="⚠",
        bg=HexColor("#1C0000"), border=RED_SOFT,
        text_color=HexColor("#FFB0B0")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 8 — MENÚ DE PAUSA
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("8  ·  Menú de Pausa", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Mientras un juego está en ejecución, puedes <b>pausar y acceder a opciones "
        "adicionales</b> regresando temporalmente a Manor Arcade. El menú de pausa "
        "se activa automáticamente al volver a Manor Arcade mientras el emulador "
        "sigue corriendo.", st["body"]))
    story.append(Spacer(1, 0.2*cm))
    pause_opts = [
        ("Continuar",      "Vuelve al emulador — el juego sigue donde lo dejaste."),
        ("Ajustes del juego",  "Permite cambiar la resolución, relación de aspecto "
                               "y otras opciones <b>para este juego en específico</b> "
                               "(override individual sobre los ajustes globales de consola)."),
        ("Salir del juego", "Cierra el emulador y regresa al menú principal de Manor Arcade."),
    ]
    for op, desc in pause_opts:
        story.append(Paragraph(f"<b>{op}</b> — {desc}", st["bullet"]))
    story.append(Spacer(1, 0.2*cm))
    story.append(InfoBox(
        "Los <b>ajustes por juego</b> tienen prioridad sobre los ajustes globales "
        "de la consola. Úsalos para configurar juegos que requieren opciones especiales "
        "sin afectar al resto de los títulos del sistema.", icon="💡",
        bg=HexColor("#0A1500"), border=GREEN_SOFT, text_color=HexColor("#A8F0C0")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 9 — FAVORITOS E HISTORIAL
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("9  ·  Favoritos e Historial", st["h1"]))
    story.append(gold_rule())

    story.append(Paragraph("Favoritos:", st["h2"]))
    story.append(Paragraph(
        "Marca tus juegos favoritos para acceder a ellos rápidamente desde el "
        "filtro <b>Favoritos</b> sin importar la consola.", st["body"]))
    fav_steps = [
        "Selecciona el juego en la cuadrícula (sin lanzarlo).",
        "Presiona <b>F</b> (teclado) o <b>Y / △</b> (gamepad).",
        "El ícono de estrella ★ aparecerá sobre la portada del juego.",
        "Para quitar de favoritos repite la misma acción.",
    ]
    for i, s in enumerate(fav_steps, 1):
        story.append(Paragraph(f"<b>{i}.</b>  {s}", st["bullet"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Historial (Recientes):", st["h2"]))
    story.append(Paragraph(
        "Manor Arcade guarda automáticamente los últimos juegos que abriste. "
        "Selecciona <b>Recientes</b> en los filtros para ver esta lista. "
        "Si hay historial, Manor Arcade abrirá esta sección al arrancar para "
        "que puedas retomar rápidamente donde lo dejaste.", st["body"]))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 10 — AJUSTES GENERALES
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("10  ·  Ajustes Generales", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Para acceder a los ajustes presiona <b>S</b> o el botón <b>☰ Start</b> "
        "del gamepad en la pantalla principal. Se pedirá la contraseña de "
        "administrador. Una vez dentro, navega entre las pestañas con "
        "<b>D-pad ← →</b> o las teclas de flecha.", st["body"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Pestaña: General", st["h2"]))
    gen_opts = [
        ("Sonido de UI",       "Activa / desactiva los efectos de sonido de la interfaz."),
        ("Sonido de video",    "Activa el audio en los videos de vista previa de juegos."),
        ("Música de fondo",    "Activa / desactiva la música ambiental de Manor Arcade."),
        ("Volumen de música",  "Ajusta el volumen de la música de fondo (0 – 100 %)."),
        ("Vista previa de video", "Muestra un clip de video del juego seleccionado."),
        ("Video de introducción", "Activa el video de intro al arrancar la aplicación."),
        ("Volumen de intro",   "Volumen independiente para el video de introducción."),
        ("Delay de video",     "Segundos de espera antes de reproducir la vista previa."),
        ("Auto-scrape portadas", "Descarga portadas automáticamente al agregar juegos."),
        ("Modo kiosco",        "Activa el bloqueo de pantalla completa (ver sección 14)."),
    ]
    story.append(simple_table(["Opción", "Descripción"], gen_opts, [4.5*cm, 11*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Pestaña: Emuladores", st["h2"]))
    story.append(Paragraph(
        "Permite configurar la ruta personalizada del ejecutable de cada emulador, "
        "si deseas usar una versión diferente a la incluida. "
        "También permite activar la opción <b>Pantalla completa</b> y "
        "<b>Omitir intro del emulador</b> para cada sistema de forma independiente.",
        st["body"]))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 11 — AJUSTES DE CONSOLA
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("11  ·  Ajustes de Consola", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Los <b>Ajustes de Consola</b> permiten personalizar la configuración de "
        "cada emulador de forma independiente: resolución, monitor de destino, "
        "relación de aspecto y más. Para acceder, ve a Ajustes y selecciona "
        "la pestaña del sistema que deseas configurar.", st["body"]))
    story.append(Spacer(1, 0.2*cm))

    console_opts = [
        ("Monitor",         "Selecciona en qué pantalla se lanzará el emulador. "
                            "Útil en configuraciones con múltiples monitores."),
        ("Resolución",      "Multiplicador de resolución interna (1x, 2x, 3x, 4x...). "
                            "Mayor valor = mejor imagen pero más exigente para la GPU."),
        ("Relación de aspecto", "Formato de la imagen: 16:9 (panorámico), 4:3 (original), "
                                "o Auto."),
        ("Filtro bilineal", "Suaviza los bordes de los píxeles. Desactivar preserva "
                            "el aspecto pixel-art original."),
        ("VSync",           "Sincronización vertical. Evita el tearing pero puede "
                            "añadir algo de latencia."),
        ("Anisotropía",     "Mejora la nitidez de texturas en perspectiva (solo PS2/PSP). "
                            "Valores: 2x, 4x, 8x, 16x."),
        ("Saltar BIOS",     "Para PS1 y PS2: omite la pantalla de arranque de Sony y "
                            "carga el juego directamente (Fast Boot)."),
        ("Pantalla completa", "Lanza el emulador siempre en pantalla completa."),
    ]
    story.append(simple_table(["Opción", "Descripción"], console_opts, [4*cm, 11.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Cómo cambiar opciones con el gamepad:", st["h2"]))
    console_nav = [
        ("Navegar entre opciones", "D-pad ↑ ↓"),
        ("Cambiar valor (combo / toggle)", "D-pad ← →  o  A"),
        ("Guardar y cerrar", "Botón Guardar (navegar hasta él y presionar A)"),
        ("Cancelar sin guardar", "B / ○  o  Esc"),
    ]
    story.append(simple_table(["Acción", "Control"], console_nav, [7*cm, 8.5*cm]))
    story.append(Spacer(1, 0.3*cm))
    story.append(InfoBox(
        "Los ajustes de consola se aplican <b>al siguiente lanzamiento</b>. "
        "Si un juego tiene ajustes individuales configurados (desde el menú de pausa), "
        "esos tienen prioridad sobre los ajustes globales de la consola.", icon="ℹ"))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 12 — TEMAS VISUALES
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("12  ·  Temas Visuales", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "Manor Arcade incluye <b>9 temas visuales</b> para personalizar la apariencia "
        "de la interfaz. El tema se cambia desde <b>Ajustes → Tema</b>. "
        "Al confirmar el cambio, la aplicación se reiniciará automáticamente para "
        "aplicar el nuevo diseño.", st["body"]))
    story.append(Spacer(1, 0.2*cm))

    temas = [
        ("Dorado Elegante",    "gold",     "Negro profundo y dorado refinado. Tema clásico de Manor Arcade."),
        ("Cristal Premium",    "glass",    "Glassmorphism translúcido con tonos azul-violeta."),
        ("Minimalista",        "minimal",  "Gris carbón y blanco — estilo Apple TV / PS5."),
        ("Atardecer",          "sunset",   "Naranja cálido y violeta profundo — cielo al anochecer."),
        ("Bosque",             "forest",   "Verde esmeralda y madera oscura — naturaleza y calma."),
        ("Océano",             "ocean",    "Azul profundo y turquesa — calma submarina."),
        ("Castle",             "castle",   "Castillo medieval de noche — piedra oscura y oro antiguo."),
        ("Vice City",          "vicecity", "Miami de noche — neón rosa estilo años 80."),
        ("Coaster",            "coaster",  "Parque de diversiones — luces de feria y fuegos artificiales."),
    ]
    story.append(simple_table(["Nombre", "Clave", "Descripción"],
        temas, [4*cm, 2.5*cm, 9*cm]))
    story.append(Spacer(1, 0.3*cm))
    story.append(InfoBox(
        "El tema activo se guarda automáticamente y persiste entre reinicios. "
        "Solo se requiere reinicio una vez por cambio de tema.",
        icon="ℹ"))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 13 — SCRAPER DE PORTADAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("13  ·  Scraper de Portadas", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "El <b>Scraper</b> descarga automáticamente las portadas, títulos y metadatos "
        "de tus juegos desde la base de datos de <b>ScreenScraper.fr</b>. "
        "Necesitas una cuenta gratuita en ese sitio para usarlo.", st["body"]))
    story.append(Spacer(1, 0.2*cm))

    story.append(Paragraph("Configuración inicial del Scraper:", st["h2"]))
    scraper_steps = [
        "Crea una cuenta gratuita en <b>screenscraper.fr</b>.",
        "En Manor Arcade ve a <b>Ajustes → Scraper</b>.",
        "Ingresa tu <b>usuario y contraseña</b> de ScreenScraper.",
        "Selecciona el <b>sistema</b> que deseas raspar (o todos).",
        "Presiona <b>Iniciar Scraper</b> y espera a que descargue las portadas.",
    ]
    for i, s in enumerate(scraper_steps, 1):
        story.append(Paragraph(f"<b>{i}.</b>  {s}", st["bullet"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Scraper automático:", st["h2"]))
    story.append(Paragraph(
        "Si tienes activada la opción <b>Auto-scrape portadas</b> en Ajustes Generales, "
        "Manor Arcade intentará descargar la portada automáticamente cada vez que "
        "detecte un juego nuevo en la carpeta de ROMs.", st["body"]))
    story.append(Spacer(1, 0.2*cm))
    story.append(InfoBox(
        "Si una portada no se descarga correctamente puedes agregar manualmente "
        "una imagen .jpg en la carpeta <b>assets/covers/&lt;sistema&gt;/</b> "
        "con el mismo nombre que el archivo ROM.", icon="💡",
        bg=HexColor("#0A1500"), border=GREEN_SOFT, text_color=HexColor("#A8F0C0")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 14 — MODO KIOSCO
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("14  ·  Modo Kiosco", st["h1"]))
    story.append(gold_rule())
    story.append(Paragraph(
        "El <b>Modo Kiosco</b> está diseñado para instalaciones públicas o comerciales "
        "donde se necesita que los clientes solo puedan usar Manor Arcade, sin "
        "acceso al escritorio de Windows.", st["body"]))
    story.append(Spacer(1, 0.2*cm))

    story.append(Paragraph("Qué hace el Modo Kiosco:", st["h2"]))
    kiosk_feats = [
        "Oculta la barra de tareas de Windows mientras Manor Arcade está activo.",
        "Bloquea la tecla Windows (⊞) para evitar salir accidentalmente a Windows.",
        "Mantiene la ventana de Manor Arcade siempre en primer plano.",
        "Se desactiva automáticamente cuando se usa la función <b>Minimizar</b> "
            "del menú de salida (para que el operador pueda acceder al escritorio).",
    ]
    for f in kiosk_feats:
        story.append(Paragraph(f"• {f}", st["bullet"]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("Activar / Desactivar Modo Kiosco:", st["h2"]))
    story.append(Paragraph(
        "Ve a <b>Ajustes → General → Modo Kiosco</b> y marca o desmarca la casilla. "
        "El cambio se aplica inmediatamente sin necesidad de reiniciar.",
        st["body"]))
    story.append(Spacer(1, 0.2*cm))
    story.append(InfoBox(
        "<b>Para salir del modo kiosco temporalmente</b> (como operador): "
        "Presiona <b>Esc</b> en la pantalla principal, luego en el menú de salida "
        "selecciona <b>Minimizar</b> (tecla M o botón ☰). "
        "Esto desactivará el kiosco y minimizará Manor Arcade, dándote acceso al "
        "escritorio. Para restaurarlo, haz clic en Manor Arcade en la barra de "
        "tareas.", icon="🔑",
        bg=HexColor("#001020"), border=BLUE_SOFT,
        text_color=HexColor("#A8C8FF")))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 15 — CONSOLAS Y FORMATOS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("15  ·  Consolas y Emuladores Soportados", st["h1"]))
    story.append(gold_rule())

    consoles_info = [
        ("PlayStation 2",     "PCSX2-Qt",              "ps2",       "Alta"),
        ("PlayStation 1",     "Duckstation",           "ps1",       "Alta"),
        ("Nintendo 64",       "Project64",             "n64",       "Alta"),
        ("Super Nintendo",    "Snes9x / RetroArch",    "snes",      "Alta"),
        ("Nintendo NES",      "Mesen / RetroArch",     "nes",       "Alta"),
        ("GameCube",          "Dolphin",               "gamecube",  "Alta"),
        ("Wii",               "Dolphin",               "wii",       "Alta"),
        ("PSP",               "PPSSPP",                "psp",       "Alta"),
        ("Game Boy Advance",  "mGBA / RetroArch",      "gba",       "Alta"),
        ("Nintendo DS",       "melonDS / RetroArch",   "nds",       "Media"),
        ("Sega Genesis",      "RetroArch (Genesis+GX)","genesis",   "Alta"),
        ("Dreamcast",         "Flycast",               "dreamcast", "Alta"),
    ]
    story.append(simple_table(
        ["Consola", "Emulador", "Carpeta ROMs", "Compatibilidad"],
        consoles_info,
        [4.2*cm, 4.2*cm, 3.2*cm, 2.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("BIOS requeridas:", st["h2"]))
    story.append(Paragraph(
        "Algunos emuladores necesitan archivos BIOS para funcionar correctamente. "
        "Estos archivos <b>no se incluyen</b> con Manor Arcade y deben obtenerse "
        "legalmente de los equipos originales.", st["body"]))
    bios = [
        ("PlayStation 2",  "SCPH-70012.bin (u otro modelo)", "emulators/pcsx2/bios/"),
        ("PlayStation 1",  "scph5501.bin (u otro modelo)",   "emulators/duckstation/bios/"),
        ("Nintendo DS",    "bios7.bin / bios9.bin / firmware.bin", "emulators/nds/bios/"),
    ]
    story.append(simple_table(
        ["Consola", "Archivo BIOS", "Ubicación"],
        bios, [3.5*cm, 6*cm, 6*cm]))

    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # 16 — SOLUCIÓN DE PROBLEMAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("16  ·  Solución de Problemas", st["h1"]))
    story.append(gold_rule())

    problems = [
        (
            "El juego no aparece en la lista",
            [
                "Verifica que el archivo esté en la carpeta correcta: <b>roms/&lt;sistema&gt;/</b>.",
                "Comprueba que la extensión del archivo sea compatible (ver Sección 4).",
                "Presiona <b>F5</b> para rescanear o reinicia Manor Arcade.",
                "Asegúrate de que el archivo no esté comprimido en un formato no soportado.",
            ]
        ),
        (
            "El emulador no abre / mensaje de error en rojo",
            [
                "Verifica que el ejecutable del emulador esté en <b>emulators/&lt;carpeta&gt;/</b>.",
                "Comprueba que el archivo ROM no esté dañado.",
                "Para PS1 y PS2: verifica que la BIOS esté en la ubicación correcta.",
                "Asegúrate de que tu GPU soporte DirectX 11 o Vulkan.",
            ]
        ),
        (
            "El juego se lanza en el monitor equivocado",
            [
                "Ve a <b>Ajustes → Ajustes de Consola → Monitor</b> y selecciona "
                    "el monitor correcto.",
                "Guarda y vuelve a lanzar el juego.",
                "Si el problema persiste, intenta cambiar la opción de monitor y "
                    "volver al monitor original.",
            ]
        ),
        (
            "La portada no aparece (imagen gris)",
            [
                "Abre el <b>Scraper</b> (Tab en la pantalla principal) y descarga "
                    "las portadas del sistema.",
                "O copia manualmente una imagen .jpg en "
                    "<b>assets/covers/&lt;sistema&gt;/</b> con el nombre exacto del ROM.",
            ]
        ),
        (
            "El gamepad no funciona",
            [
                "Verifica que el control esté conectado antes de abrir Manor Arcade.",
                "Reconecta el gamepad y espera a que Windows lo detecte.",
                "Comprueba en el indicador de la barra superior: el ícono de gamepad "
                    "debe mostrar 'Conectado'.",
                "Usa un control compatible con XInput (Xbox) o DirectInput.",
            ]
        ),
        (
            "La música o los sonidos no funcionan",
            [
                "Ve a <b>Ajustes → General</b> y verifica que Música y Sonido de UI estén activados.",
                "Comprueba que el volumen del sistema Windows no esté en 0.",
                "Reinicia Manor Arcade.",
            ]
        ),
        (
            "Manor Arcade no arranca",
            [
                "Asegúrate de ejecutar como administrador (clic derecho → Ejecutar como administrador).",
                "Verifica que la carpeta <b>data/</b> no haya sido borrada.",
                "Reinstala el paquete Visual C++ Redistributable si hay errores de DLL.",
            ]
        ),
    ]
    for titulo, soluciones in problems:
        story.append(KeepTogether([
            Paragraph(f"▶  {titulo}", st["h3"]),
        ] + [
            Paragraph(f"• {s}", st["bullet"]) for s in soluciones
        ] + [Spacer(1, 0.25*cm)]))

    story.append(Spacer(1, 0.5*cm))
    story.append(gold_rule())
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(
        "Para soporte técnico adicional, contacta a tu proveedor de Manor Arcade "
        "con una descripción detallada del problema y, si es posible, una captura "
        "de pantalla del mensaje de error.",
        st["body"]))

    # ── Construir PDF ─────────────────────────────────────────────────────────
    def _first_page(canv, doc):
        draw_cover(canv, doc)

    def _later_pages(canv, doc):
        _page_bg(canv, doc)

    doc.build(story, onFirstPage=_first_page, onLaterPages=_later_pages)
    print(f"[OK] PDF generado: {OUTPUT}")


if __name__ == "__main__":
    build()
