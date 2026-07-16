# spectra_worker.py
from PyQt5.QtCore import QThread, pyqtSignal
from spectra import compute_response_spectrum

class SpectraThread(QThread):
    progress = pyqtSignal(int)
    log = pyqtSignal(str)
    finished = pyqtSignal(dict)

    def __init__(self, results, periods, damping):
        super().__init__()
        self.results = results
        self.periods = periods
        self.damping = damping

    def run(self):
        spectra_results = {}
        try:
            n = max(len(self.results), 1)
            for i, (tr_id, d) in enumerate(self.results.items()):
                self.log.emit(f"Spectra: computing {tr_id} ...")
                psa, sv, sd = compute_response_spectrum(
                    d["acceleration"], d["dt"], self.periods, self.damping
                )
                spectra_results[tr_id] = {
                    "periods": self.periods,
                    "psa": psa,
                    "sv": sv,
                    "sd": sd
                }
                self.progress.emit(int(100 * (i + 1) / n))

            self.finished.emit(spectra_results)

        except Exception as e:
            self.log.emit(f"Spectra Error: {str(e)}")
            self.finished.emit({})
