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
