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
