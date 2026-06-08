import sys

from PyQt6.QtWidgets import QApplication, QLabel
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

app = QApplication(sys.argv)

label = QLabel()

pixmap = QPixmap(
    "assets/covers/ps2/Hot Wheels - Beat That!.png"
)

label.setPixmap(
    pixmap.scaled(
        300,
        400,
        Qt.AspectRatioMode.KeepAspectRatio
    )
)

label.show()

sys.exit(app.exec())