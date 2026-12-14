"""Render key diagnostic test frames across all 5 scenes + measure 1080p render speed."""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


DIAG_FRAMES = [
    (168,  "s1_aerial_lightning"),
    (460,  "s2_low_ocean_wave"),
    (786,  "s3_orbit_backlit_crest"),
    (950,  "s4_impact_contact"),
    (1020, "s4_impact_lightning_splash"),
    (1110, "s4_peak_explosion"),
    (1220, "s4_late_explosion"),
    (1500, "s5_drainage_pullback"),
    (1618, "s5_final_lightning"),
]


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    scene = bpy.context.scene

    # Configure diagnostic fast preview (1280x720, 32 samples) for rapid visual inspection
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 32
    scene.cycles.adaptive_threshold = 0.045
    scene.render.use_persistent_data = True

    os.makedirs(config.TEST_RENDERS_DIR, exist_ok=True)
    for frame, tag in DIAG_FRAMES:
        scene.frame_set(frame)
        active_cam = scene.camera
        best_f = -1
        for mk in scene.timeline_markers:
            if mk.frame <= frame and mk.frame > best_f and mk.camera is not None:
                best_f = mk.frame
                active_cam = mk.camera
        scene.camera = active_cam

        out_png = os.path.join(config.TEST_RENDERS_DIR, f"diag_f{frame:04d}_{tag}.png")
        scene.render.filepath = out_png
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"Rendered F{frame:4d} ({tag}, cam={active_cam.name}) in {dt:.2f}s -> {out_png}", flush=True)

    # Benchmark full 1920x1080 @ 36 samples on F460 and F1110!
    scene.render.resolution_x = config.RES_X
    scene.render.resolution_y = config.RES_Y
    scene.cycles.samples = 36
    scene.cycles.adaptive_threshold = 0.045
    for bf, bcam in [(460, "Cam_02_LowOcean"), (1110, "Cam_04_SlowMoImpact")]:
        scene.frame_set(bf)
        scene.camera = bpy.data.objects[bcam]
        bench_png = os.path.join(config.TEST_RENDERS_DIR, f"bench_1080p_f{bf}.png")
        scene.render.filepath = bench_png
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"BENCHMARK 1920x1080 @ 36 spp (F{bf}): {dt:.2f}s/frame -> est. 1800 frames = {(dt * 1800 / 60):.1f} min", flush=True)


if __name__ == "__main__":
    main()
