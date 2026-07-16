import sys, os
import pandas as pd
import numpy as np

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QGroupBox, QPushButton, QLabel, QTextEdit, QTabWidget, QTableWidget,
    QTableWidgetItem, QFileDialog, QHeaderView, QFrame, QAction,
    QDoubleSpinBox, QMessageBox, QProgressBar
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.style as mplstyle

from obspy import read

from worker import ProcessingThread
from spectra_worker import SpectraThread  # <-- use thread for spectra

mplstyle.use("fast")


class TaiwanStrongMotionProcessor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NTUT | GDMS Seismic Data Suite")
        self.setGeometry(100, 100, 1500, 900)

        self.dev_info = {
            "Institution": "National Taipei University of Technology (NTUT)",
            "Department": "Civil Engineering",
            "Author": "Mojtaba Fathisepahvand (法慕杰)",
            "Professor": "Yang, Yuan-Sen (楊元森)",
            "Project": "Scientific Visualization Class Project",
            "Date": "December 2025"
        }

        self.results = {}
        self.metadata = {}
        self.spectra_results = {}
        self.colors = ['#000000', '#c0392b', '#27ae60', '#2980b9', '#8e44ad', '#d35400']

        self.sac_file = None
        self.xml_file = None

        self._setup_theme()
        self._init_ui()
        self._create_menus()

    # ---------------- UI ----------------
    def _setup_theme(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #ffffff; }
            QGroupBox { font-weight: bold; border: 1px solid #d1d1d1; border-radius: 4px; margin-top: 20px; padding: 15px; }
            QPushButton { border-radius: 4px; padding: 8px; font-weight: 500; background-color: #f8f8f8; border: 1px solid #c0c0c0; }
            QPushButton:hover { background-color: #efefef; }
            #PrimaryAction { background-color: #004a99; color: white; border: none; }
            #PrimaryAction:hover { background-color: #003366; }
            #PrimaryAction:disabled { background-color: #cccccc; }
            QTabWidget::pane { border: 1px solid #d1d1d1; top: -1px; }
            QTabBar::tab { background: #f0f0f0; border: 1px solid #d1d1d1; padding: 10px 20px; border-bottom: none; }
            QTabBar::tab:selected { background: white; border-bottom: 2px solid #004a99; }
            QTableWidget { gridline-color: #d1d1d1; border: none; background-color: white; }
            QHeaderView::section { background-color: #f0f0f0; padding: 4px; border: 1px solid #d1d1d1; font-weight: bold; }
        """)

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)

        # ---- Sidebar ----
        sidebar = QFrame()
        sidebar.setFixedWidth(350)
        side_lay = QVBoxLayout(sidebar)

        # Logos (safe load)
        logo_container = QHBoxLayout()
        self.lbl_ntut_logo = QLabel()
        self.lbl_gdms_logo = QLabel()
        self._set_logo(self.lbl_ntut_logo, "logo_NTUT.png")
        self._set_logo(self.lbl_gdms_logo, "GDMS_logo.png")
        logo_container.addWidget(self.lbl_ntut_logo)
        logo_container.addWidget(self.lbl_gdms_logo)
        side_lay.addLayout(logo_container)

        title_label = QLabel("Seismic Data Suite")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #004a99; margin-top: 10px;")
        side_lay.addWidget(title_label)

        # Data Acquisition
        gb_io = QGroupBox("Data Acquisition")
        io_lay = QVBoxLayout(gb_io)
        self.btn_sac = QPushButton("Load SAC Waveform")
        self.btn_xml = QPushButton("Load Station XML")
        self.btn_sac.clicked.connect(self.load_sac)
        self.btn_xml.clicked.connect(self.load_xml)
        io_lay.addWidget(self.btn_sac)
        io_lay.addWidget(self.btn_xml)
        side_lay.addWidget(gb_io)

        # Run
        self.btn_run = QPushButton("Process Seismic Signals")
        self.btn_run.setObjectName("PrimaryAction")
        self.btn_run.setEnabled(False)
        self.btn_run.clicked.connect(self.start_processing)
        side_lay.addWidget(self.btn_run)

        # Progress bar (for both processing + spectra)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        side_lay.addWidget(self.progress)

        # Spectra
        self.gb_spec = QGroupBox("Spectra Parameters")
        self.gb_spec.setEnabled(False)
        spec_lay = QGridLayout(self.gb_spec)
        spec_lay.addWidget(QLabel("Damping (ζ):"), 0, 0)
        self.spin_damp = QDoubleSpinBox()
        self.spin_damp.setRange(0.01, 0.20)
        self.spin_damp.setSingleStep(0.01)
        self.spin_damp.setValue(0.05)
        spec_lay.addWidget(self.spin_damp, 0, 1)

        self.btn_spec = QPushButton("Compute Spectra")
        self.btn_spec.setEnabled(False)
        self.btn_spec.clicked.connect(self.start_spectra_thread)
        spec_lay.addWidget(self.btn_spec, 1, 0, 1, 2)
        side_lay.addWidget(self.gb_spec)

        # Export
        self.btn_csv = QPushButton("Export Analysis to CSV")
        self.btn_csv.setEnabled(False)
        self.btn_csv.clicked.connect(self.save_csv)
        side_lay.addWidget(self.btn_csv)

        # Log
        side_lay.addWidget(QLabel("Processing Log:"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        side_lay.addWidget(self.log)

        side_lay.addStretch(1)

        # ---- Tabs ----
        self.tabs = QTabWidget()
        self.can_raw = FigureCanvas(Figure(tight_layout=True, facecolor='white'))
        self.can_proc = FigureCanvas(Figure(tight_layout=True, facecolor='white'))
        self.can_spec = FigureCanvas(Figure(tight_layout=True, facecolor='white'))

        self.meta_table = QTableWidget()
        self.meta_table.setColumnCount(2)
        self.meta_table.setHorizontalHeaderLabels(["Parameter", "Value"])
        self.meta_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.tabs.addTab(self._wrap_canvas(self.can_raw), "Raw Signal")
        self.tabs.addTab(self._wrap_canvas(self.can_proc), "Time Histories")
        self.tabs.addTab(self._wrap_canvas(self.can_spec), "Response Spectra")
        self.tabs.addTab(self.meta_table, "Metadata")

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.tabs)

    def _set_logo(self, label: QLabel, path: str):
        if os.path.exists(path):
            pix = QPixmap(path).scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(pix)
        else:
            label.setText("Logo\nmissing")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color: gray; border: 1px dashed #ccc; padding: 10px;")

    def _wrap_canvas(self, canvas):
        w = QWidget()
        l = QVBoxLayout(w)
        nav = NavigationToolbar(canvas, self)
        nav.setStyleSheet("background-color: white; border: none;")
        l.addWidget(nav)
        l.addWidget(canvas)
        return w

    def _create_menus(self):
        mbar = self.menuBar()
        project_menu = mbar.addMenu("&Project")
        act = QAction("About / Credits", self)
        act.triggered.connect(self.show_about)
        project_menu.addAction(act)

    # ---------------- Actions ----------------
    def show_about(self):
        msg = "<h3>Seismic Data Suite</h3>"
        for k, v in self.dev_info.items():
            msg += f"<b>{k}:</b> {v}<br>"
        QMessageBox.information(self, "Project Information", msg)

    def load_sac(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select SAC", "", "SAC Files (*.sac);;All Files (*)")
        if not p:
            return
        self.sac_file = p
        self.log.append(f"Loaded Waveform: {os.path.basename(p)}")
        self._preview_raw_signal(p)
        self._refresh_run_button()

    def load_xml(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select XML", "", "StationXML (*.xml);;All Files (*)")
        if not p:
            return
        self.xml_file = p
        self.log.append(f"Loaded Inventory: {os.path.basename(p)}")
        self._refresh_run_button()

    def _refresh_run_button(self):
        ready = bool(self.sac_file) and bool(self.xml_file)
        self.btn_run.setEnabled(ready)

    def _preview_raw_signal(self, path):
        try:
            st = read(path)
            tr = st[0]
            time = np.arange(tr.stats.npts) * tr.stats.delta

            fig = self.can_raw.figure
            fig.clear()
            ax = fig.add_subplot(111, facecolor='white')
            ax.plot(time, tr.data, color='black', lw=0.5)
            ax.set_title(f"Raw Signal Preview: {tr.id}", color='black', fontsize=10, fontweight='bold')
            ax.set_xlabel("Time (s)", color='black')
            ax.set_ylabel("Counts", color='black')
            ax.grid(True, linestyle=':', alpha=0.6, color='gray')
            for s in ax.spines.values():
                s.set_color('black')

            self.can_raw.draw()
            self.tabs.setCurrentIndex(0)

        except Exception as e:
            self.log.append(f"Error previewing signal: {str(e)}")

    # ---------------- Processing Thread ----------------
    def start_processing(self):
        if not self.sac_file or not self.xml_file:
            QMessageBox.warning(self, "Missing input", "Please load both SAC and XML files first.")
            return

        self.progress.setValue(0)
        self.btn_run.setEnabled(False)
        self.btn_spec.setEnabled(False)
        self.btn_csv.setEnabled(False)
        self.gb_spec.setEnabled(False)

        pre_filt = [0.01, 0.05, 40, 45]  # keep your default

        self.thread = ProcessingThread(self.sac_file, self.xml_file, pre_filt)
        self.thread.progress.connect(self.progress.setValue)
        self.thread.log.connect(self.log.append)
        self.thread.finished.connect(self.on_process_complete)
        self.thread.finished.connect(lambda *_: self.btn_run.setEnabled(True))  # re-enable after finish
        self.thread.start()

        self.log.append("Started processing...")

    def on_process_complete(self, results, metadata):
        if not results:
            self.log.append("Processing failed or returned empty results.")
            return

        self.results, self.metadata = results, metadata
        self.gb_spec.setEnabled(True)
        self.btn_spec.setEnabled(True)
        self.btn_csv.setEnabled(True)

        self.log.append("Success: Signals corrected and processed.")
        self._plot_waveforms()
        self._update_meta_table()

    def _update_meta_table(self):
        if not self.metadata:
            return
        self.meta_table.setRowCount(0)
        first_key = next(iter(self.metadata))
        info = self.metadata[first_key]
        for row, (key, value) in enumerate(info.items()):
            self.meta_table.insertRow(row)
            self.meta_table.setItem(row, 0, QTableWidgetItem(str(key)))
            self.meta_table.setItem(row, 1, QTableWidgetItem(str(value)))

    def _plot_waveforms(self):
        key = next(iter(self.results))
        d = self.results[key]

        # Raw (processed view)
        fig_r = self.can_raw.figure
        fig_r.clear()
        ax_r = fig_r.add_subplot(111, facecolor='white')
        ax_r.plot(d['time'], d['raw'], color='black', lw=0.5)
        ax_r.set_title("Input Raw Acceleration (Counts)", color='black', fontweight='bold')
        ax_r.grid(True, linestyle=':', alpha=0.6, color='gray')
        self.can_raw.draw()

        # Time histories
        fig_p = self.can_proc.figure
        fig_p.clear()
        axs = fig_p.subplots(3, 1, sharex=True)

        ylabs = ["Acc (m/s²)", "Vel (m/s)", "Disp (m)"]
        keys = ['acceleration', 'velocity', 'displacement']

        for i, ax in enumerate(axs):
            ax.set_facecolor('white')
            ax.plot(d['time'], d[keys[i]], color='black', lw=0.7)
            ax.set_ylabel(ylabs[i], color='black', fontweight='bold', fontsize=9)
            ax.grid(True, linestyle=':', alpha=0.5, color='gray')
            for s in ax.spines.values():
                s.set_color('black')

        axs[2].set_xlabel("Time (s)", color='black')
        self.can_proc.draw()
        self.tabs.setCurrentIndex(1)

    # ---------------- Spectra Thread ----------------
    def start_spectra_thread(self):
        if not self.results:
            QMessageBox.warning(self, "No results", "Process signals first.")
            return

        self.progress.setValue(0)
        self.btn_spec.setEnabled(False)

        damping = float(self.spin_damp.value())
        periods = np.logspace(np.log10(0.02), np.log10(5.0), 100)

        self.spec_thread = SpectraThread(self.results, periods, damping)
        self.spec_thread.progress.connect(self.progress.setValue)
        self.spec_thread.log.connect(self.log.append)
        self.spec_thread.finished.connect(self.on_spectra_complete)
        self.spec_thread.finished.connect(lambda *_: self.btn_spec.setEnabled(True))
        self.spec_thread.start()

        self.log.append("Started spectra computation...")

    def on_spectra_complete(self, spectra_results):
        if not spectra_results:
            self.log.append("Spectra failed or returned empty results.")
            return

        self.spectra_results = spectra_results
        self._plot_spectra()
        self.log.append("Spectra complete.")
        self.tabs.setCurrentIndex(2)

    def _plot_spectra(self):
        fig = self.can_spec.figure
        fig.clear()
        axs = fig.subplots(3, 1, sharex=True)

        for idx, (tr_id, s) in enumerate(self.spectra_results.items()):
            color = self.colors[idx % len(self.colors)]
            periods = s["periods"]
            axs[0].plot(periods, s["psa"], label=tr_id, lw=1.2, color=color)
            axs[1].plot(periods, s["sv"], lw=1.2, color=color)
            axs[2].plot(periods, s["sd"], lw=1.2, color=color)

        labels = ["Sa (m/s²)", "Sv (m/s)", "Sd (m)"]
        for i, ax in enumerate(axs):
            ax.set_facecolor('white')
            ax.set_ylabel(labels[i], color='black', fontweight='bold', fontsize=9)
            ax.grid(True, which='both', linestyle=':', alpha=0.5, color='gray')

        axs[0].legend(fontsize=8, frameon=False)
        axs[2].set_xlabel("Period (s)")
        self.can_spec.draw()

    # ---------------- Export ----------------
    def save_csv(self):
        if not self.results:
            QMessageBox.warning(self, "No data", "Nothing to export. Process signals first.")
            return

        folder = QFileDialog.getExistingDirectory(self, "Export Path")
        if not folder:
            return

        for tid, d in self.results.items():
            out = pd.DataFrame({
                'Time': d['time'],
                'Acc': d['acceleration'],
                'Vel': d['velocity'],
                'Disp': d['displacement']
            })
            out.to_csv(os.path.join(folder, f"{tid}_hist.csv"), index=False)

        self.log.append("Export Complete.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = TaiwanStrongMotionProcessor()
    win.show()
    sys.exit(app.exec_())
