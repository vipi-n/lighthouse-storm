"""Assemble the 1,060-frame (17.667s @ 60 FPS) zero-vibration, fast-paced V3.3 sunset cut
from silky-smooth Scene 1/3/5 frames (frames_v3) + freshly re-rendered smooth Scene 2 & 4 frames
(frames_v33_smooth) + synchronized V3.3 soundtrack -> output/Lighthouse_Storm_Final.mp4."""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config

DIR_V3 = os.path.join(config.PROJECT_DIR, "frames_v3")
DIR_V33 = os.path.join(config.PROJECT_DIR, "frames_v33_smooth")
DIR_SEQ = os.path.join(config.PROJECT_DIR, "frames_v33_edit_seq")
WAV_V33 = os.path.join(config.AUDIO_DIR, "Lighthouse_Storm_Soundtrack_v33.wav")


def build_frame_playlist():
    playlist = []
    # Scene 1 (0.00..3.67s): 220 silky-smooth aerial sunset frames (F81..300 @ 1x)
    for f in range(81, 301, 1):
        playlist.append(os.path.join(DIR_V3, f"frame_{f:04d}.png"))
    # Scene 2 (3.67..6.17s): 150 brand-new zero-vibration low-ocean frames (F301..599 step=2)
    for f in range(301, 600, 2):
        playlist.append(os.path.join(DIR_V33, f"frame_{f:04d}.png"))
    # Scene 3 (6.17..8.67s): 150 silky-smooth fast drone orbit frames (F601..899 step=2)
    for f in range(601, 900, 2):
        playlist.append(os.path.join(DIR_V3, f"frame_{f:04d}.png"))
    # Scene 4 (8.67..12.67s): 240 brand-new zero-vibration crisp 0.54x impact frames (F901..1379 step=2)
    for f in range(901, 1380, 2):
        playlist.append(os.path.join(DIR_V33, f"frame_{f:04d}.png"))
    # Scene 5A (12.67..13.33s): 40 frames accelerating cleanly out of slow-mo (F1381..1459 step=2)
    for f in range(1381, 1460, 2):
        playlist.append(os.path.join(DIR_V3, f"frame_{f:04d}.png"))
    # Scene 5B (13.33..17.67s): 260 full-speed wide dusk pull-back & lightning finale (F1461..1720 @ 1x)
    for f in range(1461, 1721, 1):
        playlist.append(os.path.join(DIR_V3, f"frame_{f:04d}.png"))
    return playlist


def main():
    playlist = build_frame_playlist()
    print(f"Edit playlist: {len(playlist)} frames ({len(playlist)/60.0:.3f}s @ 60 FPS)")
    missing = [p for p in playlist if not (os.path.exists(p) and os.path.getsize(p) > 15000)]
    if missing:
        print(f"ERROR: {len(missing)} missing/invalid frames! First 10:", missing[:10])
        sys.exit(1)
    if not os.path.exists(WAV_V33):
        print("ERROR: Missing V3.3 soundtrack:", WAV_V33)
        sys.exit(1)

    if os.path.exists(DIR_SEQ):
        shutil.rmtree(DIR_SEQ)
    os.makedirs(DIR_SEQ, exist_ok=True)
    for idx, src in enumerate(playlist, start=1):
        os.symlink(src, os.path.join(DIR_SEQ, f"seq_{idx:04d}.png"))

    cmd = [
        (shutil.which("ffmpeg") or "ffmpeg"), "-y",
        "-framerate", "60",
        "-start_number", "1",
        "-i", os.path.join(DIR_SEQ, "seq_%04d.png"),
        "-i", WAV_V33,
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "18",
        "-maxrate", "20M",
        "-bufsize", "40M",
        "-profile:v", "high",
        "-level:v", "4.2",
        "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-colorspace", "bt709",
        "-c:a", "aac",
        "-b:a", "320k",
        "-ar", "48000",
        "-ac", "2",
        "-movflags", "+faststart",
        "-shortest",
        config.FINAL_MP4,
    ]
    print("Encoding final smooth fast-paced MP4...")
    subprocess.run(cmd, check=True)
    print("Encoded:", config.FINAL_MP4, f"({os.path.getsize(config.FINAL_MP4)/(1024*1024):.2f} MB)")

    probe = subprocess.check_output([
        (shutil.which("ffprobe") or "ffprobe"), "-v", "error",
        "-show_format", "-show_streams", "-of", "json",
        config.FINAL_MP4,
    ])
    info = json.loads(probe.decode("utf-8"))
    fmt = info["format"]
    print(f"=== FFPROBE: {float(fmt['duration']):.3f}s | {int(fmt['bit_rate'])/1e6:.2f} Mbps ===")
    for st in info["streams"]:
        if st["codec_type"] == "video":
            print(f"  Video: {st['codec_name']} {st['width']}x{st['height']} @ {st['r_frame_rate']} fps, {st['pix_fmt']}, frames={st.get('nb_frames')}")
        elif st["codec_type"] == "audio":
            print(f"  Audio: {st['codec_name']} {st['sample_rate']}Hz {st['channels']}ch @ {int(st.get('bit_rate', 0))/1000:.0f} kbps")

    bd = subprocess.run(
        [(shutil.which("ffmpeg") or "ffmpeg"), "-i", config.FINAL_MP4, "-vf", "blackdetect=d=0.05:pix_th=0.04", "-an", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    bl = [ln for ln in bd.stderr.splitlines() if "black_start" in ln]
    print(f"  Black frames: {len(bl)}")

    vdir = os.path.join(config.TEST_RENDERS_DIR, "mp4_verify_v33")
    os.makedirs(vdir, exist_ok=True)
    for sec in [1.5, 4.8, 7.7, 9.6, 11.2, 16.0]:
        subprocess.run([
            (shutil.which("ffmpeg") or "ffmpeg"), "-y", "-ss", str(sec), "-i", config.FINAL_MP4,
            "-frames:v", "1", os.path.join(vdir, f"v33_t{sec:04.1f}s.png")
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("  Extracted 6 verification frames ->", vdir)


if __name__ == "__main__":
    main()
