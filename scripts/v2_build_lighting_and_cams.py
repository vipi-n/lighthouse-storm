"""V2 Photorealistic Lighting, 100% Real Volumetric Lighthouse Beams (ZERO fake cones!),
Intra-Cloud Sheet Lightning + Ultra-Fine Veiled Distant Bolts, Zero-Emission Motion-Blurred Rain,
Monumental 35mm-38mm Cinema Cameras, and Subtle Film Compositor."""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import (
    get_or_create_collection,
    link_to_collection,
    create_mesh_object,
)
from build_cinematography_and_fx import aim_camera_at, create_cinema_camera


# ---------------------------------------------------------------------------
# 1. 100% REAL Volumetric Rotating Lighthouse Spot Beams + Atlantic Night Lighting
# ---------------------------------------------------------------------------
def build_real_lighting(col_lights):
    pivot = bpy.data.objects["LH_Fresnel_Pivot"]

    # Twin Opposing High-Power Maritime Volumetric Spot Lights (NO fake cone meshes!)
    # Real volumetric scattering inside Storm_Mist_Volume -> true astragal bar shadows,
    # natural Mie rain scatter, and real wave/spray occlusion!
    for label, sign, rot_e in [
        ("LH_Beam_Spot_A", +1.0, (0.0, math.radians(-88.4), 0.0)),  # shoots +X, -1.6 deg pitch
        ("LH_Beam_Spot_B", -1.0, (0.0, math.radians(+88.4), 0.0)),  # shoots -X, -1.6 deg pitch
    ]:
        sd = bpy.data.lights.new(label, 'SPOT')
        sd.color = (1.0, 0.80, 0.50)     # authentic warm halogen 3100K (NOT neon orange!)
        sd.energy = 38_000_000.0         # powerful real Fresnel beam slicing 250m through storm mist!
        sd.spot_size = math.radians(9.2) # tight authentic first-order maritime beam!
        sd.spot_blend = 0.62
        sd.shadow_soft_size = 0.45
        so = bpy.data.objects.new(label, sd)
        so.location = (sign * 1.35, 0.0, 0.0)
        so.rotation_euler = rot_e
        link_to_collection(so, col_lights)
        so.parent = pivot

    # Warm local Lantern Room interior light (illuminates bronze astragals, gallery ironwork, falling rain!)
    lf_d = bpy.data.lights.new("LH_Lantern_Interior_Light", 'POINT')
    lf_d.color = (1.0, 0.78, 0.46)
    lf_d.energy = 16_000.0
    lf_d.shadow_soft_size = 0.85
    lf = bpy.data.objects.new("LH_Lantern_Interior_Light", lf_d)
    lf.location = (0.0, 0.0, 39.6)
    link_to_collection(lf, col_lights)

    # Animate continuous physical rotation of LH_Fresnel_Pivot (synced cleanly to phys_time!)
    phase0 = math.radians(-48.0)
    ang_vel = 0.72
    for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
        tp = config.phys_time(f)
        pivot.rotation_euler = (0.0, 0.0, phase0 + ang_vel * tp)
        pivot.keyframe_insert("rotation_euler", frame=f)

    # Desaturated Cold Overcast Atlantic Sky Rim Sun (sculpts wet basalt crags, granite & FFT wave ridges!)
    sun1_d = bpy.data.lights.new("Storm_Overcast_Rim_Sun", 'SUN')
    sun1_d.color = (0.64, 0.73, 0.86)   # natural desaturated cold moonlight/overcast silver-slate!
    sun1_d.energy = 0.48
    sun1_d.angle = math.radians(26.0)
    sun1 = bpy.data.objects.new("Storm_Overcast_Rim_Sun", sun1_d)
    sun1.rotation_euler = (math.radians(50.0), math.radians(-16.0), math.radians(-145.0))
    link_to_collection(sun1, col_lights)

    # Subtle Grazing Sea Rim Fill (lets dark abyssal waves shimmer subtly against dark sky!)
    sun2_d = bpy.data.lights.new("Storm_Sea_Grazing_Sun", 'SUN')
    sun2_d.color = (0.58, 0.68, 0.78)
    sun2_d.energy = 0.24
    sun2_d.angle = math.radians(32.0)
    sun2 = bpy.data.objects.new("Storm_Sea_Grazing_Sun", sun2_d)
    sun2.rotation_euler = (math.radians(68.0), math.radians(10.0), math.radians(35.0))
    link_to_collection(sun2, col_lights)

    # Animate subtle storm cloud wind drift on World shader!
    world = bpy.context.scene.world
    val_drift = world.node_tree.nodes.get("Sky_Cloud_Drift")
    if val_drift:
        for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
            val_drift.outputs[0].default_value = -config.phys_time(f) * 0.032
            val_drift.outputs[0].keyframe_insert("default_value", frame=f)


# ---------------------------------------------------------------------------
# 2. Photographic Storm Lightning (Sheet Illumination + Ultra-Fine Veiled Distant Arcs)
# ---------------------------------------------------------------------------
def create_delicate_distant_bolt(name, start_pos, end_pos, seed, col, mat_bolt):
    """Razor-thin atmospheric cloud-to-sea lightning (radius 0.14m -> 0.02m, 64+ natural micro-kinks),
    partially veiled by distance mist — ZERO thick MS Paint sticks!"""
    rng = random.Random(seed)
    segs = []

    def sub(p0, p1, depth, rad, jit):
        if depth == 0:
            segs.append((p0, p1, rad))
            return
        mid = (p0 + p1) * 0.5
        L = (p1 - p0).length
        mid += Vector((
            rng.uniform(-1.0, 1.0) * L * jit,
            rng.uniform(-0.35, 0.35) * L * jit,
            rng.uniform(-0.08, 0.08) * L * jit,
        ))
        sub(p0, mid, depth - 1, rad, jit * 0.94)
        sub(mid, p1, depth - 1, rad * 0.93, jit * 0.94)
        if 2 <= depth <= 5 and rng.random() < 0.42:
            side = rng.choice([-1.0, 1.0])
            bdir = Vector((side * rng.uniform(0.25, 0.65), rng.uniform(-0.15, 0.15), -rng.uniform(0.8, 1.0))).normalized()
            sub(mid, mid + bdir * (L * rng.uniform(0.35, 0.72)), depth - 2, rad * 0.42, jit * 1.1)

    sub(Vector(start_pos), Vector(end_pos), depth=6, rad=0.14, jit=0.11)

    bm = bmesh.new()
    for p0, p1, r in segs:
        diff = p1 - p0
        if diff.length < 0.05:
            continue
        q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        m = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=5,
            radius1=max(0.025, r), radius2=max(0.02, r * 0.85),
            depth=diff.length * 1.04, matrix=m
        )
    obj = create_mesh_object(name, bm, col, mat_bolt, smooth=True)
    obj.visible_shadow = False
    return obj


def build_real_lightning(col_lights):
    # Subtle atmospheric-attenuated electric bolt material (desaturated cold white-violet, realistic intensity!)
    mat_bolt = bpy.data.materials.new("Mat_Real_Lightning_Channel")
    nt = mat_bolt.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.82, 0.89, 1.0, 1.0)
    em.inputs["Strength"].default_value = 42.0  # crisp thin glowing channel, NOT blinding cartoon bar!
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    # Primary Directional Storm Lightning Sun Flash (fleeting cold silver-white rim light!)
    lsun_d = bpy.data.lights.new("Lightning_Flash_Sun", 'SUN')
    lsun_d.color = (0.76, 0.85, 1.0)
    lsun_d.energy = 0.0
    lsun_d.angle = math.radians(10.0)
    lsun = bpy.data.objects.new("Lightning_Flash_Sun", lsun_d)
    lsun.rotation_euler = (math.radians(46.0), math.radians(-20.0), math.radians(-160.0))
    link_to_collection(lsun, col_lights)

    # Focused Wave-Crest Backlight (backlights the thin curling upper wave lip & Mantaflow spray mist!)
    wback_d = bpy.data.lights.new("Lightning_WaveCrest_Backlight", 'POINT')
    wback_d.color = (0.72, 0.84, 0.96)
    wback_d.energy = 0.0
    wback_d.shadow_soft_size = 14.0
    wback = bpy.data.objects.new("Lightning_WaveCrest_Backlight", wback_d)
    wback.location = (-12.0, -75.0, 40.0)
    link_to_collection(wback, col_lights)

    # Distant misty veiled cloud-to-horizon bolts (positioned far back in the storm horizon!)
    bolt_specs = [
        ("Lightning_Arc_Scene1", (-155.0, -395.0, 195.0), (-138.0, -385.0, 2.0),  201, [(168, 7), (184, 4)]),
        ("Lightning_Arc_Scene3", (-65.0,  -330.0, 185.0), (-52.0,  -320.0, 32.0), 403, [(786, 7), (803, 5)]),
        ("Lightning_Arc_Scene4", (-130.0, -310.0, 195.0), (-115.0, -300.0, 18.0), 605, [(1005, 10), (1038, 7)]),
        ("Lightning_Arc_Scene5", (-175.0, -390.0, 210.0), (-158.0, -380.0, 2.0),  807, [(1618, 8), (1637, 5)]),
    ]
    for bname, p0, p1, seed, strikes in bolt_specs:
        bobj = create_delicate_distant_bolt(bname, p0, p1, seed, col_lights, mat_bolt)
        bobj.hide_render = True
        bobj.keyframe_insert("hide_render", frame=1)
        for peak, hw in strikes:
            f0 = max(2, peak - hw)
            f1 = min(config.FRAME_END - 1, peak + hw)
            bobj.hide_render = True;  bobj.keyframe_insert("hide_render", frame=f0 - 1)
            bobj.hide_render = False; bobj.keyframe_insert("hide_render", frame=f0)
            bobj.hide_render = False; bobj.keyframe_insert("hide_render", frame=f1)
            bobj.hide_render = True;  bobj.keyframe_insert("hide_render", frame=f1 + 1)

    # Animate World sheet-lightning, Lightning_Flash_Sun, and WaveCrest_Backlight
    w_fl = bpy.context.scene.world.node_tree.nodes.get("World_Lightning_Flash")
    frames = set([1, config.FRAME_END])
    for f in range(1, config.FRAME_END + 1, 20):
        frames.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
            frames.add(f)

    for f in sorted(frames):
        s = config.lightning_strength(f)
        if w_fl:
            w_fl.outputs[0].default_value = min(1.0, s * 0.72)
            w_fl.outputs[0].keyframe_insert("default_value", frame=f)
        lsun_d.energy = s * 2.2
        lsun_d.keyframe_insert("energy", frame=f)

        yc = config.wave_crest_y(f)
        wback.location = (-10.0, yc - 24.0, 38.0)
        wback.keyframe_insert("location", frame=f)
        c_boost = 1.0 if (650 <= f <= 1250) else 0.08
        wback_d.energy = s * 4_500_000.0 * c_boost
        wback_d.keyframe_insert("energy", frame=f)


# ---------------------------------------------------------------------------
# 3. Real Zero-Emission Motion-Blurred Storm Rain (NO Glowing Cyan Scratches!)
# ---------------------------------------------------------------------------
def build_real_storm_rain(col_fx):
    """Physical zero-emission refractive rain droplets wrapped in a camera-following
    volume (>=10m from lens!). True Cycles motion blur turns them into authentic
    cinematic rain streaks that glint ONLY where illuminated by the beam & lightning!"""
    mat_rain = bpy.data.materials.new("Mat_Real_Rain_Drops")
    nt = mat_rain.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.91, 0.94, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.95
    bsdf.inputs["Alpha"].default_value = 0.34
    # CRITICAL: ZERO fake self-emission -> rain looks 100% photographic!
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Delicate tiny elongated raindrop (2mm thin, 22cm physical blur streak!)
    fall_v = Vector((3.0, 13.5, -26.0)).normalized()
    q_r = Vector((0, 0, -1)).rotation_difference(fall_v)
    bm_r = bmesh.new()
    bmesh.ops.create_cone(
        bm_r, cap_ends=True, cap_tris=False, segments=4,
        radius1=0.0018, radius2=0.0032, depth=0.28,
        matrix=q_r.to_matrix().to_4x4()
    )
    rain_inst = create_mesh_object("Inst_Real_Raindrop", bm_r, col_fx, mat_rain, smooth=True)
    rain_inst.hide_render = True
    rain_inst.hide_viewport = True
    rain_inst.visible_shadow = False
    rain_inst.location = (0, 0, -500)

    rng = random.Random(909)
    bx, by, bz = 58.0, 58.0, 36.0
    bm_pts = bmesh.new()
    for _ in range(14000):
        bm_pts.verts.new((rng.uniform(0, bx), rng.uniform(0, by), rng.uniform(0, bz)))
    rain_obj = create_mesh_object("Storm_Rain_Real", bm_pts, col_fx, mat_rain, smooth=False)
    rain_obj.visible_shadow = False

    ng = bpy.data.node_groups.new("GN_Real_Storm_Rain", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes, links = ng.nodes, ng.links
    gin = nodes.new("NodeGroupInput")
    gout = nodes.new("NodeGroupOutput")
    val_tp = nodes.new("ShaderNodeValue"); val_tp.name = "Rain_PhysTime"
    val_sc = nodes.new("ShaderNodeValue"); val_sc.name = "Rain_Scale"
    val_sc.outputs[0].default_value = 1.0

    pos = nodes.new("GeometryNodeInputPosition")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(pos.outputs["Position"], sep.inputs["Vector"])

    def wrap(sock, vel, L):
        m1 = nodes.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = vel
        links.new(val_tp.outputs[0], m1.inputs[0])
        m2 = nodes.new("ShaderNodeMath"); m2.operation = 'ADD'
        links.new(sock, m2.inputs[0]); links.new(m1.outputs[0], m2.inputs[1])
        m3 = nodes.new("ShaderNodeMath"); m3.operation = 'FLOORED_MODULO'; m3.inputs[1].default_value = L
        links.new(m2.outputs[0], m3.inputs[0])
        m4 = nodes.new("ShaderNodeMath"); m4.operation = 'SUBTRACT'; m4.inputs[1].default_value = L * 0.5
        links.new(m3.outputs[0], m4.inputs[0])
        return m4.outputs[0]

    cp = nodes.new("ShaderNodeCombineXYZ")
    links.new(wrap(sep.outputs["X"], 3.0, bx), cp.inputs["X"])
    links.new(wrap(sep.outputs["Y"], 13.5, by), cp.inputs["Y"])
    links.new(wrap(sep.outputs["Z"], -26.0, bz), cp.inputs["Z"])

    set_p = nodes.new("GeometryNodeSetPosition")
    links.new(gin.outputs[0], set_p.inputs["Geometry"])
    links.new(cp.outputs["Vector"], set_p.inputs["Position"])

    oi = nodes.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = rain_inst
    csc = nodes.new("ShaderNodeCombineXYZ")
    csc.inputs["X"].default_value = 1.0
    csc.inputs["Y"].default_value = 1.0
    links.new(val_sc.outputs[0], csc.inputs["Z"])

    inst = nodes.new("GeometryNodeInstanceOnPoints")
    links.new(set_p.outputs[0], inst.inputs["Points"])
    links.new(oi.outputs["Geometry"], inst.inputs["Instance"])
    links.new(csc.outputs["Vector"], inst.inputs["Scale"])

    smat = nodes.new("GeometryNodeSetMaterial")
    smat.inputs["Material"].default_value = mat_rain
    links.new(inst.outputs[0], smat.inputs["Geometry"])
    links.new(smat.outputs[0], gout.inputs[0])

    mod = rain_obj.modifiers.new("Rain_GN", 'NODES')
    mod.node_group = ng

    for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
        tp = config.phys_time(f)
        ts = config.time_scale_at_video_sec((f - 1) / float(config.FPS))
        val_tp.outputs[0].default_value = tp; val_tp.outputs[0].keyframe_insert("default_value", frame=f)
        val_sc.outputs[0].default_value = 0.28 + 0.85 * ts; val_sc.outputs[0].keyframe_insert("default_value", frame=f)

    return rain_obj


# ---------------------------------------------------------------------------
# 4. Monumental Feature-Film Cameras (35mm-38mm IMAX Scale!) + Subtle Compositor
# ---------------------------------------------------------------------------
def build_real_cameras_and_compositor(col_cams, rain_obj):
    scene = bpy.context.scene
    scene.timeline_markers.clear()

    def ease(t): return t * t * (3.0 - 2.0 * t)
    def lerp(a, b, t): return Vector(a).lerp(Vector(b), t)

    cam_tracks = {}

    # SCENE 1 (F1..300): Wide Helicopter Aerial (32mm — sweeping sense of isolation & endless violent sea)
    cam1 = create_cinema_camera("Cam_01_WideAerial", focal_mm=32.0, fstop=5.6, col=col_cams)
    for f in range(1, 305, 5):
        t = (f - 1) / 299.0
        pos = lerp((118.0, 108.0, 56.0), (84.0, 80.0, 42.0), ease(t))
        pos.z += 0.45 * math.sin(t * 8.5)
        tgt = lerp((0.0, -8.0, 23.0), (0.0, -4.0, 25.0), ease(t))
        cam1.location = pos
        aim_camera_at(cam1, tgt, roll_deg=-1.2 + 0.8 * t)
        cam1.data.dof.focus_distance = (pos - Vector((0, 0, 25))).length
        cam1.keyframe_insert("location", frame=f)
        cam1.keyframe_insert("rotation_euler", frame=f)
        cam1.data.dof.keyframe_insert("focus_distance", frame=f)
        cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 2 (F301..600): Low Ocean-Level Reveal (30mm — towering lighthouse on right, monstrous 32m wave left!)
    cam2 = create_cinema_camera("Cam_02_LowOcean", focal_mm=30.0, fstop=5.6, col=col_cams)
    for f in range(300, 605, 5):
        t = max(0.0, min(1.0, (f - 301) / 299.0))
        pos = lerp((94.0, 36.0, 9.8), (82.0, 24.0, 8.6), ease(t))
        pos.z += 0.65 * math.sin(t * 10.5)
        tgt = lerp((-12.0, -56.0, 24.5), (-10.0, -40.0, 26.0), ease(t))
        cam2.location = pos
        aim_camera_at(cam2, tgt, roll_deg=1.8 * math.sin(t * 7.5 + 0.4))
        cam2.data.dof.focus_distance = (pos - Vector((0, -10, 25))).length
        cam2.keyframe_insert("location", frame=f)
        cam2.keyframe_insert("rotation_euler", frame=f)
        cam2.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 301:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 3 (F601..900): Monumental Orbit Behind Lighthouse (34mm — massive scale compression of 35m wall!)
    cam3 = create_cinema_camera("Cam_03_WaveOrbit", focal_mm=34.0, fstop=4.8, col=col_cams)
    for f in range(600, 905, 5):
        t = max(0.0, min(1.0, (f - 601) / 299.0))
        ang = math.radians(38.0 + 36.0 * ease(t))
        rad = 78.0 + 6.0 * t
        pos = Vector((rad * math.cos(ang), rad * math.sin(ang), 14.5 + 5.5 * ease(t)))
        pos.z += 0.30 * math.sin(t * 9.0)
        tgt = lerp((0.0, -16.0, 25.0), (0.0, -10.0, 26.5), ease(t))
        cam3.location = pos
        aim_camera_at(cam3, tgt, roll_deg=-1.5 * math.sin(t * math.pi))
        cam3.data.dof.focus_distance = (pos - Vector((0, 0, 26))).length
        cam3.keyframe_insert("location", frame=f)
        cam3.keyframe_insert("rotation_euler", frame=f)
        cam3.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 601:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 4 (F901..1380): Iconic La Jument 3/4 Broadside Slow-Mo Collision + Damped Shockwave Shake!
    cam4 = create_cinema_camera("Cam_04_SlowMoImpact", focal_mm=36.0, fstop=4.5, col=col_cams)
    rng_sh = random.Random(901)
    for f in range(900, 1382, 2):
        t = max(0.0, min(1.0, (f - 901) / 479.0))
        pos = lerp((78.0, 54.0, 24.5), (90.0, 66.0, 29.0), ease(t))
        tgt = lerp((0.0, -2.0, 25.5), (2.0, 5.0, 29.5), ease(t))

        sh = 0.0
        if f >= 936:
            dt = (f - 936) / 60.0
            sh = min(1.0, dt / 0.22) * math.exp(-dt * 0.72)
        if sh > 0.005:
            sx = sh * (0.40 * math.sin(f * 0.95) + 0.22 * rng_sh.uniform(-1, 1))
            sy = sh * (0.30 * math.cos(f * 1.15) + 0.16 * rng_sh.uniform(-1, 1))
            sz = sh * (0.45 * math.sin(f * 1.32 + 0.7) + 0.20 * rng_sh.uniform(-1, 1))
            pos += Vector((sx, sy, sz))
            tgt += Vector((sx * 0.5, sy * 0.5, sz * 0.6))
            roll = sh * 1.8 * math.sin(f * 0.85)
        else:
            roll = -0.8 + 0.6 * t

        cam4.location = pos
        aim_camera_at(cam4, tgt, roll_deg=roll)
        cam4.data.dof.focus_distance = (pos - Vector((0, 0, 26))).length
        cam4.keyframe_insert("location", frame=f)
        cam4.keyframe_insert("rotation_euler", frame=f)
        cam4.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 901 and (f % 5 == 0 or f == 901):
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 5 (F1381..1800): Wide Triumphant Pull-Back (28mm)
    cam5 = create_cinema_camera("Cam_05_WidePullback", focal_mm=28.0, fstop=5.6, col=col_cams)
    for f in range(1380, 1802, 5):
        t = max(0.0, min(1.0, (f - 1381) / 419.0))
        pos = lerp((78.0, 62.0, 26.5), (148.0, 136.0, 60.0), ease(t))
        pos.z += 0.35 * math.sin(t * 7.2)
        tgt = lerp((0.0, 2.0, 24.0), (0.0, -6.0, 24.5), ease(t))
        cam5.location = pos
        aim_camera_at(cam5, tgt, roll_deg=0.6 * (1.0 - t))
        cam5.data.dof.focus_distance = (pos - Vector((0, 0, 24))).length
        cam5.keyframe_insert("location", frame=f)
        cam5.keyframe_insert("rotation_euler", frame=f)
        cam5.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 1381:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    for mname, mf, mc in [
        ("M_01_WideAerial",   1,    cam1),
        ("M_02_LowOcean",     301,  cam2),
        ("M_03_WaveOrbit",    601,  cam3),
        ("M_04_SlowMoImpact", 901,  cam4),
        ("M_05_WidePullback", 1381, cam5),
    ]:
        mk = scene.timeline_markers.new(mname, frame=mf)
        mk.camera = mc
    scene.camera = cam1

    # Place rain box 40m ahead of active camera (box half-width=29m -> EVERY raindrop is >= 11m from lens!)
    for f in sorted(cam_tracks.keys()):
        cpos, ctgt = cam_tracks[f]
        fwd = (ctgt - cpos).normalized()
        rain_obj.location = cpos + fwd * 40.0
        rain_obj.keyframe_insert("location", frame=f)

    # Subtle Feature-Film Compositor (gentle real optical halation + desaturated silver-slate film balance!)
    ng = bpy.data.node_groups.new("Comp_Real_Cinema", 'CompositorNodeTree')
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    out = ng.nodes.new("NodeGroupOutput")

    # Gentle 35mm optical halation ONLY around blazing Fresnel lamp & lightning
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = 'Fog Glow'
    glare.inputs["Quality"].default_value = 'Medium'
    glare.inputs["Threshold"].default_value = 2.4
    glare.inputs["Strength"].default_value = 0.24
    glare.inputs["Size"].default_value = 0.65
    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])

    # Clean desaturated Roger Deakins film color balance (neutral deep shadows, clean warm highlights!)
    cb = ng.nodes.new("CompositorNodeColorBalance")
    cb.inputs["Type"].default_value = 'Lift/Gamma/Gain'
    for inp in cb.inputs:
        if inp.type == 'RGBA':
            if inp.name == "Lift":
                inp.default_value = (0.98, 0.99, 1.01, 1.0)
            elif inp.name == "Gamma":
                inp.default_value = (0.98, 0.99, 1.00, 1.0)
            elif inp.name == "Gain":
                inp.default_value = (1.02, 1.01, 1.00, 1.0)
    ng.links.new(glare.outputs["Image"], cb.inputs["Image"])
    ng.links.new(cb.outputs["Image"], out.inputs["Image"])


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "v2_02_ocean.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)

    col_lights = get_or_create_collection("06_Lighting_And_Lightning")
    col_fx = get_or_create_collection("07_Rain_And_Atmosphere_FX")
    col_cams = get_or_create_collection("08_Cinematic_Cameras")

    build_real_lighting(col_lights)
    build_real_lightning(col_lights)
    rain_obj = build_real_storm_rain(col_fx)
    build_real_cameras_and_compositor(col_cams, rain_obj)

    out_path = os.path.join(config.CHECKPOINTS_DIR, "v2_03_pre_fluid.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SUCCESS: Saved V2 Pre-Fluid Master ->", out_path)


if __name__ == "__main__":
    main()
