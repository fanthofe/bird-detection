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
