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

    # Fix the mock to properly set the .name attribute
    input_mock = MagicMock()
    input_mock.name = "images"
    output_mock = MagicMock()
    output_mock.name = "output0"

    mock_session.get_inputs.return_value = [input_mock]
    mock_session.get_outputs.return_value = [output_mock]
    mock_session.run.return_value = [fake_output]

    from src.core.detector import detect
    result = detect("fake/path.jpg")
    assert isinstance(result, DetectionResult)
    assert result.petrel_arrivee == 1
    assert result.petrel_proximite == 1
    assert result.needs_validation is True
