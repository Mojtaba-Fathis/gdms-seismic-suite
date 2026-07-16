#worker.py

from PyQt5.QtCore import QThread, pyqtSignal
from processor import process_sac_file

class ProcessingThread(QThread):
    progress = pyqtSignal(int)
    log = pyqtSignal(str)
    finished = pyqtSignal(dict, dict)

    def __init__(self, sac, xml, pre_filt):
        super().__init__()
        self.sac = sac
        self.xml = xml
        self.pre_filt = pre_filt

    def run(self):
        try:
            results, metadata = process_sac_file(
                self.sac, self.xml, self.pre_filt,
                progress=self.progress.emit,
                log=self.log.emit
            )
            self.finished.emit(results, metadata)
        except Exception as e:
            self.log.emit(f"Critical Error: {str(e)}")
            self.finished.emit({}, {})
