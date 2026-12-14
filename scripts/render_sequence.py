"""Production resumable frame-sequence renderer for Lighthouse Storm (1920x1080 @ 60 FPS)."""
import argparse
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def get_camera_for_frame(scene, frame):
    active_cam = scene.camera
    best_f = -1
    for mk in scene.timeline_markers:
        if mk.frame <= frame and mk.frame > best_f and mk.camera is not None:
            best_f = mk.frame
            active_cam = mk.camera
    return active_cam


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=config.FRAME_START)
    parser.add_argument("--end", type=int, default=config.FRAME_END)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--adaptive", type=float, default=0.065)
    parser.add_argument("--out-dir", type=str, default=config.FRAMES_DIR)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    scene = bpy.context.scene

    # Ensure Metal GPU + GPU OIDN active
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')

    scene.render.resolution_x = config.RES_X
    scene.render.resolution_y = config.RES_Y
    scene.render.resolution_percentage = 100
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = args.adaptive
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = 'FAST'
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = 'GPU'
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15

    os.makedirs(args.out_dir, exist_ok=True)

    t_start_all = time.time()
    rendered_count = 0
    skipped_count = 0
    frame_list = list(range(args.start, args.end + 1, args.step))
    total_target = len(frame_list)

    print(f"=== RENDERING FRAMES {args.start}..{args.end} step={args.step} ({total_target} frames) @ {config.RES_X}x{config.RES_Y}, {args.samples} spp -> {args.out_dir} ===", flush=True)

    for idx_f, f in enumerate(frame_list):
        out_path = os.path.join(args.out_dir, f"frame_{f:04d}.png")
        if (not args.overwrite) and os.path.exists(out_path) and os.path.getsize(out_path) > 12000:
            skipped_count += 1
            continue

        scene.frame_set(f)
        scene.camera = get_camera_for_frame(scene, f)
        scene.render.filepath = out_path

        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rendered_count += 1

        if rendered_count <= 3 or (rendered_count % 25 == 0) or idx_f == total_target - 1:
            elapsed = time.time() - t_start_all
            avg = elapsed / max(1, rendered_count)
            remaining = (total_target - 1 - idx_f)
            eta_min = (remaining * avg) / 60.0
            print(
                f"[F{f:04d}/{args.end:04d}] cam={scene.camera.name} | "
                f"frame={dt:.2f}s | avg={avg:.2f}s | done={rendered_count+skipped_count}/{total_target} | ETA={eta_min:.1f}m",
                flush=True,
            )

    total_min = (time.time() - t_start_all) / 60.0
    print(f"=== RENDER BATCH COMPLETE: rendered={rendered_count}, skipped={skipped_count}, total={total_min:.2f} min ===")


if __name__ == "__main__":
    main()
