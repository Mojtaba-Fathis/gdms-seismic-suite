#filter.py
from scipy.signal import butter, filtfilt

def highpass(data, cutoff_hz, fs, order=4):
    nyq = 0.5 * fs
    normal_cutoff = cutoff_hz / nyq
    b, a = butter(order, normal_cutoff, btype='high')
    return filtfilt(b, a, data)
