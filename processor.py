#peocessor.py

import numpy as np
from obspy import read, read_inventory
from kinematics import compute_acc_vel_disp
from metadata import extract_metadata

def process_sac_file(sac_path, xml_path, pre_filt=None, progress=None, log=None):
    results = {}; metadata = {}
    st = read(sac_path)
    inv = read_inventory(xml_path)
    
    for i, tr in enumerate(st):
        tr_id = tr.id
        if log: log(f"Processing Component: {tr_id}")
        
        # Remove Response
        tr_acc = tr.copy()
        tr_acc.remove_response(inventory=inv, output="ACC", pre_filt=pre_filt, taper=True)
        
        dt = tr_acc.stats.delta
        acc, vel, disp = compute_acc_vel_disp(tr_acc.data, dt)
        
        results[tr_id] = {
            "time": np.arange(len(acc)) * dt,
            "dt": dt,
            "raw": tr.data.copy(),
            "acceleration": acc, "velocity": vel, "displacement": disp,
            "pga": abs(acc).max(), "pgv": abs(vel).max(), "pgd": abs(disp).max()
        }
        metadata[tr_id] = extract_metadata(tr, acc, abs(acc).max(), abs(vel).max(), abs(disp).max())
        
        if progress: progress(int(100 * (i + 1) / len(st)))
            
    return results, metadata