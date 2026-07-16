# metadata.py


from obspy.core.util import AttribDict

def extract_metadata(tr, acc, pga, pgv, pgd):
    if not hasattr(tr.stats, 'sac') or tr.stats.sac is None:
        tr.stats.sac = AttribDict()
    
    sac = tr.stats.sac
    lat = sac.get('stla', -12345)
    lon = sac.get('stlo', -12345)
    
    return {
        "Network": tr.stats.network,
        "Station Code": tr.stats.station,
        "Station Name": sac.get('kstnm', 'Unknown').strip(),
        "Latitude": f"{lat:.6f}" if lat != -12345 else "N/A",
        "Longitude": f"{lon:.6f}" if lon != -12345 else "N/A",
        "Sampling Rate (Hz)": f"{tr.stats.sampling_rate:.1f}",
        "PGA (m/s²)": f"{pga:.5f}",
        "PGV (cm/s)": f"{pgv*100:.2f}",
        "PGD (cm)": f"{pgd*100:.2f}",
    }