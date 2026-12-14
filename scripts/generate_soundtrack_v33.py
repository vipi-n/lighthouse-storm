"""Synthesize synchronized 48 kHz stereo soundtrack for the fast-paced, zero-vibration
17.667s (1,060 frames @ 60 FPS) V3.3 edit of Lighthouse Storm."""
import math
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from generate_soundtrack import fft_bandpass, colored_noise, stereo_reverb, smoothstep_arr

SR = 48000
TOTAL_FRAMES = 1060
DUR = TOTAL_FRAMES / 60.0  # 17.6667s
N = int(round(SR * DUR))


def slowmo_duck_v33(t):
    """Subtle acoustic half-speed slow-motion depth across Scene 4 (8.67s..12.67s)."""
    d_in = smoothstep_arr(8.45, 8.95, t)
    d_out = smoothstep_arr(12.2, 13.3, t)
    return np.clip(d_in * (1.0 - d_out), 0.0, 1.0)


def main():
    rng = np.random.default_rng(4343)
    t = np.arange(N) / float(SR)
    sm = slowmo_duck_v33(t)

    # 1. Violent Ocean Swells + Rising Wave Roar + Post-Impact Drainage
    low_l = fft_bandpass(colored_noise(N, 1.8, rng), 35.0, 340.0, 2.0)
    low_r = fft_bandpass(colored_noise(N, 1.8, rng), 35.0, 340.0, 2.0)
    mid_l = fft_bandpass(colored_noise(N, 1.15, rng), 200.0, 1650.0, 1.8)
    mid_r = fft_bandpass(colored_noise(N, 1.15, rng), 200.0, 1650.0, 1.8)
    hi_l = fft_bandpass(colored_noise(N, 0.7, rng), 1800.0, 8200.0, 1.8)
    hi_r = fft_bandpass(colored_noise(N, 0.7, rng), 1800.0, 8200.0, 1.8)

    swell_l = 0.65 + 0.35 * np.sin(2 * np.pi * 0.24 * t + 0.4) * np.cos(2 * np.pi * 0.11 * t)
    swell_r = 0.65 + 0.35 * np.sin(2 * np.pi * 0.22 * t + 1.9) * np.cos(2 * np.pi * 0.09 * t + 0.8)

    mega_build = smoothstep_arr(3.5, 8.85, t)
    drain_rush = smoothstep_arr(12.4, 13.8, t) * (1.0 - 0.55 * smoothstep_arr(15.2, DUR, t))
    hi_mod = (1.0 - 0.42 * sm) + 0.85 * drain_rush
    low_mod = 0.85 + 1.35 * mega_build + 0.45 * sm

    oc_l = 0.34 * low_l * swell_l * low_mod + 0.22 * mid_l * (0.7 + 0.6 * swell_l + 0.65 * mega_build) + 0.11 * hi_l * swell_l * hi_mod
    oc_r = 0.34 * low_r * swell_r * low_mod + 0.22 * mid_r * (0.7 + 0.6 * swell_r + 0.65 * mega_build) + 0.11 * hi_r * swell_r * hi_mod

    # 2. Heavy Driving Rainfall
    rb_l = fft_bandpass(colored_noise(N, 0.65, rng), 950.0, 10500.0, 1.6)
    rb_r = fft_bandpass(colored_noise(N, 0.65, rng), 950.0, 10500.0, 1.6)
    imp_l = np.where(rng.random(N) < 0.018, rng.standard_normal(N), 0.0)
    imp_r = np.where(rng.random(N) < 0.018, rng.standard_normal(N), 0.0)
    pt_l = fft_bandpass(imp_l, 2200.0, 12000.0, 1.5) * 0.45
    pt_r = fft_bandpass(imp_r, 2200.0, 12000.0, 1.5) * 0.45
    g_l = 0.78 + 0.28 * np.sin(2 * np.pi * 0.32 * t + 0.2)
    g_r = 0.78 + 0.28 * np.sin(2 * np.pi * 0.32 * t + 1.1)
    rn_l = (0.145 * rb_l + 0.065 * pt_l) * g_l * (1.0 - 0.38 * sm)
    rn_r = (0.145 * rb_r + 0.065 * pt_r) * g_r * (1.0 - 0.38 * sm)

    # 3. Howling Coastal Winds
    wb_l = fft_bandpass(colored_noise(N, 1.3, rng), 140.0, 1400.0, 2.0)
    wb_r = fft_bandpass(colored_noise(N, 1.3, rng), 140.0, 1400.0, 2.0)
    hw_l = np.zeros(N); hw_r = np.zeros(N)
    for f0, fm, rate, ph, pl, pr in [
        (245.0, 58.0, 0.19, 0.2, 0.65, 0.35),
        (392.0, 92.0, 0.26, 1.7, 0.38, 0.62),
        (615.0, 145.0, 0.35, 3.1, 0.55, 0.45),
    ]:
        env = np.maximum(0.0, np.sin(2 * np.pi * rate * t + ph)) ** 2.2
        freq = (f0 + fm * np.sin(2 * np.pi * (rate * 0.65) * t + ph * 1.3)) * (1.0 - 0.30 * sm)
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        n_mod = fft_bandpass(rng.standard_normal(N), 4.0, 32.0, 2.0) * 1.8
        v = np.sin(phase + n_mod) * env * 0.055
        hw_l += v * pl; hw_r += v * pr
    w_env = 0.65 + 0.45 * np.sin(2 * np.pi * 0.16 * t + 0.8) ** 2
    wn_l = 0.16 * wb_l * w_env * (1.0 - 0.25 * sm) + hw_l
    wn_r = 0.16 * wb_r * w_env * (1.0 - 0.25 * sm) + hw_r

    # 4. Exact Re-Timed Frame-Synced Lightning Thunder Strikes!
    th_l = np.zeros(N); th_r = np.zeros(N)
    thunder_specs = [
        # (flash_sec, delay_s, amp, pan, dur_s)
        (1.45,  0.25, 0.95, -0.42, 3.6),  # Scene 1 bolt (F168 -> out 87)
        (5.03,  0.35, 0.52, +0.38, 2.6),  # Scene 2 sheet flash (F465 -> out 302)
        (7.70,  0.12, 1.25, -0.15, 3.4),  # Scene 3 wave-crest bolt (F786 -> out 462)
        (9.53,  0.08, 1.30, -0.28, 4.2),  # Scene 4 impact bolt (F1005 -> out 572)
        (15.95, 0.22, 1.15, -0.45, 3.2),  # Scene 5 finale wide bolt (F1618 -> out 957)
    ]
    for t_fl, delay, amp, pan, dur in thunder_specs:
        i0 = int((t_fl + delay) * SR)
        seg_n = min(N - i0, int(dur * SR))
        if seg_n <= 100:
            continue
        ts = np.arange(seg_n) / float(SR)
        crack = fft_bandpass(rng.standard_normal(seg_n), 450.0, 6800.0, 1.5) * np.exp(-ts / 0.075) * 0.88
        clap_env = np.exp(-ts / 0.85)
        for _ in range(6):
            tc = rng.uniform(0.05, min(1.8, dur * 0.6))
            wc = rng.uniform(0.05, 0.22)
            clap_env += rng.uniform(0.35, 0.9) * np.exp(-((ts - tc) / wc) ** 2)
        cl_l = fft_bandpass(colored_noise(seg_n, 1.4, rng), 75.0, 520.0, 1.8) * clap_env * np.exp(-ts / (dur * 0.45))
        cl_r = fft_bandpass(colored_noise(seg_n, 1.4, rng), 75.0, 520.0, 1.8) * clap_env * np.exp(-ts / (dur * 0.45))
        sub = fft_bandpass(colored_noise(seg_n, 2.0, rng), 24.0, 88.0, 2.2) * (1.0 - np.exp(-ts / 0.12)) * np.exp(-ts / (dur * 0.50)) * 1.45
        pl = math.sqrt(0.5 * (1.0 - pan)); pr = math.sqrt(0.5 * (1.0 + pan))
        th_l[i0:i0 + seg_n] += amp * (0.48 * crack * pl + 0.55 * cl_l * (0.7 + 0.3 * pl) + 0.65 * sub)
        th_r[i0:i0 + seg_n] += amp * (0.48 * crack * pr + 0.55 * cl_r * (0.7 + 0.3 * pr) + 0.65 * sub)

    # 5. Cataclysmic Wave Impact at EXACT t = 8.95s (F936 -> out_idx 537)!
    im_l = np.zeros(N); im_r = np.zeros(N)
    t_hit = 8.95
    wh_env = smoothstep_arr(7.9, 8.90, t) * (1.0 - smoothstep_arr(8.92, 9.08, t))
    im_l += fft_bandpass(colored_noise(N, 1.3, rng), 120.0, 1200.0, 2.0) * wh_env * 0.46
    im_r += fft_bandpass(colored_noise(N, 1.3, rng), 120.0, 1200.0, 2.0) * wh_env * 0.46

    i_hit = int(t_hit * SR)
    dur_hit = min(N - i_hit, int(5.5 * SR))
    ts = np.arange(dur_hit) / float(SR)
    f_drop = 62.0 * np.exp(-ts / 0.38) + 28.0
    ph_d = 2.0 * np.pi * np.cumsum(f_drop) / SR
    sub_boom = (np.sin(ph_d) + 0.35 * np.sin(2.0 * ph_d)) * (1.0 - np.exp(-ts / 0.015)) * np.exp(-ts / 1.75)

    slam_env = (1.0 - np.exp(-ts / 0.02)) * np.exp(-ts / 1.15)
    sl_l = fft_bandpass(colored_noise(dur_hit, 1.65, rng), 40.0, 480.0, 1.8) * slam_env
    sl_r = fft_bandpass(colored_noise(dur_hit, 1.65, rng), 40.0, 480.0, 1.8) * slam_env

    roar_env = (1.0 - np.exp(-ts / 0.16)) * np.exp(-np.maximum(0.0, ts - 2.3) / 1.8)
    roar_env *= (1.0 + 0.32 * np.exp(-((ts - 1.2) / 0.55) ** 2))
    rl_l = fft_bandpass(colored_noise(dur_hit, 1.5, rng), 55.0, 620.0, 1.6) * roar_env
    rl_r = fft_bandpass(colored_noise(dur_hit, 1.5, rng), 55.0, 620.0, 1.6) * roar_env

    sp_env = (1.0 - np.exp(-ts / 0.25)) * np.exp(-np.maximum(0.0, ts - 1.8) / 2.2)
    sp_l = fft_bandpass(colored_noise(dur_hit, 0.85, rng), 1100.0, 6800.0, 1.6) * sp_env
    sp_r = fft_bandpass(colored_noise(dur_hit, 0.85, rng), 1100.0, 6800.0, 1.6) * sp_env

    im_l[i_hit:i_hit + dur_hit] += 0.96 * sub_boom + 0.76 * sl_l + 0.60 * rl_l + 0.26 * sp_l
    im_r[i_hit:i_hit + dur_hit] += 0.96 * sub_boom + 0.76 * sl_r + 0.60 * rl_r + 0.26 * sp_r

    dr_env = smoothstep_arr(12.6, 13.8, t) * (1.0 - 0.75 * smoothstep_arr(15.4, DUR, t))
    im_l += fft_bandpass(colored_noise(N, 0.95, rng), 350.0, 4800.0, 1.6) * dr_env * 0.20
    im_r += fft_bandpass(colored_noise(N, 0.95, rng), 350.0, 4800.0, 1.6) * dr_env * 0.20

    # 6. Punchy Dark Orchestral Score synced to 17.67s 5-Act Arc
    def warm_ens(freq_hz, n_harm=7, bright=0.45):
        sl = np.zeros(N); sr_ = np.zeros(N)
        for idx, cents in enumerate((-7.0, -2.5, +2.5, +7.0)):
            f = freq_hz * (2.0 ** (cents / 1200.0))
            vib = 0.0022 * np.sin(2.0 * np.pi * (0.38 + 0.07 * idx) * t + idx * 1.1)
            ph = 2.0 * np.pi * np.cumsum(f * (1.0 + vib)) / SR
            v = sum((1.0 / (h ** (1.45 - 0.45 * bright))) * np.sin(h * ph + idx * 0.3 * h) for h in range(1, n_harm + 1))
            pan = 0.25 + 0.5 * (idx / 3.0)
            sl += v * math.cos(pan * math.pi * 0.5)
            sr_ += v * math.sin(pan * math.pi * 0.5)
        return sl / 4.0, sr_ / 4.0

    d1_l, d1_r = warm_ens(36.71, 5, 0.30)
    a1_l, a1_r = warm_ens(55.00, 6, 0.35)
    d2_l, d2_r = warm_ens(73.42, 8, 0.50)
    f2_l, f2_r = warm_ens(87.31, 7, 0.45)
    bb2_l, bb2_r = warm_ens(116.54, 8, 0.60)
    a2_l, a2_r = warm_ens(110.00, 7, 0.50)
    e3_l, e3_r = warm_ens(164.81, 6, 0.42)

    e_drone = smoothstep_arr(0.2, 2.4, t) * (1.0 - smoothstep_arr(DUR - 1.5, DUR, t))
    e_tens = smoothstep_arr(3.5, 8.75, t) * (1.0 - smoothstep_arr(8.85, 9.3, t))
    e_imp = smoothstep_arr(8.92, 9.3, t) * (1.0 - smoothstep_arr(12.2, 13.8, t))
    e_hero = smoothstep_arr(12.5, 14.0, t) * (1.0 - smoothstep_arr(DUR - 1.8, DUR, t))

    riser_env = smoothstep_arr(5.8, 8.85, t) * (1.0 - smoothstep_arr(8.88, 9.05, t))
    f_r = 110.0 * (2.0 ** (1.35 * smoothstep_arr(5.8, 8.88, t)))
    ph_r = 2.0 * np.pi * np.cumsum(f_r) / SR
    riser = (np.sin(ph_r) + 0.45 * np.sin(2.0 * ph_r) + 0.22 * np.sin(3.0 * ph_r)) * riser_env * 0.095

    pulse = np.zeros(N)
    for idx_b, tb in enumerate([6.2, 6.85, 7.42, 7.92, 8.35, 8.72]):
        ib = int(tb * SR)
        bn = min(N - ib, int(0.40 * SR))
        if bn > 10:
            tsb = np.arange(bn) / float(SR)
            pulse[ib:ib + bn] += (0.22 + 0.05 * idx_b) * np.sin(2.0 * np.pi * (46.0 * np.exp(-tsb / 0.15) + 28.0) * tsb) * np.exp(-tsb / 0.13)

    sc_l = (0.16 * d1_l * (e_drone * 0.65 + e_tens * 0.8 + e_imp * 1.15 + e_hero * 0.8)
            + 0.12 * a1_l * (e_drone * 0.5 + e_imp * 0.9 + e_hero * 0.85)
            + 0.10 * d2_l * (e_tens * 0.85 + e_imp * 0.95)
            + 0.075 * f2_l * (e_tens * 0.65 + e_imp * 0.80)
            + 0.085 * bb2_l * e_tens + 0.075 * a2_l * e_hero + 0.065 * e3_l * e_hero + riser * 0.85 + pulse)
    sc_r = (0.16 * d1_r * (e_drone * 0.65 + e_tens * 0.8 + e_imp * 1.15 + e_hero * 0.8)
            + 0.12 * a1_r * (e_drone * 0.5 + e_imp * 0.9 + e_hero * 0.85)
            + 0.10 * d2_r * (e_tens * 0.85 + e_imp * 0.95)
            + 0.075 * f2_r * (e_tens * 0.65 + e_imp * 0.80)
            + 0.085 * bb2_r * e_tens + 0.075 * a2_r * e_hero + 0.065 * e3_r * e_hero + riser * 0.85 + pulse)

    sc_l = fft_bandpass(sc_l, 26.0, 2600.0, 1.8)
    sc_r = fft_bandpass(sc_r, 26.0, 2600.0, 1.8)
    sc_l, sc_r = stereo_reverb(sc_l, sc_r, decay=0.80, wet=0.36)

    left = oc_l + rn_l + wn_l + th_l + im_l + sc_l
    right = oc_r + rn_r + wn_r + th_r + im_r + sc_r

    # Master fade-in/out + soft-knee limiter + -1.0 dBFS peak normalize
    env_m = smoothstep_arr(0.0, 0.25, t) * (1.0 - smoothstep_arr(DUR - 0.95, DUR, t))
    left = fft_bandpass(left * env_m, 22.0, 20000.0, 2.0)
    right = fft_bandpass(right * env_m, 22.0, 20000.0, 2.0)
    rms = math.sqrt(0.5 * (float(np.mean(left ** 2)) + float(np.mean(right ** 2))))
    drive = 0.22 / max(rms, 1e-6)
    left = np.tanh(left * drive * 0.88) / np.tanh(0.88)
    right = np.tanh(right * drive * 0.88) / np.tanh(0.88)
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    gain = 0.891 / peak
    left = np.clip(left * gain, -1.0, 1.0)
    right = np.clip(right * gain, -1.0, 1.0)

    stereo = np.empty((N, 2), dtype=np.int16)
    stereo[:, 0] = np.round(left * 32767.0).astype(np.int16)
    stereo[:, 1] = np.round(right * 32767.0).astype(np.int16)

    out_wav = os.path.join(config.AUDIO_DIR, "Lighthouse_Storm_Soundtrack_v33.wav")
    with wave.open(out_wav, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())
    rms_db = 20.0 * math.log10(math.sqrt(0.5 * (float(np.mean(left ** 2)) + float(np.mean(right ** 2)))) + 1e-9)
    print(f"SUCCESS: Wrote {out_wav} ({DUR:.3f}s, {SR}Hz stereo, RMS={rms_db:.1f} dBFS, Peak=-1.0 dBFS)")


if __name__ == "__main__":
    main()
