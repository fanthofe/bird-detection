from PyQt6.QtWidgets import QMainWindow, QTabWidget
from src.core.models import PhotoStatus
from src.ui.tab_import import TabImport
from src.ui.tab_processing import TabProcessing
from src.ui.tab_validation import TabValidation
from src.ui.tab_export import TabExport


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PétrelDetect")
        self.setMinimumSize(960, 680)
        self._all_results: list = []

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.tab_import = TabImport()
        self.tab_processing = TabProcessing()
        self.tab_validation = TabValidation()
        self.tab_export = TabExport()

        self.tabs.addTab(self.tab_import, "📁 Import")
        self.tabs.addTab(self.tab_processing, "⚙️ Traitement")
        self.tabs.addTab(self.tab_validation, "👁️ Validation")
        self.tabs.addTab(self.tab_export, "📊 Export")

        for i in range(1, 4):
            self.tabs.setTabEnabled(i, False)

        self.tab_import.photos_ready.connect(self._on_photos_ready)
        self.tab_processing.processing_done.connect(self._on_processing_done)
        self.tab_validation.validation_done.connect(self._on_validation_done)

    def _on_photos_ready(self, paths: list):
        self.tabs.setTabEnabled(1, True)
        self.tabs.setCurrentIndex(1)
        self.tab_processing.start(paths)

    def _on_processing_done(self, results: list):
        self._all_results = results
        pending = [r for r in results if r.statut == PhotoStatus.PENDING_VALIDATION]
        if pending:
            self.tabs.setTabEnabled(2, True)
            self.tabs.setCurrentIndex(2)
            self.tab_validation.load_queue(results)
        else:
            self._finalize(results)

    def _on_validation_done(self, validated: list):
        validated_map = {r.chemin_photo: r for r in validated}
        for i, r in enumerate(self._all_results):
            if r.chemin_photo in validated_map:
                self._all_results[i] = validated_map[r.chemin_photo]
        self._finalize(self._all_results)

    def _finalize(self, results: list):
        self.tabs.setTabEnabled(3, True)
        self.tabs.setCurrentIndex(3)
        self.tab_export.load_results(results)
