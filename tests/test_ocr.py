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

@patch("src.core.ocr.cv2.imread")
@patch("src.core.ocr.reader")
def test_extract_metadata_success(mock_reader, mock_imread):
    import numpy as np
    mock_imread.return_value = np.zeros((480, 640, 3), dtype=np.uint8)
    mock_reader.readtext.side_effect = [
        ["CAM03"],
        ["15/04/2024", "14:23:07"],
    ]
    result = extract_metadata("fake/path.jpg")
    assert result.id_cam == "CAM03"
    assert result.date == "15/04/2024"
    assert result.heure == "14:23:07"
    assert result.success is True

@patch("src.core.ocr.cv2.imread")
@patch("src.core.ocr.reader")
def test_extract_metadata_failure(mock_reader, mock_imread):
    import numpy as np
    mock_imread.return_value = np.zeros((480, 640, 3), dtype=np.uint8)
    mock_reader.readtext.side_effect = [[], []]
    result = extract_metadata("fake/path.jpg")
    assert result.success is False
