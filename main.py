import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QHBoxLayout,
    QVBoxLayout
)

from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

from game_scanner import scan_games


class ManorArcade(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Manor Arcade")

        self.setStyleSheet("""
            QMainWindow{
                background-color:#050505;
            }

            QLabel{
                color:white;
            }

            QListWidget{
                background:#0B0F14;
                color:white;
                border:none;
                font-size:18px;
                outline:none;
            }

            QListWidget::item{
                padding:18px;
                margin:4px;
                border-radius:10px;
            }

            QListWidget::item:selected{
                background:#D4AF37;
                color:black;
                font-weight:bold;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==================================
        # PANEL IZQUIERDO
        # ==================================

        left_panel = QWidget()
        left_panel.setFixedWidth(320)

        left_panel.setStyleSheet("""
            background-color:#0B0F14;
            border-right:1px solid #1E232B;
        """)

        left_layout = QVBoxLayout()

        # LOGO

        self.logo = QLabel()
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap("assets/logos/torres_logo.png")

        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                260,
                160,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.logo.setPixmap(pixmap)
        else:
            self.logo.setText("TORRES CUSTOM MANOR")

        left_layout.addWidget(self.logo)

        # MENU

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

        # ==================================
        # PANEL DERECHO
        # ==================================

        right_panel = QWidget()

        right_panel.setStyleSheet("""
            background-color:#07090C;
        """)

        right_layout = QVBoxLayout()

        self.title_label = QLabel("PLAYSTATION 2")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label.setStyleSheet("""
            font-size:42px;
            font-weight:bold;
            color:#D4AF37;
            padding:25px;
        """)

        right_layout.addWidget(self.title_label)

        self.games_list = QListWidget()

        self.games_list.setStyleSheet("""
            QListWidget{
                background:#050505;
                color:white;
                border:none;
                font-size:16px;
            }

            QListWidget::item{
                padding:15px;
                margin:2px;
            }

            QListWidget::item:selected{
                background:#D4AF37;
                color:black;
            }
        """)

        right_layout.addWidget(self.games_list)

        right_panel.setLayout(right_layout)

        # ==================================

        main_layout.addWidget(left_panel)
        main_layout.addWidget(right_panel)

        central.setLayout(main_layout)

        self.menu.currentTextChanged.connect(self.load_games)

        self.load_games("PlayStation 2")

        self.showFullScreen()

    def load_games(self, system_display):

        self.games_list.clear()

        self.title_label.setText(system_display.upper())

        mapping = {
            "PlayStation 2": "ps2",
            "PlayStation": "ps1",
            "Nintendo 64": "n64",
            "Super Nintendo": "snes",
            "GameCube": "gamecube",
            "PSP": "psp"
        }

        folder = mapping.get(system_display)

        if not folder:
            return

        games = scan_games(folder)

        if not games:
            self.games_list.addItem("No se encontraron juegos")

        for game in games:
            self.games_list.addItem(game)

    def keyPressEvent(self, event):

        if event.key() == Qt.Key.Key_Escape:
            self.showNormal()

        super().keyPressEvent(event)


app = QApplication(sys.argv)

window = ManorArcade()
window.show()

sys.exit(app.exec())