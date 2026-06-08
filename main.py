import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
    QGridLayout,
    QScrollArea
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from game_scanner import scan_games
from game_card import GameCard
from launcher import launch_game


# =========================================================
# HILO DE MONITOREO EN SEGUNDO PLANO
# =========================================================
class ProcessMonitor(QThread):
    # Señal que se activará cuando el emulador se cierre
    process_finished = pyqtSignal()

    def __init__(self, process):
        super().__init__()
        self.process = process

    def run(self):
        if self.process:
            # .wait() detiene este hilo (no la interfaz) hasta que el proceso de Windows muera
            self.process.wait()
        self.process_finished.emit()


# =========================================================
# VENTANA PRINCIPAL DEL FRONTEND
# =========================================================
class ManorArcade(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Manor Arcade")

        self.setStyleSheet("""
            QMainWindow {
                background-color: #050505;
            }
            QLabel {
                color: white;
            }
            QListWidget {
                background: #0B0F14;
                color: white;
                border: none;
                font-size: 18px;
                outline: none;
            }
            QListWidget::item {
                padding: 18px;
                margin: 4px;
                border-radius: 10px;
            }
            QListWidget::item:selected {
                background: #D4AF37;
                color: black;
                font-weight: bold;
            }
            QScrollArea {
                background-color: transparent;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # PANEL IZQUIERDO (MENÚ)
        left_panel = QWidget()
        left_panel.setFixedWidth(320)
        left_panel.setStyleSheet("""
            background-color: #0B0F14;
            border-right: 1px solid #1E232B;
        """)

        left_layout = QVBoxLayout()
        self.logo = QLabel()
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap("assets/logos/torres_logo.png")
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                260, 160,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.logo.setPixmap(pixmap)
        else:
            self.logo.setText("TORRES CUSTOM MANOR")
            self.logo.setStyleSheet("font-size: 20px; font-weight: bold; color: #D4AF37; padding: 20px;")

        left_layout.addWidget(self.logo)

        self.menu = QListWidget()
        sistemas = [
            "PlayStation 2",
            "PlayStation",
            "Nintendo 64",
            "Super Nintendo",
            "GameCube",
            "PSP"
        ]

        for sistema in sistemas:
            self.menu.addItem(QListWidgetItem(sistema))

        self.menu.setCurrentRow(0)
        left_layout.addWidget(self.menu)
        left_panel.setLayout(left_layout)

        # PANEL DERECHO (CUADRÍCULA)
        right_panel = QWidget()
        right_panel.setStyleSheet("background-color: #07090C;")
        right_layout = QVBoxLayout()

        self.title_label = QLabel("PLAYSTATION 2")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("""
            font-size: 42px;
            font-weight: bold;
            color: #D4AF37;
            padding: 20px;
        """)
        right_layout.addWidget(self.title_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("border: none; background-color: transparent;")

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background-color: transparent;")
        
        self.grid = QGridLayout()
        self.grid.setSpacing(25)
        self.grid.setContentsMargins(30, 20, 30, 20)

        self.cards_container.setLayout(self.grid)
        self.scroll.setWidget(self.cards_container)
        right_layout.addWidget(self.scroll)
        right_panel.setLayout(right_layout)

        main_layout.addWidget(left_panel)
        main_layout.addWidget(right_panel)
        central.setLayout(main_layout)

        self.menu.currentTextChanged.connect(self.load_games)
        self.load_games("PlayStation 2")

        self.showFullScreen()

    # =========================================================
    # ACCIÓN: LANZAR JUEGO Y OCULTAR FRONTEND
    # =========================================================
    def launch_game(self, rom_path):
        current_system = self.menu.currentItem().text()

        mapping = {
            "PlayStation 2": "ps2",
            "PlayStation": "ps1",
            "Nintendo 64": "n64",
            "Super Nintendo": "snes",
            "GameCube": "gamecube",
            "PSP": "psp"
        }

        system_id = mapping.get(current_system)
        if system_id:
            # Lanzamos el juego y recuperamos el proceso de Windows
            process = launch_game(system_id, rom_path)
            
            if process:
                # Ocultamos por completo o minimizamos la ventana del frontend
                self.showMinimized()

                # Creamos el hilo de monitoreo para que vigile el emulador
                self.monitor = ProcessMonitor(process)
                self.monitor.process_finished.connect(self.on_game_closed)
                self.monitor.start()

    def on_game_closed(self):
        """Se ejecuta automáticamente al cerrar el emulador."""
        # Restauramos el frontend en pantalla completa al instante
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def clear_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        for i in range(self.grid.columnCount()):
            self.grid.setColumnStretch(i, 0)
        for i in range(self.grid.rowCount()):
            self.grid.setRowStretch(i, 0)

    def load_games(self, system_display):
        self.clear_grid()
        self.title_label.setText(system_display.upper())

        mapping = {
            "PlayStation 2": "ps2",
            "PlayStation": "ps1",
            "Nintendo 64": "n64",
            "Super Nintendo": "snes",
            "GameCube": "gamecube",
            "PSP": "psp"
        }

        system_folder = mapping.get(system_display)
        if not system_folder:
            return

        games = scan_games(system_folder)

        row = 0
        col = 0
        COLUMNS_COUNT = 4

        for game in games:
            cover = None
            png_cover = Path(f"assets/covers/{system_folder}/{game['title']}.png")
            jpg_cover = Path(f"assets/covers/{system_folder}/{game['title']}.jpg")

            if png_cover.exists():
                cover = str(png_cover)
            elif jpg_cover.exists():
                cover = str(jpg_cover)

            card = GameCard(game["title"], game["rom"], cover)
            
            # Mapeamos el evento de doble clic de manera segura
            card.mouseDoubleClickEvent = lambda event, r=game["rom"]: self.launch_game(r)

            self.grid.addWidget(card, row, col)

            col += 1
            if col >= COLUMNS_COUNT:
                col = 0
                row += 1

        self.grid.setColumnStretch(COLUMNS_COUNT, 1)
        self.grid.setRowStretch(row + 1, 1)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        super().keyPressEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ManorArcade()
    window.show()
    sys.exit(app.exec())