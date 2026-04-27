import os
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QListWidgetItem, QFileDialog,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif"}


class DropZone(QLabel):
    folder_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("📂  Glissez vos dossiers de photos ici\nou cliquez sur Parcourir")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumHeight(120)
        self.setStyleSheet(
            "border: 2px dashed #475569; border-radius: 8px;"
            "color: #64748b; font-size: 14px; background: #0f172a;"
        )
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isdir(path):
                self.folder_dropped.emit(path)


class TabImport(QWidget):
    photos_ready = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._folders: list = []
        self._photo_paths: list = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        self.drop_zone = DropZone()
        self.drop_zone.folder_dropped.connect(self._add_folder)
        layout.addWidget(self.drop_zone)

        btns = QHBoxLayout()
        self.btn_browse = QPushButton("Parcourir...")
        self.btn_browse.clicked.connect(self._browse)
        self.btn_clear = QPushButton("Effacer")
        self.btn_clear.clicked.connect(self._clear)
        btns.addWidget(self.btn_browse)
        btns.addWidget(self.btn_clear)
        btns.addStretch()
        layout.addLayout(btns)

        self.folder_list = QListWidget()
        layout.addWidget(self.folder_list)

        bottom = QHBoxLayout()
        self.lbl_total = QLabel("Total : 0 photos")
        self.btn_start = QPushButton("▶  Lancer l'analyse")
        self.btn_start.setEnabled(False)
        self.btn_start.clicked.connect(lambda: self.photos_ready.emit(list(self._photo_paths)))
        bottom.addWidget(self.lbl_total)
        bottom.addStretch()
        bottom.addWidget(self.btn_start)
        layout.addLayout(bottom)

    def _add_folder(self, path: str):
        if path in self._folders:
            return
        self._folders.append(path)
        paths = self._collect_images(path)
        self._photo_paths.extend(paths)
        self.folder_list.addItem(QListWidgetItem(f"📁 {path}  ({len(paths)} photos)"))
        self.lbl_total.setText(f"Total : {len(self._photo_paths)} photos")
        self.btn_start.setEnabled(bool(self._photo_paths))

    def _browse(self):
        path = QFileDialog.getExistingDirectory(self, "Sélectionner un dossier")
        if path:
            self._add_folder(path)

    def _clear(self):
        self._folders.clear()
        self._photo_paths.clear()
        self.folder_list.clear()
        self.lbl_total.setText("Total : 0 photos")
        self.btn_start.setEnabled(False)

    @staticmethod
    def _collect_images(folder: str) -> list:
        paths = []
        for root, _, files in os.walk(folder):
            for f in files:
                if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS:
                    paths.append(os.path.join(root, f))
        return sorted(paths)
