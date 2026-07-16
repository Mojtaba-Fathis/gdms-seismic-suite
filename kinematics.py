# kinematics.py
import numpy as np
from scipy import signal
from filters import highpass

def compute_acc_vel_disp(acc_raw, dt):
    fs = 1.0 / dt
    
    # Process Acceleration
    acc = signal.detrend(acc_raw, type='linear')
    acc = highpass(acc, 0.033, fs)
    
    # Integration 1: Velocity
    vel = np.cumsum(acc) * dt
    vel = signal.detrend(vel, type='linear')
    vel = highpass(vel, 0.025, fs)
    
    # Integration 2: Displacement
    disp = np.cumsum(vel) * dt
    disp = signal.detrend(disp, type='linear')
    disp = highpass(disp, 0.020, fs)
    
    return acc, vel, disp