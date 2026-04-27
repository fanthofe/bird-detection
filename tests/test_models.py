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
