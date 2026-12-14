"""Shared configuration, physical timeline, and utilities for Lighthouse Storm VFX."""
import math
import os

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELIVERABLE_DIR = os.path.join(PROJECT_DIR, "output")

SCRIPTS_DIR = os.path.join(PROJECT_DIR, "scripts")
FRAMES_DIR = os.path.join(PROJECT_DIR, "frames")
TEST_RENDERS_DIR = os.path.join(PROJECT_DIR, "test_renders")
CACHE_DIR = os.path.join(PROJECT_DIR, "cache")
AUDIO_DIR = os.path.join(PROJECT_DIR, "audio")
CHECKPOINTS_DIR = os.path.join(PROJECT_DIR, "checkpoints")

BLEND_MAIN = os.path.join(PROJECT_DIR, "Lighthouse_Storm.blend")
FINAL_MP4 = os.path.join(DELIVERABLE_DIR, "Lighthouse_Storm_Final.mp4")
HERO_THUMBNAIL = os.path.join(DELIVERABLE_DIR, "Lighthouse_Storm_4K.png")

FPS = 60
DURATION_SEC = 30.0
FRAME_START = 1
FRAME_END = 1800

RES_X = 1920
RES_Y = 1080
THUMB_X = 3840
THUMB_Y = 2160

# Physical wave & timing parameters
WAVE_SPEED = 18.5        # m/s (realistic deep-water celerity for ~220m rogue wave)
WAVE_MAX_HEIGHT = 35.5   # meters crest height above mean sea level
IMPACT_PHYS_TIME = 14.68 # physical seconds when curling wave lip slams the lighthouse
IMPACT_Y = -24.0         # wave body Y at impact (with +14.5m forward curl -> lip at -9.5m!)

# Scene boundaries (inclusive frames, 60 FPS)
SCENES = {
    "Scene1_WideAerial":    (1, 300),
    "Scene2_LowOcean":      (301, 600),
    "Scene3_WaveOrbit":     (601, 900),
    "Scene4_SlowMoImpact":  (901, 1380),
    "Scene5_WidePullback":  (1381, 1800),
}

# Lightning events: (peak_frame, half_width_frames, intensity, bolt_xy_pos, bolt_height, is_hero_bolt)
LIGHTNING_EVENTS = [
    # Scene 1: Distant dramatic bolt illuminating entire storm
    (168, 12, 1.0,  (-135.0, -310.0), 195.0, True),
    (184, 7,  0.65, (-135.0, -310.0), 195.0, True),  # double restrike flicker
    # Scene 2: Subtle distant cloud sheet flash in upper thunderheads
    (465, 10, 0.55, (140.0,  -340.0), 210.0, False),
    # Scene 3: Iconic bright lightning directly behind the 35m translucent curling crest!
    (786, 11, 1.25, (-28.0,  -165.0), 165.0, True),
    (803, 9,  0.90, (-28.0,  -165.0), 165.0, True),
    # Scene 4: Explosive slow-mo lightning rim-lighting airborne droplets & spray plumes
    (1005, 18, 1.35, (-95.0, -140.0), 175.0, True),
    (1038, 14, 0.85, (-95.0, -140.0), 175.0, True),
    # Scene 5: Spectacular closing wide lightning bolt illuminating the triumphant lighthouse
    (1618, 13, 1.20, (-150.0, -295.0), 210.0, True),
    (1637, 8,  0.80, (-150.0, -295.0), 210.0, True),
]


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def time_scale_at_video_sec(t_vid: float) -> float:
    """Smooth time-dilation factor: 1.0 normal, ramping down to 0.22 during Scene 4 slow-mo."""
    s_down = _smoothstep(14.0, 15.1, t_vid)
    s_up = _smoothstep(21.6, 24.2, t_vid)
    # 1.0 -> 0.22 -> 0.95
    scale = 1.0 - 0.78 * s_down + 0.73 * s_up
    return scale


# Precompute exact integrated physical time table for frames 1..1850
_PHYS_TIME_TABLE = [0.0]
for _f in range(1, 1860):
    _t_prev = (_f - 1) / float(FPS)
    _t_mid = (_f - 0.5) / float(FPS)
    _dt = (1.0 / float(FPS)) * time_scale_at_video_sec(_t_mid)
    _PHYS_TIME_TABLE.append(_PHYS_TIME_TABLE[-1] + _dt)


def phys_time(frame: float) -> float:
    """Integrated physical simulation time (seconds) for a given animation frame (1-indexed)."""
    idx = max(0.0, frame - 1.0)
    i0 = int(math.floor(idx))
    frac = idx - i0
    if i0 >= len(_PHYS_TIME_TABLE) - 1:
        extra = (idx - (len(_PHYS_TIME_TABLE) - 1)) / float(FPS)
        return _PHYS_TIME_TABLE[-1] + extra * 0.95
    return _PHYS_TIME_TABLE[i0] * (1.0 - frac) + _PHYS_TIME_TABLE[i0 + 1] * frac


def wave_crest_y(frame: float) -> float:
    """World Y coordinate of the 35m rogue wave crest at a given frame."""
    tp = phys_time(frame)
    return IMPACT_Y + WAVE_SPEED * (tp - IMPACT_PHYS_TIME)


def wave_height_at_y(y_crest: float) -> float:
    """Rogue wave crest height (meters) smoothly shoaling up to 35.5m near the island and subsiding after."""
    # Rises from ~7m at Y=-310 to 35.5m at Y=-55..-18, then loses energy after passing island
    if y_crest < -18.0:
        t = _smoothstep(-320.0, -52.0, y_crest)
        return 6.5 + (WAVE_MAX_HEIGHT - 6.5) * (t ** 0.85)
    else:
        t = _smoothstep(-18.0, 125.0, y_crest)
        return WAVE_MAX_HEIGHT * (1.0 - 0.75 * t)


def wave_curl_factor(y_crest: float) -> float:
    """0.0 = steep swell, 1.0 = full overhanging plunging breaker curl right before impact."""
    rise = _smoothstep(-135.0, -28.0, y_crest)
    collapse = _smoothstep(-12.0, 36.0, y_crest)
    return max(0.0, rise * (1.0 - collapse))


def lightning_strength(frame: float) -> float:
    """Combined normalized lightning illumination pulse [0..1.5] at a given frame."""
    total = 0.0
    for peak, hw, amp, _, _, _ in LIGHTNING_EVENTS:
        d = abs(frame - peak)
        if d < hw * 2.5:
            # Sharp rise, slightly slower electric decay
            if frame < peak:
                w = math.exp(-((d / (hw * 0.45)) ** 2))
            else:
                w = math.exp(-((d / (hw * 0.85)) ** 1.6))
            total += amp * w
    return total


if __name__ == "__main__":
    print("=== Lighthouse Storm Timeline Check ===")
    for f in [1, 150, 300, 450, 600, 750, 792, 900, 945, 1050, 1150, 1250, 1380, 1600, 1800]:
        tp = phys_time(f)
        yc = wave_crest_y(f)
        wh = wave_height_at_y(yc)
        cf = wave_curl_factor(yc)
        ts = time_scale_at_video_sec((f - 1) / FPS)
        print(f"F{f:4d} (t={((f-1)/FPS):5.2f}s, ts={ts:.2f}, tp={tp:5.2f}s) | Y={yc:7.1f}m | H={wh:5.1f}m | Curl={cf:.2f}")
