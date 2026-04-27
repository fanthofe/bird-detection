"""
Convertit model.pt (téléchargé depuis Colab) en model.onnx pour l'application.
Usage : python training/export_onnx.py --model best.pt
"""
import argparse
import shutil
from pathlib import Path


def export(model_path: str, output: str = "src/models/petrel_model.onnx") -> None:
    from ultralytics import YOLO
    model = YOLO(model_path)
    exported = model.export(format="onnx", imgsz=640, dynamic=False, simplify=True)
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    shutil.move(exported, output)
    print(f"Modèle exporté vers {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Chemin vers model.pt")
    parser.add_argument("--output", default="src/models/petrel_model.onnx")
    args = parser.parse_args()
    export(args.model, args.output)
