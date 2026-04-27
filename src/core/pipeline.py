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
