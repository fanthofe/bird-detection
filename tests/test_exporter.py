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
