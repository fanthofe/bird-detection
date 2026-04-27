from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QCheckBox, QPushButton, QProgressBar, QSizePolicy,
)
from src.core.models import PhotoResult, PhotoStatus


class TabValidation(QWidget):
    validation_done = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._queue: list = []
        self._index = 0
        self._setup_ui()
        self._setup_shortcuts()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(16)

        left = QVBoxLayout()
        self.photo_label = QLabel("Aucune photo chargée")
        self.photo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_label.setMinimumSize(500, 380)
        self.photo_label.setStyleSheet("background:#0f172a; border-radius:6px; color:#64748b;")
        self.photo_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left.addWidget(self.photo_label)

        self.lbl_meta = QLabel("")
        self.lbl_meta.setStyleSheet("color:#94a3b8; font-size:11px;")
        left.addWidget(self.lbl_meta)

        self.bar_progress = QProgressBar()
        left.addWidget(self.bar_progress)
        layout.addLayout(left, stretch=3)

        right = QVBoxLayout()
        right.setSpacing(10)

        self.lbl_confidence = QLabel("")
        self.lbl_confidence.setStyleSheet("color:#fca5a5; font-weight:bold; font-size:11px;")
        right.addWidget(self.lbl_confidence)

        right.addWidget(QLabel("Détection IA (confirmer ou corriger) :"))

        self.chk_petrel_arrivee = QCheckBox("🐦 Pétrel — arrivée")
        self.chk_petrel_sortie = QCheckBox("🐦 Pétrel — sortie")
        self.chk_petrel_proximite = QCheckBox("🐦 Pétrel à proximité")
        self.chk_rat_terrier = QCheckBox("🐀 Rat dans le terrier")
        self.chk_rat_proximite = QCheckBox("🐀 Rat à proximité")
        self.chk_aucun = QCheckBox("◯ Aucun animal visible")
        self.chk_aucun.stateChanged.connect(self._on_aucun)

        for chk in (self.chk_petrel_arrivee, self.chk_petrel_sortie,
                    self.chk_petrel_proximite, self.chk_rat_terrier,
                    self.chk_rat_proximite, self.chk_aucun):
            right.addWidget(chk)

        right.addStretch()

        nav = QHBoxLayout()
        self.btn_prev = QPushButton("← Précédent")
        self.btn_next = QPushButton("Valider & Suivant →")
        self.btn_prev.clicked.connect(self._prev)
        self.btn_next.clicked.connect(self._validate_next)
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.btn_next)
        right.addLayout(nav)

        hint = QLabel("Entrée = valider  ·  ← → = naviguer")
        hint.setStyleSheet("color:#475569; font-size:10px;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right.addWidget(hint)
        layout.addLayout(right, stretch=1)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence(Qt.Key.Key_Return), self, self._validate_next)
        QShortcut(QKeySequence(Qt.Key.Key_Right), self, self._validate_next)
        QShortcut(QKeySequence(Qt.Key.Key_Left), self, self._prev)

    def load_queue(self, results: list):
        self._queue = [r for r in results if r.statut == PhotoStatus.PENDING_VALIDATION]
        self._index = 0
        self.bar_progress.setMaximum(max(len(self._queue), 1))
        self._show_current()

    def _show_current(self):
        if not self._queue:
            self.photo_label.setText("✅ Toutes les photos ont été validées.")
            return

        r = self._queue[self._index]
        self.bar_progress.setValue(self._index + 1)

        pix = QPixmap(r.chemin_photo)
        if not pix.isNull():
            pix = pix.scaled(500, 380, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
            self.photo_label.setPixmap(pix)
        else:
            self.photo_label.setText("Image illisible")

        name = r.chemin_photo.replace("\\", "/").split("/")[-1]
        self.lbl_meta.setText(
            f"{name}  ·  {r.id_cam or '?'}  ·  {r.date or '?'}  ·  {r.heure or '?'}"
            f"  ({self._index + 1}/{len(self._queue)})"
        )
        max_conf = max(r.confidences.values(), default=0)
        self.lbl_confidence.setText(f"⚠ Confiance IA : {int(max_conf * 100)}%")

        self.chk_petrel_arrivee.setChecked(bool(r.petrel_arrivee))
        self.chk_petrel_sortie.setChecked(bool(r.petrel_sortie))
        self.chk_petrel_proximite.setChecked(bool(r.petrel_proximite))
        self.chk_rat_terrier.setChecked(bool(r.rat_terrier))
        self.chk_rat_proximite.setChecked(bool(r.rat_proximite))
        self.chk_aucun.setChecked(False)
        self.btn_prev.setEnabled(self._index > 0)

    def _on_aucun(self, state: int):
        if state == Qt.CheckState.Checked.value:
            for chk in (self.chk_petrel_arrivee, self.chk_petrel_sortie,
                        self.chk_petrel_proximite, self.chk_rat_terrier, self.chk_rat_proximite):
                chk.setChecked(False)

    def _apply(self, result: PhotoResult):
        result.petrel_arrivee = int(self.chk_petrel_arrivee.isChecked())
        result.petrel_sortie = int(self.chk_petrel_sortie.isChecked())
        result.petrel_proximite = int(self.chk_petrel_proximite.isChecked())
        result.rat_terrier = int(self.chk_rat_terrier.isChecked())
        result.rat_proximite = int(self.chk_rat_proximite.isChecked())
        result.statut = PhotoStatus.VALIDATED

    def _validate_next(self):
        if not self._queue:
            return
        self._apply(self._queue[self._index])
        self._index += 1
        if self._index >= len(self._queue):
            self.photo_label.setText("✅ Validation terminée.")
            self.validation_done.emit(self._queue)
        else:
            self._show_current()

    def _prev(self):
        if 0 < self._index < len(self._queue):
            self._apply(self._queue[self._index])
            self._index -= 1
            self._show_current()
