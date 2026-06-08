from pathlib import Path

from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt


class GameCard(QWidget):

    def __init__(self, title, cover_path=None):
        super().__init__()

        self.setFixedSize(220, 320)

        layout = QVBoxLayout()

        self.cover = QLabel()
        self.cover.setFixedSize(200, 260)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if cover_path and Path(cover_path).exists():

            pixmap = QPixmap(cover_path)

            pixmap = pixmap.scaled(
                200,
                260,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            self.cover.setPixmap(pixmap)

        else:

            self.cover.setText("SIN\nCARÁTULA")

            self.cover.setStyleSheet("""
                background:#111;
                border:2px solid #D4AF37;
                color:white;
                font-size:18px;
            """)

        self.title = QLabel(title)

        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title.setStyleSheet("""
            color:white;
            font-size:14px;
            font-weight:bold;
        """)

        layout.addWidget(self.cover)
        layout.addWidget(self.title)

        self.setLayout(layout)