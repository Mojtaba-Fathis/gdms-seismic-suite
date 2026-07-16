import sys, os
import pandas as pd
import numpy as np
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QPalette, QColor, QPixmap
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.style as mplstyle

# Maintain functional logic imports
from worker import ProcessingThread
from spectra import compute_response_spectrum

# Set a professional plotting style globally
mplstyle.use('fast')

class TaiwanStrongMotionProcessor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NTUT | GDMS Seismic Analysis Suite")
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
        
        # Professional color palette for multiple components
        self.colors = ['#000000', '#c0392b', '#27ae60', '#2980b9', '#8e44ad', '#d35400']
        
        self._setup_theme()
        self._init_ui()
        self._create_menus()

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
        
        # Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(350)
        side_lay = QVBoxLayout(sidebar)
        
        # --- Logo Header Section ---
        logo_container = QHBoxLayout()
        
        # Taipei Tech Logo
        self.lbl_ntut_logo = QLabel()
        pix_ntut = QPixmap("logo_NTUT.png").scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.lbl_ntut_logo.setPixmap(pix_ntut)
        self.lbl_ntut_logo.setAlignment(Qt.AlignCenter)
        
        # GDMS Logo
        self.lbl_gdms_logo = QLabel()
        pix_gdms = QPixmap("GDMS_logo.png").scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.lbl_gdms_logo.setPixmap(pix_gdms)
        self.lbl_gdms_logo.setAlignment(Qt.AlignCenter)
        
        logo_container.addWidget(self.lbl_ntut_logo)
        logo_container.addWidget(self.lbl_gdms_logo)
        side_lay.addLayout(logo_container)

        title_label = QLabel("Seismic Data Processor")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #004a99; margin-top: 10px;")
        side_lay.addWidget(title_label)

        # Controls
        gb_io = QGroupBox("Data Acquisition")
        io_lay = QVBoxLayout(gb_io)
        self.btn_sac = QPushButton("Load SAC Waveform")
        self.btn_xml = QPushButton("Load Station XML")
        self.btn_sac.clicked.connect(self.load_sac)
        self.btn_xml.clicked.connect(self.load_xml)
        io_lay.addWidget(self.btn_sac); io_lay.addWidget(self.btn_xml)
        side_lay.addWidget(gb_io)

        self.btn_run = QPushButton("Process Seismic Signals")
        self.btn_run.setObjectName("PrimaryAction")
        self.btn_run.setEnabled(False)
        self.btn_run.clicked.connect(self.start_processing)
        side_lay.addWidget(self.btn_run)

        self.gb_spec = QGroupBox("Spectra Parameters")
        self.gb_spec.setEnabled(False)
        spec_lay = QGridLayout(self.gb_spec)
        spec_lay.addWidget(QLabel("Damping (ζ):"), 0, 0)
        self.spin_damp = QDoubleSpinBox()
        self.spin_damp.setRange(0.01, 0.20); self.spin_damp.setValue(0.05)
        spec_lay.addWidget(self.spin_damp, 0, 1)
        self.btn_spec = QPushButton("Compute Spectra")
        self.btn_spec.clicked.connect(self.generate_spectra)
        spec_lay.addWidget(self.btn_spec, 1, 0, 1, 2)
        side_lay.addWidget(self.gb_spec)

        self.btn_csv = QPushButton("Export Analysis to CSV")
        self.btn_csv.setEnabled(False)
        self.btn_csv.clicked.connect(self.save_csv)
        side_lay.addWidget(self.btn_csv)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        side_lay.addWidget(QLabel("Processing Log:"))
        side_lay.addWidget(self.log)

        # Tabs
        self.tabs = QTabWidget()
        self.can_raw = FigureCanvas(Figure(tight_layout=True, facecolor='white'))
        self.can_proc = FigureCanvas(Figure(tight_layout=True, facecolor='white'))
        self.can_spec = FigureCanvas(Figure(tight_layout=True, facecolor='white'))
        
        # Metadata Tab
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

    def _wrap_canvas(self, canvas):
        w = QWidget(); l = QVBoxLayout(w)
        nav = NavigationToolbar(canvas, self)
        nav.setStyleSheet("background-color: white; border: none;")
        l.addWidget(nav); l.addWidget(canvas); return w

    def _create_menus(self):
        mbar = self.menuBar()
        about_menu = mbar.addMenu("&Project")
        act = QAction("About / Credits", self)
        act.triggered.connect(self.show_about)
        about_menu.addAction(act)

    def show_about(self):
        info = "\n".join([f"{k}: {v}" for k, v in self.dev_info.items()])
        QMessageBox.information(self, "Project Information", info)

    def load_sac(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select SAC", "", "*.sac")
        if p: self.sac_file = p; self.btn_run.setEnabled(hasattr(self, 'xml_file'))

    def load_xml(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select XML", "", "*.xml")
        if p: self.xml_file = p; self.btn_run.setEnabled(hasattr(self, 'sac_file'))

    def start_processing(self):
        self.thread = ProcessingThread(self.sac_file, self.xml_file, [0.01, 0.05, 40, 45])
        self.thread.finished.connect(self.on_process_complete)
        self.thread.start()

    def on_process_complete(self, results, metadata):
        self.results = results
        self.metadata = metadata
        self.gb_spec.setEnabled(True); self.btn_csv.setEnabled(True)
        self.log.append("Success: Signals corrected and processed.")
        self._plot_waveforms()
        self._update_meta_table()

    def _update_meta_table(self):
        if not self.metadata: return
        self.meta_table.setRowCount(0)
        first_key = next(iter(self.metadata))
        info = self.metadata[first_key]
        for row, (key, value) in enumerate(info.items()):
            self.meta_table.insertRow(row)
            self.meta_table.setItem(row, 0, QTableWidgetItem(str(key)))
            self.meta_table.setItem(row, 1, QTableWidgetItem(str(value)))

    def _plot_waveforms(self):
        key = next(iter(self.results)); d = self.results[key]
        # Raw Plot
        fig_r = self.can_raw.figure; fig_r.clear()
        ax_r = fig_r.add_subplot(111, facecolor='white')
        ax_r.plot(d['time'], d['raw'], color='black', lw=0.5)
        ax_r.set_title("Input Raw Acceleration (Counts)", color='black', fontsize=10, fontweight='bold')
        ax_r.grid(True, linestyle=':', alpha=0.6, color='gray')
        for s in ax_r.spines.values(): s.set_color('black')
        self.can_raw.draw()

        # Time History Plot
        fig_p = self.can_proc.figure; fig_p.clear()
        axs = fig_p.subplots(3, 1, sharex=True)
        ylabs = ["Acc (m/s²)", "Vel (m/s)", "Disp (m)"]
        keys = ['acceleration', 'velocity', 'displacement']
        for i, ax in enumerate(axs):
            ax.set_facecolor('white')
            ax.plot(d['time'], d[keys[i]], color='black', lw=0.7)
            ax.set_ylabel(ylabs[i], color='black', fontweight='bold')
            ax.grid(True, linestyle=':', alpha=0.5, color='gray')
            for s in ax.spines.values(): s.set_color('black')
        axs[2].set_xlabel("Time (s)", color='black')
        self.can_proc.draw()

    def generate_spectra(self):
        damp = self.spin_damp.value(); periods = np.logspace(np.log10(0.02), np.log10(5.0), 100)
        fig = self.can_spec.figure; fig.clear(); axs = fig.subplots(3, 1, sharex=True)
        for idx, (tr_id, d) in enumerate(self.results.items()):
            color = self.colors[idx % len(self.colors)]
            psa, sv, sd = compute_response_spectrum(d['acceleration'], d['dt'], periods, damp)
            self.spectra_results[tr_id] = {'periods': periods, 'psa': psa, 'sv': sv, 'sd': sd}
            axs[0].plot(periods, psa, label=tr_id, lw=1.2, color=color)
            axs[1].plot(periods, sv, lw=1.2, color=color)
            axs[2].plot(periods, sd, lw=1.2, color=color)
        
        # Professional B/W Formatting for Spectra
        titles = ["Sa (m/s²)", "Sv (m/s)", "Sd (m)"]
        for i, ax in enumerate(axs):
            ax.set_facecolor('white')
            ax.set_ylabel(titles[i], color='black', fontweight='bold')
            ax.grid(True, which='both', linestyle=':', alpha=0.5, color='gray')
            for s in ax.spines.values(): s.set_color('black')
        axs[0].legend(fontsize=8, frameon=False)
        self.can_spec.draw()
        self.tabs.setCurrentIndex(2)

    def save_csv(self):
        f = QFileDialog.getExistingDirectory(self, "Export Path")
        if not f: return
        for tid, d in self.results.items():
            pd.DataFrame({'Time': d['time'], 'Acc': d['acceleration'], 'Vel': d['velocity'], 'Disp': d['displacement']}).to_csv(os.path.join(f, f"{tid}_hist.csv"), index=False)
            if tid in self.spectra_results:
                s = self.spectra_results[tid]
                pd.DataFrame({'Period': s['periods'], 'Sa': s['psa'], 'Sv': s['sv'], 'Sd': s['sd']}).to_csv(os.path.join(f, f"{tid}_spec.csv"), index=False)
        self.log.append("Export Complete.")

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyle("Fusion")
    win = TaiwanStrongMotionProcessor(); win.show(); sys.exit(app.exec_())