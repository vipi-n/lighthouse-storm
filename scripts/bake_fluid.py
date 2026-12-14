"""Bake Mantaflow FLIP Liquid + Mesh + Spray/Foam/Bubble particles for Lighthouse Storm."""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "02_ocean_fluid_unbaked.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)

    scene = bpy.context.scene
    dom = bpy.data.objects["Fluid_Impact_Domain"]
    bpy.context.view_layer.objects.active = dom
    dom.select_set(True)

    # Temporarily ensure domain is unhidden during bake evaluation
    dom.hide_viewport = False
    dom.hide_render = False

    ds = dom.modifiers["Fluid_Domain"].domain_settings
    print(f"Starting Mantaflow FLIP bake: res={ds.resolution_max}, mesh_scale={ds.mesh_scale}, frames={ds.cache_frame_start}..{ds.cache_frame_end}")
    print(f"Cache dir: {ds.cache_directory}")

    t0 = time.time()
    bpy.ops.fluid.bake_all()
    dt = time.time() - t0
    print(f"MANTAFLOW BAKE COMPLETE in {dt:.1f}s ({dt/60.0:.2f} min)!")

    # Re-apply render visibility keyframes cleanly so domain stays hidden before frame 878
    for f, hide_val in [(1, True), (876, True), (878, False), (1800, False)]:
        dom.hide_render = hide_val
        dom.keyframe_insert("hide_render", frame=f)

    # Diagnostic inspection across impact & drainage frames
    for f in [890, 920, 960, 1020, 1100, 1220, 1380, 1520, 1680]:
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        ev = dom.evaluated_get(deps)
        n_v = len(ev.data.vertices)
        n_p = len(ev.data.polygons)
        max_z = max((v.co.z for v in ev.data.vertices), default=-99.0)
        ps_info = ", ".join(f"{ps.name}:{len(ps.particles)}" for ps in ev.particle_systems)
        print(f"  Frame {f:4d}: Mesh polys={n_p:7d}, Peak Z={max_z:5.1f}m | Particles: {ps_info}")

    out_path = os.path.join(config.CHECKPOINTS_DIR, "03_ocean_fluid_baked.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SUCCESS: Saved", out_path)


if __name__ == "__main__":
    main()
