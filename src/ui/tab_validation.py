from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal


class TabValidation(QWidget):
    validation_done = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Validation — à implémenter"))

    def load_queue(self, results: list):
        pass
