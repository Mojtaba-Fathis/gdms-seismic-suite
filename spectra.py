# spectra.py

import numpy as np

def compute_response_spectrum(acc_g, dt, periods, damping=0.05):
    n_steps = len(acc_g)
    m = 1.0 
    p = -m * acc_g  
    
    psa = np.zeros(len(periods))
    psv = np.zeros(len(periods))
    sd = np.zeros(len(periods))

    # Pre-calculate forcing components to save operations in the loop
    p_curr = p[:-1]
    p_next = p[1:]

    for idx, T in enumerate(periods):
        if T <= 0:
            # At T=0, PSA equals the Peak Ground Acceleration (PGA)
            psa[idx] = np.abs(acc_g).max()
            sd[idx] = 0.0
            psv[idx] = 0.0
            continue
            
        wn = 2 * np.pi / T
        wd = wn * np.sqrt(1 - damping**2)
        beta = np.exp(-damping * wn * dt)
        k = m * (wn**2)
        
        # Recurrence Coefficients for Displacement (u) and Velocity (v)
        # Based on Nigam-Jennings exact solution for linear interpolation
        s_wd_dt = np.sin(wd * dt)
        c_wd_dt = np.cos(wd * dt)
        
        A = beta * ((damping / np.sqrt(1 - damping**2)) * s_wd_dt + c_wd_dt)
        B = beta * ((1 / wd) * s_wd_dt)
        C = (1/k) * ((2*damping)/(wn*dt) + beta * (((1 - 2*damping**2)/(wd*dt) - damping/np.sqrt(1-damping**2)) * s_wd_dt - (1 + 2*damping/(wn*dt)) * c_wd_dt))
        D = (1/k) * (1 - (2*damping)/(wn*dt) + beta * (((2*damping**2 - 1)/(wd*dt)) * s_wd_dt + (2*damping/(wn*dt)) * c_wd_dt))
        
        Ap = -beta * (wn / np.sqrt(1 - damping**2)) * s_wd_dt
        Bp = beta * (c_wd_dt - (damping / np.sqrt(1 - damping**2)) * s_wd_dt)
        Cp = (1/k) * (-1/dt + beta * ((wn/np.sqrt(1-damping**2) + damping/(dt*np.sqrt(1-damping**2))) * s_wd_dt + (1/dt) * c_wd_dt))
        Dp = (1/k) * (1/dt - beta * ((damping/(dt*np.sqrt(1-damping**2))) * s_wd_dt + (1/dt) * c_wd_dt))

        # Combined forcing vectors for speed
        force_u = C * p_curr + D * p_next
        force_v = Cp * p_curr + Dp * p_next
        
        # Sequential Time-Stepping
        u_i, v_i = 0.0, 0.0
        max_u = 0.0
        
        for i in range(n_steps - 1):
            u_next = A * u_i + B * v_i + force_u[i]
            v_next = Ap * u_i + Bp * v_i + force_v[i]
            
            u_i = u_next
            v_i = v_next
            
            if abs(u_i) > max_u:
                max_u = abs(u_i)

        # PSUDO CALCULATIONS: Ensure Sa and Sv follow Sd trends
        sd[idx] = max_u
        psv[idx] = max_u * wn      # Pseudo-velocity: Sv = Sd * ω
        psa[idx] = max_u * (wn**2) # Pseudo-acceleration: Sa = Sd * ω²
        
    return psa, psv, sd