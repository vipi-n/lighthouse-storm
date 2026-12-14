"""Build all 5 cinematic cameras + timeline markers, rotating golden lighthouse volumetric beam,
3D branching lightning bolts + synced storm flashes, camera-follow slanted rain Geometry Nodes,
subtle camera shake, and Blender 5.2 cinematic compositor."""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import (
    get_or_create_collection,
    link_to_collection,
    create_mesh_object,
)


# ---------------------------------------------------------------------------
# 1. Rotating Golden Lighthouse Volumetric Beam & Storm Lighting
# ---------------------------------------------------------------------------
def build_lighting_and_beam(col_lights):
    pivot = bpy.data.objects["LH_Fresnel_Pivot"]

    # A. Twin Opposing High-Power Volumetric Spot Beams (parented to LH_Fresnel_Pivot!)
    # Pivot center is at (0, 0, 38.65). Beams shine along +X and -X of pivot, tilted down 4.5 deg!
    beam_spots = []
    for label, sign, rot_euler in [
        ("LH_Beam_Spot_A", +1.0, (0.0, math.radians(85.2), 0.0)),   # points toward +X, slightly down
        ("LH_Beam_Spot_B", -1.0, (0.0, math.radians(-85.2), 0.0)),  # points toward -X, slightly down
    ]:
        sdata = bpy.data.lights.new(label, 'SPOT')
        sdata.color = (1.0, 0.72, 0.32)
        sdata.energy = 24_000_000.0
        sdata.spot_size = math.radians(14.5)
        sdata.spot_blend = 0.58
        sdata.shadow_soft_size = 0.65
        sobj = bpy.data.objects.new(label, sdata)
        sobj.location = (sign * 1.45, 0.0, 0.0)
        sobj.rotation_euler = rot_euler
        link_to_collection(sobj, col_lights)
        sobj.parent = pivot
        beam_spots.append(sobj)

    # B. Subtle Optical Volumetric Core Sheath Cones (enhances crisp dramatic beam shafts through rain
    # with zero hard edges via smooth Fresnel + axial falloff + turbulent mist noise!)
    mat_beam = bpy.data.materials.new("Mat_Lighthouse_Beam_Volumetric")
    nt = mat_beam.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (1.0, 0.78, 0.42, 1.0)
    pvol.inputs["Density"].default_value = 0.0
    pvol.inputs["Emission Color"].default_value = (1.0, 0.74, 0.32, 1.0)
    nt.links.new(pvol.outputs["Volume"], out.inputs["Volume"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Cone generated Z goes 0 (near lantern) -> 1 (far tip 165m away)
    # Radial distance from cone axis: sqrt((X-0.5)^2 + (Y-0.5)^2) * 2
    sub_x = nt.nodes.new("ShaderNodeMath")
    sub_x.operation = 'SUBTRACT'
    sub_x.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], sub_x.inputs[0])

    sub_y = nt.nodes.new("ShaderNodeMath")
    sub_y.operation = 'SUBTRACT'
    sub_y.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], sub_y.inputs[0])

    rx2 = nt.nodes.new("ShaderNodeMath")
    rx2.operation = 'MULTIPLY'
    nt.links.new(sub_x.outputs["Value"], rx2.inputs[0])
    nt.links.new(sub_x.outputs["Value"], rx2.inputs[1])

    ry2 = nt.nodes.new("ShaderNodeMath")
    ry2.operation = 'MULTIPLY'
    nt.links.new(sub_y.outputs["Value"], ry2.inputs[0])
    nt.links.new(sub_y.outputs["Value"], ry2.inputs[1])

    r_dist = nt.nodes.new("ShaderNodeMath")
    r_dist.operation = 'SQRT'
    add_r = nt.nodes.new("ShaderNodeMath")
    add_r.operation = 'ADD'
    nt.links.new(rx2.outputs["Value"], add_r.inputs[0])
    nt.links.new(ry2.outputs["Value"], add_r.inputs[1])
    nt.links.new(add_r.outputs["Value"], r_dist.inputs[0])

    # Normalize radial distance by local cone width (narrow at Z=0, wide at Z=1)
    # Cone radius ratio at Z: lerp(0.08, 0.50, Z)
    cone_w = nt.nodes.new("ShaderNodeMapRange")
    cone_w.inputs["From Min"].default_value = 0.0
    cone_w.inputs["From Max"].default_value = 1.0
    cone_w.inputs["To Min"].default_value = 0.085
    cone_w.inputs["To Max"].default_value = 0.49
    nt.links.new(sep.outputs["Z"], cone_w.inputs["Value"])

    r_norm = nt.nodes.new("ShaderNodeMath")
    r_norm.operation = 'DIVIDE'
    nt.links.new(r_dist.outputs["Value"], r_norm.inputs[0])
    nt.links.new(cone_w.outputs["Result"], r_norm.inputs[1])

    # Smooth Gaussian radial core fade (1 at beam centerline -> 0 cleanly inside cone wall!)
    rad_fade = nt.nodes.new("ShaderNodeMapRange")
    rad_fade.interpolation_type = 'SMOOTHSTEP'
    rad_fade.clamp = True
    rad_fade.inputs["From Min"].default_value = 0.05
    rad_fade.inputs["From Max"].default_value = 0.92
    rad_fade.inputs["To Min"].default_value = 1.0
    rad_fade.inputs["To Max"].default_value = 0.0
    nt.links.new(r_norm.outputs["Value"], rad_fade.inputs["Value"])

    rad_pow = nt.nodes.new("ShaderNodeMath")
    rad_pow.operation = 'POWER'
    rad_pow.inputs[1].default_value = 2.2
    nt.links.new(rad_fade.outputs["Result"], rad_pow.inputs[0])

    # Longitudinal inverse-square-like falloff (bright right out of lantern -> fading softly into dark mist)
    ax_fade = nt.nodes.new("ShaderNodeMapRange")
    ax_fade.interpolation_type = 'SMOOTHSTEP'
    ax_fade.clamp = True
    ax_fade.inputs["From Min"].default_value = 0.0
    ax_fade.inputs["From Max"].default_value = 1.0
    ax_fade.inputs["To Min"].default_value = 1.0
    ax_fade.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], ax_fade.inputs["Value"])

    ax_pow = nt.nodes.new("ShaderNodeMath")
    ax_pow.operation = 'POWER'
    ax_pow.inputs[1].default_value = 2.6
    nt.links.new(ax_fade.outputs["Result"], ax_pow.inputs[0])

    # Turbulent rain/mist wisps slicing across the beam!
    geom_b = nt.nodes.new("ShaderNodeNewGeometry")
    n_bw = nt.nodes.new("ShaderNodeTexNoise")
    n_bw.inputs["Scale"].default_value = 0.055
    n_bw.inputs["Detail"].default_value = 4.0
    nt.links.new(geom_b.outputs["Position"], n_bw.inputs["Vector"])
    map_bw = nt.nodes.new("ShaderNodeMapRange")
    map_bw.inputs["From Min"].default_value = 0.25
    map_bw.inputs["From Max"].default_value = 0.78
    map_bw.inputs["To Min"].default_value = 0.55
    map_bw.inputs["To Max"].default_value = 1.35
    map_bw.clamp = True
    nt.links.new(n_bw.outputs["Fac"], map_bw.inputs["Value"])

    m_em1 = nt.nodes.new("ShaderNodeMath")
    m_em1.operation = 'MULTIPLY'
    nt.links.new(rad_pow.outputs["Value"], m_em1.inputs[0])
    nt.links.new(ax_pow.outputs["Value"], m_em1.inputs[1])

    m_em2 = nt.nodes.new("ShaderNodeMath")
    m_em2.operation = 'MULTIPLY'
    nt.links.new(m_em1.outputs["Value"], m_em2.inputs[0])
    nt.links.new(map_bw.outputs["Result"], m_em2.inputs[1])

    m_em3 = nt.nodes.new("ShaderNodeMath")
    m_em3.operation = 'MULTIPLY'
    m_em3.inputs[1].default_value = 0.145  # subtle physically convincing optical glow!
    nt.links.new(m_em2.outputs["Value"], m_em3.inputs[0])
    nt.links.new(m_em3.outputs["Value"], pvol.inputs["Emission Strength"])

    # Create tapered cone meshes along +X and -X of pivot
    beam_len = 165.0
    for label, sign, rot_euler in [
        ("LH_Beam_VolCone_A", +1.0, (0.0, math.radians(94.8), 0.0)),
        ("LH_Beam_VolCone_B", -1.0, (0.0, math.radians(-94.8), 0.0)),
    ]:
        bm_bc = bmesh.new()
        # Local cone extending along +Z from Z=0 (r=1.35m) to Z=beam_len (r=21.5m)
        bmesh.ops.create_cone(
            bm_bc, cap_ends=True, cap_tris=False, segments=28,
            radius1=1.35, radius2=21.5, depth=beam_len,
            matrix=Matrix.Translation((0.0, 0.0, beam_len * 0.5))
        )
        bobj = create_mesh_object(label, bm_bc, col_lights, mat_beam, smooth=True)
        bobj.location = (sign * 1.4, 0.0, 0.0)
        bobj.rotation_euler = rot_euler
        bobj.parent = pivot
        bobj.visible_shadow = False
        bobj.display_type = 'WIRE'

    # Warm local Lantern Room glow light (lights up astragal bars, cupola underside, gallery railing, rain!)
    lfill_d = bpy.data.lights.new("LH_Lantern_Room_Fill", 'POINT')
    lfill_d.color = (1.0, 0.72, 0.34)
    lfill_d.energy = 85_000.0
    lfill_d.shadow_soft_size = 1.15
    lfill = bpy.data.objects.new("LH_Lantern_Room_Fill", lfill_d)
    lfill.location = (0.0, 0.0, 38.65)
    link_to_collection(lfill, col_lights)

    # Animate continuous physical rotation of LH_Fresnel_Pivot!
    # Angular velocity = 0.68 rad/s (~9.2s per full revolution -> twin beams sweep every ~4.6s!)
    # Phased nicely so the beam sweeps across Scene 1, lights wave in Scene 2/3, and cuts through Scene 4 spray!
    phase_start = math.radians(-25.0)
    ang_vel = 0.68
    for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
        tp = config.phys_time(f)
        pivot.rotation_euler = (0.0, 0.0, phase_start + ang_vel * tp)
        pivot.keyframe_insert("rotation_euler", frame=f)
    pivot.rotation_euler = (0.0, 0.0, phase_start + ang_vel * config.phys_time(config.FRAME_END))
    pivot.keyframe_insert("rotation_euler", frame=config.FRAME_END)

    # C. Base Storm Night Lighting (cinematic blue-grey storm sky rim + ocean bounce)
    sun_d = bpy.data.lights.new("Storm_Moon_Rim_Sun", 'SUN')
    sun_d.color = (0.48, 0.66, 0.94)
    sun_d.energy = 0.85
    sun_d.angle = math.radians(16.0)
    sun_obj = bpy.data.objects.new("Storm_Moon_Rim_Sun", sun_d)
    # Coming slightly from behind-left (-X, -Y) high in storm breaks -> dramatic wet rim edges!
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(-18.0), math.radians(-148.0))
    link_to_collection(sun_obj, col_lights)

    # Subtle cool sea-foam bounce light illuminating the rocky island & dark granite underside
    fill_d = bpy.data.lights.new("Storm_Sea_Bounce_Area", 'AREA')
    fill_d.shape = 'RECTANGLE'
    fill_d.size = 65.0
    fill_d.size_y = 65.0
    fill_d.color = (0.36, 0.56, 0.78)
    fill_d.energy = 140_000.0
    fill_obj = bpy.data.objects.new("Storm_Sea_Bounce_Area", fill_d)
    fill_obj.location = (28.0, 32.0, 26.0)
    fill_obj.rotation_euler = (math.radians(68.0), 0.0, math.radians(138.0))
    link_to_collection(fill_obj, col_lights)

    # Subtle rim accent light from the sea side so the dark approaching 35m wave face reads with liquid sheen!
    wrim_d = bpy.data.lights.new("Storm_Wave_Grazing_Sun", 'SUN')
    wrim_d.color = (0.42, 0.64, 0.86)
    wrim_d.energy = 0.45
    wrim_d.angle = math.radians(24.0)
    wrim = bpy.data.objects.new("Storm_Wave_Grazing_Sun", wrim_d)
    wrim.rotation_euler = (math.radians(66.0), math.radians(12.0), math.radians(35.0))
    link_to_collection(wrim, col_lights)


# ---------------------------------------------------------------------------
# 2. Procedural 3D Forked Lightning Bolts + Synchronized Storm Flash System
# ---------------------------------------------------------------------------
def create_forked_lightning_mesh(name, start_pos, end_pos, seed, col, mat_bolt):
    """Build jagged recursive 3D branching lightning bolt geometry."""
    rng = random.Random(seed)
    segments = []  # list of (p0, p1, radius)

    def subdivide_bolt(p0, p1, depth, radius, jitter_scale):
        if depth == 0:
            segments.append((p0, p1, radius))
            return
        mid = (p0 + p1) * 0.5
        length = (p1 - p0).length
        # Random horizontal jagged displacement
        mid += Vector((
            rng.uniform(-1.0, 1.0) * length * jitter_scale,
            rng.uniform(-0.6, 0.6) * length * jitter_scale,
            rng.uniform(-0.15, 0.15) * length * jitter_scale,
        ))
        subdivide_bolt(p0, mid, depth - 1, radius, jitter_scale * 0.85)
        subdivide_bolt(mid, p1, depth - 1, radius * 0.92, jitter_scale * 0.85)

        # Spawn realistic downward secondary fork branches!
        if depth >= 2 and rng.random() < 0.62:
            b_dir = (p1 - p0).normalized()
            b_dir += Vector((rng.uniform(-0.75, 0.75), rng.uniform(-0.35, 0.35), -0.35))
            b_end = mid + b_dir.normalized() * (length * rng.uniform(0.55, 0.95))
            subdivide_bolt(mid, b_end, depth - 2, radius * 0.48, jitter_scale * 0.95)

    subdivide_bolt(Vector(start_pos), Vector(end_pos), depth=5, radius=1.05, jitter_scale=0.22)

    bm = bmesh.new()
    for p0, p1, rad in segments:
        diff = p1 - p0
        if diff.length < 0.05:
            continue
        q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        m = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6,
            radius1=rad, radius2=rad * 0.85, depth=diff.length * 1.04, matrix=m
        )
    obj = create_mesh_object(name, bm, col, mat_bolt, smooth=True)
    obj.visible_shadow = False
    return obj


def build_lightning_system(col_lights):
    # Glowing electric cyan-white bolt shader
    mat_bolt = bpy.data.materials.new("Mat_Lightning_Bolt")
    nt = mat_bolt.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.76, 0.90, 1.0, 1.0)
    em.inputs["Strength"].default_value = 320.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    # Global Lightning Sun Flash (illuminates ocean, lighthouse, rain, and clouds cleanly!)
    lsun_d = bpy.data.lights.new("Lightning_Flash_Sun", 'SUN')
    lsun_d.color = (0.68, 0.85, 1.0)
    lsun_d.energy = 0.0
    lsun_d.angle = math.radians(6.0)
    lsun = bpy.data.objects.new("Lightning_Flash_Sun", lsun_d)
    lsun.rotation_euler = (math.radians(48.0), math.radians(-22.0), math.radians(-162.0))
    link_to_collection(lsun, col_lights)

    # Dedicated Hero Wave-Crest Backlight Point Light!
    # Positioned directly behind the 35m curling wave crest during Scene 3 (frames 775..820)
    # and Scene 4 impact lightning (frames 985..1065) so the translucent emerald lip GLOWS!
    wback_d = bpy.data.lights.new("Lightning_WaveCrest_Backlight", 'POINT')
    wback_d.color = (0.58, 0.92, 1.0)
    wback_d.energy = 0.0
    wback_d.shadow_soft_size = 18.0
    wback = bpy.data.objects.new("Lightning_WaveCrest_Backlight", wback_d)
    wback.location = (-18.0, -95.0, 48.0)
    link_to_collection(wback, col_lights)

    # Build 4 distinct 3D forked lightning bolts for the 4 hero bolt sequences!
    # Group closely spaced restrikes onto the same bolt mesh!
    bolt_groups = [
        ("Lightning_Bolt_Scene1", (-135.0, -310.0, 215.0), (-118.0, -295.0, -2.0), 101, [(168, 10), (184, 6)]),
        ("Lightning_Bolt_Scene3", (-28.0,  -175.0, 185.0), (-16.0,  -160.0, 15.0), 303, [(786, 10), (803, 7)]),
        ("Lightning_Bolt_Scene4", (-95.0,  -155.0, 195.0), (-78.0,  -142.0, 8.0),  404, [(1005, 15), (1038, 12)]),
        ("Lightning_Bolt_Scene5", (-150.0, -295.0, 220.0), (-132.0, -280.0, -2.0), 505, [(1618, 11), (1637, 7)]),
    ]
    for bname, p_top, p_bot, seed, strikes in bolt_groups:
        bobj = create_forked_lightning_mesh(bname, p_top, p_bot, seed, col_lights, mat_bolt)
        # Hide everywhere except the exact bright strike frames!
        bobj.hide_render = True
        bobj.keyframe_insert("hide_render", frame=1)
        for peak, hw in strikes:
            f0 = max(2, peak - hw)
            f1 = min(config.FRAME_END - 1, peak + hw)
            bobj.hide_render = True
            bobj.keyframe_insert("hide_render", frame=f0 - 1)
            bobj.hide_render = False
            bobj.keyframe_insert("hide_render", frame=f0)
            bobj.hide_render = False
            bobj.keyframe_insert("hide_render", frame=f1)
            bobj.hide_render = True
            bobj.keyframe_insert("hide_render", frame=f1 + 1)

    # Keyframe World_Lightning_Flash, Lightning_Flash_Sun, and Lightning_WaveCrest_Backlight
    # densely around every lightning strike (every 2 frames near peaks, sparse elsewhere!)
    world_flash_node = bpy.context.scene.world.node_tree.nodes.get("World_Lightning_Flash")
    active_frames = set([1, config.FRAME_END])
    for f in range(1, config.FRAME_END + 1, 20):
        active_frames.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
            active_frames.add(f)

    for f in sorted(active_frames):
        s = config.lightning_strength(f)
        if world_flash_node:
            world_flash_node.outputs[0].default_value = s * 1.15
            world_flash_node.outputs[0].keyframe_insert("default_value", frame=f)

        lsun_d.energy = s * 15.5
        lsun_d.keyframe_insert("energy", frame=f)

        # Track WaveCrest Backlight right behind the approaching crest during Scene 3 & 4!
        yc = config.wave_crest_y(f)
        wback.location = (-16.0, yc - 28.0, 44.0)
        wback.keyframe_insert("location", frame=f)
        # Strong backlight boost during Scene 3 & 4 lightning!
        crest_boost = 1.0 if (650 <= f <= 1250) else 0.15
        wback_d.energy = s * 95_000_000.0 * crest_boost
        wback_d.keyframe_insert("energy", frame=f)


# ---------------------------------------------------------------------------
# 3. Camera-Follow Heavy Slanted Storm Rain (Geometry Nodes!)
# ---------------------------------------------------------------------------
def build_storm_rain(col_fx):
    """Build dense heavy slanted storm rain using a camera-tracking 3D Geometry Nodes
    point-cloud wrapped smoothly modulo a local 56x56x36m box around the active camera.
    Rain streaks follow wind+gravity, slow down authentically in Scene 4 slow-mo,
    and catch the golden lighthouse beam and electric lightning!"""

    # Raindrop streak shader (specular catching highlights, no shadow rays!)
    mat_rain = bpy.data.materials.new("Mat_Storm_Rain_Streaks")
    nt = mat_rain.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.88, 0.96, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.9
    bsdf.inputs["Alpha"].default_value = 0.42
    # Subtle self-sheen so rain reads cleanly even in dark troughs!
    bsdf.inputs["Emission Color"].default_value = (0.45, 0.62, 0.80, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Raindrop elongated streak mesh oriented along fierce storm fall vector (2.5, 11.5, -24.0)
    fall_vec = Vector((2.8, 12.5, -24.0)).normalized()
    q_rain = Vector((0, 0, -1)).rotation_difference(fall_vec)

    bm_r = bmesh.new()
    # Thin tapered streak (length ~0.52m, radius ~0.008m -> looks like realistic camera-shutter rain!)
    bmesh.ops.create_cone(
        bm_r, cap_ends=True, cap_tris=False, segments=5,
        radius1=0.005, radius2=0.011, depth=0.58,
        matrix=q_rain.to_matrix().to_4x4()
    )
    rain_inst = create_mesh_object("Inst_Rain_Streak", bm_r, col_fx, mat_rain, smooth=True)
    rain_inst.hide_render = True
    rain_inst.hide_viewport = True
    rain_inst.visible_shadow = False
    rain_inst.location = (0, 0, -500)

    # Create container mesh holding 16,500 random initial raindrop seed positions inside a 58x58x36m box
    rng = random.Random(777)
    box_x, box_y, box_z = 62.0, 62.0, 38.0
    n_drops = 16500
    bm_pts = bmesh.new()
    for _ in range(n_drops):
        bm_pts.verts.new((
            rng.uniform(0.0, box_x),
            rng.uniform(0.0, box_y),
            rng.uniform(0.0, box_z),
        ))
    rain_obj = create_mesh_object("Storm_Rain_System", bm_pts, col_fx, mat_rain, smooth=False)
    rain_obj.visible_shadow = False

    # Geometry Nodes: wrap positions modulo (box_x, box_y, box_z) as they fall along velocity * PhysTime,
    # recenter around local (0,0,0), and instance Inst_Rain_Streak scaled by TimeScale!
    ng = bpy.data.node_groups.new("GN_Storm_Rain_Wrap", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes = ng.nodes
    links = ng.links

    gin = nodes.new("NodeGroupInput")
    gout = nodes.new("NodeGroupOutput")

    val_t = nodes.new("ShaderNodeValue")
    val_t.name = "Rain_PhysTime"
    val_sc = nodes.new("ShaderNodeValue")
    val_sc.name = "Rain_Streak_Scale"
    val_sc.outputs[0].default_value = 1.0

    pos = nodes.new("GeometryNodeInputPosition")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(pos.outputs["Position"], sep.inputs["Vector"])

    # Velocity components: vx=2.8, vy=12.5, vz=-24.0 m/s
    def wrapped_axis(coord_sock, vel, box_len):
        m_vel = nodes.new("ShaderNodeMath")
        m_vel.operation = 'MULTIPLY'
        m_vel.inputs[1].default_value = vel
        links.new(val_t.outputs["Value"], m_vel.inputs[0])

        m_add = nodes.new("ShaderNodeMath")
        m_add.operation = 'ADD'
        links.new(coord_sock, m_add.inputs[0])
        links.new(m_vel.outputs["Value"], m_add.inputs[1])

        m_mod = nodes.new("ShaderNodeMath")
        m_mod.operation = 'FLOORED_MODULO'
        m_mod.inputs[1].default_value = box_len
        links.new(m_add.outputs["Value"], m_mod.inputs[0])

        m_ctr = nodes.new("ShaderNodeMath")
        m_ctr.operation = 'SUBTRACT'
        m_ctr.inputs[1].default_value = box_len * 0.5
        links.new(m_mod.outputs["Value"], m_ctr.inputs[0])
        return m_ctr.outputs["Value"]

    wx = wrapped_axis(sep.outputs["X"], 2.8, box_x)
    wy = wrapped_axis(sep.outputs["Y"], 12.5, box_y)
    wz = wrapped_axis(sep.outputs["Z"], -24.0, box_z)

    comb_p = nodes.new("ShaderNodeCombineXYZ")
    links.new(wx, comb_p.inputs["X"])
    links.new(wy, comb_p.inputs["Y"])
    links.new(wz, comb_p.inputs["Z"])

    set_p = nodes.new("GeometryNodeSetPosition")
    links.new(gin.outputs["Geometry"], set_p.inputs["Geometry"])
    links.new(comb_p.outputs["Vector"], set_p.inputs["Position"])

    # Instance elongated rain streak mesh onto each wrapped vertex
    obj_info = nodes.new("GeometryNodeObjectInfo")
    obj_info.inputs["Object"].default_value = rain_inst

    comb_sc = nodes.new("ShaderNodeCombineXYZ")
    comb_sc.inputs["X"].default_value = 1.0
    comb_sc.inputs["Y"].default_value = 1.0
    links.new(val_sc.outputs["Value"], comb_sc.inputs["Z"])

    inst_node = nodes.new("GeometryNodeInstanceOnPoints")
    links.new(set_p.outputs["Geometry"], inst_node.inputs["Points"])
    links.new(obj_info.outputs["Geometry"], inst_node.inputs["Instance"])
    links.new(comb_sc.outputs["Vector"], inst_node.inputs["Scale"])

    set_mat = nodes.new("GeometryNodeSetMaterial")
    set_mat.inputs["Material"].default_value = mat_rain
    links.new(inst_node.outputs["Instances"], set_mat.inputs["Geometry"])
    links.new(set_mat.outputs["Geometry"], gout.inputs["Geometry"])

    mod = rain_obj.modifiers.new("Rain_GN", 'NODES')
    mod.node_group = ng

    # Keyframe rain PhysTime & streak length (shorter crisp beads in Scene 4 slow-mo!)
    for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
        tp = config.phys_time(f)
        ts = config.time_scale_at_video_sec((f - 1) / float(config.FPS))
        val_t.outputs[0].default_value = tp
        val_t.outputs[0].keyframe_insert("default_value", frame=f)
        # Real-time streak = 1.15x, slow-mo streak shortens gracefully to 0.35x!
        val_sc.outputs[0].default_value = 0.25 + 0.90 * ts
        val_sc.outputs[0].keyframe_insert("default_value", frame=f)

    return rain_obj


# ---------------------------------------------------------------------------
# 3B. Slow-Motion Ballistic Impact Droplets & Explosive Foam Spray (Geometry Nodes!)
# ---------------------------------------------------------------------------
def build_impact_explosion_droplets(col_fx):
    """Pure Geometry Nodes ballistic explosion of 28,000 sparkling water droplets &
    aerated foam flecks erupting off the lighthouse shaft & basalt prow right at
    wave impact (synced smoothly to config.phys_time so slow-mo feels razor-authentic!)."""
    drop_inst = bpy.data.objects.get("Inst_Spray_Droplet")
    foam_inst = bpy.data.objects.get("Inst_Foam_Globule")
    mat_drop = bpy.data.materials.get("Mat_Water_Droplets")
    mat_foam = bpy.data.materials.get("Mat_Foam_Particles")

    rng = random.Random(940)

    def make_ballistic_burst(name, n_pts, inst_obj, mat_obj, v_scale, size_base, t0_phys, seed_off):
        # Create mesh whose vertices store initial position, and attributes store initial velocity & birth delay!
        bm = bmesh.new()
        vels = []
        delays = []
        scales = []
        for i in range(n_pts):
            # Spawn along waveward arc of rocky prow & granite lighthouse shaft!
            ang = rng.uniform(-math.pi * 0.92, -math.pi * 0.08)  # waveward front (-Y) wrapping flanks!
            is_upper = rng.random() < 0.62
            if is_upper:
                z0 = rng.uniform(12.0, 34.5)
                r0 = rng.uniform(4.2, 6.2)
            else:
                z0 = rng.uniform(2.0, 14.0)
                r0 = rng.uniform(7.0, 18.0)

            x0 = r0 * math.cos(ang) + rng.uniform(-1.5, 1.5)
            y0 = r0 * math.sin(ang) + rng.uniform(-2.0, 1.0)
            bm.verts.new((x0, y0, z0))

            # Violent outward-split + skyward fountain + gale-leeward (+Y) velocity!
            vx = math.cos(ang) * rng.uniform(8.0, 26.0) + rng.uniform(-4.0, 4.0)
            vy = rng.uniform(10.0, 32.0)  # carried violently past tower flanks (+Y)!
            vz = rng.uniform(14.0, 38.0) * (1.15 if is_upper else 0.85)
            vels.append((vx * v_scale, vy * v_scale, vz * v_scale))
            delays.append(rng.uniform(0.0, 1.35))
            scales.append(size_base * rng.uniform(0.35, 1.85))

        obj = create_mesh_object(name, bm, col_fx, mat_obj, smooth=False)
        obj.visible_shadow = False

        # Store custom per-vertex attributes (vel, birth_delay, p_scale)
        mesh = obj.data
        attr_v = mesh.attributes.new("init_vel", 'FLOAT_VECTOR', 'POINT')
        for idx, vv in enumerate(vels):
            attr_v.data[idx].vector = vv
        attr_d = mesh.attributes.new("birth_delay", 'FLOAT', 'POINT')
        for idx, dd in enumerate(delays):
            attr_d.data[idx].value = dd
        attr_s = mesh.attributes.new("p_scale", 'FLOAT', 'POINT')
        for idx, ss in enumerate(scales):
            attr_s.data[idx].value = ss

        # Geometry Nodes ballistic kinematics:
        # dt = max(0, (PhysTime - t0_phys) - birth_delay)
        # alive = (dt > 0) and (dt < 4.5)
        # pos_new = pos + vel * dt_drag + (0, 2.5 * dt^2, -4.9 * dt^2)  [gravity + gale wind push!]
        ng = bpy.data.node_groups.new(f"GN_{name}", 'GeometryNodeTree')
        ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
        ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
        nodes = ng.nodes
        links = ng.links

        gin = nodes.new("NodeGroupInput")
        gout = nodes.new("NodeGroupOutput")
        val_tp = nodes.new("ShaderNodeValue")
        val_tp.name = "Burst_PhysTime"

        n_vel = nodes.new("GeometryNodeInputNamedAttribute")
        n_vel.data_type = 'FLOAT_VECTOR'
        n_vel.inputs["Name"].default_value = "init_vel"

        n_del = nodes.new("GeometryNodeInputNamedAttribute")
        n_del.data_type = 'FLOAT'
        n_del.inputs["Name"].default_value = "birth_delay"

        n_sc = nodes.new("GeometryNodeInputNamedAttribute")
        n_sc.data_type = 'FLOAT'
        n_sc.inputs["Name"].default_value = "p_scale"

        # elapsed = PhysTime - t0_phys - birth_delay
        sub1 = nodes.new("ShaderNodeMath")
        sub1.operation = 'SUBTRACT'
        sub1.inputs[1].default_value = t0_phys
        links.new(val_tp.outputs["Value"], sub1.inputs[0])

        dt_raw = nodes.new("ShaderNodeMath")
        dt_raw.operation = 'SUBTRACT'
        links.new(sub1.outputs["Value"], dt_raw.inputs[0])
        links.new(n_del.outputs["Attribute"], dt_raw.inputs[1])

        dt_clamped = nodes.new("ShaderNodeMath")
        dt_clamped.operation = 'MAXIMUM'
        dt_clamped.inputs[1].default_value = 0.0
        links.new(dt_raw.outputs["Value"], dt_clamped.inputs[0])

        # Soft air drag: dt_drag = (1 - exp(-0.42 * dt)) / 0.42  (approximated cleanly as dt / (1 + 0.32*dt))
        m_drag_den = nodes.new("ShaderNodeMath")
        m_drag_den.operation = 'MULTIPLY_ADD'
        m_drag_den.inputs[1].default_value = 0.34
        m_drag_den.inputs[2].default_value = 1.0
        links.new(dt_clamped.outputs["Value"], m_drag_den.inputs[0])

        dt_drag = nodes.new("ShaderNodeMath")
        dt_drag.operation = 'DIVIDE'
        links.new(dt_clamped.outputs["Value"], dt_drag.inputs[0])
        links.new(m_drag_den.outputs["Value"], dt_drag.inputs[1])

        # vel * dt_drag
        v_disp = nodes.new("ShaderNodeVectorMath")
        v_disp.operation = 'SCALE'
        links.new(n_vel.outputs["Attribute"], v_disp.inputs[0])
        links.new(dt_drag.outputs["Value"], v_disp.inputs["Scale"])

        # Gravity + fierce gale acceleration: 0.5 * (1.2, 6.5, -9.81) * dt^2
        dt2 = nodes.new("ShaderNodeMath")
        dt2.operation = 'MULTIPLY'
        links.new(dt_clamped.outputs["Value"], dt2.inputs[0])
        links.new(dt_clamped.outputs["Value"], dt2.inputs[1])

        g_disp = nodes.new("ShaderNodeVectorMath")
        g_disp.operation = 'SCALE'
        g_disp.inputs[0].default_value = (0.8, 3.8, -4.905)
        links.new(dt2.outputs["Value"], g_disp.inputs["Scale"])

        tot_disp = nodes.new("ShaderNodeVectorMath")
        tot_disp.operation = 'ADD'
        links.new(v_disp.outputs["Vector"], tot_disp.inputs[0])
        links.new(g_disp.outputs["Vector"], tot_disp.inputs[1])

        set_p = nodes.new("GeometryNodeSetPosition")
        links.new(gin.outputs["Geometry"], set_p.inputs["Geometry"])
        links.new(tot_disp.outputs["Vector"], set_p.inputs["Offset"])

        # Visible scale: 0 when dt_raw <= 0 or dt_raw > 5.2, smoothly fading at birth & death!
        fade_in = nodes.new("ShaderNodeMapRange")
        fade_in.clamp = True
        fade_in.inputs["From Min"].default_value = 0.0
        fade_in.inputs["From Max"].default_value = 0.08
        fade_in.inputs["To Min"].default_value = 0.0
        fade_in.inputs["To Max"].default_value = 1.0
        links.new(dt_raw.outputs["Value"], fade_in.inputs["Value"])

        fade_out = nodes.new("ShaderNodeMapRange")
        fade_out.clamp = True
        fade_out.inputs["From Min"].default_value = 3.2
        fade_out.inputs["From Max"].default_value = 5.4
        fade_out.inputs["To Min"].default_value = 1.0
        fade_out.inputs["To Max"].default_value = 0.0
        links.new(dt_raw.outputs["Value"], fade_out.inputs["Value"])

        life_env = nodes.new("ShaderNodeMath")
        life_env.operation = 'MULTIPLY'
        links.new(fade_in.outputs["Result"], life_env.inputs[0])
        links.new(fade_out.outputs["Result"], life_env.inputs[1])

        final_sc = nodes.new("ShaderNodeMath")
        final_sc.operation = 'MULTIPLY'
        links.new(life_env.outputs["Value"], final_sc.inputs[0])
        links.new(n_sc.outputs["Attribute"], final_sc.inputs[1])

        # Selection: only instance alive particles (dt_raw > 0.001 and dt_raw < 5.4)!
        is_born = nodes.new("ShaderNodeMath")
        is_born.operation = 'GREATER_THAN'
        is_born.inputs[1].default_value = 0.001
        links.new(dt_raw.outputs["Value"], is_born.inputs[0])

        is_young = nodes.new("ShaderNodeMath")
        is_young.operation = 'LESS_THAN'
        is_young.inputs[1].default_value = 5.4
        links.new(dt_raw.outputs["Value"], is_young.inputs[0])

        sel_alive = nodes.new("ShaderNodeMath")
        sel_alive.operation = 'MULTIPLY'
        links.new(is_born.outputs["Value"], sel_alive.inputs[0])
        links.new(is_young.outputs["Value"], sel_alive.inputs[1])

        obj_info = nodes.new("GeometryNodeObjectInfo")
        obj_info.inputs["Object"].default_value = inst_obj

        inst_node = nodes.new("GeometryNodeInstanceOnPoints")
        links.new(set_p.outputs["Geometry"], inst_node.inputs["Points"])
        links.new(sel_alive.outputs["Value"], inst_node.inputs["Selection"])
        links.new(obj_info.outputs["Geometry"], inst_node.inputs["Instance"])
        links.new(final_sc.outputs["Value"], inst_node.inputs["Scale"])

        set_mat = nodes.new("GeometryNodeSetMaterial")
        set_mat.inputs["Material"].default_value = mat_obj
        links.new(inst_node.outputs["Instances"], set_mat.inputs["Geometry"])
        links.new(set_mat.outputs["Geometry"], gout.inputs["Geometry"])

        mod = obj.modifiers.new("Impact_Burst_GN", 'NODES')
        mod.node_group = ng

        # Keyframe PhysTime across entire 1800 frames!
        for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
            val_tp.outputs[0].default_value = config.phys_time(f)
            val_tp.outputs[0].keyframe_insert("default_value", frame=f)

        return obj

    # Launch right at curling wave contact (frame ~925 -> phys_time ~14.73s)!
    t0_hit = config.phys_time(925)
    make_ballistic_burst("Impact_Explosion_Droplets", 22000, drop_inst, mat_drop, v_scale=1.08, size_base=1.15, t0_phys=t0_hit, seed_off=1)
    make_ballistic_burst("Impact_Explosion_Foam",     14000, foam_inst, mat_foam, v_scale=0.88, size_base=1.35, t0_phys=t0_hit + 0.06, seed_off=2)


# ---------------------------------------------------------------------------
# 4. Five Choreographed Cinematic Cameras + Timeline Markers + Rain Tracker
# ---------------------------------------------------------------------------
def aim_camera_at(cam_obj, target_pos, roll_deg=0.0):
    direction = Vector(target_pos) - cam_obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    eul = rot_quat.to_euler()
    if roll_deg != 0.0:
        mat = rot_quat.to_matrix() @ Matrix.Rotation(math.radians(roll_deg), 3, 'Z')
        eul = mat.to_euler()
    cam_obj.rotation_euler = eul


def create_cinema_camera(name, focal_mm, fstop, col):
    cdata = bpy.data.cameras.new(name)
    cdata.lens = focal_mm
    cdata.sensor_width = 36.0
    cdata.clip_start = 0.2
    cdata.clip_end = 2500.0
    cdata.dof.use_dof = True
    cdata.dof.aperture_fstop = fstop
    cobj = bpy.data.objects.new(name, cdata)
    link_to_collection(cobj, col)
    return cobj


def build_cameras_and_markers(col_cams, rain_obj):
    scene = bpy.context.scene
    scene.timeline_markers.clear()

    # Helper: smooth ease in/out interpolation
    def ease(t):
        return t * t * (3.0 - 2.0 * t)

    def lerp_vec(a, b, t):
        return Vector(a).lerp(Vector(b), t)

    cam_tracks = {}  # frame -> (cam_pos, look_target) so rain follows the active camera seamlessly!

    # ------------------------------------------------------------------
    # SCENE 1 (F1–300, 0–5s): Wide Aerial Helicopter Shot over Violent Sea
    # ------------------------------------------------------------------
    cam1 = create_cinema_camera("Cam_01_WideAerial", focal_mm=28.0, fstop=5.6, col=col_cams)
    for f in range(1, 305, 5):
        t = (f - 1) / 299.0
        pos = lerp_vec((96.0, 96.0, 56.0), (62.0, 68.0, 39.0), ease(t))
        # Subtle helicopter wind turbulence drift
        pos.z += 0.55 * math.sin(t * 9.0)
        pos.x += 0.40 * math.cos(t * 7.2)
        tgt = lerp_vec((0.0, -8.0, 22.0), (0.0, -4.0, 24.5), ease(t))
        cam1.location = pos
        aim_camera_at(cam1, tgt, roll_deg=-1.8 + 1.2 * t)
        cam1.data.dof.focus_distance = (pos - Vector((0, 0, 24))).length
        cam1.keyframe_insert("location", frame=f)
        cam1.keyframe_insert("rotation_euler", frame=f)
        cam1.data.dof.keyframe_insert("focus_distance", frame=f)
        cam_tracks[f] = (pos.copy(), tgt.copy())

    # ------------------------------------------------------------------
    # SCENE 2 (F301–600, 5–10s): Low-Angle Ocean Surface Reveal of Monster Wave!
    # Anchors lighthouse on right third, vast 30m rogue wave rising from the left/center horizon!
    # ------------------------------------------------------------------
    cam2 = create_cinema_camera("Cam_02_LowOcean", focal_mm=38.0, fstop=5.6, col=col_cams)
    for f in range(300, 605, 5):
        t = max(0.0, min(1.0, (f - 301) / 299.0))
        # Skimming right above churning ocean troughs at Z ~ 6.2..7.5m (safe from clipping ocean mesh!)
        pos = lerp_vec((48.0, 44.0, 7.6), (40.0, 34.0, 6.8), ease(t))
        # Organic boat/sea-swell bobbing
        pos.z += 0.85 * math.sin(t * 11.5)
        roll = 2.6 * math.sin(t * 8.2 + 0.5)
        # Look past the lighthouse toward the colossal approaching wave wall in the distance!
        tgt = lerp_vec((-16.0, -105.0, 17.5), (-10.0, -78.0, 21.5), ease(t))
        cam2.location = pos
        aim_camera_at(cam2, tgt, roll_deg=roll)
        cam2.data.dof.focus_distance = (pos - Vector((0, 0, 20))).length
        cam2.keyframe_insert("location", frame=f)
        cam2.keyframe_insert("rotation_euler", frame=f)
        cam2.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 301:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # ------------------------------------------------------------------
    # SCENE 3 (F601–900, 10–15s): Terrifying Orbit Behind Lighthouse & 35m Curling Wave!
    # ------------------------------------------------------------------
    cam3 = create_cinema_camera("Cam_03_WaveOrbit", focal_mm=30.0, fstop=4.8, col=col_cams)
    for f in range(600, 905, 5):
        t = max(0.0, min(1.0, (f - 601) / 299.0))
        # Smooth heroic orbit arc around leeward flank emphasizing colossal 35m wall rising behind tower!
        ang = math.radians(38.0 + 44.0 * ease(t))  # sweeps from (+49, +38) around to (+11, +66)!
        rad = 62.0 + 6.0 * t
        pos = Vector((rad * math.cos(ang), rad * math.sin(ang), 12.5 + 4.8 * ease(t)))
        pos.z += 0.35 * math.sin(t * 10.0)
        # Pitch slightly upward toward tower + looming 35m curling backlit crest behind it!
        tgt = lerp_vec((0.0, -18.0, 23.0), (0.0, -10.0, 25.5), ease(t))
        cam3.location = pos
        aim_camera_at(cam3, tgt, roll_deg=-2.0 * math.sin(t * math.pi))
        cam3.data.dof.focus_distance = (pos - Vector((0, 0, 25))).length
        cam3.keyframe_insert("location", frame=f)
        cam3.keyframe_insert("rotation_euler", frame=f)
        cam3.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 601:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # ------------------------------------------------------------------
    # SCENE 4 (F901–1380, 15–23s): Dramatic Slow-Motion Collision + Camera Shake!
    # Iconic 3/4 broadside angle: curling wave arrives LEFT -> RIGHT, slams tower,
    # explodes 52m skyward with thousands of droplets, spray, foam & golden beam!
    # ------------------------------------------------------------------
    cam4 = create_cinema_camera("Cam_04_SlowMoImpact", focal_mm=32.0, fstop=4.5, col=col_cams)
    rng_sh = random.Random(901)
    # Keyframe every 2 frames during Scene 4 so impact camera shake is razor-authentic!
    for f in range(900, 1382, 2):
        t = max(0.0, min(1.0, (f - 901) / 479.0))
        # Gentle heroic drift upward & slightly outward as the 50m spray tower explodes!
        pos = lerp_vec((56.0, 24.0, 17.5), (64.0, 34.0, 23.5), ease(t))
        tgt = lerp_vec((0.0, -4.0, 23.5), (2.0, 4.0, 27.5), ease(t))

        # Physical damped camera shockwave triggered right at wave impact (frame 942..1200)!
        shake_amp = 0.0
        if f >= 940:
            dt_imp = (f - 940) / 60.0
            # Fast attack (0.25s), heavy visceral rumble decaying smoothly over 4s
            attack = min(1.0, dt_imp / 0.25)
            decay = math.exp(-dt_imp * 0.72)
            shake_amp = attack * decay

        if shake_amp > 0.005:
            # Multi-frequency organic impact vibration (never cartoonish jitter)
            sx = shake_amp * (0.45 * math.sin(f * 0.95) + 0.28 * rng_sh.uniform(-1, 1))
            sy = shake_amp * (0.35 * math.cos(f * 1.15) + 0.22 * rng_sh.uniform(-1, 1))
            sz = shake_amp * (0.52 * math.sin(f * 1.32 + 0.7) + 0.26 * rng_sh.uniform(-1, 1))
            pos += Vector((sx, sy, sz))
            tgt += Vector((sx * 0.5, sy * 0.5, sz * 0.65))
            roll = shake_amp * 2.2 * math.sin(f * 0.85)
        else:
            roll = -1.2 + 0.8 * t

        cam4.location = pos
        aim_camera_at(cam4, tgt, roll_deg=roll)
        cam4.data.dof.focus_distance = (pos - Vector((0, 0, 24))).length
        cam4.keyframe_insert("location", frame=f)
        cam4.keyframe_insert("rotation_euler", frame=f)
        cam4.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 901 and (f % 5 == 0 or f == 901):
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # ------------------------------------------------------------------
    # SCENE 5 (F1381–1800, 23–30s): Triumphant Wide Pull-Back & Final Lightning!
    # ------------------------------------------------------------------
    cam5 = create_cinema_camera("Cam_05_WidePullback", focal_mm=26.0, fstop=5.6, col=col_cams)
    for f in range(1380, 1802, 5):
        t = max(0.0, min(1.0, (f - 1381) / 419.0))
        pos = lerp_vec((58.0, 48.0, 23.0), (124.0, 118.0, 56.0), ease(t))
        pos.z += 0.4 * math.sin(t * 7.5)
        tgt = lerp_vec((0.0, 2.0, 22.0), (0.0, -6.0, 23.5), ease(t))
        cam5.location = pos
        aim_camera_at(cam5, tgt, roll_deg=0.8 * (1.0 - t))
        cam5.data.dof.focus_distance = (pos - Vector((0, 0, 23))).length
        cam5.keyframe_insert("location", frame=f)
        cam5.keyframe_insert("rotation_euler", frame=f)
        cam5.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 1381:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # Bind cameras to exact Timeline Markers so the entire 1800-frame film cuts cleanly!
    marker_specs = [
        ("M_01_WideAerial",   1,    cam1),
        ("M_02_LowOcean",     301,  cam2),
        ("M_03_WaveOrbit",    601,  cam3),
        ("M_04_SlowMoImpact", 901,  cam4),
        ("M_05_WidePullback", 1381, cam5),
    ]
    for mname, mframe, mcam in marker_specs:
        mk = scene.timeline_markers.new(mname, frame=mframe)
        mk.camera = mcam
    scene.camera = cam1

    # Position Storm_Rain_System right in front of the active camera throughout all 5 scenes!
    # Placed 24m ahead of camera along its forward gaze so rain fills near & mid foreground richly!
    # Use CONSTANT keyframe jump across camera cut frames (300->301, 600->601, 900->901, 1380->1381)
    cut_frames = {301, 601, 901, 1381}
    sorted_f = sorted(cam_tracks.keys())
    for f in sorted_f:
        cpos, ctgt = cam_tracks[f]
        fwd = (ctgt - cpos).normalized()
        rpos = cpos + fwd * 22.0
        rain_obj.location = rpos
        rain_obj.keyframe_insert("location", frame=f)

    # Also animate Mist_Drift_Mapping in Hero_Atmosphere_Volume so storm fog visibly rolls with gale wind!
    mat_fog = bpy.data.materials.get("Mat_Storm_Atmosphere_Volume")
    if mat_fog:
        m_drift = mat_fog.node_tree.nodes.get("Mist_Drift_Mapping")
        if m_drift:
            for f in range(1, config.FRAME_END + 1, 30):
                tp = config.phys_time(f)
                m_drift.inputs["Location"].default_value = (0.0, -tp * 0.16, 0.0)
                m_drift.inputs["Location"].keyframe_insert("default_value", frame=f)


# ---------------------------------------------------------------------------
# 5. Blender 5.2 Cinematic Compositor (Halation Glare, Subtle Streaks, Grade)
# ---------------------------------------------------------------------------
def build_compositor():
    scene = bpy.context.scene
    ng = bpy.data.node_groups.get("Comp_Lighthouse_Storm")
    if ng is None:
        ng = bpy.data.node_groups.new("Comp_Lighthouse_Storm", 'CompositorNodeTree')
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    out = ng.nodes.new("NodeGroupOutput")

    # 1. Cinematic Fog Glow bloom on blazing Fresnel lamp, warm windows & lightning bolts!
    glare_fog = ng.nodes.new("CompositorNodeGlare")
    glare_fog.inputs["Type"].default_value = 'Fog Glow'
    glare_fog.inputs["Quality"].default_value = 'High'
    glare_fog.inputs["Threshold"].default_value = 1.6
    glare_fog.inputs["Strength"].default_value = 0.42
    glare_fog.inputs["Size"].default_value = 0.72
    ng.links.new(rl.outputs["Image"], glare_fog.inputs["Image"])

    # 2. Subtle anamorphic optical streaks on blinding highlights (Fresnel core + lightning)
    glare_str = ng.nodes.new("CompositorNodeGlare")
    glare_str.inputs["Type"].default_value = 'Streaks'
    glare_str.inputs["Quality"].default_value = 'High'
    glare_str.inputs["Threshold"].default_value = 4.5
    glare_str.inputs["Strength"].default_value = 0.14
    glare_str.inputs["Streaks"].default_value = 2
    glare_str.inputs["Streaks Angle"].default_value = 0.0
    glare_str.inputs["Fade"].default_value = 0.88
    ng.links.new(glare_fog.outputs["Image"], glare_str.inputs["Image"])

    # 3. Subtle Hollywood Cinema Color Balance (cool stormy teal shadows, crisp neutral-warm highlights)
    cb = ng.nodes.new("CompositorNodeColorBalance")
    cb.inputs["Type"].default_value = 'Lift/Gamma/Gain'
    # In Blender 5.2, ColorBalance has both float factor & RGBA sockets named Lift/Gamma/Gain; set the RGBA ones!
    color_targets = {
        "Lift":  (0.96, 0.99, 1.04, 1.0),
        "Gamma": (0.98, 1.00, 1.02, 1.0),
        "Gain":  (1.03, 1.01, 0.99, 1.0),
    }
    for inp in cb.inputs:
        if inp.name in color_targets and inp.type == 'RGBA':
            inp.default_value = color_targets[inp.name]
    ng.links.new(glare_str.outputs["Image"], cb.inputs["Image"])

    # 4. Ultra-subtle Cinema Lens Dispersion (authentic glass feel without gimmicky edges)
    lens = ng.nodes.new("CompositorNodeLensdist")
    lens.inputs["Distortion"].default_value = -0.008
    lens.inputs["Dispersion"].default_value = 0.0035
    lens.inputs["Fit"].default_value = True
    ng.links.new(cb.outputs["Image"], lens.inputs["Image"])

    ng.links.new(lens.outputs["Image"], out.inputs["Image"])


def main():
    baked_path = os.path.join(config.CHECKPOINTS_DIR, "03_ocean_fluid_baked.blend")
    unbaked_path = os.path.join(config.CHECKPOINTS_DIR, "02_ocean_fluid_unbaked.blend")
    in_path = baked_path if os.path.exists(baked_path) else unbaked_path
    print("Loading:", in_path)
    bpy.ops.wm.open_mainfile(filepath=in_path)

    col_lights = get_or_create_collection("06_Lighting_And_Lightning")
    col_fx = get_or_create_collection("07_Rain_And_Atmosphere_FX")
    col_cams = get_or_create_collection("08_Cinematic_Cameras")

    build_lighting_and_beam(col_lights)
    build_lightning_system(col_lights)
    rain_obj = build_storm_rain(col_fx)
    build_impact_explosion_droplets(col_fx)
    build_cameras_and_markers(col_cams, rain_obj)
    build_compositor()

    # Keep Mantaflow cache path cleanly relative to Lighthouse_Storm.blend!
    dom = bpy.data.objects.get("Fluid_Impact_Domain")
    if dom and "Fluid_Domain" in dom.modifiers:
        dom.modifiers["Fluid_Domain"].domain_settings.cache_directory = "//lighthouse-storm/cache/fluid_impact"

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved complete editable project to", config.BLEND_MAIN)
    print("Collections:", [c.name for c in bpy.data.collections])
    print("Timeline markers:", [(m.name, m.frame, m.camera.name) for m in bpy.context.scene.timeline_markers])


if __name__ == "__main__":
    main()
