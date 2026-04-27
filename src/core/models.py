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
