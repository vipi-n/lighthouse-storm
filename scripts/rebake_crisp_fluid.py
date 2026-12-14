"""Re-bake sharp, non-blobby, razor-detailed Mantaflow FLIP wave collision (V2):
- Closed smooth watertight collider (ZERO sticky particles clinging to lantern/cupola!)
- Organic displaced jagged wave-front inflow (Z=0..25m, NO boxy sausage!)
- Crisp liquid mesh settings: res=104, mesh_scale=2, mesh_particle_radius=0.95, smoothen=0
- Crisp wave pulse F880..1015 so Scene 4 erupts violently around tower & Scene 5 drains cleanly off rock ledges!"""
import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Matrix, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import create_mesh_object, tower_radius_at_z


def rebuild_crisp_fluid_setup():
    col_fluid = bpy.data.collections["05_Fluid_Simulation"]

    # Remove old boxy inflows & sticky collider
    for old_name in ("Fluid_Collider_Proxy", "Fluid_Wave_Inflow_Body", "Fluid_Wave_Inflow_Lip"):
        o = bpy.data.objects.get(old_name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    # 1. Clean Watertight Closed Collider (Island Solid + Smooth Tapered Tower up to Gallery!)
    # Notice: NO plane_init and surface_distance=0.0 -> zero sticky marshmallow icing on lantern!
    bm_col = bmesh.new()

    # Build solid closed rock island mass matching Basalt_Island_Hero (with closed bottom cap at Z=-6m!)
    src_isl = bpy.data.objects["Basalt_Island_Hero"]
    deps = bpy.context.evaluated_depsgraph_get()
    ev_i = src_isl.evaluated_get(deps)
    m_i = ev_i.to_mesh()
    m_i.transform(src_isl.matrix_world)
    bm_tmp = bmesh.new()
    bm_tmp.from_mesh(m_i)
    ev_i.to_mesh_clear()
    # Close bottom boundary loop so island is a true watertight solid volume!
    boundary_edges = [e for e in bm_tmp.edges if e.is_boundary]
    if boundary_edges:
        bmesh.ops.contextual_create(bm_tmp, geom=boundary_edges)
    bmesh.ops.recalc_face_normals(bm_tmp, faces=list(bm_tmp.faces))
    m_closed = bpy.data.meshes.new("_tmp_isl")
    bm_tmp.to_mesh(m_closed)
    bm_tmp.free()
    bm_col.from_mesh(m_closed)
    bpy.data.meshes.remove(m_closed)

    # Add solid flared lighthouse plinth & tower shaft (watertight cylinder Z=6..36m, smooth slick stone!)
    z_s = [6.0, 9.0, 12.0, 15.0, 19.0, 24.0, 29.0, 33.4, 34.4, 36.2]
    r_s = [
        tower_radius_at_z(8.5), tower_radius_at_z(9.0), tower_radius_at_z(12.0),
        tower_radius_at_z(15.0), tower_radius_at_z(19.0), tower_radius_at_z(24.0),
        tower_radius_at_z(29.0), tower_radius_at_z(33.4), 4.25, 2.85,
    ]
    segs = 32
    rings = []
    for zc, rc in zip(z_s, r_s):
        ring = [bm_col.verts.new((rc * math.cos(2*math.pi*k/segs), rc * math.sin(2*math.pi*k/segs), zc)) for k in range(segs)]
        rings.append(ring)
    for ir in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm_col.faces.new((rings[ir][k], rings[ir][kn], rings[ir+1][kn], rings[ir+1][k]))
    bm_col.faces.new(rings[-1])
    bm_col.faces.new(list(reversed(rings[0])))

    # Add solid keeper's cottage collider
    bmesh.ops.create_cube(bm_col, size=1.0, matrix=Matrix.Translation((0.0, 7.6, 11.2)) @ Matrix.Diagonal((7.2, 5.6, 5.8, 1.0)))

    collider_obj = create_mesh_object("Fluid_Collider_Proxy", bm_col, col_fluid, None, smooth=False)
    collider_obj.hide_render = True
    collider_obj.hide_viewport = False
    collider_obj.display_type = 'WIRE'
    m_eff = collider_obj.modifiers.new("Fluid_Effector", 'FLUID')
    m_eff.fluid_type = 'EFFECTOR'
    m_eff.effector_settings.effector_type = 'COLLISION'
    m_eff.effector_settings.surface_distance = 0.0
    m_eff.effector_settings.use_plane_init = False
    m_eff.effector_settings.subframes = 1

    # 2. Organic Sculpted Jagged Wave-Crest Inflow (NOT a rectangular box!)
    # Tapered natural curling wave wedge from Z=0..25m, thickest at center X=0, jagged wind-ripped top ridge!
    bm_inf = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm_inf, subdivisions=4, radius=1.0)
    for v in ret["verts"]:
        p = v.co
        # Stretch into a sweeping curved wave-wall arc (width ~52m along X, height ~26m along Z, depth ~8m along Y)
        x = p.x * 26.0
        # Natural forward leaning wave profile: upper part leans forward toward +Y!
        z_norm = (p.z + 1.0) * 0.5  # 0..1
        # Lateral arch: tallest at center (26m), tapering gracefully to 12m at flanks
        h_lat = 25.5 * (0.48 + 0.52 * max(0.0, 1.0 - (p.x ** 2)))
        z = z_norm * h_lat
        y = -25.5 + p.y * 4.5 + (z_norm ** 1.8) * 6.5 - 0.008 * x * x
        # Jagged natural ocean-wave turbulence on crest & face so inflow NEVER looks boxy!
        n_j = noise.noise(Vector((x * 0.14 + 2.3, z * 0.18, 1.7)))
        z += n_j * 3.8 * z_norm
        y += noise.noise(Vector((x * 0.12, z * 0.15 + 4.1, 0.5))) * 2.6
        v.co = Vector((x, y, max(0.2, z)))

    inflow_obj = create_mesh_object("Fluid_Wave_Inflow_Body", bm_inf, col_fluid, None, smooth=True)
    inflow_obj.hide_render = True
    inflow_obj.hide_viewport = False
    inflow_obj.display_type = 'WIRE'
    m_ib = inflow_obj.modifiers.new("Fluid_Inflow", 'FLUID')
    m_ib.fluid_type = 'FLOW'
    fs_b = m_ib.flow_settings
    fs_b.flow_type = 'LIQUID'
    fs_b.flow_behavior = 'INFLOW'
    fs_b.use_initial_velocity = True
    # High-energy surge slamming into rocky prow & flared granite wave-deflector -> rockets a dramatic
    # natural 45m crown explosion up and around BOTH sides of the tower!
    fs_b.velocity_coord = (0.0, 29.5, 6.2)
    fs_b.subframes = 1

    # Crisp finite wave pulse: ON F880..1010, OFF cleanly at F1015!
    # So Scene 4 (F901..1380) showcases the full monumental slow-mo impact & crown split,
    # and Scene 5 (F1381..1800) shows clean dramatic rock-ledge drainage with the tower 100% clear!
    for f, on_val in [(875, False), (880, True), (1010, True), (1015, False), (1700, False)]:
        fs_b.use_inflow = on_val
        inflow_obj.keyframe_insert(data_path=f'modifiers["{m_ib.name}"].flow_settings.use_inflow', frame=f)

    # 3. Reconfigure Fluid_Impact_Domain for SHARP, CRISP, NON-BLOBBY liquid sheets!
    dom = bpy.data.objects["Fluid_Impact_Domain"]
    dom.hide_viewport = False
    dom.hide_render = False
    ds = dom.modifiers["Fluid_Domain"].domain_settings

    cache_v2 = os.path.join(config.CACHE_DIR, "fluid_impact_v2")
    os.makedirs(cache_v2, exist_ok=True)
    ds.cache_directory = cache_v2
    ds.cache_type = 'ALL'
    ds.cache_frame_end = 1660
    ds.cache_frame_start = 880

    # SHARP thin realistic liquid sheets (NO marshmallow pillows!)
    ds.resolution_max = 104
    ds.use_mesh = True
    ds.mesh_scale = 2
    ds.mesh_particle_radius = 0.96   # Tight crisp droplets & shredded sheets (was 1.65 marshmallow!)
    ds.mesh_smoothen_pos = 0         # Preserve crisp splash tendrils!
    ds.mesh_smoothen_neg = 0
    ds.mesh_concave_upper = 2.2
    ds.mesh_concave_lower = 0.3

    ds.flip_ratio = 0.97
    ds.particle_max = 14
    ds.particle_min = 5
    ds.cfl_condition = 3.5
    ds.timesteps_max = 4
    ds.timesteps_min = 1

    # Clean spray/foam generation
    ds.use_spray_particles = True
    ds.use_foam_particles = True
    ds.use_bubble_particles = False  # Saves memory & keeps BVH blazing fast!
    ds.sndparticle_potential_min_wavecrest = 1.4
    ds.sndparticle_potential_max_wavecrest = 7.0
    ds.sndparticle_potential_min_trappedair = 4.0
    ds.sndparticle_potential_max_trappedair = 18.0
    ds.sndparticle_sampling_wavecrest = 18
    ds.sndparticle_sampling_trappedair = 10
    ds.sndparticle_life_min = 1.4
    ds.sndparticle_life_max = 3.6

    # Re-keyframe time_scale cleanly (slightly livelier drainage in Scene 5 so tower clears 100%!)
    dom.animation_data_clear()
    for f in range(880, 1665, 10):
        ts = config.time_scale_at_video_sec((f - 1) / float(config.FPS))
        if f > 1280:
            ts = min(1.35, ts * 1.25)  # energetic cascading waterfall drainage in Scene 5!
        ds.time_scale = ts
        dom.keyframe_insert(data_path='modifiers["Fluid_Domain"].domain_settings.time_scale', frame=f)

    # Bake V2 Mantaflow FLIP simulation!
    bpy.context.view_layer.objects.active = dom
    dom.select_set(True)
    print(f"Baking SHARP V2 Mantaflow FLIP: res={ds.resolution_max}, mesh_rad={ds.mesh_particle_radius}, frames={ds.cache_frame_start}..{ds.cache_frame_end}", flush=True)
    t0 = time.time()
    bpy.ops.fluid.bake_all()
    print(f"SHARP V2 MANTAFLOW BAKE COMPLETE in {(time.time()-t0)/60.0:.2f} min!", flush=True)

    # Re-apply visibility keyframes (hidden before F883 and after F1660!)
    for f, hide_val in [(1, True), (882, True), (884, False), (1658, False), (1662, True), (1800, True)]:
        dom.hide_render = hide_val
        dom.keyframe_insert("hide_render", frame=f)

    # Ensure Spray & Foam render with our micro-fine droplets/foam instances
    drop_inst = bpy.data.objects.get("Inst_Spray_Droplet")
    foam_inst = bpy.data.objects.get("Inst_Foam_Globule")
    for ps in dom.particle_systems:
        pset = ps.settings
        if "Liquid" in ps.name:
            pset.render_type = 'NONE'
        elif "Spray" in ps.name and drop_inst:
            pset.render_type = 'OBJECT'
            pset.instance_object = drop_inst
            pset.particle_size = 1.0
            pset.size_random = 0.65
            pset.use_scale_instance = True
        elif "Foam" in ps.name and foam_inst:
            pset.render_type = 'OBJECT'
            pset.instance_object = foam_inst
            pset.particle_size = 1.0
            pset.size_random = 0.65
            pset.use_scale_instance = True

    # Inspect peak splash & Scene 5 drainage!
    scene = bpy.context.scene
    for f in [920, 960, 1020, 1110, 1220, 1380, 1500, 1618]:
        scene.frame_set(f)
        ev = dom.evaluated_get(bpy.context.evaluated_depsgraph_get())
        zs = [v.co.z for v in ev.data.vertices]
        mz = max(zs) if zs else -99.0
        ps_info = ", ".join(f"{ps.name}:{len(ps.particles)}" for ps in ev.particle_systems)
        print(f"  V2 Fluid F{f:4d}: polys={len(ev.data.polygons):7d}, Peak Z={mz:5.1f}m | {ps_info}", flush=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    rebuild_crisp_fluid_setup()
    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved SHARP V2 Fluid into", config.BLEND_MAIN)


if __name__ == "__main__":
    main()
