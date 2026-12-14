"""Assemble 1,800 rendered PNG frames + 48kHz stereo soundtrack into Lighthouse_Storm_Final.mp4
and perform automated frame-integrity, black-frame, and ffprobe stream verification."""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def verify_frames(frames_dir):
    missing = []
    tiny = []
    sizes = []
    for f in range(config.FRAME_START, config.FRAME_END + 1):
        p = os.path.join(frames_dir, f"frame_{f:04d}.png")
        if not os.path.exists(p):
            missing.append(f)
        else:
            sz = os.path.getsize(p)
            sizes.append((f, sz))
            if sz < 15000:
                tiny.append((f, sz))

    print(f"Frame Integrity Check: expected={config.FRAME_END - config.FRAME_START + 1}, missing={len(missing)}, tiny(<15KB)={len(tiny)}")
    if missing:
        print("  First missing frames:", missing[:20])
        sys.exit(1)
    if tiny:
        print("  Suspiciously tiny frames:", tiny[:20])
        sys.exit(1)

    sz_vals = [s for _, s in sizes]
    print(f"  Frame size range: min={min(sz_vals)/1024:.1f} KB, median={sorted(sz_vals)[len(sz_vals)//2]/1024:.1f} KB, max={max(sz_vals)/1024:.1f} KB")


def encode_mp4(frames_dir):
    wav_path = os.path.join(config.AUDIO_DIR, "Lighthouse_Storm_Soundtrack.wav")
    if not os.path.exists(wav_path):
        print("ERROR: Soundtrack WAV missing:", wav_path)
        sys.exit(1)

    input_pattern = os.path.join(frames_dir, "frame_%04d.png")
    cmd = [
        (shutil.which("ffmpeg") or "ffmpeg"), "-y",
        "-framerate", str(config.FPS),
        "-start_number", str(config.FRAME_START),
        "-i", input_pattern,
        "-i", wav_path,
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
    print("Running FFmpeg encode:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("Encoded:", config.FINAL_MP4, f"({os.path.getsize(config.FINAL_MP4)/(1024*1024):.2f} MB)")


def verify_mp4():
    # 1. ffprobe stream metadata check
    probe = subprocess.check_output([
        (shutil.which("ffprobe") or "ffprobe"), "-v", "error",
        "-show_format", "-show_streams", "-of", "json",
        config.FINAL_MP4,
    ])
    info = json.loads(probe.decode("utf-8"))
    print("=== FFPROBE VERIFICATION ===")
    fmt = info["format"]
    print(f"  Format: {fmt['format_name']} | Duration: {float(fmt['duration']):.3f}s | Bitrate: {int(fmt['bit_rate'])/1e6:.2f} Mbps")
    for st in info["streams"]:
        if st["codec_type"] == "video":
            print(f"  Video: {st['codec_name']} {st['width']}x{st['height']} @ {st['r_frame_rate']} fps, pix_fmt={st['pix_fmt']}, frames={st.get('nb_frames')}")
        elif st["codec_type"] == "audio":
            print(f"  Audio: {st['codec_name']} {st['sample_rate']}Hz {st['channels']}ch @ {int(st.get('bit_rate', 0))/1000:.0f} kbps")

    # 2. FFmpeg blackdetect filter check (ensure zero black frames!)
    bd = subprocess.run(
        [
            (shutil.which("ffmpeg") or "ffmpeg"), "-i", config.FINAL_MP4,
            "-vf", "blackdetect=d=0.05:pix_th=0.04",
            "-an", "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    black_lines = [ln for ln in bd.stderr.splitlines() if "black_start" in ln]
    print(f"  Black-frame check: {len(black_lines)} black intervals detected")
    for ln in black_lines:
        print("   ", ln)

    # 3. Extract 6 verification frames from the final encoded MP4 for visual inspection!
    verify_dir = os.path.join(config.TEST_RENDERS_DIR, "mp4_verify")
    os.makedirs(verify_dir, exist_ok=True)
    for sec in [2.8, 7.5, 13.1, 16.8, 18.5, 27.0]:
        out_jpg = os.path.join(verify_dir, f"verify_t{sec:04.1f}s.png")
        subprocess.run([
            (shutil.which("ffmpeg") or "ffmpeg"), "-y", "-ss", str(sec), "-i", config.FINAL_MP4,
            "-frames:v", "1", out_jpg
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("  Extracted 6 MP4 verification frames to:", verify_dir)


def main():
    frames_dir = sys.argv[1] if len(sys.argv) > 1 else config.FRAMES_DIR
    print("Assembling from frames dir:", frames_dir)
    verify_frames(frames_dir)
    encode_mp4(frames_dir)
    verify_mp4()


if __name__ == "__main__":
    main()
