from pathlib import Path
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt6.QtGui import QPixmap, QEnterEvent
from PyQt6.QtCore import Qt, pyqtSignal

class GameCard(QWidget):
    # Definimos una señal personalizada que enviará la ruta de la ROM al hacer doble clic
    double_clicked = pyqtSignal(str)

    def __init__(self, title, rom_path, cover_path=None):
        super().__init__()
        self.title_text = title
        self.rom_path = rom_path

        self.setFixedSize(220, 320)
        
        # Estilo base de la tarjeta (añadimos un hover suave)
        self.setStyleSheet("""
            GameCard {
                background-color: #0F1318;
                border-radius: 8px;
                border: 1px solid #1A222D;
            }
            GameCard:hover {
                background-color: #161C24;
                border: 1px solid #D4AF37;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.cover = QLabel()
        self.cover.setFixedSize(200, 250)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setStyleSheet("border-radius: 4px; background-color: #050505;")

        if cover_path and Path(cover_path).exists():
            pixmap = QPixmap(cover_path)
            pixmap = pixmap.scaled(
                200,
                250,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.cover.setPixmap(pixmap)
        else:
            self.cover.setText("SIN\nCARÁTULA")
            self.cover.setStyleSheet("""
                background: #111;
                border: 2px dashed #333;
                color: #555;
                font-size: 16px;
                font-weight: bold;
                border-radius: 4px;
            """)

        self.title = QLabel(title)
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setWordWrap(True) # Por si el título es muy largo
        self.title.setStyleSheet("""
            color: white;
            font-size: 12px;
            font-weight: bold;
        """)

        layout.addWidget(self.cover)
        layout.addWidget(self.title, alignment=Qt.AlignmentFlag.AlignTop)
        self.setLayout(layout)

    # Captura el doble clic y emite nuestra señal con la ROM correspondiente
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self.rom_path)
        super().mouseDoubleClickEvent(event)