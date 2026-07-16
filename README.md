# NTUT GDMS Seismic Analysis Suite

A desktop application (Python / PyQt5) for processing Taiwan strong-motion
seismic waveform data. It reads SAC waveforms and StationXML metadata,
removes instrument response, derives acceleration / velocity / displacement
time histories, and computes elastic response spectra.

## Features
- Loads SAC waveform + StationXML metadata files
- Instrument response removal with configurable pre-filter
- Baseline correction and high-pass filtering (velocity/displacement derived
  by integration)
- Elastic response spectra (pseudo-acceleration, pseudo-velocity, spectral
  displacement) via an exact Nigam–Jennings recursive time-stepping solver
- Threaded processing so the GUI stays responsive, with progress reporting
- Interactive plots for raw signal, time histories, and response spectra
- Station/record metadata table (PGA, PGV, PGD, coordinates, etc.)
- CSV export of processed time histories

## Project structure
```
main.py             # Application entry point (PyQt5 GUI)
worker.py            # QThread wrapper for signal processing
spectra_worker.py     # QThread wrapper for response spectrum computation
processor.py         # SAC processing pipeline (response removal, kinematics, metadata)
kinematics.py        # Detrending / filtering / integration to get acc-vel-disp
filters.py           # Butterworth high-pass filter utility
spectra.py           # Nigam-Jennings response spectrum solver
metadata.py          # Station/record metadata extraction
legacy/              # Earlier development iterations, kept for reference
```

## Installation
```bash
git clone https://github.com/<your-username>/gdms-seismic-suite.git
cd gdms-seismic-suite
pip install -r requirements.txt
```

## Usage
```bash
python main.py
```
1. Load a SAC waveform file and its corresponding StationXML file.
2. Click **Process Seismic Signals** to remove instrument response and
   derive acceleration/velocity/displacement.
3. Set a damping ratio and click **Compute Spectra** to generate response
   spectra.
4. Export results to CSV.

## Background
Developed as a Scientific Visualization class project, Department of Civil
Engineering, National Taipei University of Technology (NTUT), under the
supervision of Prof. Yang, Yuan-Sen.

## License
MIT (see `LICENSE`).
