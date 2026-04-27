# PétrelDetect — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Application Windows locale qui traite 20 000+ photos de pièges photographiques, extrait les métadonnées par OCR, détecte pétrels et rats avec YOLOv8, valide les détections incertaines, et exporte en Excel.

**Architecture:** PyQt6 avec 4 onglets (Import → Traitement → Validation → Export). Le pipeline tourne dans un QThread. EasyOCR lit le texte incrusté (id_cam bas-gauche, date/heure haut-gauche). YOLOv8 ONNX détecte les 5 classes animales. Les résultats sont des dataclasses PhotoResult exportées via openpyxl.

**Tech Stack:** Python 3.11, PyQt6, EasyOCR, onnxruntime, OpenCV, openpyxl, PyInstaller, pytest

---

## File Map

| Fichier | Responsabilité |
|---|---|
| `src/main.py` | Point d'entrée QApplication |
| `src/ui/main_window.py` | QMainWindow, QTabWidget, câblage des signaux |
| `src/ui/tab_import.py` | Sélection dossiers, drag & drop, signal `photos_ready` |
| `src/ui/tab_processing.py` | Barres de progression, log, worker QThread |
| `src/ui/tab_validation.py` | Affichage photo, cases à cocher, navigation |
| `src/ui/tab_export.py` | Statistiques, aperçu tableau, boutons export |
| `src/core/models.py` | `PhotoResult` dataclass, `PhotoStatus` enum |
| `src/core/ocr.py` | Wrapper EasyOCR, parsing regex |
| `src/core/detector.py` | Wrapper ONNX, seuils de confiance |
| `src/core/pipeline.py` | Orchestration, multiprocessing, checkpoint JSON |
| `src/core/worker.py` | `PipelineWorker(QThread)` |
| `src/core/exporter.py` | Excel (openpyxl) + CSV |
| `tests/test_models.py` | Tests PhotoResult |
| `tests/test_ocr.py` | Tests OCR (EasyOCR mocké) |
| `tests/test_detector.py` | Tests détection (ONNX mocké) |
| `tests/test_pipeline.py` | Tests pipeline (OCR + detector mockés) |
| `tests/test_exporter.py` | Tests export Excel/CSV |
| `training/train_colab.ipynb` | Notebook Google Colab |
| `training/export_onnx.py` | Convertit model.pt → model.onnx |
| `build.bat` | Script PyInstaller Windows |
| `petrel_detect.spec` | Configuration PyInstaller |

---

### Task 1 : Scaffolding du projet

**Files:**
- Create: `requirements.txt`
- Create: `requirements-dev.txt`
- Create: `src/__init__.py`, `src/ui/__init__.py`, `src/core/__init__.py`
- Create: `tests/__init__.py`, `tests/samples/.gitkeep`
- Create: `.gitignore`

- [ ] **Step 1 : Créer la structure de dossiers**

```bash
mkdir -p src/ui src/core src/models tests/samples training docs/superpowers/plans
touch src/__init__.py src/ui/__init__.py src/core/__init__.py tests/__init__.py tests/samples/.gitkeep
```

- [ ] **Step 2 : Créer requirements.txt**

```
PyQt6>=6.5.0
easyocr>=1.7.0
onnxruntime>=1.16.0
opencv-python-headless>=4.8.0
openpyxl>=3.1.0
Pillow>=10.0.0
numpy>=1.24.0
```

- [ ] **Step 3 : Créer requirements-dev.txt**

```
pytest>=7.4.0
```

- [ ] **Step 4 : Créer .gitignore**

```
__pycache__/
*.pyc
.venv/
dist/
build/
src/models/petrel_model.onnx
.superpowers/
```

- [ ] **Step 5 : Installer les dépendances**

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

Résultat attendu : installation sans erreur (EasyOCR et onnxruntime prennent quelques minutes)

- [ ] **Step 6 : Commit**

```bash
git init
git add .
git commit -m "chore: initial project scaffolding"
```

---

### Task 2 : Modèles de données — PhotoResult et PhotoStatus

**Files:**
- Create: `src/core/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1 : Écrire les tests (qui échouent)**

`tests/test_models.py` :

```python
from src.core.models import PhotoResult, PhotoStatus


def test_photo_result_defaults():
    r = PhotoResult(chemin_photo="/path/photo.jpg")
    assert r.id_cam is None
    assert r.petrel_arrivee == 0
    assert r.statut == PhotoStatus.PENDING_VALIDATION
    assert r.confidences == {}


def test_photo_result_to_dict_includes_all_columns():
    r = PhotoResult(
        chemin_photo="/path/photo.jpg",
        id_cam="CAM01",
        date="15/04/2024",
        heure="14:23:07",
        petrel_arrivee=1,
        statut=PhotoStatus.AUTO,
    )
    d = r.to_dict()
    assert d["chemin_photo"] == "/path/photo.jpg"
    assert d["id_cam"] == "CAM01"
    assert d["petrel_arrivee"] == 1
    assert d["statut"] == "auto"
    for col in ("petrel_sortie", "petrel_proximite", "rat_terrier", "rat_proximite"):
        assert col in d
```

- [ ] **Step 2 : Vérifier que les tests échouent**

```bash
pytest tests/test_models.py -v
```

Résultat attendu : `ImportError`

- [ ] **Step 3 : Implémenter src/core/models.py**

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class PhotoStatus(str, Enum):
    AUTO = "auto"
    VALIDATED = "validé"
    OCR_FAILED = "ocr_failed"
    ERROR = "error"
    PENDING_VALIDATION = "pending"


@dataclass
class PhotoResult:
    chemin_photo: str
    id_cam: Optional[str] = None
    date: Optional[str] = None
    heure: Optional[str] = None
    petrel_arrivee: int = 0
    petrel_sortie: int = 0
    petrel_proximite: int = 0
    rat_terrier: int = 0
    rat_proximite: int = 0
    statut: PhotoStatus = PhotoStatus.PENDING_VALIDATION
    confidences: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "chemin_photo": self.chemin_photo,
            "id_cam": self.id_cam,
            "date": self.date,
            "heure": self.heure,
            "petrel_arrivee": self.petrel_arrivee,
            "petrel_sortie": self.petrel_sortie,
            "petrel_proximite": self.petrel_proximite,
            "rat_terrier": self.rat_terrier,
            "rat_proximite": self.rat_proximite,
            "statut": self.statut.value,
        }
```

- [ ] **Step 4 : Vérifier que les tests passent**

```bash
pytest tests/test_models.py -v
```

Résultat attendu : `2 passed`

- [ ] **Step 5 : Commit**

```bash
git add src/core/models.py tests/test_models.py
git commit -m "feat: add PhotoResult dataclass and PhotoStatus enum"
```

---

### Task 3 : Module OCR

**Files:**
- Create: `src/core/ocr.py`
- Create: `tests/test_ocr.py`

id_cam est en bas-gauche (20% hauteur, 50% largeur). Date et heure sont en haut-gauche (15% hauteur, 60% largeur).

- [ ] **Step 1 : Écrire les tests (qui échouent)**

`tests/test_ocr.py` :

```python
from unittest.mock import patch
from src.core.ocr import parse_cam_id, parse_date, parse_heure, extract_metadata


def test_parse_cam_id_standard():
    assert parse_cam_id("CAM03 Site A") == "CAM03"

def test_parse_cam_id_with_space():
    assert parse_cam_id("CAM 07") == "CAM07"

def test_parse_cam_id_not_found():
    assert parse_cam_id("nothing here") is None

def test_parse_date_slash():
    assert parse_date("15/04/2024 texte") == "15/04/2024"

def test_parse_date_not_found():
    assert parse_date("no date") is None

def test_parse_heure_with_seconds():
    assert parse_heure("14:23:07") == "14:23:07"

def test_parse_heure_without_seconds():
    assert parse_heure("14:23 text") == "14:23"

def test_parse_heure_not_found():
    assert parse_heure("no time") is None

@patch("src.core.ocr.reader")
def test_extract_metadata_success(mock_reader):
    mock_reader.readtext.side_effect = [
        ["CAM03"],
        ["15/04/2024", "14:23:07"],
    ]
    result = extract_metadata("fake/path.jpg")
    assert result.id_cam == "CAM03"
    assert result.date == "15/04/2024"
    assert result.heure == "14:23:07"
    assert result.success is True

@patch("src.core.ocr.reader")
def test_extract_metadata_failure(mock_reader):
    mock_reader.readtext.side_effect = [[], []]
    result = extract_metadata("fake/path.jpg")
    assert result.success is False
```

- [ ] **Step 2 : Vérifier que les tests échouent**

```bash
pytest tests/test_ocr.py -v
```

Résultat attendu : `ImportError`

- [ ] **Step 3 : Implémenter src/core/ocr.py**

```python
import re
from dataclasses import dataclass
from typing import Optional

import cv2
import easyocr

reader = easyocr.Reader(["en"], gpu=False, verbose=False)


@dataclass
class OCRResult:
    id_cam: Optional[str]
    date: Optional[str]
    heure: Optional[str]
    success: bool


def parse_cam_id(text: str) -> Optional[str]:
    match = re.search(r'[Cc][Aa][Mm]\s*(\d+)', text)
    return f"CAM{match.group(1)}" if match else None


def parse_date(text: str) -> Optional[str]:
    match = re.search(r'\d{2}[/\-]\d{2}[/\-]\d{4}|\d{4}[/\-]\d{2}[/\-]\d{2}', text)
    return match.group(0) if match else None


def parse_heure(text: str) -> Optional[str]:
    match = re.search(r'\d{2}:\d{2}(?::\d{2})?', text)
    return match.group(0) if match else None


def extract_metadata(image_path: str) -> OCRResult:
    img = cv2.imread(image_path)
    if img is None:
        return OCRResult(id_cam=None, date=None, heure=None, success=False)

    h, w = img.shape[:2]
    bottom_left = img[int(0.80 * h):, : int(0.50 * w)]
    top_left = img[: int(0.15 * h), : int(0.60 * w)]

    cam_texts = reader.readtext(bottom_left, detail=0)
    dt_texts = reader.readtext(top_left, detail=0)

    id_cam = parse_cam_id(" ".join(cam_texts))
    date = parse_date(" ".join(dt_texts))
    heure = parse_heure(" ".join(dt_texts))

    return OCRResult(id_cam=id_cam, date=date, heure=heure, success=bool(id_cam or date or heure))
```

- [ ] **Step 4 : Vérifier que les tests passent**

```bash
pytest tests/test_ocr.py -v
```

Résultat attendu : `10 passed`

- [ ] **Step 5 : Commit**

```bash
git add src/core/ocr.py tests/test_ocr.py
git commit -m "feat: add OCR module for extracting camera metadata from image overlay"
```

---

### Task 4 : Module Detector

**Files:**
- Create: `src/core/detector.py`
- Create: `tests/test_detector.py`

YOLOv8 ONNX : output shape `[1, 9, 8400]` (4 bbox + 5 classes). Confiance ≥ 85% = auto, [40%, 85%[ = validation humaine, < 40% = ignoré.

- [ ] **Step 1 : Écrire les tests (qui échouent)**

`tests/test_detector.py` :

```python
from unittest.mock import patch, MagicMock
import numpy as np
from src.core.detector import CLASSES, CONF_AUTO, CONF_MIN, scores_to_flags, DetectionResult


def test_classes_definition():
    assert CLASSES == [
        "petrel_arrivee", "petrel_sortie", "petrel_proximite",
        "rat_terrier", "rat_proximite",
    ]


def test_scores_to_flags_high_confidence_auto():
    scores = {"petrel_arrivee": 0.92}
    flags, confidences, needs_validation = scores_to_flags(scores)
    assert flags["petrel_arrivee"] == 1
    assert needs_validation is False


def test_scores_to_flags_uncertain_triggers_validation():
    scores = {"petrel_arrivee": 0.62}
    flags, confidences, needs_validation = scores_to_flags(scores)
    assert flags["petrel_arrivee"] == 1
    assert needs_validation is True


def test_scores_to_flags_below_min_ignored():
    scores = {"petrel_arrivee": 0.30}
    flags, confidences, needs_validation = scores_to_flags(scores)
    assert flags["petrel_arrivee"] == 0
    assert needs_validation is False


def test_scores_to_flags_empty_input():
    flags, confidences, needs_validation = scores_to_flags({})
    assert all(v == 0 for v in flags.values())
    assert needs_validation is False


@patch("src.core.detector._session")
@patch("src.core.detector.cv2.imread")
def test_detect_returns_detection_result(mock_imread, mock_session):
    mock_imread.return_value = np.zeros((480, 640, 3), dtype=np.uint8)
    fake_output = np.zeros((1, 9, 8400), dtype=np.float32)
    fake_output[0, 4, 0] = 0.92   # petrel_arrivee — auto
    fake_output[0, 6, 1] = 0.62   # petrel_proximite — uncertain
    mock_session.run.return_value = [fake_output]
    mock_session.get_inputs.return_value = [MagicMock(name="images")]
    mock_session.get_outputs.return_value = [MagicMock(name="output0")]

    from src.core.detector import detect
    result = detect("fake/path.jpg")
    assert isinstance(result, DetectionResult)
    assert result.petrel_arrivee == 1
    assert result.petrel_proximite == 1
    assert result.needs_validation is True
```

- [ ] **Step 2 : Vérifier que les tests échouent**

```bash
pytest tests/test_detector.py -v
```

Résultat attendu : `ImportError`

- [ ] **Step 3 : Implémenter src/core/detector.py**

```python
import os
from dataclasses import dataclass, field
from typing import Optional

import cv2
import numpy as np
import onnxruntime as ort

CLASSES = [
    "petrel_arrivee",
    "petrel_sortie",
    "petrel_proximite",
    "rat_terrier",
    "rat_proximite",
]

CONF_AUTO = 0.85
CONF_MIN = 0.40

_MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "petrel_model.onnx")
_session: Optional[ort.InferenceSession] = None


def _get_session() -> ort.InferenceSession:
    global _session
    if _session is None:
        _session = ort.InferenceSession(_MODEL_PATH, providers=["CPUExecutionProvider"])
    return _session


@dataclass
class DetectionResult:
    petrel_arrivee: int = 0
    petrel_sortie: int = 0
    petrel_proximite: int = 0
    rat_terrier: int = 0
    rat_proximite: int = 0
    confidences: dict = field(default_factory=dict)
    needs_validation: bool = False


def scores_to_flags(
    scores: dict,
) -> tuple:
    flags = {cls: 0 for cls in CLASSES}
    confidences = {}
    needs_validation = False

    for cls, score in scores.items():
        if score < CONF_MIN:
            continue
        flags[cls] = 1
        confidences[cls] = score
        if score < CONF_AUTO:
            needs_validation = True

    return flags, confidences, needs_validation


def detect(image_path: str) -> DetectionResult:
    session = _get_session()
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name

    img = cv2.imread(image_path)
    img = cv2.resize(img, (640, 640))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    blob = np.expand_dims(np.transpose(img, (2, 0, 1)), 0)

    raw = session.run([output_name], {input_name: blob})[0]  # [1, 9, 8400]
    class_scores = raw[0, 4:, :]   # [5, 8400]
    max_per_class = class_scores.max(axis=1)  # [5]

    scores = {
        cls: float(score)
        for cls, score in zip(CLASSES, max_per_class)
        if score >= CONF_MIN
    }
    flags, confidences, needs_validation = scores_to_flags(scores)

    return DetectionResult(
        petrel_arrivee=flags["petrel_arrivee"],
        petrel_sortie=flags["petrel_sortie"],
        petrel_proximite=flags["petrel_proximite"],
        rat_terrier=flags["rat_terrier"],
        rat_proximite=flags["rat_proximite"],
        confidences=confidences,
        needs_validation=needs_validation,
    )
```

- [ ] **Step 4 : Vérifier que les tests passent**

```bash
pytest tests/test_detector.py -v
```

Résultat attendu : `6 passed`

- [ ] **Step 5 : Commit**

```bash
git add src/core/detector.py tests/test_detector.py
git commit -m "feat: add YOLOv8 ONNX detector with confidence threshold logic"
```

---

### Task 5 : Module Pipeline

**Files:**
- Create: `src/core/pipeline.py`
- Create: `tests/test_pipeline.py`

- [ ] **Step 1 : Écrire les tests (qui échouent)**

`tests/test_pipeline.py` :

```python
from unittest.mock import patch, MagicMock
from src.core.models import PhotoResult, PhotoStatus
from src.core.pipeline import process_photo, save_checkpoint, load_checkpoint


def test_process_photo_auto_validated():
    ocr = MagicMock(id_cam="CAM01", date="15/04/2024", heure="14:23", success=True)
    det = MagicMock(
        petrel_arrivee=1, petrel_sortie=0, petrel_proximite=0,
        rat_terrier=0, rat_proximite=0,
        confidences={"petrel_arrivee": 0.92},
        needs_validation=False,
    )
    with patch("src.core.pipeline.extract_metadata", return_value=ocr), \
         patch("src.core.pipeline.detect", return_value=det):
        result = process_photo("/path/photo.jpg")
    assert result.id_cam == "CAM01"
    assert result.petrel_arrivee == 1
    assert result.statut == PhotoStatus.AUTO


def test_process_photo_pending_validation():
    ocr = MagicMock(id_cam="CAM01", date="15/04/2024", heure="14:23", success=True)
    det = MagicMock(
        petrel_arrivee=1, petrel_sortie=0, petrel_proximite=0,
        rat_terrier=0, rat_proximite=0,
        confidences={"petrel_arrivee": 0.65},
        needs_validation=True,
    )
    with patch("src.core.pipeline.extract_metadata", return_value=ocr), \
         patch("src.core.pipeline.detect", return_value=det):
        result = process_photo("/path/photo.jpg")
    assert result.statut == PhotoStatus.PENDING_VALIDATION


def test_process_photo_error_on_exception():
    with patch("src.core.pipeline.extract_metadata", side_effect=Exception("fail")):
        result = process_photo("/bad/path.jpg")
    assert result.statut == PhotoStatus.ERROR


def test_checkpoint_roundtrip(tmp_path):
    path = str(tmp_path / "ckpt.json")
    results = [PhotoResult(chemin_photo="/a.jpg", id_cam="CAM01", statut=PhotoStatus.AUTO)]
    save_checkpoint(results, path)
    loaded = load_checkpoint(path)
    assert len(loaded) == 1
    assert loaded[0].chemin_photo == "/a.jpg"
    assert loaded[0].statut == PhotoStatus.AUTO


def test_load_checkpoint_missing_returns_empty():
    assert load_checkpoint("/no/such/file.json") == []
```

- [ ] **Step 2 : Vérifier que les tests échouent**

```bash
pytest tests/test_pipeline.py -v
```

Résultat attendu : `ImportError`

- [ ] **Step 3 : Implémenter src/core/pipeline.py**

```python
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Callable, Optional

from src.core.models import PhotoResult, PhotoStatus
from src.core.ocr import extract_metadata
from src.core.detector import detect

CHECKPOINT_FILE = "petrel_checkpoint.json"


def process_photo(image_path: str) -> PhotoResult:
    result = PhotoResult(chemin_photo=image_path)
    try:
        ocr = extract_metadata(image_path)
        result.id_cam = ocr.id_cam
        result.date = ocr.date
        result.heure = ocr.heure
        if not ocr.success:
            result.statut = PhotoStatus.OCR_FAILED

        det = detect(image_path)
        result.petrel_arrivee = det.petrel_arrivee
        result.petrel_sortie = det.petrel_sortie
        result.petrel_proximite = det.petrel_proximite
        result.rat_terrier = det.rat_terrier
        result.rat_proximite = det.rat_proximite
        result.confidences = det.confidences

        if result.statut != PhotoStatus.OCR_FAILED:
            result.statut = (
                PhotoStatus.PENDING_VALIDATION if det.needs_validation else PhotoStatus.AUTO
            )
    except Exception:
        result.statut = PhotoStatus.ERROR

    return result


def save_checkpoint(results: list, path: str) -> None:
    data = [
        {**r.to_dict(), "confidences": r.confidences}
        for r in results
    ]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_checkpoint(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [
        PhotoResult(
            chemin_photo=d["chemin_photo"],
            id_cam=d.get("id_cam"),
            date=d.get("date"),
            heure=d.get("heure"),
            petrel_arrivee=d.get("petrel_arrivee", 0),
            petrel_sortie=d.get("petrel_sortie", 0),
            petrel_proximite=d.get("petrel_proximite", 0),
            rat_terrier=d.get("rat_terrier", 0),
            rat_proximite=d.get("rat_proximite", 0),
            statut=PhotoStatus(d.get("statut", "pending")),
            confidences=d.get("confidences", {}),
        )
        for d in data
    ]


def process_batch(
    photo_paths: list,
    on_progress: Callable,
    checkpoint_path: str = CHECKPOINT_FILE,
    workers: Optional[int] = None,
) -> list:
    existing = load_checkpoint(checkpoint_path)
    done_paths = {r.chemin_photo for r in existing}
    remaining = [p for p in photo_paths if p not in done_paths]
    results = list(existing)
    total = len(photo_paths)
    max_workers = workers or max(1, os.cpu_count() - 1)

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_photo, p): p for p in remaining}
        for future in as_completed(futures):
            results.append(future.result())
            save_checkpoint(results, checkpoint_path)
            on_progress(results[-1], len(results), total)

    return results
```

- [ ] **Step 4 : Vérifier que les tests passent**

```bash
pytest tests/test_pipeline.py -v
```

Résultat attendu : `5 passed`

- [ ] **Step 5 : Commit**

```bash
git add src/core/pipeline.py tests/test_pipeline.py
git commit -m "feat: add batch pipeline with multiprocessing and checkpoint resume"
```

---

### Task 6 : Module Exporter

**Files:**
- Create: `src/core/exporter.py`
- Create: `tests/test_exporter.py`

- [ ] **Step 1 : Écrire les tests (qui échouent)**

`tests/test_exporter.py` :

```python
import csv
import os
from openpyxl import load_workbook
import pytest
from src.core.models import PhotoResult, PhotoStatus
from src.core.exporter import export_excel, export_csv

COLUMNS = [
    "chemin_photo", "id_cam", "date", "heure",
    "petrel_arrivee", "petrel_sortie", "petrel_proximite",
    "rat_terrier", "rat_proximite", "statut",
]


@pytest.fixture
def results():
    return [
        PhotoResult(
            chemin_photo="/cam01/img001.jpg", id_cam="CAM01",
            date="15/04/2024", heure="14:23:07",
            petrel_arrivee=1, petrel_proximite=1,
            statut=PhotoStatus.AUTO,
        ),
        PhotoResult(
            chemin_photo="/cam02/img042.jpg", id_cam="CAM02",
            date="15/04/2024", heure="16:05:11",
            rat_terrier=1, statut=PhotoStatus.VALIDATED,
        ),
    ]


def test_export_excel_creates_file(tmp_path, results):
    out = str(tmp_path / "r.xlsx")
    export_excel(results, out)
    assert os.path.exists(out)


def test_export_excel_headers(tmp_path, results):
    out = str(tmp_path / "r.xlsx")
    export_excel(results, out)
    wb = load_workbook(out)
    ws = wb.active
    headers = [ws.cell(1, c).value for c in range(1, len(COLUMNS) + 1)]
    assert headers == COLUMNS


def test_export_excel_data_row(tmp_path, results):
    out = str(tmp_path / "r.xlsx")
    export_excel(results, out)
    wb = load_workbook(out)
    ws = wb.active
    assert ws.cell(2, 2).value == "CAM01"
    assert ws.cell(2, 5).value == 1   # petrel_arrivee


def test_export_excel_has_resume_sheet(tmp_path, results):
    out = str(tmp_path / "r.xlsx")
    export_excel(results, out)
    wb = load_workbook(out)
    assert "Résumé" in wb.sheetnames


def test_export_csv_row_count(tmp_path, results):
    out = str(tmp_path / "r.csv")
    export_csv(results, out)
    with open(out, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert len(rows) == 3   # header + 2 lignes
```

- [ ] **Step 2 : Vérifier que les tests échouent**

```bash
pytest tests/test_exporter.py -v
```

Résultat attendu : `ImportError`

- [ ] **Step 3 : Implémenter src/core/exporter.py**

```python
import csv
from collections import defaultdict

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from src.core.models import PhotoResult

COLUMNS = [
    "chemin_photo", "id_cam", "date", "heure",
    "petrel_arrivee", "petrel_sortie", "petrel_proximite",
    "rat_terrier", "rat_proximite", "statut",
]

_GREEN = PatternFill("solid", fgColor="C6EFCE")
_WHITE = PatternFill("solid", fgColor="FFFFFF")
_BOLD = Font(bold=True)
_FLAG_COLS = {"petrel_arrivee", "petrel_sortie", "petrel_proximite", "rat_terrier", "rat_proximite"}


def _write_data_sheet(ws, results: list) -> None:
    ws.append(COLUMNS)
    for cell in ws[1]:
        cell.font = _BOLD
    ws.freeze_panes = "A2"

    for r in results:
        d = r.to_dict()
        ws.append([d[col] for col in COLUMNS])
        row_idx = ws.max_row
        for col_idx, col in enumerate(COLUMNS, start=1):
            if col in _FLAG_COLS:
                cell = ws.cell(row_idx, col_idx)
                cell.fill = _GREEN if cell.value == 1 else _WHITE


def _write_summary_sheet(ws, results: list) -> None:
    stats = defaultdict(lambda: {
        "total": 0, "petrel_arrivee": 0, "petrel_sortie": 0,
        "petrel_proximite": 0, "rat_terrier": 0, "rat_proximite": 0,
    })
    for r in results:
        key = r.id_cam or "inconnu"
        stats[key]["total"] += 1
        for f in ("petrel_arrivee", "petrel_sortie", "petrel_proximite", "rat_terrier", "rat_proximite"):
            stats[key][f] += getattr(r, f)

    headers = ["id_cam", "total_photos", "petrel_arrivee", "petrel_sortie",
               "petrel_proximite", "rat_terrier", "rat_proximite"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = _BOLD

    for cam, s in sorted(stats.items()):
        ws.append([cam, s["total"], s["petrel_arrivee"], s["petrel_sortie"],
                   s["petrel_proximite"], s["rat_terrier"], s["rat_proximite"]])


def export_excel(results: list, output_path: str) -> None:
    wb = Workbook()
    ws_data = wb.active
    ws_data.title = "Résultats"
    _write_data_sheet(ws_data, results)
    _write_summary_sheet(wb.create_sheet("Résumé"), results)
    wb.save(output_path)


def export_csv(results: list, output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for r in results:
            writer.writerow(r.to_dict())
```

- [ ] **Step 4 : Vérifier que tous les tests passent**

```bash
pytest tests/ -v
```

Résultat attendu : tous les tests passent

- [ ] **Step 5 : Commit**

```bash
git add src/core/exporter.py tests/test_exporter.py
git commit -m "feat: add Excel and CSV exporter with per-camera summary sheet"
```

---

### Task 7 : Squelette UI — main_window.py + onglets vides

**Files:**
- Create: `src/main.py`
- Create: `src/ui/main_window.py`
- Create: `src/ui/tab_import.py`, `tab_processing.py`, `tab_validation.py`, `tab_export.py`

- [ ] **Step 1 : Créer src/main.py**

```python
import sys
from PyQt6.QtWidgets import QApplication
from src.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PétrelDetect")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 2 : Créer les onglets placeholder**

`src/ui/tab_import.py` :
```python
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal


class TabImport(QWidget):
    photos_ready = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Import — à implémenter"))
```

`src/ui/tab_processing.py` :
```python
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal


class TabProcessing(QWidget):
    processing_done = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Traitement — à implémenter"))

    def start(self, photo_paths: list):
        pass
```

`src/ui/tab_validation.py` :
```python
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal


class TabValidation(QWidget):
    validation_done = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Validation — à implémenter"))

    def load_queue(self, results: list):
        pass
```

`src/ui/tab_export.py` :
```python
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel


class TabExport(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        QVBoxLayout(self).addWidget(QLabel("Export — à implémenter"))

    def load_results(self, results: list):
        pass
```

- [ ] **Step 3 : Créer src/ui/main_window.py**

```python
from PyQt6.QtWidgets import QMainWindow, QTabWidget
from src.core.models import PhotoResult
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
        pending = [r for r in results if r.statut.value == "pending"]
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
```

- [ ] **Step 4 : Vérifier que la fenêtre s'ouvre**

```bash
python src/main.py
```

Résultat attendu : fenêtre avec 4 onglets, seul "Import" est cliquable.

- [ ] **Step 5 : Commit**

```bash
git add src/main.py src/ui/
git commit -m "feat: add PyQt6 main window skeleton with wired tab signals"
```

---

### Task 8 : Onglet Import (complet)

**Files:**
- Modify: `src/ui/tab_import.py`

- [ ] **Step 1 : Implémenter tab_import.py**

```python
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
```

- [ ] **Step 2 : Tester manuellement**

```bash
python src/main.py
```

Résultat attendu : drop zone visible, "Parcourir..." ouvre un dialogue, la liste se remplit avec le nombre de photos, le bouton "Lancer" devient actif.

- [ ] **Step 3 : Commit**

```bash
git add src/ui/tab_import.py
git commit -m "feat: implement Import tab with drag-and-drop folder selection"
```

---

### Task 9 : Worker QThread + Onglet Traitement

**Files:**
- Create: `src/core/worker.py`
- Modify: `src/ui/tab_processing.py`

- [ ] **Step 1 : Créer src/core/worker.py**

```python
from PyQt6.QtCore import QThread, pyqtSignal
from src.core.pipeline import process_batch


class PipelineWorker(QThread):
    progress = pyqtSignal(object, int, int)  # PhotoResult, done, total
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, photo_paths: list, parent=None):
        super().__init__(parent)
        self._paths = photo_paths
        self._active = True

    def run(self):
        try:
            results = process_batch(self._paths, on_progress=self._on_progress)
            if self._active:
                self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))

    def _on_progress(self, result, done: int, total: int):
        if self._active:
            self.progress.emit(result, done, total)

    def stop(self):
        self._active = False
        self.quit()
```

- [ ] **Step 2 : Implémenter tab_processing.py**

```python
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
```

- [ ] **Step 3 : Tester manuellement**

```bash
python src/main.py
```

Résultat attendu : onglet Traitement affiche les stats, barres de progression, journal, bouton Stop.

- [ ] **Step 4 : Commit**

```bash
git add src/core/worker.py src/ui/tab_processing.py
git commit -m "feat: implement Processing tab with QThread pipeline worker"
```

---

### Task 10 : Onglet Validation (complet)

**Files:**
- Modify: `src/ui/tab_validation.py`

- [ ] **Step 1 : Implémenter tab_validation.py**

```python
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
        if self._index > 0:
            self._apply(self._queue[self._index])
            self._index -= 1
            self._show_current()
```

- [ ] **Step 2 : Tester manuellement**

```bash
python src/main.py
```

Résultat attendu : onglet Validation montre la zone photo à gauche, 6 cases à cocher à droite, boutons de navigation.

- [ ] **Step 3 : Commit**

```bash
git add src/ui/tab_validation.py
git commit -m "feat: implement Validation tab with photo viewer and checkbox navigation"
```

---

### Task 11 : Onglet Export (complet)

**Files:**
- Modify: `src/ui/tab_export.py`

- [ ] **Step 1 : Implémenter tab_export.py**

```python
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
```

- [ ] **Step 2 : Test end-to-end manuel**

Placez quelques JPG dans un dossier et lancez l'app.

```bash
python src/main.py
```

Parcourez le flux complet : Import → Traitement → (Validation si photos incertaines) → Export. Vérifiez que le fichier Excel généré contient les bonnes colonnes et les bonnes valeurs.

Note : ce test nécessite `src/models/petrel_model.onnx`. Sans modèle, patcher temporairement `src/core/detector.py` pour retourner un `DetectionResult()` fixe.

- [ ] **Step 3 : Commit**

```bash
git add src/ui/tab_export.py
git commit -m "feat: implement Export tab with stats preview and Excel/CSV download"
```

---

### Task 12 : Packaging PyInstaller

**Files:**
- Create: `petrel_detect.spec`
- Create: `build.bat`

- [ ] **Step 1 : Installer PyInstaller**

```bash
pip install pyinstaller
```

- [ ] **Step 2 : Créer petrel_detect.spec**

```python
block_cipher = None

a = Analysis(
    ['src/main.py'],
    pathex=['.'],
    binaries=[],
    datas=[('src/models/petrel_model.onnx', 'src/models')],
    hiddenimports=['easyocr', 'onnxruntime', 'cv2', 'openpyxl', 'PyQt6', 'numpy'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='PetrelDetect',
    debug=False,
    strip=False,
    upx=True,
    console=False,
)

coll = COLLECT(
    exe, a.binaries, a.zipfiles, a.datas,
    strip=False,
    upx=True,
    name='PetrelDetect',
)
```

- [ ] **Step 3 : Créer build.bat**

```bat
@echo off
echo Building PetrelDetect...
if not exist "src\models\petrel_model.onnx" (
    echo ERREUR : src\models\petrel_model.onnx introuvable.
    echo Lancez d'abord training\export_onnx.py.
    exit /b 1
)
pyinstaller petrel_detect.spec --clean --noconfirm
echo.
echo Build termine : dist\PetrelDetect\PetrelDetect.exe
```

- [ ] **Step 4 : Lancer le build (Windows, avec modèle présent)**

```bat
build.bat
```

Résultat attendu : dossier `dist/PetrelDetect/` créé avec `PetrelDetect.exe`.

- [ ] **Step 5 : Commit**

```bash
git add petrel_detect.spec build.bat
git commit -m "chore: add PyInstaller spec and Windows build script"
```

---

### Task 13 : Notebook d'entraînement Google Colab

**Files:**
- Create: `training/export_onnx.py`
- Create: `training/train_colab.ipynb`
- Create: `requirements-training.txt`

- [ ] **Step 1 : Créer training/export_onnx.py**

```python
"""
Convertit model.pt (téléchargé depuis Colab) en model.onnx pour l'application.
Usage : python training/export_onnx.py --model best.pt
"""
import argparse
import shutil
from pathlib import Path


def export(model_path: str, output: str = "src/models/petrel_model.onnx") -> None:
    from ultralytics import YOLO
    model = YOLO(model_path)
    exported = model.export(format="onnx", imgsz=640, dynamic=False, simplify=True)
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    shutil.move(exported, output)
    print(f"Modèle exporté vers {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Chemin vers model.pt")
    parser.add_argument("--output", default="src/models/petrel_model.onnx")
    args = parser.parse_args()
    export(args.model, args.output)
```

- [ ] **Step 2 : Créer requirements-training.txt**

```
ultralytics>=8.0.0
pyyaml>=6.0
```

- [ ] **Step 3 : Créer training/train_colab.ipynb**

Créer le fichier avec ce contenu JSON :

```json
{
 "nbformat": 4,
 "nbformat_minor": 5,
 "metadata": {
  "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}
 },
 "cells": [
  {"cell_type": "markdown", "metadata": {}, "source": ["# PétrelDetect — Entraînement YOLOv8\n", "Entraîne le modèle de détection pétrel/rat sur vos photos annotées."]},
  {"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": ["!pip install ultralytics pyyaml -q"]},
  {"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": ["from google.colab import drive\n", "drive.mount('/content/drive')"]},
  {"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": [
   "# ⚙️ MODIFIER CES VALEURS\n",
   "DRIVE_DATA = '/content/drive/MyDrive/petrel_data'  # dossier contenant images/ et labels/\n",
   "EPOCHS = 100\n",
   "BATCH  = 16\n",
   "MODEL  = 'yolov8n.pt'  # nano ; remplacer par yolov8s.pt pour plus de précision"
  ]},
  {"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": [
   "import yaml\n",
   "cfg = {\n",
   "    'path': DRIVE_DATA,\n",
   "    'train': 'images/train',\n",
   "    'val':   'images/val',\n",
   "    'names': {0:'petrel_arrivee', 1:'petrel_sortie', 2:'petrel_proximite', 3:'rat_terrier', 4:'rat_proximite'}\n",
   "}\n",
   "with open('data.yaml','w') as f: yaml.dump(cfg, f)\n",
   "print('data.yaml créé')"
  ]},
  {"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": [
   "from ultralytics import YOLO\n",
   "model = YOLO(MODEL)\n",
   "model.train(data='data.yaml', epochs=EPOCHS, imgsz=640, batch=BATCH,\n",
   "            project='/content/drive/MyDrive/petrel_runs', name='v1', exist_ok=True)\n",
   "print('Entraînement terminé')"
  ]},
  {"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": [
   "from google.colab import files\n",
   "best = '/content/drive/MyDrive/petrel_runs/v1/weights/best.pt'\n",
   "files.download(best)\n",
   "print(f'Téléchargez best.pt puis lancez : python training/export_onnx.py --model best.pt')"
  ]}
 ]
}
```

- [ ] **Step 4 : Commit**

```bash
git add training/ requirements-training.txt
git commit -m "feat: add Google Colab training notebook and ONNX export script"
```

---

## Self-Review

**Couverture spec :**
- ✅ OCR id_cam (bas-gauche), date/heure (haut-gauche) — Task 3
- ✅ 5 classes YOLO, seuils 85%/40% — Task 4
- ✅ Pipeline multiprocessing + checkpoint — Task 5
- ✅ Export Excel avec feuille Résumé + CSV — Task 6
- ✅ Interface 4 onglets PyQt6 — Tasks 7–11
- ✅ Drag & drop + sélection dossier — Task 8
- ✅ Raccourcis clavier validation — Task 10
- ✅ PyInstaller Windows — Task 12
- ✅ Notebook Colab + export ONNX — Task 13
- ✅ Gestion erreurs (photo corrompue, OCR failed, checkpoint) — Tasks 3–5

**Cohérence des types :**
- `photos_ready = pyqtSignal(list)` → `_on_photos_ready(paths: list)` ✅
- `processing_done = pyqtSignal(list)` → `_on_processing_done(results: list)` ✅
- `validation_done = pyqtSignal(list)` → `_on_validation_done(validated: list)` ✅
- `PhotoResult.to_dict()` utilisé par exporter et tab_export ✅
- `PhotoStatus.PENDING_VALIDATION` filtré dans `load_queue()` et `_on_processing_done()` ✅
