# PétrelDetect — CLAUDE.md

Application Windows locale de détection automatique de pétrels et rats sur photos de pièges photographiques. Utilise YOLOv8 (détection) + EasyOCR (lecture texte incrusté) + PyQt6 (interface). Packagée en exe via PyInstaller.

## Stack technique

- **Python 3.11**
- **PyQt6** — interface graphique (4 onglets : Import, Traitement, Validation, Export)
- **YOLOv8 / ONNX Runtime** — détection pétrel/rat (modèle entraîné sur données client)
- **EasyOCR** — lecture OCR du texte incrusté en bas-gauche des photos (id_cam, date, heure)
- **openpyxl** — génération fichier Excel résultats
- **PyInstaller** — packaging en exécutable Windows autonome

## Commandes

```bash
# Installer les dépendances
pip install -r requirements.txt

# Lancer l'application en dev
python src/main.py

# Lancer les tests
python -m pytest tests/

# Construire l'exe Windows (depuis Windows)
build.bat
```

## Structure

```
src/
  main.py               # Point d'entrée PyQt6
  ui/                   # Onglets de l'interface
    main_window.py      # Fenêtre principale + navigation onglets
    tab_import.py       # Sélection dossiers photos
    tab_processing.py   # Progression OCR + YOLO
    tab_validation.py   # Validation humaine photos incertaines
    tab_export.py       # Export Excel/CSV
  core/
    ocr.py              # EasyOCR : extrait id_cam, date, heure
    detector.py         # YOLOv8 ONNX : détecte pétrel/rat
    pipeline.py         # Orchestration multiprocessing
    exporter.py         # Génération Excel avec openpyxl
  models/
    petrel_model.onnx   # Modèle entraîné (non versionné — sauvegarder séparément)
training/
  train_colab.ipynb     # Notebook Google Colab pour entraîner/réentraîner
  export_onnx.py        # Convertit model.pt → model.onnx
tests/
  test_ocr.py
  test_detector.py
  samples/              # Photos de test
```

## Paramètres détectés

Pour chaque photo : `id_cam`, `date`, `heure` (via OCR), puis 5 flags 0/1 :
`petrel_arrivee`, `petrel_sortie`, `petrel_proximite`, `rat_terrier`, `rat_proximite`

## Seuil de confiance

Le seuil de confiance YOLO est fixé à **85%** par défaut. En dessous, la photo est ajoutée à la file de validation humaine (onglet Validation). Ce seuil est configurable dans `core/pipeline.py`.

## Modèle ONNX

`src/models/petrel_model.onnx` n'est pas versionné (trop lourd). Il est produit par le notebook Colab (`training/train_colab.ipynb`) et doit être sauvegardé séparément sur Google Drive. Pour regénérer l'exe après mise à jour du modèle : placer le nouveau `petrel_model.onnx` dans `src/models/` puis lancer `build.bat`.

## Traitement parallèle

`pipeline.py` utilise `multiprocessing` Python avec N-1 cœurs CPU. Le traitement de 20 000 photos sur un PC de bureau moderne prend environ 1-2 heures (sans GPU).

## Spec complète

[docs/superpowers/specs/2026-04-27-petrel-detection-design.md](docs/superpowers/specs/2026-04-27-petrel-detection-design.md)
