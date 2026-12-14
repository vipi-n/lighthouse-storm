"""Render high-resolution 4K (3840x2160) hero cinematic thumbnail of the wave crashing into the lighthouse."""
import argparse
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    parser = argparse.ArgumentParser()
    parser.add_argument("--frame", type=int, default=1030)
    parser.add_argument("--samples", type=int, default=192)
    args = parser.parse_args(argv)

    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    scene = bpy.context.scene

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')

    scene.render.resolution_x = config.THUMB_X
    scene.render.resolution_y = config.THUMB_Y
    scene.render.resolution_percentage = 100
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.volume_step_rate = 1.0
    scene.cycles.volume_max_steps = 256
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 15

    scene.frame_set(args.frame)
    scene.camera = bpy.data.objects["Cam_04_SlowMoImpact"]
    scene.render.filepath = config.HERO_THUMBNAIL

    print(f"Rendering 4K Hero Thumbnail (F{args.frame}, {config.THUMB_X}x{config.THUMB_Y}, {args.samples} spp) -> {config.HERO_THUMBNAIL}")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"SUCCESS: 4K Thumbnail rendered in {time.time() - t0:.1f}s -> {config.HERO_THUMBNAIL}")


if __name__ == "__main__":
    main()
