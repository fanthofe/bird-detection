@echo off
echo Building PetrelDetect...
if not exist "src\models\petrel_model.onnx" (
    echo ERREUR : src\models\petrel_model.onnx introuvable.
    echo Lancez d'abord training\export_onnx.py.
    exit /b 1
)
pyinstaller petrel_detect.spec --clean --noconfirm
echo.
echo Build termine : dist\PetrelDetect\PetrelDetect.exe
