from PyQt6.QtCore import QThread, pyqtSignal
from src.core.pipeline import process_batch


class PipelineWorker(QThread):
    progress = pyqtSignal(object, int, int)  # PhotoResult, done, total
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, photo_paths: list, parent=None):
        super().__init__(parent)
        self._paths = photo_paths
        self._active = True

    def run(self):
        try:
            results = process_batch(self._paths, on_progress=self._on_progress)
            if self._active:
                self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))

    def _on_progress(self, result, done: int, total: int):
        if self._active:
            self.progress.emit(result, done, total)

    def stop(self):
        self._active = False
        self.quit()
