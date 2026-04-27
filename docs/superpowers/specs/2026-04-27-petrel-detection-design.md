# PétrelDetect — Design Spec
**Date :** 2026-04-27  
**Client :** ONG de préservation des pétrels  
**Statut :** Validé par le client

---

## 1. Contexte et objectifs

L'équipe terrain utilise des pièges photographiques pour surveiller les nids de pétrels et détecter la présence de rats. Ils génèrent plus de 20 000 photos par campagne. L'objectif est de remplacer l'annotation manuelle photo par photo par un outil automatisé qui détecte les paramètres clés sur chaque image.

**Contraintes clés :**
- Exécutable Windows autonome (une seule machine traite tout)
- Pas de GPU dédié (CPU uniquement)
- Internet disponible
- Données d'entraînement existantes (centaines à milliers de photos labellisées)
- Sortie : fichier Excel/CSV

---

## 2. Paramètres à détecter

Pour chaque photo, l'outil produit les 8 colonnes suivantes :

| Colonne | Source | Type |
|---|---|---|
| `chemin_photo` | Chemin fichier local | String |
| `id_cam` | OCR texte incrusté (bas gauche) | String |
| `date` | OCR texte incrusté (haut gauche) | Date (JJ/MM/AAAA) |
| `heure` | OCR texte incrusté (haut gauche) | Heure (HH:MM:SS) |
| `petrel_arrivee` | YOLOv8 | 0 ou 1 |
| `petrel_sortie` | YOLOv8 | 0 ou 1 |
| `petrel_proximite` | YOLOv8 | 0 ou 1 |
| `rat_terrier` | YOLOv8 | 0 ou 1 |
| `rat_proximite` | YOLOv8 | 0 ou 1 |
| `statut` | Pipeline | `auto`, `validé`, `ocr_failed`, `error` |

**Règle de conversion YOLO → flag binaire :**  
Pour chaque classe, `flag = 1` si YOLO détecte au moins une boîte englobante pour cette classe avec une confiance ≥ seuil. Sinon `flag = 0`. Une photo est envoyée en validation humaine si au moins une classe a une confiance comprise entre 40% et 85% (détection incertaine). En dessous de 40%, la classe est ignorée (faux positif probable).

---

## 3. Architecture générale

```
Photos (JPG/PNG/TIFF)
    │
    ▼
[OCR Module — EasyOCR]
    Lit la zone bas-gauche de chaque photo
    Extrait : id_cam, date, heure
    │
    ▼
[Détection — YOLOv8 nano (ONNX)]
    Analyse l'image entière
    Retourne un score de confiance par classe
    │
    ▼
[Tri automatique]
    Confiance ≥ 85% → validé automatiquement
    Confiance < 85% → file de validation humaine
    │
    ├──► [Validation UI — PyQt6]
    │        L'opérateur confirme/corrige les cases
    │
    ▼
[Export — openpyxl]
    Génère results.xlsx + results.csv
```

---

## 4. Composants techniques

### 4.1 OCR — EasyOCR
- Recadre la zone bas-gauche (20% de hauteur, 50% de largeur)
- Applique EasyOCR en mode anglais
- Parsing regex : `id_cam` (ex. `CAM03`), `date` (`DD/MM/YYYY`), `heure` (`HH:MM:SS`)
- Fallback : si l'OCR échoue, les 3 champs restent vides et la photo est marquée `ocr_failed`

### 4.2 Détection — YOLOv8
- Modèle : YOLOv8 nano ou small, exporté en ONNX pour performance CPU
- 5 classes : `petrel_arrivee`, `petrel_sortie`, `petrel_proximite`, `rat_terrier`, `rat_proximite`
- Seuil de confiance configurable par classe (défaut : 85% validation auto, 40% détection minimale)
- Une photo est marquée `à valider` si au moins une classe a une confiance dans la zone [40%, 85%[
- Traitement parallèle : multiprocessing Python (N-1 cœurs CPU)

### 4.3 Interface — PyQt6, 4 onglets
**Onglet Import**
- Drag & drop de dossiers ou sélection via navigateur
- Affichage du nombre de fichiers détectés par dossier
- Formats acceptés : JPG, JPEG, PNG, TIFF
- Bouton "Lancer l'analyse"

**Onglet Traitement**
- Barres de progression séparées OCR et YOLO
- Statistiques temps réel : total, traitées, à valider, temps restant estimé
- Journal des dernières opérations
- Boutons Pause / Arrêter

**Onglet Validation**
- Affichage de la photo en pleine largeur
- Overlay : id_cam, date, heure (lu par OCR)
- Badge de confiance IA (rouge si < 85%)
- 5 cases à cocher pré-remplies par l'IA
- Case supplémentaire "Aucun animal visible"
- Navigation : boutons Précédent / Valider & Suivant
- Raccourcis clavier : Entrée = valider, ← → = naviguer
- Compteur de progression (ex. "12 / 47 à valider")

**Onglet Export**
- Récapitulatif : total analysé, pétrels, rats, photos en attente
- Aperçu du tableau (10 premières lignes)
- Bouton "Exporter Excel (.xlsx)"
- Bouton "Exporter CSV"
- Nom de fichier par défaut : `resultats_YYYY-MM-DD_HH-MM.xlsx`

### 4.4 Export — openpyxl
- Une ligne par photo
- En-têtes figés (freeze_panes)
- Colonnes 0/1 avec mise en forme conditionnelle (vert = 1, blanc = 0)
- Feuille supplémentaire "Résumé" avec statistiques par caméra

### 4.5 Packaging — PyInstaller
- Mode `--onedir` (dossier autonome, plus fiable que `--onefile` avec les modèles ML)
- Le fichier `model.onnx` et EasyOCR sont embarqués
- Script `build.bat` pour reconstruire l'exe depuis le modèle
- Testé sur Windows 10 et Windows 11

---

## 5. Pipeline d'entraînement (Google Colab)

Le modèle est entraîné séparément et n'est pas reconstruit à chaque lancement de l'app.

**Livrables d'entraînement :**
- `training/train_colab.ipynb` — notebook clé en main
- `training/data/` — structure attendue des données annotées (format YOLO : images + labels .txt)
- `training/export_onnx.py` — script de conversion model.pt → model.onnx

**Workflow client :**
1. Ouvrir `train_colab.ipynb` dans Google Colab
2. Connecter Google Drive (photos annotées stockées là)
3. Cliquer "Run All"
4. Télécharger `model.pt` (entraînement ~1-3h sur T4)
5. Exécuter `export_onnx.py` localement → `model.onnx`
6. Lancer `build.bat` → nouvel exe avec le nouveau modèle

**Données requises par classe (minimum) :**
- 300 exemples positifs par classe
- ~500 photos "vides" (aucun animal) comme exemples négatifs
- Total recommandé : 2 000 – 5 000 photos annotées

---

## 6. Gestion des erreurs

| Situation | Comportement |
|---|---|
| Photo corrompue ou illisible | Ignorée, signalée dans le journal, `status = error` dans l'Excel |
| OCR ne trouve pas de texte | Champs `id_cam`, `date`, `heure` vides, photo marquée `ocr_failed` |
| YOLO confiance < seuil | Photo ajoutée à la file de validation humaine |
| Interruption pendant le traitement | Reprise possible depuis la dernière photo traitée (checkpoint JSON) |
| Dossier vide ou sans photos valides | Message d'erreur explicite dans l'interface |

---

## 7. Structure du projet

```
bird-detection/
├── CLAUDE.md
├── requirements.txt
├── build.bat                        # Script PyInstaller Windows
├── src/
│   ├── main.py                      # Point d'entrée
│   ├── ui/
│   │   ├── main_window.py           # Fenêtre principale + onglets
│   │   ├── tab_import.py
│   │   ├── tab_processing.py
│   │   ├── tab_validation.py
│   │   └── tab_export.py
│   ├── core/
│   │   ├── ocr.py                   # Wrapper EasyOCR
│   │   ├── detector.py              # Wrapper YOLOv8/ONNX
│   │   ├── pipeline.py              # Orchestration OCR + détection
│   │   └── exporter.py             # Génération Excel/CSV
│   └── models/
│       └── petrel_model.onnx        # Modèle entraîné (non versionné)
├── training/
│   ├── train_colab.ipynb
│   ├── export_onnx.py
│   └── data/                        # Structure YOLO (images/ + labels/)
├── tests/
│   ├── test_ocr.py
│   ├── test_detector.py
│   └── samples/                     # Quelques photos de test
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-04-27-petrel-detection-design.md
```

---

## 8. Tests

- `test_ocr.py` : vérifie le parsing OCR sur 10 photos de référence (résultats attendus hardcodés)
- `test_detector.py` : vérifie que YOLO charge et produit un output valide sur une photo de test
- Tests manuels : lancer l'exe sur un lot de 100 photos, vérifier l'Excel produit

---

## 9. Livrables

| Livrable | Description |
|---|---|
| `PétrelDetect.exe` (dossier) | Application Windows prête à l'emploi |
| `train_colab.ipynb` | Notebook Google Colab pour réentraîner |
| `model.onnx` | Modèle entraîné à sauvegarder précieusement |
| `build.bat` | Script pour regénérer l'exe après mise à jour du modèle |
| Documentation utilisateur | Guide PDF (import → traitement → validation → export) |
