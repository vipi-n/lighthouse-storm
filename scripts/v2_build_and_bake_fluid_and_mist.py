"""V2 Dual-Physics Mantaflow Impact Engine:
1. Sharp Dark-Glassy Mantaflow FLIP Liquid Collision (res=104, mesh_scale=2, rad=0.88, smoothen=0)
   splitting around the monolithic lighthouse and draining off the craggy basalt cliffs.
2. REAL Mantaflow Volumetric Sea-Spray / Mist GAS Simulation (res=88, noise_scale=2 -> 176 detail!)
   erupting 55m upward in billowing turbulent La Jument spray plumes blown leeward by hurricane gale,
   physically lit from within by the real rotating golden volumetric lighthouse beams!
3. Subtle Zero-Emission Motion-Blurred Ballistic Droplets (NO snow-confetti dots!)."""
import math
import os
import random
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Matrix, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import (
    get_or_create_collection,
    link_to_collection,
    create_mesh_object,
)
from v2_build_environment import tower_radius_at_z


def build_impact_materials():
    mats = {}

    # 1. Photorealistic Dark Atlantic Impact Liquid (glossy dark sea-green + lacy desaturated froth,
    #    ZERO marshmallow frosting + clean Scene 5 upper-tower clear fade!)
    mat_liq = bpy.data.materials.new("Mat_Real_Impact_Liquid")
    nt = mat_liq.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_lo = nt.nodes.new("ShaderNodeTexNoise")
    n_lo.inputs["Scale"].default_value = 0.65; n_lo.inputs["Detail"].default_value = 10.0
    n_lo.inputs["Roughness"].default_value = 0.70; n_lo.inputs["Distortion"].default_value = 0.45
    nt.links.new(geom.outputs["Position"], n_lo.inputs["Vector"])

    n_hi = nt.nodes.new("ShaderNodeTexNoise")
    n_hi.inputs["Scale"].default_value = 2.8; n_hi.inputs["Detail"].default_value = 8.0; n_hi.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_hi.inputs["Vector"])

    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.55; b1.inputs["Distance"].default_value = 0.14
    nt.links.new(n_lo.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.35; b2.inputs["Distance"].default_value = 0.035
    nt.links.new(n_hi.outputs["Fac"], b2.inputs["Height"]); nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    # Deep dark glassy Atlantic seawater core
    bsdf_w = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_w.inputs["Base Color"].default_value = (0.004, 0.015, 0.018, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.045
    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.78
    bsdf_w.inputs["Transmission Weight"].default_value = 0.42
    nt.links.new(b2.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Natural aerated off-white storm froth (desaturated cool off-white, never chalky cartoon!)
    bsdf_f = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_f.inputs["Base Color"].default_value = (0.68, 0.73, 0.76, 1.0)
    bsdf_f.inputs["Roughness"].default_value = 0.58
    nt.links.new(b2.outputs["Normal"], bsdf_f.inputs["Normal"])

    transl_f = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_f.inputs["Color"].default_value = (0.52, 0.62, 0.66, 1.0)
    nt.links.new(b2.outputs["Normal"], transl_f.inputs["Normal"])

    mix_fm = nt.nodes.new("ShaderNodeMixShader"); mix_fm.inputs["Fac"].default_value = 0.28
    nt.links.new(bsdf_f.outputs["BSDF"], mix_fm.inputs[1])
    nt.links.new(transl_f.outputs["BSDF"], mix_fm.inputs[2])

    # Foam mask driven by sharp pointiness + high-freq noise + moderate elevation aeration
    mp_pt = nt.nodes.new("ShaderNodeMapRange"); mp_pt.clamp = True
    mp_pt.inputs["From Min"].default_value = 0.49; mp_pt.inputs["From Max"].default_value = 0.59
    nt.links.new(geom.outputs["Pointiness"], mp_pt.inputs["Value"])

    mp_z = nt.nodes.new("ShaderNodeMapRange"); mp_z.clamp = True
    mp_z.inputs["From Min"].default_value = 6.0; mp_z.inputs["From Max"].default_value = 30.0
    mp_z.inputs["To Min"].default_value = 0.18; mp_z.inputs["To Max"].default_value = 0.70
    nt.links.new(sep.outputs["Z"], mp_z.inputs["Value"])

    add_a = nt.nodes.new("ShaderNodeMath"); add_a.operation = 'ADD'
    nt.links.new(mp_pt.outputs["Result"], add_a.inputs[0]); nt.links.new(mp_z.outputs["Result"], add_a.inputs[1])
    mul_a = nt.nodes.new("ShaderNodeMath"); mul_a.operation = 'MULTIPLY'
    nt.links.new(add_a.outputs[0], mul_a.inputs[0]); nt.links.new(n_lo.outputs["Fac"], mul_a.inputs[1])

    rmp_a = nt.nodes.new("ShaderNodeValToRGB")
    rmp_a.color_ramp.elements[0].position = 0.30; rmp_a.color_ramp.elements[0].color = (0, 0, 0, 1)
    rmp_a.color_ramp.elements[1].position = 0.60; rmp_a.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1)
    nt.links.new(mul_a.outputs[0], rmp_a.inputs["Fac"])

    mix_wf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rmp_a.outputs["Color"], mix_wf.inputs["Fac"])
    nt.links.new(bsdf_w.outputs["BSDF"], mix_wf.inputs[1])
    nt.links.new(mix_fm.outputs["Shader"], mix_wf.inputs[2])

    # Delicate Ragged Edge Shredding + Scene 5 Upper-Tower Clear Fade (leaves rocky ledges streaming!)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mp_clr_z = nt.nodes.new("ShaderNodeMapRange"); mp_clr_z.clamp = True; mp_clr_z.interpolation_type = 'SMOOTHSTEP'
    mp_clr_z.inputs["From Min"].default_value = 13.5; mp_clr_z.inputs["From Max"].default_value = 19.5
    nt.links.new(sep.outputs["Z"], mp_clr_z.inputs["Value"])

    val_clr = nt.nodes.new("ShaderNodeValue"); val_clr.name = "Scene5_Tower_Clear"
    for f, v in [(1, 0.0), (1390, 0.0), (1520, 1.0), (1800, 1.0)]:
        val_clr.outputs[0].default_value = v; val_clr.outputs[0].keyframe_insert("default_value", frame=f)

    mul_clr = nt.nodes.new("ShaderNodeMath"); mul_clr.operation = 'MULTIPLY'
    nt.links.new(mp_clr_z.outputs["Result"], mul_clr.inputs[0]); nt.links.new(val_clr.outputs[0], mul_clr.inputs[1])

    mix_out = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul_clr.outputs[0], mix_out.inputs["Fac"])
    nt.links.new(mix_wf.outputs["Shader"], mix_out.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_out.inputs[2])
    nt.links.new(mix_out.outputs["Shader"], out.inputs["Surface"])
    mats["liquid"] = mat_liq

    # 2. REAL Volumetric Sea-Spray / Mist Explosion Shader (Mantaflow GAS density!)
    mat_mist = bpy.data.materials.new("Mat_Real_SprayMist_Volume")
    nt = mat_mist.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.78, 0.83, 0.87, 1.0)  # realistic natural misty sea-spray!
    pvol.inputs["Anisotropy"].default_value = 0.45               # soft forward-scattering spray sheen!
    nt.links.new(pvol.outputs["Volume"], out.inputs["Volume"])

    attr_d = nt.nodes.new("ShaderNodeAttribute"); attr_d.attribute_name = "density"
    # Soft gamma/power on density for crisp wispy edges + dense turbulent spray cores!
    pow_d = nt.nodes.new("ShaderNodeMath"); pow_d.operation = 'POWER'
    pow_d.inputs[1].default_value = 1.25
    nt.links.new(attr_d.outputs["Fac"], pow_d.inputs[0])

    mul_d = nt.nodes.new("ShaderNodeMath"); mul_d.operation = 'MULTIPLY'
    mul_d.inputs[1].default_value = 0.42                         # dramatic volumetric La Jument sea-spray density!
    nt.links.new(pow_d.outputs[0], mul_d.inputs[0])
    nt.links.new(mul_d.outputs[0], pvol.inputs["Density"])
    mats["spray_mist"] = mat_mist

    # 3. Zero-Emission Physical Motion-Blurred Water Droplets (NO snow-confetti glow!)
    mat_drop = bpy.data.materials.new("Mat_Real_Splash_Droplets")
    nt = mat_drop.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.80, 0.84, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.90
    bsdf.inputs["Alpha"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = 0.0  # CRITICAL: ONLY glints from real beam & lightning!
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["droplets"] = mat_drop

    return mats


def build_shared_watertight_collider(col_fluid):
    """Build smooth watertight collider matching Basalt_SeaStack_Hero + Monolithic Lighthouse Bastion & Tower."""
    bm = bmesh.new()

    # Copy solid closed basalt sea stack
    src = bpy.data.objects["Basalt_SeaStack_Hero"]
    ev = src.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m_tmp = ev.to_mesh()
    m_tmp.transform(src.matrix_world)
    bm.from_mesh(m_tmp)
    ev.to_mesh_clear()

    # Add solid bastion cylinder + flared granite tower shaft up to gallery
    z_s = [7.0, 10.5, 13.0, 13.5, 16.0, 20.0, 25.0, 30.0, 34.4, 35.4, 37.2]
    r_s = [8.4, 8.0, 7.6, tower_radius_at_z(13.5), tower_radius_at_z(16.0),
           tower_radius_at_z(20.0), tower_radius_at_z(25.0), tower_radius_at_z(30.0),
           tower_radius_at_z(34.4), 4.35, 2.92]
    segs = 32
    rings = [[bm.verts.new((rc*math.cos(2*math.pi*k/segs), rc*math.sin(2*math.pi*k/segs), zc)) for k in range(segs)]
             for zc, rc in zip(z_s, r_s)]
    for ir in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir+1][kn], rings[ir+1][k]))
    bm.faces.new(rings[-1])
    bm.faces.new(list(reversed(rings[0])))

    col_obj = create_mesh_object("Fluid_Collider_V2", bm, col_fluid, None, smooth=False)
    col_obj.hide_render = True
    col_obj.hide_viewport = False
    col_obj.display_type = 'WIRE'
    me = col_obj.modifiers.new("Fluid_Effector", 'FLUID')
    me.fluid_type = 'EFFECTOR'
    me.effector_settings.effector_type = 'COLLISION'
    me.effector_settings.surface_distance = 0.0
    me.effector_settings.use_plane_init = False
    me.effector_settings.subframes = 1
    return col_obj


def build_and_bake_flip_liquid(col_fluid, mats):
    """Build & bake sharp non-blobby Mantaflow FLIP Liquid collision (F880..1660)."""
    # Sculpted jagged wave-front inflow (Z=0..26m, organic wedge — NOT a rectangular box!)
    bm_inf = bmesh.new()
    ret = bmesh.ops.create_icosphere(bm_inf, subdivisions=4, radius=1.0)
    for v in ret["verts"]:
        p = v.co
        x = p.x * 27.0
        zn = (p.z + 1.0) * 0.5
        h_lat = 26.5 * (0.45 + 0.55 * max(0.0, 1.0 - p.x * p.x))
        z = zn * h_lat
        y = -25.5 + p.y * 4.5 + (zn ** 1.8) * 6.5 - 0.008 * x * x
        z += noise.noise(Vector((x * 0.14 + 2.1, z * 0.18, 1.4))) * 3.5 * zn
        y += noise.noise(Vector((x * 0.12, z * 0.15 + 3.8, 0.6))) * 2.4
        v.co = Vector((x, y, max(0.2, z)))

    inflow = create_mesh_object("Fluid_Inflow_WaveWall", bm_inf, col_fluid, None, smooth=True)
    inflow.hide_render = True; inflow.hide_viewport = False; inflow.display_type = 'WIRE'
    mi = inflow.modifiers.new("Fluid_Inflow", 'FLUID')
    mi.fluid_type = 'FLOW'
    fs = mi.flow_settings
    fs.flow_type = 'LIQUID'
    fs.flow_behavior = 'INFLOW'
    fs.use_initial_velocity = True
    fs.velocity_coord = (0.0, 31.0, 6.8)
    fs.subframes = 1
    for f, on_v in [(875, False), (880, True), (1005, True), (1010, False), (1700, False)]:
        fs.use_inflow = on_v
        inflow.keyframe_insert(data_path=f'modifiers["{mi.name}"].flow_settings.use_inflow', frame=f)

    # Liquid Domain (74 x 70 x 58m, open sides & top!)
    bm_d = bmesh.new()
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 27.0)) @ Matrix.Diagonal((74.0, 70.0, 58.0, 1.0)))
    dom = create_mesh_object("Fluid_Liquid_Impact", bm_d, col_fluid, mats["liquid"], smooth=True)
    md = dom.modifiers.new("Fluid_Domain", 'FLUID')
    md.fluid_type = 'DOMAIN'
    ds = md.domain_settings
    ds.domain_type = 'LIQUID'

    cache_dir = os.path.join(config.CACHE_DIR, "v2_flip_liquid")
    os.makedirs(cache_dir, exist_ok=True)
    ds.cache_directory = cache_dir
    ds.cache_type = 'ALL'
    ds.cache_frame_end = 1660
    ds.cache_frame_start = 880
    ds.cache_data_format = 'OPENVDB'
    ds.cache_mesh_format = 'BOBJECT'

    ds.resolution_max = 104
    ds.use_mesh = True
    ds.mesh_scale = 2
    ds.mesh_particle_radius = 0.88   # Ultra-crisp shredded sheets & liquid splashes!
    ds.mesh_smoothen_pos = 0
    ds.mesh_smoothen_neg = 0
    ds.mesh_concave_upper = 2.0
    ds.mesh_concave_lower = 0.3

    ds.use_collision_border_front = False
    ds.use_collision_border_back = False
    ds.use_collision_border_left = False
    ds.use_collision_border_right = False
    ds.use_collision_border_top = False
    ds.use_collision_border_bottom = True
    ds.flip_ratio = 0.97
    ds.cfl_condition = 3.5
    ds.timesteps_max = 4
    ds.use_spray_particles = False
    ds.use_foam_particles = False
    ds.use_bubble_particles = False

    for f in range(880, 1665, 10):
        ts = config.time_scale_at_video_sec((f - 1) / float(config.FPS))
        if f > 1280:
            ts = min(1.35, ts * 1.25)
        ds.time_scale = ts
        dom.keyframe_insert(data_path=f'modifiers["{md.name}"].domain_settings.time_scale', frame=f)

    # Bake FLIP Liquid!
    bpy.context.view_layer.objects.active = dom
    dom.select_set(True)
    print("Baking V2 Sharp FLIP Liquid (res=104, rad=0.88, F880..1660)...", flush=True)
    t0 = time.time()
    bpy.ops.fluid.bake_all()
    print(f"V2 FLIP LIQUID BAKE COMPLETE in {(time.time()-t0)/60.0:.2f} min!", flush=True)

    # Hide before F884 and after F1660
    for f, hv in [(1, True), (882, True), (884, False), (1658, False), (1662, True), (1800, True)]:
        dom.hide_render = hv; dom.keyframe_insert("hide_render", frame=f)

    # Disable Liquid inflow viewport visibility after bake so it won't interfere with GAS solver!
    inflow.hide_viewport = True
    return dom


def build_and_bake_volumetric_spray_mist(col_fluid, mats):
    """Build & bake REAL Mantaflow Volumetric Sea-Spray / Mist GAS Simulation (res=88, noise_scale=2)!
    Erupts 55m upward on wave collision and tears leeward (+Y) in realistic cauliflower ocean spray plumes!"""

    # 1. Hurricane Gale Wind + Turbulence Force Fields affecting the GAS spray mist!
    bpy.ops.object.effector_add(type='WIND', location=(0.0, -45.0, 25.0))
    wind = bpy.context.active_object
    wind.name = "Mist_Hurricane_Wind"
    wind.rotation_euler = (math.radians(-90.0), 0.0, math.radians(-10.0))  # blows fiercely along +Y (and slight +X)!
    wind.field.strength = 26.0
    wind.field.noise = 3.5
    link_to_collection(wind, col_fluid)

    bpy.ops.object.effector_add(type='TURBULENCE', location=(0.0, 0.0, 28.0))
    turb = bpy.context.active_object
    turb.name = "Mist_Spray_Turbulence"
    turb.field.strength = 14.0
    turb.field.size = 6.5
    turb.field.flow = 1.5
    link_to_collection(turb, col_fluid)

    # 2. Curved Impact Spray Mist Emitter wrapping the waveward cliff prow & granite lighthouse face!
    bm_em = bmesh.new()
    # Semicircular rocky prow & tower front impact zone (Y=-18..-4m, X=-24..+24m, Z=4..28m)
    for i in range(18):
        ang = math.radians(-165.0 + i * (150.0 / 17.0))
        r = 12.0 + 4.0 * abs(math.cos(ang))
        x = r * math.cos(ang)
        y = r * math.sin(ang) - 2.5
        z_top = 26.0 - 10.0 * abs(math.cos(ang))
        bmesh.ops.create_icosphere(
            bm_em, subdivisions=2, radius=3.4,
            matrix=Matrix.Translation((x, y, 0.5 * (4.0 + z_top))) @ Matrix.Diagonal((1.2, 0.8, (z_top - 4.0) / 6.5, 1.0))
        )
    em_obj = create_mesh_object("Mist_Flow_Impact_Burst", bm_em, col_fluid, None, smooth=False)
    em_obj.hide_render = True; em_obj.hide_viewport = False; em_obj.display_type = 'WIRE'

    mf = em_obj.modifiers.new("Gas_Inflow", 'FLUID')
    mf.fluid_type = 'FLOW'
    fs = mf.flow_settings
    fs.flow_type = 'SMOKE'
    fs.flow_behavior = 'INFLOW'
    fs.density = 2.6
    fs.temperature = -0.15            # cool heavy ocean mist arches up & naturally cascades down!
    fs.use_initial_velocity = True
    fs.velocity_coord = (0.0, 24.0, 32.0)  # explosive 55m skyward + leeward spray fountain!
    fs.velocity_random = 0.85
    fs.subframes = 1

    # Keyframe spray mist burst: explosive eruption F912..1115 -> shuts off so plumes drift & clear in Scene 5!
    for f, on_v in [(900, False), (912, True), (1110, True), (1120, False), (1680, False)]:
        fs.use_inflow = on_v
        em_obj.keyframe_insert(data_path=f'modifiers["{mf.name}"].flow_settings.use_inflow', frame=f)

    # 3. Mantaflow Volumetric Spray Mist GAS Domain (80m X x 106m Y x 66m Z!)
    bm_gd = bmesh.new()
    bmesh.ops.create_cube(
        bm_gd, size=1.0,
        matrix=Matrix.Translation((0.0, 14.0, 31.0)) @ Matrix.Diagonal((80.0, 106.0, 66.0, 1.0))
    )
    gdom = create_mesh_object("Fluid_SprayMist_Domain", bm_gd, col_fluid, mats["spray_mist"], smooth=False)
    gdom.display_type = 'WIRE'
    mg = gdom.modifiers.new("Gas_Domain", 'FLUID')
    mg.fluid_type = 'DOMAIN'
    ds = mg.domain_settings
    ds.domain_type = 'GAS'

    g_cache = os.path.join(config.CACHE_DIR, "v2_gas_spray_mist")
    os.makedirs(g_cache, exist_ok=True)
    ds.cache_directory = g_cache
    ds.cache_type = 'ALL'
    ds.cache_frame_end = 1660
    ds.cache_frame_start = 905
    ds.cache_data_format = 'OPENVDB'

    # High-detail billowing cauliflower spray mist!
    ds.resolution_max = 88
    ds.use_noise = True
    ds.noise_scale = 2                # Effective 176-voxel volumetric ocean spray detail!
    ds.noise_strength = 1.65
    ds.vorticity = 2.4
    ds.alpha = 0.002                  # Subtle gravity pull on heavy wet sea spray
    ds.beta = 0.05
    ds.use_dissolve_smoke = True
    ds.dissolve_speed = 55            # Gradually evaporates naturally into storm wind in Scene 5!
    ds.use_dissolve_smoke_log = True
    ds.use_adaptive_domain = True
    ds.adapt_margin = 4

    # Open side & top boundaries so spray blows freely leeward!
    ds.use_collision_border_front = False
    ds.use_collision_border_back = False
    ds.use_collision_border_left = False
    ds.use_collision_border_right = False
    ds.use_collision_border_top = False
    ds.use_collision_border_bottom = True

    # Synchronize Gas time_scale cleanly to slow-mo Scene 4 -> lively wind-clearing Scene 5!
    for f in range(905, 1665, 10):
        ts = config.time_scale_at_video_sec((f - 1) / float(config.FPS))
        if f > 1280:
            ts = min(1.4, ts * 1.3)
        ds.time_scale = ts
        gdom.keyframe_insert(data_path=f'modifiers["{mg.name}"].domain_settings.time_scale', frame=f)

    # Bake Volumetric Sea-Spray Mist GAS Simulation!
    bpy.context.view_layer.objects.active = gdom
    gdom.select_set(True)
    print("Baking V2 Volumetric Sea-Spray Mist GAS Sim (res=88 + 2x noise, F905..1660)...", flush=True)
    t0 = time.time()
    bpy.ops.fluid.bake_all()
    print(f"V2 VOLUMETRIC SPRAY MIST BAKE COMPLETE in {(time.time()-t0)/60.0:.2f} min!", flush=True)

    # Hide domain before F908 and after F1660
    for f, hv in [(1, True), (906, True), (908, False), (1658, False), (1662, True), (1800, True)]:
        gdom.hide_render = hv; gdom.keyframe_insert("hide_render", frame=f)

    return gdom


def build_subtle_motion_blurred_droplets(col_fx, mats):
    """Restrained 12,000 tiny non-emissive physical droplets inside the spray plume.
    Zero Emission + Cycles Motion Blur -> realistic streaking glint ONLY in beam & lightning,
    ZERO glowing white snow-confetti!"""
    bm_d = bmesh.new()
    bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=0.026)  # realistic 2.6cm water droplets!
    d_inst = create_mesh_object("Inst_Real_Splash_Drop", bm_d, col_fx, mats["droplets"], smooth=True)
    d_inst.hide_render = True; d_inst.hide_viewport = True; d_inst.visible_shadow = False
    d_inst.location = (0, 0, -500)

    rng = random.Random(942)
    n_pts = 12000
    bm = bmesh.new()
    vels, delays, scales = [], [], []
    for _ in range(n_pts):
        ang = rng.uniform(-math.pi * 0.90, -math.pi * 0.10)
        z0 = rng.uniform(5.0, 32.0)
        r0 = rng.uniform(4.6, 14.5)
        bm.verts.new((r0 * math.cos(ang), r0 * math.sin(ang) - 1.0, z0))
        vx = math.cos(ang) * rng.uniform(8.0, 26.0) + rng.uniform(-4.0, 4.0)
        vy = rng.uniform(12.0, 34.0)
        vz = rng.uniform(14.0, 38.0)
        vels.append((vx, vy, vz))
        delays.append(rng.uniform(0.0, 1.25))
        scales.append(rng.uniform(0.45, 1.55))

    obj = create_mesh_object("Impact_Real_Droplets", bm, col_fx, mats["droplets"], smooth=False)
    obj.visible_shadow = False
    mesh = obj.data
    av = mesh.attributes.new("init_vel", 'FLOAT_VECTOR', 'POINT')
    ad = mesh.attributes.new("birth_delay", 'FLOAT', 'POINT')
    asc = mesh.attributes.new("p_scale", 'FLOAT', 'POINT')
    for i in range(n_pts):
        av.data[i].vector = vels[i]; ad.data[i].value = delays[i]; asc.data[i].value = scales[i]

    t0_hit = config.phys_time(922)
    ng = bpy.data.node_groups.new("GN_Real_Splash_Droplets", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes, links = ng.nodes, ng.links
    gin = nodes.new("NodeGroupInput"); gout = nodes.new("NodeGroupOutput")
    val_tp = nodes.new("ShaderNodeValue"); val_tp.name = "Burst_PhysTime"

    nv = nodes.new("GeometryNodeInputNamedAttribute"); nv.data_type = 'FLOAT_VECTOR'; nv.inputs["Name"].default_value = "init_vel"
    nd = nodes.new("GeometryNodeInputNamedAttribute"); nd.data_type = 'FLOAT'; nd.inputs["Name"].default_value = "birth_delay"
    ns = nodes.new("GeometryNodeInputNamedAttribute"); ns.data_type = 'FLOAT'; ns.inputs["Name"].default_value = "p_scale"

    sub1 = nodes.new("ShaderNodeMath"); sub1.operation = 'SUBTRACT'; sub1.inputs[1].default_value = t0_hit
    links.new(val_tp.outputs[0], sub1.inputs[0])
    dt_raw = nodes.new("ShaderNodeMath"); dt_raw.operation = 'SUBTRACT'
    links.new(sub1.outputs[0], dt_raw.inputs[0]); links.new(nd.outputs["Attribute"], dt_raw.inputs[1])
    dt_c = nodes.new("ShaderNodeMath"); dt_c.operation = 'MAXIMUM'; dt_c.inputs[1].default_value = 0.0
    links.new(dt_raw.outputs[0], dt_c.inputs[0])

    den = nodes.new("ShaderNodeMath"); den.operation = 'MULTIPLY_ADD'; den.inputs[1].default_value = 0.36; den.inputs[2].default_value = 1.0
    links.new(dt_c.outputs[0], den.inputs[0])
    dt_d = nodes.new("ShaderNodeMath"); dt_d.operation = 'DIVIDE'
    links.new(dt_c.outputs[0], dt_d.inputs[0]); links.new(den.outputs[0], dt_d.inputs[1])

    vdisp = nodes.new("ShaderNodeVectorMath"); vdisp.operation = 'SCALE'
    links.new(nv.outputs["Attribute"], vdisp.inputs[0]); links.new(dt_d.outputs[0], vdisp.inputs["Scale"])
    dt2 = nodes.new("ShaderNodeMath"); dt2.operation = 'MULTIPLY'
    links.new(dt_c.outputs[0], dt2.inputs[0]); links.new(dt_c.outputs[0], dt2.inputs[1])
    gdisp = nodes.new("ShaderNodeVectorMath"); gdisp.operation = 'SCALE'; gdisp.inputs[0].default_value = (1.0, 4.2, -4.905)
    links.new(dt2.outputs[0], gdisp.inputs["Scale"])
    tot = nodes.new("ShaderNodeVectorMath"); tot.operation = 'ADD'
    links.new(vdisp.outputs[0], tot.inputs[0]); links.new(gdisp.outputs[0], tot.inputs[1])

    sp = nodes.new("GeometryNodeSetPosition")
    links.new(gin.outputs[0], sp.inputs["Geometry"]); links.new(tot.outputs[0], sp.inputs["Offset"])

    born = nodes.new("ShaderNodeMath"); born.operation = 'GREATER_THAN'; born.inputs[1].default_value = 0.001
    links.new(dt_raw.outputs[0], born.inputs[0])
    yng = nodes.new("ShaderNodeMath"); yng.operation = 'LESS_THAN'; yng.inputs[1].default_value = 4.6
    links.new(dt_raw.outputs[0], yng.inputs[0])
    sel = nodes.new("ShaderNodeMath"); sel.operation = 'MULTIPLY'
    links.new(born.outputs[0], sel.inputs[0]); links.new(yng.outputs[0], sel.inputs[1])

    oi = nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = d_inst
    inst = nodes.new("GeometryNodeInstanceOnPoints")
    links.new(sp.outputs[0], inst.inputs["Points"])
    links.new(sel.outputs[0], inst.inputs["Selection"])
    links.new(oi.outputs["Geometry"], inst.inputs["Instance"])
    links.new(ns.outputs["Attribute"], inst.inputs["Scale"])

    smat = nodes.new("GeometryNodeSetMaterial"); smat.inputs["Material"].default_value = mats["droplets"]
    links.new(inst.outputs[0], smat.inputs["Geometry"])
    links.new(smat.outputs[0], gout.inputs[0])

    mod = obj.modifiers.new("Splash_Droplets_GN", 'NODES')
    mod.node_group = ng
    for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
        val_tp.outputs[0].default_value = config.phys_time(f)
        val_tp.outputs[0].keyframe_insert("default_value", frame=f)


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "v2_03_pre_fluid.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)

    col_fluid = get_or_create_collection("05_Fluid_Simulation")
    col_fx = get_or_create_collection("07_Rain_And_Atmosphere_FX")

    mats = build_impact_materials()
    build_shared_watertight_collider(col_fluid)
    build_and_bake_flip_liquid(col_fluid, mats)
    build_and_bake_volumetric_spray_mist(col_fluid, mats)
    build_subtle_motion_blurred_droplets(col_fx, mats)

    # Save complete V2 Master project right to Lighthouse_Storm.blend!
    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved V2 Photoreal Master with Dual Mantaflow Liquid + Volumetric Mist ->", config.BLEND_MAIN)


if __name__ == "__main__":
    main()
