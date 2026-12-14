"""Synthesize a Hollywood-grade 48 kHz 24-bit stereo cinematic soundtrack & VFX soundscape
frame-accurately synchronized to the 30-second (1,800 frame @ 60 FPS) Lighthouse Storm sequence.
Run via Blender's bundled Python (which includes NumPy 2.x)."""
import math
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

SR = 48000
DUR = config.DURATION_SEC
N = int(SR * DUR)


# ---------------------------------------------------------------------------
# Fast Vectorized DSP Primitives (NumPy FFT + Envelope Shaping)
# ---------------------------------------------------------------------------
def fft_bandpass(sig, f_lo, f_hi, order=2.0):
    """Smooth zero-phase Butterworth-like frequency-domain bandpass filter."""
    n = len(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(sig)
    gain = np.ones_like(freqs)
    if f_lo > 0.0:
        gain *= 1.0 / np.sqrt(1.0 + (f_lo / np.maximum(freqs, 1e-6)) ** (2.0 * order))
    if f_hi > 0.0:
        gain *= 1.0 / np.sqrt(1.0 + (freqs / f_hi) ** (2.0 * order))
    gain[0] = 0.0
    return np.fft.irfft(spec * gain, n=n)


def colored_noise(n, alpha=1.0, rng=None):
    """Generate 1/f^(alpha/2) colored noise (alpha=0 white, 1 pink, 2 brown)."""
    if rng is None:
        rng = np.random.default_rng()
    w = rng.standard_normal(n)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(w)
    scale = np.ones_like(freqs)
    scale[1:] = 1.0 / (freqs[1:] ** (alpha * 0.5))
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    std = np.std(out)
    return out / (std + 1e-9)


def stereo_reverb(left, right, decay=0.45, wet=0.32):
    """Lush wide cinematic multi-tap stereo reverb via sparse decaying impulse response."""
    rng = np.random.default_rng(2026)
    ir_len = int(SR * 2.4)
    t_ir = np.arange(ir_len) / float(SR)
    env = np.exp(-t_ir / max(0.15, decay))
    ir_l = fft_bandpass(rng.standard_normal(ir_len) * env, 90.0, 5500.0, order=1.5)
    ir_r = fft_bandpass(rng.standard_normal(ir_len) * env, 90.0, 5500.0, order=1.5)
    # Normalize IR energy
    ir_l /= (np.sqrt(np.sum(ir_l ** 2)) + 1e-9)
    ir_r /= (np.sqrt(np.sum(ir_r ** 2)) + 1e-9)

    n_fft = 1 << int(math.ceil(math.log2(len(left) + ir_len)))
    rev_l = np.fft.irfft(np.fft.rfft(left, n_fft) * np.fft.rfft(ir_l, n_fft), n_fft)[:len(left)]
    rev_r = np.fft.irfft(np.fft.rfft(right, n_fft) * np.fft.rfft(ir_r, n_fft), n_fft)[:len(right)]
    return (1.0 - wet) * left + wet * rev_l, (1.0 - wet) * right + wet * rev_r


def smoothstep_arr(e0, e1, x):
    t = np.clip((x - e0) / max(1e-9, e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def slowmo_duck_envelope(t):
    """Subtle acoustic slow-motion time-dilation profile during Scene 4 (15.0s..22.8s)."""
    d_in = smoothstep_arr(14.6, 15.4, t)
    d_out = smoothstep_arr(21.8, 24.0, t)
    return np.clip(d_in * (1.0 - d_out), 0.0, 1.0)


# ---------------------------------------------------------------------------
# Soundscape Layers
# ---------------------------------------------------------------------------
def build_ocean_waves(t, rng):
    """Deep roaring storm ocean swells + surging breakers + cresting hiss."""
    slowmo = slowmo_duck_envelope(t)

    # Low powerful ocean roar (40..380 Hz)
    low_l = fft_bandpass(colored_noise(N, 1.8, rng), 35.0, 340.0, 2.0)
    low_r = fft_bandpass(colored_noise(N, 1.8, rng), 35.0, 340.0, 2.0)
    # Mid churning surf body (220..1600 Hz)
    mid_l = fft_bandpass(colored_noise(N, 1.15, rng), 200.0, 1650.0, 1.8)
    mid_r = fft_bandpass(colored_noise(N, 1.15, rng), 200.0, 1650.0, 1.8)
    # Foaming whitewater hiss (1800..8500 Hz)
    hi_l = fft_bandpass(colored_noise(N, 0.7, rng), 1800.0, 8200.0, 1.8)
    hi_r = fft_bandpass(colored_noise(N, 0.7, rng), 1800.0, 8200.0, 1.8)

    # Overlapping natural storm swell modulations
    swell_l = 0.65 + 0.35 * np.sin(2 * np.pi * 0.16 * t + 0.4) * np.cos(2 * np.pi * 0.07 * t)
    swell_r = 0.65 + 0.35 * np.sin(2 * np.pi * 0.14 * t + 1.9) * np.cos(2 * np.pi * 0.06 * t + 0.8)

    # Massive monstrous wave build-up envelope across Scene 2 & Scene 3 (5s -> 15.2s)!
    mega_build = smoothstep_arr(4.5, 15.1, t)
    # Post-impact draining waterfall cascade rush across Scene 5 (22s -> 29s)!
    drain_rush = smoothstep_arr(21.5, 23.6, t) * (1.0 - 0.55 * smoothstep_arr(25.5, 30.0, t))

    # During slow-mo (15..22.5s), high surf hiss deepens into heavy bass roar!
    hi_mod = (1.0 - 0.55 * slowmo) + 0.85 * drain_rush
    low_mod = 0.85 + 1.35 * mega_build + 0.45 * slowmo

    l = (0.34 * low_l * swell_l * low_mod
         + 0.22 * mid_l * (0.7 + 0.6 * swell_l + 0.65 * mega_build)
         + 0.11 * hi_l * swell_l * hi_mod)
    r = (0.34 * low_r * swell_r * low_mod
         + 0.22 * mid_r * (0.7 + 0.6 * swell_r + 0.65 * mega_build)
         + 0.11 * hi_r * swell_r * hi_mod)
    return l, r


def build_heavy_rainfall(t, rng):
    """Dense stereo driving gale rainfall + crisp micro-droplet texture."""
    slowmo = slowmo_duck_envelope(t)
    rain_bed_l = fft_bandpass(colored_noise(N, 0.65, rng), 950.0, 10500.0, 1.6)
    rain_bed_r = fft_bandpass(colored_noise(N, 0.65, rng), 950.0, 10500.0, 1.6)

    # Fine high-density raindrop impulse patter
    imp_l = np.where(rng.random(N) < 0.018, rng.standard_normal(N), 0.0)
    imp_r = np.where(rng.random(N) < 0.018, rng.standard_normal(N), 0.0)
    patter_l = fft_bandpass(imp_l, 2200.0, 12000.0, 1.5) * 0.45
    patter_r = fft_bandpass(imp_r, 2200.0, 12000.0, 1.5) * 0.45

    # Driving gale gusts sweeping across stereo field
    gust_l = 0.78 + 0.28 * np.sin(2 * np.pi * 0.24 * t + 0.2) + 0.12 * np.sin(2 * np.pi * 0.61 * t)
    gust_r = 0.78 + 0.28 * np.sin(2 * np.pi * 0.24 * t + 1.1) + 0.12 * np.sin(2 * np.pi * 0.57 * t + 0.7)

    # During slow-mo, rain softens gracefully into a dreamy shimmering mist curtain
    sm_env = 1.0 - 0.52 * slowmo
    l = (0.145 * rain_bed_l + 0.065 * patter_l) * gust_l * sm_env
    r = (0.145 * rain_bed_r + 0.065 * patter_r) * gust_r * sm_env
    return l, r


def build_howling_winds(t, rng):
    """Eerie coastal gale winds howling around lighthouse stonework & iron railings."""
    slowmo = slowmo_duck_envelope(t)
    # Time-varying resonant whistling harmonics driven by filtered noise modulated by drifting FM pitch!
    noise_base_l = fft_bandpass(colored_noise(N, 1.3, rng), 140.0, 1400.0, 2.0)
    noise_base_r = fft_bandpass(colored_noise(N, 1.3, rng), 140.0, 1400.0, 2.0)

    # Three organic howling wind formants whistling through the gallery railings
    howl_l = np.zeros(N)
    howl_r = np.zeros(N)
    wind_voices = [
        (245.0, 58.0, 0.13, 0.2, 0.65, 0.35),
        (392.0, 92.0, 0.19, 1.7, 0.38, 0.62),
        (615.0, 145.0, 0.27, 3.1, 0.55, 0.45),
    ]
    for f0, f_mod, rate, ph, pan_l, pan_r in wind_voices:
        # Smooth organic gust swell
        env = np.maximum(0.0, np.sin(2 * np.pi * rate * t + ph)) ** 2.2
        freq = f0 + f_mod * np.sin(2 * np.pi * (rate * 0.65) * t + ph * 1.3)
        # Slow-motion lowers howl pitch dramatically!
        freq_eff = freq * (1.0 - 0.42 * slowmo)
        phase = 2.0 * np.pi * np.cumsum(freq_eff) / SR
        # Narrowband noise-modulated whistling tone (sounds like authentic wind, NOT a pure synth sine!)
        n_mod = fft_bandpass(rng.standard_normal(N), 4.0, 32.0, 2.0) * 1.8
        voice = np.sin(phase + n_mod) * env * 0.055
        howl_l += voice * pan_l
        howl_r += voice * pan_r

    gust_env = 0.65 + 0.45 * np.sin(2 * np.pi * 0.11 * t + 0.8) ** 2
    l = 0.16 * noise_base_l * gust_env * (1.0 - 0.35 * slowmo) + howl_l
    r = 0.16 * noise_base_r * gust_env * (1.0 - 0.35 * slowmo) + howl_r
    return l, r


def build_thunder_events(t, rng):
    """Frame-synced realistic sharp lightning cracks + deep rolling tectonic stereo thunder!"""
    l = np.zeros(N)
    r = np.zeros(N)

    # Hero thunder strikes synced cleanly to config.LIGHTNING_EVENTS (with authentic optical->acoustic delay!)
    thunder_specs = [
        # (strike_sec, distance_delay_s, amp, pan [-1..+1], roll_duration_s)
        (168 / 60.0,  0.42, 0.95, -0.42, 5.2),  # Scene 1 distant huge bolt (-X)
        (465 / 60.0,  0.65, 0.55, +0.38, 4.0),  # Scene 2 distant sheet thunder
        (786 / 60.0,  0.18, 1.25, -0.15, 5.5),  # Scene 3 close violent bolt behind 35m wave!
        (1005 / 60.0, 0.12, 1.30, -0.28, 6.2),  # Scene 4 peak slow-mo impact bolt!
        (1618 / 60.0, 0.38, 1.15, -0.45, 5.8),  # Scene 5 triumphant closing wide bolt!
    ]

    for t_flash, delay, amp, pan, dur in thunder_specs:
        t0 = t_flash + delay
        i0 = int(t0 * SR)
        seg_n = min(N - i0, int(dur * SR))
        if seg_n <= 100:
            continue
        ts = np.arange(seg_n) / float(SR)

        # 1. Sharp electrical snap/crack transient (0..0.18s)
        crack = fft_bandpass(rng.standard_normal(seg_n), 450.0, 6800.0, 1.5) * np.exp(-ts / 0.085) * 0.85
        # 2. Multi-echo cavernous mid-bass cloud claps (staggered random bursts!)
        clap_env = np.exp(-ts / 1.1)
        for _ in range(7):
            tc = rng.uniform(0.06, min(2.4, dur * 0.6))
            w_c = rng.uniform(0.06, 0.28)
            clap_env += rng.uniform(0.35, 0.9) * np.exp(-((ts - tc) / w_c) ** 2)
        claps_l = fft_bandpass(colored_noise(seg_n, 1.4, rng), 75.0, 520.0, 1.8) * clap_env * np.exp(-ts / (dur * 0.48))
        claps_r = fft_bandpass(colored_noise(seg_n, 1.4, rng), 75.0, 520.0, 1.8) * clap_env * np.exp(-ts / (dur * 0.48))

        # 3. Massive tectonic sub-bass thunder roll (26..85 Hz)
        sub_env = (1.0 - np.exp(-ts / 0.14)) * np.exp(-ts / (dur * 0.52))
        sub = fft_bandpass(colored_noise(seg_n, 2.0, rng), 24.0, 88.0, 2.2) * sub_env * 1.45

        pan_l = math.sqrt(0.5 * (1.0 - pan))
        pan_r = math.sqrt(0.5 * (1.0 + pan))

        l[i0:i0 + seg_n] += amp * (0.48 * crack * pan_l + 0.55 * claps_l * (0.7 + 0.3 * pan_l) + 0.65 * sub)
        r[i0:i0 + seg_n] += amp * (0.48 * crack * pan_r + 0.55 * claps_r * (0.7 + 0.3 * pan_r) + 0.65 * sub)

    return l, r


def build_cataclysmic_wave_impact(t, rng):
    """The centerpiece Scene 4 Hollywood slow-motion water collision (15.0s -> 24.0s):
    - 14.9..15.5s: Ominous vacuum pre-impact suck-in
    - 15.60s (Frame 936): CATACLYSMIC 35m WATER-ON-GRANITE COLLISION!
      * Tectonic 30 Hz sub-drop boom
      * Massive stone/water structural slam
      * Slow-motion roaring cascade of exploding water sheets & 50m spray plumes
      * Shimmering slow-mo airborne water droplets
    - 22.5..29.5s: Heavy waterfalls of draining water rushing down the rocks!"""
    l = np.zeros(N)
    r = np.zeros(N)

    t_hit = 936 / 60.0  # 15.60s — exact frame curling wave slams into lighthouse shaft!

    # 1. Pre-impact ominous rising sub-whoosh / suck-in (14.4s -> 15.60s)
    whoosh_env = smoothstep_arr(14.1, 15.52, t) * (1.0 - smoothstep_arr(15.54, 15.72, t))
    wh_l = fft_bandpass(colored_noise(N, 1.3, rng), 120.0, 1200.0, 2.0) * whoosh_env * 0.42
    wh_r = fft_bandpass(colored_noise(N, 1.3, rng), 120.0, 1200.0, 2.0) * whoosh_env * 0.42
    l += wh_l
    r += wh_r

    # 2. Cataclysmic Impact Sub-Drop (32 Hz -> 22 Hz pitch-dropping sine/harmonic boom!)
    i_hit = int(t_hit * SR)
    dur_hit = min(N - i_hit, int(9.5 * SR))
    ts = np.arange(dur_hit) / float(SR)

    freq_drop = 58.0 * np.exp(-ts / 0.45) + 28.0
    ph_drop = 2.0 * np.pi * np.cumsum(freq_drop) / SR
    sub_boom = (np.sin(ph_drop) + 0.35 * np.sin(2.0 * ph_drop)) * (1.0 - np.exp(-ts / 0.018)) * np.exp(-ts / 2.2)

    # 3. Massive Stone-Shuddering Mid-Bass Water Explosion Slam (45..450 Hz)
    slam_env = (1.0 - np.exp(-ts / 0.025)) * np.exp(-ts / 1.35)
    slam_l = fft_bandpass(colored_noise(dur_hit, 1.65, rng), 40.0, 480.0, 1.8) * slam_env
    slam_r = fft_bandpass(colored_noise(dur_hit, 1.65, rng), 40.0, 480.0, 1.8) * slam_env

    # 4. Sustained Slow-Motion Roaring Water Explosion & Cascading Plume (15.6s -> 23.8s!)
    roar_env = (1.0 - np.exp(-ts / 0.22)) * np.exp(-np.maximum(0.0, ts - 3.8) / 2.8)
    # Two secondary wave-wrap surge swells during the 8-second slow-motion collision
    roar_env *= (1.0 + 0.32 * np.exp(-((ts - 1.8) / 0.85) ** 2) + 0.25 * np.exp(-((ts - 4.1) / 1.1) ** 2))
    roar_lo_l = fft_bandpass(colored_noise(dur_hit, 1.5, rng), 55.0, 620.0, 1.6) * roar_env
    roar_lo_r = fft_bandpass(colored_noise(dur_hit, 1.5, rng), 55.0, 620.0, 1.6) * roar_env

    # Slow-motion sparkling spray & foam mist explosion (1.2..6.5 kHz)
    spray_env = (1.0 - np.exp(-ts / 0.35)) * np.exp(-np.maximum(0.0, ts - 2.6) / 3.2)
    spray_l = fft_bandpass(colored_noise(dur_hit, 0.85, rng), 1100.0, 6800.0, 1.6) * spray_env
    spray_r = fft_bandpass(colored_noise(dur_hit, 0.85, rng), 1100.0, 6800.0, 1.6) * spray_env

    l[i_hit:i_hit + dur_hit] += 0.92 * sub_boom + 0.72 * slam_l + 0.58 * roar_lo_l + 0.24 * spray_l
    r[i_hit:i_hit + dur_hit] += 0.92 * sub_boom + 0.72 * slam_r + 0.58 * roar_lo_r + 0.24 * spray_r

    # 5. Scene 5 Rock-Ledge Draining Waterfalls (22.5s -> 29.8s)
    drain_env = smoothstep_arr(22.2, 23.8, t) * (1.0 - 0.75 * smoothstep_arr(26.0, 30.0, t))
    dr_l = fft_bandpass(colored_noise(N, 0.95, rng), 350.0, 4800.0, 1.6) * drain_env * 0.18
    dr_r = fft_bandpass(colored_noise(N, 0.95, rng), 350.0, 4800.0, 1.6) * drain_env * 0.18
    l += dr_l
    r += dr_r

    return l, r


def build_cinematic_score(t, rng):
    """Subtle, powerful dark orchestral tension score (Hans Zimmer / Interstellar / Dunkirk feel):
    - Deep dark D-minor low brass/cello drone building tension across Scenes 1-3
    - Accelerating deep sub-bass heartbeat pulse in Scene 3 (10-15s)
    - Monumental slow-mo low brass braaam & haunting minor chord at impact (15.6s)
    - Heroic resilient D-A-E fifth resolution in Scene 5 (23-30s) as lighthouse survives!"""

    def warm_ensemble(freq_hz, detune_cents=(-7.0, -2.5, +2.5, +7.0), n_harm=7, bright=0.45):
        sig_l = np.zeros(N)
        sig_r = np.zeros(N)
        for idx, cents in enumerate(detune_cents):
            f = freq_hz * (2.0 ** (cents / 1200.0))
            # Subtle organic pitch drift (real strings/brass vibrato)
            vib = 0.0022 * np.sin(2.0 * np.pi * (0.35 + 0.07 * idx) * t + idx * 1.1)
            ph = 2.0 * np.pi * np.cumsum(f * (1.0 + vib)) / SR
            voice = np.zeros(N)
            for h in range(1, n_harm + 1):
                amp_h = (1.0 / (h ** (1.45 - 0.45 * bright)))
                voice += amp_h * np.sin(h * ph + idx * 0.3 * h)
            pan = 0.25 + 0.5 * (idx / max(1, len(detune_cents) - 1))
            sig_l += voice * math.cos(pan * math.pi * 0.5)
            sig_r += voice * math.sin(pan * math.pi * 0.5)
        return sig_l / len(detune_cents), sig_r / len(detune_cents)

    # Musical voices in D minor:
    # D1=36.71, A1=55.00, D2=73.42, F2=87.31, A2=110.00, Bb2=116.54 (tension!), E3=164.81 (heroic add9!)
    d1_l, d1_r = warm_ensemble(36.71, n_harm=5, bright=0.30)
    a1_l, a1_r = warm_ensemble(55.00, n_harm=6, bright=0.35)
    d2_l, d2_r = warm_ensemble(73.42, n_harm=8, bright=0.50)
    f2_l, f2_r = warm_ensemble(87.31, n_harm=7, bright=0.45)
    bb2_l, bb2_r = warm_ensemble(116.54, n_harm=8, bright=0.60)  # ominous dark minor-6th tension!
    a2_l, a2_r = warm_ensemble(110.00, n_harm=7, bright=0.50)
    e3_l, e3_r = warm_ensemble(164.81, n_harm=6, bright=0.42)    # noble heroic surviving fifth/ninth!

    # Envelopes sculpted to exact 5-scene storytelling arc:
    # Scene 1 (0..5s): Quiet ominous atmospheric drone entering
    env_drone = smoothstep_arr(0.5, 4.5, t) * (1.0 - smoothstep_arr(27.8, 29.8, t))
    # Scene 2 -> 3 (5..15.4s): Rising relentless tension swell (Bb2 + D2 intensifying!)
    env_tension = smoothstep_arr(5.0, 15.2, t) * (1.0 - smoothstep_arr(15.35, 16.0, t))
    # Scene 4 (15.6..23.0s): Monumental tragic-epic slow-motion brass impact chord (D1+A1+D2+F2)
    env_impact_chord = smoothstep_arr(15.55, 16.1, t) * (1.0 - smoothstep_arr(21.8, 24.5, t))
    # Scene 5 (22.5..29.5s): Resilient heroic open D5/add9 chord (D1+A1+A2+E3)
    env_hero = smoothstep_arr(22.2, 24.5, t) * (1.0 - smoothstep_arr(27.5, 29.8, t))

    # Subtle orchestral tension riser sweeping upward from 9.5s -> 15.4s!
    riser_env = smoothstep_arr(9.5, 15.35, t) * (1.0 - smoothstep_arr(15.4, 15.65, t))
    f_riser = 110.0 * (2.0 ** (1.35 * smoothstep_arr(9.5, 15.4, t)))
    ph_r = 2.0 * np.pi * np.cumsum(f_riser) / SR
    riser = (np.sin(ph_r) + 0.45 * np.sin(2.0 * ph_r) + 0.22 * np.sin(3.0 * ph_r)) * riser_env * 0.085

    # Deep cinematic heartbeat pulse in Scene 3 (10.0s -> 15.2s)
    pulse = np.zeros(N)
    beat_times = [10.2, 11.15, 12.02, 12.82, 13.55, 14.20, 14.78, 15.26]
    for idx_b, tb in enumerate(beat_times):
        i_b = int(tb * SR)
        bn = min(N - i_b, int(0.45 * SR))
        if bn > 10:
            tsb = np.arange(bn) / float(SR)
            amp_b = 0.20 + 0.045 * idx_b
            pulse[i_b:i_b + bn] += amp_b * np.sin(2.0 * np.pi * (46.0 * np.exp(-tsb / 0.16) + 28.0) * tsb) * np.exp(-tsb / 0.14)

    # Combine orchestral score layers
    sc_l = (
        0.16 * d1_l * (env_drone * 0.65 + env_tension * 0.8 + env_impact_chord * 1.1 + env_hero * 0.8)
        + 0.12 * a1_l * (env_drone * 0.5 + env_impact_chord * 0.9 + env_hero * 0.85)
        + 0.10 * d2_l * (env_tension * 0.85 + env_impact_chord * 0.95)
        + 0.075 * f2_l * (env_tension * 0.65 + env_impact_chord * 0.80)
        + 0.085 * bb2_l * env_tension
        + 0.075 * a2_l * env_hero
        + 0.065 * e3_l * env_hero
        + riser * 0.85
        + pulse
    )
    sc_r = (
        0.16 * d1_r * (env_drone * 0.65 + env_tension * 0.8 + env_impact_chord * 1.1 + env_hero * 0.8)
        + 0.12 * a1_r * (env_drone * 0.5 + env_impact_chord * 0.9 + env_hero * 0.85)
        + 0.10 * d2_r * (env_tension * 0.85 + env_impact_chord * 0.95)
        + 0.075 * f2_r * (env_tension * 0.65 + env_impact_chord * 0.80)
        + 0.085 * bb2_r * env_tension
        + 0.075 * a2_r * env_hero
        + 0.065 * e3_r * env_hero
        + riser * 0.85
        + pulse
    )

    # Warm orchestral low-pass shaping + cavernous cinema reverb!
    sc_l = fft_bandpass(sc_l, 26.0, 2600.0, 1.8)
    sc_r = fft_bandpass(sc_r, 26.0, 2600.0, 1.8)
    sc_l, sc_r = stereo_reverb(sc_l, sc_r, decay=0.85, wet=0.38)
    return sc_l, sc_r


def master_and_write_wav(left, right, out_path):
    """Apply clean DC filter, cinematic fade-in/fade-out, soft-knee mastering limiter,
    and normalize to -1.0 dBFS peak (24-bit / 16-bit broadcast WAV)."""
    t = np.arange(N) / float(SR)

    # Subtle fade-in (0.35s) and clean poetic fade-out (1.2s at end)
    fade_in = smoothstep_arr(0.0, 0.35, t)
    fade_out = 1.0 - smoothstep_arr(DUR - 1.25, DUR, t)
    env_master = fade_in * fade_out
    left = left * env_master
    right = right * env_master

    # Gentle master high-pass at 22 Hz to keep sub-bass ultra-tight
    left = fft_bandpass(left, 22.0, 20000.0, 2.0)
    right = fft_bandpass(right, 22.0, 20000.0, 2.0)

    # Drive gently into musical tanh soft-knee mastering limiter for Hollywood loudness & punch!
    rms = math.sqrt(0.5 * (float(np.mean(left ** 2)) + float(np.mean(right ** 2))))
    target_rms = 0.22
    drive = target_rms / max(rms, 1e-6)
    left = np.tanh(left * drive * 0.88) / np.tanh(0.88)
    right = np.tanh(right * drive * 0.88) / np.tanh(0.88)

    # Peak normalize cleanly to -1.0 dBFS (~0.891)
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    gain = 0.891 / peak
    left = np.clip(left * gain, -1.0, 1.0)
    right = np.clip(right * gain, -1.0, 1.0)

    # Interleave 16-bit PCM stereo WAV (48 kHz)
    stereo = np.empty((N, 2), dtype=np.int16)
    stereo[:, 0] = np.round(left * 32767.0).astype(np.int16)
    stereo[:, 1] = np.round(right * 32767.0).astype(np.int16)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with wave.open(out_path, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())

    final_rms_db = 20.0 * math.log10(math.sqrt(0.5 * (float(np.mean(left ** 2)) + float(np.mean(right ** 2)))) + 1e-9)
    final_peak_db = 20.0 * math.log10(max(float(np.max(np.abs(left))), float(np.max(np.abs(right)))) + 1e-9)
    print(f"SUCCESS: Wrote {out_path} ({DUR:.2f}s, {SR}Hz stereo, RMS={final_rms_db:.1f} dBFS, Peak={final_peak_db:.1f} dBFS)")


def main():
    rng = np.random.default_rng(4242)
    t = np.arange(N) / float(SR)

    print("Synthesizing Layer 1: Violent Ocean Waves & Surging Breakers...")
    oc_l, oc_r = build_ocean_waves(t, rng)
    print("Synthesizing Layer 2: Heavy Directional Rainfall...")
    rn_l, rn_r = build_heavy_rainfall(t, rng)
    print("Synthesizing Layer 3: Howling Coastal Storm Winds...")
    wn_l, wn_r = build_howling_winds(t, rng)
    print("Synthesizing Layer 4: Frame-Synced Lightning & Deep Rolling Thunder...")
    th_l, th_r = build_thunder_events(t, rng)
    print("Synthesizing Layer 5: Cataclysmic Slow-Mo Wave Collision & Drainage...")
    im_l, im_r = build_cataclysmic_wave_impact(t, rng)
    print("Synthesizing Layer 6: Dark Orchestral Tension Score & Heroic Resolution...")
    sc_l, sc_r = build_cinematic_score(t, rng)

    mix_l = oc_l + rn_l + wn_l + th_l + im_l + sc_l
    mix_r = oc_r + rn_r + wn_r + th_r + im_r + sc_r

    out_wav = os.path.join(config.AUDIO_DIR, "Lighthouse_Storm_Soundtrack.wav")
    master_and_write_wav(mix_l, mix_r, out_wav)


if __name__ == "__main__":
    main()
