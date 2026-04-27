from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel


class TabExport(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Export — à implémenter"))

    def load_results(self, results: list):
        pass
