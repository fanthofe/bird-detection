from datetime import datetime, timedelta
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QProgressBar, QTextEdit, QPushButton, QGridLayout,
)
from src.core.models import PhotoStatus
from src.core.worker import PipelineWorker


class TabProcessing(QWidget):
    processing_done = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._start_time = None
        self._to_validate = 0
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        grid = QGridLayout()
        self.lbl_total = self._stat_box("0", "Total photos")
        self.lbl_done = self._stat_box("0", "Traitées")
        self.lbl_validate = self._stat_box("0", "À valider")
        self.lbl_eta = self._stat_box("--", "Temps restant")
        for i, w in enumerate([self.lbl_total, self.lbl_done, self.lbl_validate, self.lbl_eta]):
            grid.addWidget(w, 0, i)
        layout.addLayout(grid)

        layout.addWidget(QLabel("OCR (id_cam / date / heure)"))
        self.bar_ocr = QProgressBar()
        layout.addWidget(self.bar_ocr)

        layout.addWidget(QLabel("Détection YOLO (pétrel / rat)"))
        self.bar_yolo = QProgressBar()
        layout.addWidget(self.bar_yolo)

        layout.addWidget(QLabel("Journal"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(140)
        layout.addWidget(self.log)

        btns = QHBoxLayout()
        self.btn_stop = QPushButton("⏹  Arrêter")
        self.btn_stop.clicked.connect(self._stop)
        self.btn_stop.setEnabled(False)
        btns.addWidget(self.btn_stop)
        btns.addStretch()
        layout.addLayout(btns)

    def _stat_box(self, value: str, label: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)
        num = QLabel(value)
        num.setAlignment(Qt.AlignmentFlag.AlignCenter)
        num.setStyleSheet("font-size: 22px; font-weight: bold;")
        num.setObjectName("num")
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color: #64748b; font-size: 11px;")
        v.addWidget(num)
        v.addWidget(lbl)
        return box

    def _set_stat(self, box: QWidget, value: str):
        box.findChild(QLabel, "num").setText(value)

    def start(self, photo_paths: list):
        self._start_time = datetime.now()
        self._to_validate = 0
        total = len(photo_paths)
        self._set_stat(self.lbl_total, str(total))
        self._set_stat(self.lbl_done, "0")
        self._set_stat(self.lbl_validate, "0")
        self._set_stat(self.lbl_eta, "--")
        self.bar_ocr.setMaximum(total)
        self.bar_yolo.setMaximum(total)
        self.bar_ocr.setValue(0)
        self.bar_yolo.setValue(0)
        self.log.clear()
        self.btn_stop.setEnabled(True)

        self._worker = PipelineWorker(photo_paths)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress(self, result, done: int, total: int):
        if result.statut == PhotoStatus.PENDING_VALIDATION:
            self._to_validate += 1
        self.bar_ocr.setValue(min(done, total))
        self.bar_yolo.setValue(done)
        self._set_stat(self.lbl_done, str(done))
        self._set_stat(self.lbl_validate, str(self._to_validate))
        elapsed = (datetime.now() - self._start_time).total_seconds()
        if done > 0:
            eta = int((elapsed / done) * (total - done))
            self._set_stat(self.lbl_eta, str(timedelta(seconds=eta)))
        name = result.chemin_photo.replace("\\", "/").split("/")[-1]
        icon = {"auto": "✓", "pending": "⚠", "error": "✗", "ocr_failed": "?"}.get(
            result.statut.value, "·"
        )
        self.log.append(f"{icon} {name}")

    def _on_finished(self, results: list):
        self.btn_stop.setEnabled(False)
        self.log.append(f"\n✅ Terminé — {len(results)} photos traitées")
        self.processing_done.emit(results)

    def _on_error(self, msg: str):
        self.log.append(f"❌ Erreur : {msg}")
        self.btn_stop.setEnabled(False)

    def _stop(self):
        if self._worker:
            self._worker.stop()
        self.btn_stop.setEnabled(False)
        self.log.append("⏹ Arrêté")
