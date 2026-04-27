import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QFileDialog, QGridLayout, QHeaderView,
)
from src.core.models import PhotoResult, PhotoStatus
from src.core.exporter import export_excel, export_csv

_PREVIEW_COLS = [
    "chemin_photo", "id_cam", "date", "heure",
    "petrel_arrivee", "petrel_sortie", "petrel_proximite",
    "rat_terrier", "rat_proximite", "statut",
]


class TabExport(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._results: list = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        grid = QGridLayout()
        self.lbl_total = self._stat("0", "Photos analysées")
        self.lbl_petrel = self._stat("0", "Pétrels détectés")
        self.lbl_rat = self._stat("0", "Rats détectés")
        self.lbl_pending = self._stat("0", "En attente")
        for i, w in enumerate([self.lbl_total, self.lbl_petrel, self.lbl_rat, self.lbl_pending]):
            grid.addWidget(w, 0, i)
        layout.addLayout(grid)

        layout.addWidget(QLabel("Aperçu (10 premières lignes) :"))
        self.table = QTableWidget(0, len(_PREVIEW_COLS))
        self.table.setHorizontalHeaderLabels(_PREVIEW_COLS)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

        btns = QHBoxLayout()
        self.btn_excel = QPushButton("⬇  Exporter Excel (.xlsx)")
        self.btn_csv = QPushButton("⬇  Exporter CSV")
        self.btn_excel.clicked.connect(self._export_excel)
        self.btn_csv.clicked.connect(self._export_csv)
        self.btn_excel.setEnabled(False)
        self.btn_csv.setEnabled(False)
        btns.addWidget(self.btn_excel)
        btns.addWidget(self.btn_csv)
        btns.addStretch()
        layout.addLayout(btns)

    def _stat(self, value: str, label: str) -> QWidget:
        box = QWidget()
        v = QVBoxLayout(box)
        num = QLabel(value)
        num.setStyleSheet("font-size:22px; font-weight:bold;")
        num.setObjectName("num")
        lbl = QLabel(label)
        lbl.setStyleSheet("color:#64748b; font-size:11px;")
        v.addWidget(num)
        v.addWidget(lbl)
        return box

    def _set_stat(self, box: QWidget, value: str):
        box.findChild(QLabel, "num").setText(value)

    def load_results(self, results: list):
        self._results = results
        petrels = sum(1 for r in results if r.petrel_arrivee or r.petrel_sortie or r.petrel_proximite)
        rats = sum(1 for r in results if r.rat_terrier or r.rat_proximite)
        pending = sum(1 for r in results if r.statut == PhotoStatus.PENDING_VALIDATION)
        self._set_stat(self.lbl_total, str(len(results)))
        self._set_stat(self.lbl_petrel, str(petrels))
        self._set_stat(self.lbl_rat, str(rats))
        self._set_stat(self.lbl_pending, str(pending))

        self.table.setRowCount(0)
        for r in results[:10]:
            d = r.to_dict()
            row = self.table.rowCount()
            self.table.insertRow(row)
            for col, key in enumerate(_PREVIEW_COLS):
                self.table.setItem(row, col, QTableWidgetItem(str(d.get(key, ""))))

        self.btn_excel.setEnabled(True)
        self.btn_csv.setEnabled(True)

    def _default_name(self, ext: str) -> str:
        ts = datetime.now().strftime("%Y-%m-%d_%H-%M")
        return os.path.join(os.path.expanduser("~"), f"resultats_{ts}.{ext}")

    def _export_excel(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer Excel", self._default_name("xlsx"), "Fichiers Excel (*.xlsx)"
        )
        if path:
            export_excel(self._results, path)

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer CSV", self._default_name("csv"), "Fichiers CSV (*.csv)"
        )
        if path:
            export_csv(self._results, path)
