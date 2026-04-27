from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal


class TabProcessing(QWidget):
    processing_done = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Traitement — à implémenter"))

    def start(self, photo_paths: list):
        pass
