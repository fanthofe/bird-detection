# PétrelDetect

Application Windows de détection automatique de pétrels et rats sur photos de pièges photographiques.

## Description

PétrelDetect est une solution locale et autonome conçue pour analyser automatiquement des milliers de photos de pièges photographiques. L'application détecte la présence de pétrels et de rats, extrait les métadonnées intégrées (identifiant caméra, date, heure) via OCR, et génère un rapport d'analyse en Excel/CSV.

**Cas d'usage principal** : Soutien aux projets de conservation d'espèces côtières menés par des organismes de protection de la nature.

## Caractéristiques

- ✅ **Détection automatique** — YOLOv8 (modèle entraîné) identifie pétrels et rats
- ✅ **Extraction de métadonnées** — EasyOCR lit l'ID caméra, date et heure incrustes en bas-gauche
- ✅ **Validation humaine** — Interface pour vérifier les détections incertaines (confiance < 85%)
- ✅ **Export structuré** — Résultats en Excel ou CSV avec flags indicateurs
- ✅ **Traitement parallèle** — Utilise tous les cœurs CPU disponibles pour optimiser la vitesse
- ✅ **Packaging autonome** — Exécutable Windows (.exe) sans dépendances externes

## Stack technique

| Composant | Outil | Rôle |
|-----------|-------|------|
| Interface graphique | PyQt6 | 4 onglets : Import, Traitement, Validation, Export |
| Détection d'objets | YOLOv8 + ONNX Runtime | Identification pétrel/rat |
| OCR | EasyOCR | Lecture texte incrusté (métadonnées) |
| Export données | openpyxl | Génération fichier Excel |
| Packaging | PyInstaller | Exécutable Windows autonome |
| Langage | Python 3.11 | Runtime |

## Installation

### Prérequis

- **Python 3.11+**
- **pip** (gestionnaire de paquets Python)

### Étapes

```bash
# 1. Cloner ou télécharger le dépôt
git clone <URL-du-repo>
cd bird-detection

# 2. Créer un environnement virtuel (optionnel mais recommandé)
python -m venv venv
source venv/bin/activate  # Sur Windows : venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Placer le modèle ONNX (si absent)
# Le fichier src/models/petrel_model.onnx doit être présent
# Voir section "Modèle ONNX" ci-dessous
```

## Utilisation

### Mode développement

```bash
python src/main.py
```

L'application lance une fenêtre PyQt6 avec 4 onglets :

1. **Import** — Sélectionner un dossier contenant les photos
2. **Traitement** — Progression du traitement OCR + YOLO
3. **Validation** — Vérifier et corriger les détections incertaines
4. **Export** — Télécharger les résultats en Excel/CSV

### Mode production (exécutable Windows)

```bash
build.bat
```

Génère `dist/PetrelDetect.exe` (Windows uniquement).

## Structure du projet

```
bird-detection/
├── src/
│   ├── main.py                    # Point d'entrée PyQt6
│   ├── ui/
│   │   ├── main_window.py         # Fenêtre principale + navigation onglets
│   │   ├── tab_import.py          # Sélection dossiers photos
│   │   ├── tab_processing.py      # Progression OCR + YOLO
│   │   ├── tab_validation.py      # Validation humaine photos incertaines
│   │   └── tab_export.py          # Export Excel/CSV
│   ├── core/
│   │   ├── ocr.py                 # EasyOCR : extrait id_cam, date, heure
│   │   ├── detector.py            # YOLOv8 ONNX : détecte pétrel/rat
│   │   ├── pipeline.py            # Orchestration multiprocessing
│   │   └── exporter.py            # Génération Excel avec openpyxl
│   ├── models/
│   │   └── petrel_model.onnx      # Modèle entraîné (non versionné)
│   └── assets/                    # Ressources (icônes, images)
├── training/
│   ├── train_colab.ipynb          # Notebook Google Colab (entraînement)
│   └── export_onnx.py             # Conversion model.pt → model.onnx
├── tests/
│   ├── test_ocr.py
│   ├── test_detector.py
│   └── samples/                   # Photos de test
├── requirements.txt               # Dépendances Python
├── build.bat                      # Script build Windows
└── README.md                      # Ce fichier
```

## Configuration

### Seuil de confiance YOLO

Par défaut, les détections avec une confiance < **85%** sont marquées pour validation humaine.

Pour modifier ce seuil, éditer `src/core/pipeline.py` :

```python
CONFIDENCE_THRESHOLD = 0.85  # Changer ici
```

### Modèle ONNX

Le fichier `src/models/petrel_model.onnx` n'est **pas versionné** dans Git (trop volumineux).

**Pour obtenir le modèle** :
1. Entraîner via le notebook Colab : `training/train_colab.ipynb`
2. Exporter en ONNX : `python training/export_onnx.py`
3. Placer le fichier dans `src/models/petrel_model.onnx`

**Pour regénérer l'exe après mise à jour du modèle** :
```bash
# Placer le nouveau petrel_model.onnx dans src/models/
build.bat
```

## Paramètres extraits

Pour chaque photo analysée, l'application extrait :

| Paramètre | Source | Format |
|-----------|--------|--------|
| `id_cam` | OCR (bas-gauche) | Chaîne (ex: "CAM001") |
| `date` | OCR (bas-gauche) | ISO 8601 (YYYY-MM-DD) |
| `heure` | OCR (bas-gauche) | HH:MM:SS |
| `petrel_arrivee` | YOLO | 0 ou 1 |
| `petrel_sortie` | YOLO | 0 ou 1 |
| `petrel_proximite` | YOLO | 0 ou 1 |
| `rat_terrier` | YOLO | 0 ou 1 |
| `rat_proximite` | YOLO | 0 ou 1 |

## Performances

- **Traitement parallèle** — N-1 cœurs CPU utilisés
- **Temps de traitement** — ~1-2 heures pour 20 000 photos (PC de bureau moderne, sans GPU)

## Tests

```bash
# Exécuter la suite de tests
python -m pytest tests/

# Tests avec couverture
python -m pytest tests/ --cov=src
```

## Contribution

Les contributions sont bienvenues ! Pour modifier le projet :

1. Créer une branche (`git checkout -b feature/ma-feature`)
2. Commit les changements (`git commit -m "Ajouter ma feature"`)
3. Pousser la branche (`git push origin feature/ma-feature`)
4. Ouvrir une Pull Request

## Licence

À compléter selon la licence du projet.

## Support

Pour toute question ou signalement de bug, veuillez ouvrir une [issue GitHub](../../issues).

---

**Développé pour la conservation des espèces côtières** 🐦
