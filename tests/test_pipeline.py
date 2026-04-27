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
