"""Render high-resolution 4K (3840x2160) hero cinematic thumbnail of the wave crashing into the lighthouse."""
import os
import sys
import time
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    scene = bpy.context.scene

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')

    # True 4K UHD high-sample hero settings (without overwriting .blend's 1080p animation settings!)
    scene.render.resolution_x = 3840
    scene.render.resolution_y = 2160
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 72
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.028
    scene.cycles.volume_step_rate = 3.0
    scene.cycles.volume_max_steps = 40
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = 'ACCURATE'
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = 'GPU'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15

    # Hero frame F1020: full granite lighthouse + glowing emerald 35m wave crashing + silver spray + golden beam!
    hero_frame = 1020
    out_4k = config.HERO_THUMBNAIL
    scene.frame_set(hero_frame)
    scene.camera = bpy.data.objects["Cam_04_SlowMoImpact"]
    scene.render.filepath = out_4k

    print(f"=== RENDERING 4K HERO THUMBNAIL F{hero_frame} (3840x2160 @ 72 spp) -> {out_4k} ===", flush=True)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    sz_mb = os.path.getsize(out_4k) / (1024.0 * 1024.0)
    print(f"SUCCESS: Rendered 4K Hero Thumbnail in {dt:.1f}s ({sz_mb:.2f} MB) -> {out_4k}", flush=True)


if __name__ == "__main__":
    main()
