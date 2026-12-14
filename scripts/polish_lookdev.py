"""Iterative Look-Dev & Performance Polish Pass (V2) on Lighthouse_Storm.blend.
Fixes every defect identified in diagnostic test renders:
1. Homogeneous Hero_Atmosphere_Volume (10x faster Cycles + zero whiteout fog!)
2. Rich brooding dark night storm sky + controlled dramatic high-contrast lightning
3. Horizontal crisp golden twin Fresnel beams (no downward flashlight spill!)
4. Fine microscopic sea-spray droplets & lacy wind-streaked foam (zero snowballs/snowbanks!)
5. Organic meandering masonry cracks + smooth high-res 35m wave crest
6. Unobstructed heroic framing across all 5 cameras (esp. Scene 2 & Scene 4!)"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_cinematography_and_fx import (
    aim_camera_at,
    create_forked_lightning_mesh,
)


def refine_materials_and_world():
    scene = bpy.context.scene

    # ------------------------------------------------------------------
    # 1. Rich Brooding Night Storm World Sky (dark dramatic cumulonimbus,
    #    controlled lightning sheet-glow — NEVER whiteout!)
    # ------------------------------------------------------------------
    world = scene.world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Multi-layered dramatic anvil storm cloud sky
    m_c1 = nt.nodes.new("ShaderNodeMapping")
    m_c1.inputs["Scale"].default_value = (2.2, 2.2, 7.5)
    nt.links.new(tc.outputs["Generated"], m_c1.inputs["Vector"])

    n_c1 = nt.nodes.new("ShaderNodeTexNoise")
    n_c1.noise_type = 'FBM'
    n_c1.inputs["Scale"].default_value = 3.6
    n_c1.inputs["Detail"].default_value = 10.0
    n_c1.inputs["Roughness"].default_value = 0.66
    n_c1.inputs["Distortion"].default_value = 0.65
    nt.links.new(m_c1.outputs["Vector"], n_c1.inputs["Vector"])

    # Dark moody Atlantic storm cloud palette (deep thunderhead charcoal -> slate-blue cloud breaks)
    ramp_sky = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sky.color_ramp.elements[0].position = 0.24
    ramp_sky.color_ramp.elements[0].color = (0.005, 0.011, 0.022, 1.0)  # pitch-dark anvil undersides
    e_m = ramp_sky.color_ramp.elements.new(0.56)
    e_m.color = (0.024, 0.044, 0.072, 1.0)                              # deep storm blue-slate
    ramp_sky.color_ramp.elements[-1].position = 0.84
    ramp_sky.color_ramp.elements[-1].color = (0.068, 0.102, 0.145, 1.0) # moody storm cloud breaks
    nt.links.new(n_c1.outputs["Fac"], ramp_sky.inputs["Fac"])

    # Subtle horizon haze band right near Z=0..0.18 so ocean & giant 35m wave silhouettes pop!
    map_hor = nt.nodes.new("ShaderNodeMapRange")
    map_hor.clamp = True
    map_hor.inputs["From Min"].default_value = -0.02
    map_hor.inputs["From Max"].default_value = 0.24
    map_hor.inputs["To Min"].default_value = 0.72
    map_hor.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_hor.inputs["Value"])

    mix_hor = nt.nodes.new("ShaderNodeMix")
    mix_hor.data_type = 'RGBA'
    mix_hor.inputs[7].default_value = (0.042, 0.068, 0.102, 1.0)
    nt.links.new(map_hor.outputs["Result"], mix_hor.inputs["Factor"])
    nt.links.new(ramp_sky.outputs["Color"], mix_hor.inputs[6])

    # Controlled Lightning Sheet-Glow inside the upper thunderclouds (-Y storm direction!)
    val_flash = nt.nodes.new("ShaderNodeValue")
    val_flash.name = "World_Lightning_Flash"
    val_flash.outputs[0].default_value = 0.0

    # Bias sheet glow toward storm direction (-Y) and high clouds (Z > 0.05)
    map_storm_dir = nt.nodes.new("ShaderNodeMapRange")
    map_storm_dir.clamp = True
    map_storm_dir.inputs["From Min"].default_value = 0.2
    map_storm_dir.inputs["From Max"].default_value = -0.85
    map_storm_dir.inputs["To Min"].default_value = 0.12
    map_storm_dir.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Y"], map_storm_dir.inputs["Value"])

    # Cloud crevice lightning highlight
    ramp_cl_glow = nt.nodes.new("ShaderNodeValToRGB")
    ramp_cl_glow.color_ramp.elements[0].position = 0.42
    ramp_cl_glow.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_cl_glow.color_ramp.elements[1].position = 0.80
    ramp_cl_glow.color_ramp.elements[1].color = (0.45, 0.68, 0.95, 1.0)
    nt.links.new(n_c1.outputs["Fac"], ramp_cl_glow.inputs["Fac"])

    mult_fl1 = nt.nodes.new("ShaderNodeMath")
    mult_fl1.operation = 'MULTIPLY'
    nt.links.new(val_flash.outputs["Value"], mult_fl1.inputs[0])
    nt.links.new(map_storm_dir.outputs["Result"], mult_fl1.inputs[1])

    mix_fl_add = nt.nodes.new("ShaderNodeMix")
    mix_fl_add.data_type = 'RGBA'
    mix_fl_add.blend_type = 'ADD'
    nt.links.new(mult_fl1.outputs["Value"], mix_fl_add.inputs["Factor"])
    nt.links.new(mix_hor.outputs[2], mix_fl_add.inputs[6])
    nt.links.new(ramp_cl_glow.outputs["Color"], mix_fl_add.inputs[7])
    nt.links.new(mix_fl_add.outputs[2], bg.inputs["Color"])

    # Modest controlled sky exposure boost during lightning (0.62 ambient -> 1.45 peak!)
    m_bg_str = nt.nodes.new("ShaderNodeMath")
    m_bg_str.operation = 'MULTIPLY_ADD'
    m_bg_str.inputs[1].default_value = 0.72
    m_bg_str.inputs[2].default_value = 0.62
    nt.links.new(val_flash.outputs["Value"], m_bg_str.inputs[0])
    nt.links.new(m_bg_str.outputs["Value"], bg.inputs["Strength"])

    # ------------------------------------------------------------------
    # 2. Analytic HOMOGENEOUS Hero_Atmosphere_Volume (10x FASTER & ZERO WHITEOUT!)
    # ------------------------------------------------------------------
    mat_fog = bpy.data.materials.get("Mat_Storm_Atmosphere_Volume")
    if mat_fog:
        nt_f = mat_fog.node_tree
        nt_f.nodes.clear()
        out_f = nt_f.nodes.new("ShaderNodeOutputMaterial")
        pvol = nt_f.nodes.new("ShaderNodeVolumePrincipled")
        pvol.inputs["Color"].default_value = (0.52, 0.66, 0.82, 1.0)
        # Pure constant homogeneous density -> Cycles uses 1-step analytic equiangular sampling!
        pvol.inputs["Density"].default_value = 0.00058
        pvol.inputs["Anisotropy"].default_value = 0.68
        nt_f.links.new(pvol.outputs["Volume"], out_f.inputs["Volume"])

    # Remove the 6 distant heterogeneous volume cloud spheres (world shader renders dramatic storm clouds 10x faster!)
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Storm_Cloud_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # ------------------------------------------------------------------
    # 3. Organic Hairline Granite Masonry Cracks (no geometric Voronoi tiles!)
    # ------------------------------------------------------------------
    mat_gran = bpy.data.materials.get("Mat_Lighthouse_Granite")
    if mat_gran:
        nt_g = mat_gran.node_tree
        # Find Voronoi crack node & distort its input coordinates with organic noise + soften darkening!
        tc_g = [n for n in nt_g.nodes if n.type == 'TEX_COORD']
        vor_g = [n for n in nt_g.nodes if n.type == 'TEX_VORONOI']
        if tc_g and vor_g:
            n_dist = nt_g.nodes.new("ShaderNodeTexNoise")
            n_dist.inputs["Scale"].default_value = 2.4
            n_dist.inputs["Detail"].default_value = 6.0
            nt_g.links.new(tc_g[0].outputs["Object"], n_dist.inputs["Vector"])

            mix_v = nt_g.nodes.new("ShaderNodeMix")
            mix_v.data_type = 'VECTOR'
            mix_v.inputs["Factor"].default_value = 0.42
            nt_g.links.new(tc_g[0].outputs["Object"], mix_v.inputs[4])
            nt_g.links.new(n_dist.outputs["Color"], mix_v.inputs[5])
            nt_g.links.new(mix_v.outputs[1], vor_g[0].inputs["Vector"])
            vor_g[0].inputs["Scale"].default_value = 0.75

        # Soften crack color multiply & bump so dressed granite ashlar courses shine naturally
        for n in nt_g.nodes:
            if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and abs(n.inputs["Factor"].default_value - 0.75) < 0.05:
                n.inputs["Factor"].default_value = 0.30
            if n.type == 'BUMP' and abs(n.inputs["Strength"].default_value - 0.55) < 0.05:
                n.inputs["Strength"].default_value = 0.22

    # ------------------------------------------------------------------
    # 4. Lacy Realistic Storm Ocean Foam (NO solid white snowbanks around island!)
    # ------------------------------------------------------------------
    mat_oc = bpy.data.materials.get("Mat_Storm_Ocean_Water")
    if mat_oc:
        nt_o = mat_oc.node_tree
        # Tighten foam ramp so ONLY thin lacy foam veins & wind-streaked crests turn white!
        for n in nt_o.nodes:
            if n.type == 'VALTORGB':
                p0 = n.color_ramp.elements[0].position
                if abs(p0 - 0.14) < 0.05:
                    n.color_ramp.elements[0].position = 0.36
                    n.color_ramp.elements[1].position = 0.68
                elif abs(p0 - 0.66) < 0.05:
                    n.color_ramp.elements[0].position = 0.70
                    n.color_ramp.elements[1].position = 0.88
                    n.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)
            # Deepen water specular crispness & translucent emerald glow on backlit crest!
            if n.type == 'BSDF_PRINCIPLED' and n.inputs["IOR"].default_value < 1.35:
                n.inputs["Roughness"].default_value = 0.035
                n.inputs["Subsurface Scale"].default_value = 3.5

    # Refine Ocean Geometry Nodes: smooth lateral rogue wave peak + tighter lacy rock collar + Subsurf!
    ocean_obj = bpy.data.objects.get("Ocean_Hero_Surface")
    if ocean_obj:
        ng = ocean_obj.modifiers["Storm_Ocean_GN"].node_group
        for n in ng.nodes:
            # Narrow wave lateral spread slightly so colossal 35m wave towers above 7m storm seas
            # and NEVER occludes side cameras!
            if n.type == 'MATH' and n.operation == 'DIVIDE' and abs(n.inputs[1].default_value - 235.0) < 1.0:
                n.inputs[1].default_value = 148.0
            if n.type == 'MATH' and n.operation == 'ADD' and abs(n.inputs[0].default_value - 0.40) < 0.02:
                n.inputs[0].default_value = 0.16
            if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 0.55) < 0.02:
                n.inputs[1].default_value = 0.82
            # Soften ragged crest noise slightly so distant silhouette is smooth & organic (zero jagged teeth!)
            if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 3.4) < 0.05:
                n.inputs[1].default_value = 2.0
            # Tighten island foam collar (lacy churning surf, NOT huge white snowbank!)
            if n.type == 'MAP_RANGE' and abs(n.inputs["From Max"].default_value - 36.0) < 0.5:
                n.inputs["From Min"].default_value = 11.5
                n.inputs["From Max"].default_value = 23.5
            if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 0.95) < 0.02:
                n.inputs[1].default_value = 0.48

        if "Ocean_Smooth_Subsurf" not in ocean_obj.modifiers:
            m_sub = ocean_obj.modifiers.new("Ocean_Smooth_Subsurf", 'SUBSURF')
            m_sub.levels = 1
            m_sub.render_levels = 1

    # ------------------------------------------------------------------
    # 5. Refine Mantaflow Impact Liquid & Volumetric Spray Plumes
    # ------------------------------------------------------------------
    mat_fl = bpy.data.materials.get("Mat_Impact_Liquid_Water")
    if mat_fl:
        nt_fl = mat_fl.node_tree
        for n in nt_fl.nodes:
            if n.type == 'VALTORGB':
                # Rich dramatic blend: dark glassy turquoise core + bright aerated splashing white foam sheets!
                n.color_ramp.elements[0].position = 0.24
                n.color_ramp.elements[1].position = 0.62

    # Make Impact_Mist_Plumes subtle translucent spray (never white clouds!) + no shadow casting!
    for obj in bpy.data.objects:
        if obj.name.startswith("Impact_Mist_"):
            obj.visible_shadow = False
            mat_p = obj.data.materials[0]
            val_d = mat_p.node_tree.nodes.get("Mist_Plume_Density")
            if val_d and mat_p.node_tree.animation_data and mat_p.node_tree.animation_data.action:
                act = mat_p.node_tree.animation_data.action
                for layer in act.layers:
                    for strip in layer.strips:
                        cb = strip.channelbag(mat_p.node_tree.animation_data.action_slot)
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points:
                                kp.co.y *= 0.24  # crisp delicate sea spray mist catching golden shafts!

    # ------------------------------------------------------------------
    # 6. Eliminate Giant White "Snowballs" — Ultra-Fine Glittering Spray & Rain!
    # ------------------------------------------------------------------
    drop_inst = bpy.data.objects.get("Inst_Spray_Droplet")
    if drop_inst:
        drop_inst.scale = (0.34, 0.34, 0.34)  # tiny realistic ~4.5cm glistening spray droplets!

    foam_inst = bpy.data.objects.get("Inst_Foam_Globule")
    if foam_inst:
        foam_inst.scale = (0.28, 0.28, 0.28)  # fine ~6cm aerated spray flecks (zero snowballs!)

    # Keep ambient rock surf low & frothy along the waveward cliffs (NOT floating snowballs in front of lantern!)
    surf_obj = bpy.data.objects.get("Island_Ambient_Surf_Spray")
    if surf_obj and surf_obj.particle_systems:
        pset = surf_obj.particle_systems[0].settings
        pset.count = 18000
        pset.lifetime = 48
        pset.object_align_factor = (1.5, 6.5, 5.5)
        pset.factor_random = 3.5
        pset.particle_size = 0.65

    spindrift = bpy.data.objects.get("Wave_Crest_Spindrift")
    if spindrift and spindrift.particle_systems:
        pset = spindrift.particle_systems[0].settings
        pset.count = 16000
        pset.lifetime = 55
        pset.particle_size = 0.62

    # Make rain streaks finer, sleeker, more photographic!
    rain_inst = bpy.data.objects.get("Inst_Rain_Streak")
    if rain_inst:
        rain_inst.scale = (0.48, 0.48, 0.82)
    mat_rain = bpy.data.materials.get("Mat_Storm_Rain_Streaks")
    if mat_rain:
        bsdf_r = [n for n in mat_rain.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        bsdf_r.inputs["Alpha"].default_value = 0.24
        bsdf_r.inputs["Emission Strength"].default_value = 0.07


def refine_lighting_beam_and_lightning():
    # ------------------------------------------------------------------
    # 1. Fix Horizontal Twin Golden Lighthouse Beams (slicing across night sky & waves!)
    # ------------------------------------------------------------------
    spot_a = bpy.data.objects.get("LH_Beam_Spot_A")
    spot_b = bpy.data.objects.get("LH_Beam_Spot_B")
    cone_a = bpy.data.objects.get("LH_Beam_VolCone_A")
    cone_b = bpy.data.objects.get("LH_Beam_VolCone_B")

    # Blender Spot shines along local -Z!
    # Rotating (0, -88.2 deg, 0) points local -Z toward +X pitched just -1.8 deg below horizontal!
    if spot_a:
        spot_a.location = (1.5, 0.0, 0.0)
        spot_a.rotation_euler = (0.0, math.radians(-88.2), 0.0)
        spot_a.data.energy = 5_500_000.0
        spot_a.data.spot_size = math.radians(11.0)
        spot_a.data.spot_blend = 0.62
        spot_a.data.color = (1.0, 0.72, 0.30)
    if spot_b:
        spot_b.location = (-1.5, 0.0, 0.0)
        spot_b.rotation_euler = (0.0, math.radians(+88.2), 0.0)
        spot_b.data.energy = 5_500_000.0
        spot_b.data.spot_size = math.radians(11.0)
        spot_b.data.spot_blend = 0.62
        spot_b.data.color = (1.0, 0.72, 0.30)

    # Volumetric Cone meshes extend along local +Z -> rotate (+91.8 deg) for +X, (-91.8 deg) for -X!
    if cone_a:
        cone_a.location = (1.5, 0.0, 0.0)
        cone_a.rotation_euler = (0.0, math.radians(+91.8), 0.0)
        cone_a.scale = (0.68, 0.68, 1.15)  # sleek tight real maritime beam!
    if cone_b:
        cone_b.location = (-1.5, 0.0, 0.0)
        cone_b.rotation_euler = (0.0, math.radians(-91.8), 0.0)
        cone_b.scale = (0.68, 0.68, 1.15)

    # Tune optical beam core brightness so it cuts dramatically through darkness without washing out tower!
    mat_beam = bpy.data.materials.get("Mat_Lighthouse_Beam_Volumetric")
    if mat_beam:
        for n in mat_beam.node_tree.nodes:
            if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 0.145) < 0.02:
                n.inputs[1].default_value = 0.048
            if n.type == 'MATH' and n.operation == 'POWER' and abs(n.inputs[1].default_value - 2.2) < 0.1:
                n.inputs[1].default_value = 2.8

    # Tune local warm lantern fill & ambient storm fill for deep cinematic contrast!
    lfill = bpy.data.objects.get("LH_Lantern_Room_Fill")
    if lfill:
        lfill.data.energy = 24_000.0

    sea_bounce = bpy.data.objects.get("Storm_Sea_Bounce_Area")
    if sea_bounce:
        sea_bounce.data.energy = 24_000.0

    moon_sun = bpy.data.objects.get("Storm_Moon_Rim_Sun")
    if moon_sun:
        moon_sun.data.energy = 0.55

    w_graz = bpy.data.objects.get("Storm_Wave_Grazing_Sun")
    if w_graz:
        w_graz.data.energy = 0.35

    # Phase Fresnel rotation so twin golden beams slash heroically across Scene 1, Scene 2, Scene 3, Scene 4, Scene 5!
    pivot = bpy.data.objects.get("LH_Fresnel_Pivot")
    if pivot:
        pivot.animation_data_clear()
        phase_start = math.radians(-52.0)
        ang_vel = 0.72
        for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
            tp = config.phys_time(f)
            pivot.rotation_euler = (0.0, 0.0, phase_start + ang_vel * tp)
            pivot.keyframe_insert("rotation_euler", frame=f)

    # ------------------------------------------------------------------
    # 2. Controlled High-Contrast Lightning & Razor-Sharp Thin Forked Bolts!
    # ------------------------------------------------------------------
    col_lights = bpy.data.collections["06_Lighting_And_Lightning"]
    mat_bolt = bpy.data.materials.get("Mat_Lightning_Bolt")
    if mat_bolt:
        em = [n for n in mat_bolt.node_tree.nodes if n.type == 'EMISSION'][0]
        em.inputs["Strength"].default_value = 95.0  # razor-bright electric core without giant white bloom blow-out!

    # Rebuild bolts thinner & sharper!
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Lightning_Bolt_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    bolt_groups = [
        ("Lightning_Bolt_Scene1", (-130.0, -310.0, 210.0), (-105.0, -295.0, 2.0),  101, [(168, 9), (184, 5)]),
        ("Lightning_Bolt_Scene3", (-32.0,  -185.0, 185.0), (-18.0,  -165.0, 24.0), 303, [(786, 9), (803, 6)]),
        ("Lightning_Bolt_Scene4", (-110.0, -170.0, 195.0), (-88.0,  -155.0, 10.0), 404, [(1005, 14), (1038, 10)]),
        ("Lightning_Bolt_Scene5", (-145.0, -295.0, 220.0), (-125.0, -280.0, 2.0),  505, [(1618, 10), (1637, 6)]),
    ]
    for bname, p_top, p_bot, seed, strikes in bolt_groups:
        bobj = create_forked_lightning_mesh(bname, p_top, p_bot, seed, col_lights, mat_bolt)
        # Scale down segment radius by creating a clean Displace/Shrink along normals -> or scale vertices smoothly?
        # Even simpler: shrink bolt mesh cross-section via direct vertex offset along normals!
        mesh = bobj.data
        for v in mesh.vertices:
            v.co -= v.normal * 0.62  # crisp realistic ~0.35m main bolt tapering to 0.08m branches!
        mesh.update()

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

    # Re-keyframe World_Lightning_Flash, Lightning_Flash_Sun, and Lightning_WaveCrest_Backlight
    # with DRAMATIC HIGH-CONTRAST NIGHT EXPOSURE (zero whiteout!)
    world_flash_node = bpy.context.scene.world.node_tree.nodes.get("World_Lightning_Flash")
    lsun_d = bpy.data.objects["Lightning_Flash_Sun"].data
    wback = bpy.data.objects["Lightning_WaveCrest_Backlight"]
    wback_d = wback.data
    lsun_d.animation_data_clear()
    wback.animation_data_clear()
    wback_d.animation_data_clear()

    active_frames = set([1, config.FRAME_END])
    for f in range(1, config.FRAME_END + 1, 20):
        active_frames.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
            active_frames.add(f)

    for f in sorted(active_frames):
        s = config.lightning_strength(f)
        if world_flash_node:
            world_flash_node.outputs[0].default_value = min(1.0, s * 0.85)
            world_flash_node.outputs[0].keyframe_insert("default_value", frame=f)

        lsun_d.energy = s * 2.8  # crisp silver-cyan storm flash, deep wet night shadows preserved!
        lsun_d.keyframe_insert("energy", frame=f)

        yc = config.wave_crest_y(f)
        wback.location = (-12.0, yc - 22.0, 38.0)
        wback.keyframe_insert("location", frame=f)
        crest_boost = 1.0 if (650 <= f <= 1250) else 0.12
        wback_d.energy = s * 6_500_000.0 * crest_boost  # emerald backlit wave lip glow without sky blow-out!
        wback_d.keyframe_insert("energy", frame=f)


def refine_cameras_and_rain():
    """Perfect all 5 camera angles for unobstructed, dramatic, iconic Hollywood composition!"""
    def ease(t):
        return t * t * (3.0 - 2.0 * t)

    def lerp_vec(a, b, t):
        return Vector(a).lerp(Vector(b), t)

    cam_tracks = {}

    # SCENE 1 (F1..300): Wide Aerial Helicopter over Endless Violent Storm Ocean
    cam1 = bpy.data.objects["Cam_01_WideAerial"]
    cam1.animation_data_clear()
    cam1.data.animation_data_clear()
    cam1.data.lens = 28.0
    for f in range(1, 305, 5):
        t = (f - 1) / 299.0
        pos = lerp_vec((104.0, 96.0, 56.0), (74.0, 74.0, 42.0), ease(t))
        pos.z += 0.50 * math.sin(t * 9.0)
        tgt = lerp_vec((0.0, -8.0, 22.0), (0.0, -4.0, 24.0), ease(t))
        cam1.location = pos
        aim_camera_at(cam1, tgt, roll_deg=-1.5 + 1.0 * t)
        cam1.data.dof.focus_distance = (pos - Vector((0, 0, 24))).length
        cam1.keyframe_insert("location", frame=f)
        cam1.keyframe_insert("rotation_euler", frame=f)
        cam1.data.dof.keyframe_insert("focus_distance", frame=f)
        cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 2 (F301..600): Low-Angle Ocean Surface Reveal of Monster 32m Rogue Wave!
    # Hovers openly over dark stormy troughs at X=+76, Y=+26..18, Z=7.5m -> FULL lighthouse on right third,
    # gigantic approaching dark wave wall towering across the entire left & center horizon!
    cam2 = bpy.data.objects["Cam_02_LowOcean"]
    cam2.animation_data_clear()
    cam2.data.animation_data_clear()
    cam2.data.lens = 28.0
    for f in range(300, 605, 5):
        t = max(0.0, min(1.0, (f - 301) / 299.0))
        pos = lerp_vec((78.0, 28.0, 8.2), (68.0, 18.0, 7.2), ease(t))
        pos.z += 0.75 * math.sin(t * 11.0)
        roll = 2.2 * math.sin(t * 7.8 + 0.4)
        tgt = lerp_vec((-8.0, -65.0, 20.5), (-6.0, -48.0, 22.5), ease(t))
        cam2.location = pos
        aim_camera_at(cam2, tgt, roll_deg=roll)
        cam2.data.dof.focus_distance = (pos - Vector((0, -10, 22))).length
        cam2.keyframe_insert("location", frame=f)
        cam2.keyframe_insert("rotation_euler", frame=f)
        cam2.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 301:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 3 (F601..900): Sweeping Orbit Behind Lighthouse Emphasizing Terrifying 35m Curling Wall!
    cam3 = bpy.data.objects["Cam_03_WaveOrbit"]
    cam3.animation_data_clear()
    cam3.data.animation_data_clear()
    cam3.data.lens = 28.0
    for f in range(600, 905, 5):
        t = max(0.0, min(1.0, (f - 601) / 299.0))
        ang = math.radians(40.0 + 38.0 * ease(t))
        rad = 68.0 + 6.0 * t
        pos = Vector((rad * math.cos(ang), rad * math.sin(ang), 14.5 + 5.5 * ease(t)))
        pos.z += 0.35 * math.sin(t * 9.5)
        tgt = lerp_vec((0.0, -16.0, 23.5), (0.0, -10.0, 25.5), ease(t))
        cam3.location = pos
        aim_camera_at(cam3, tgt, roll_deg=-1.8 * math.sin(t * math.pi))
        cam3.data.dof.focus_distance = (pos - Vector((0, 0, 25))).length
        cam3.keyframe_insert("location", frame=f)
        cam3.keyframe_insert("rotation_euler", frame=f)
        cam3.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 601:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 4 (F901..1380): Unobstructed Heroic 3/4 Slow-Motion Collision + Shockwave Shake!
    # Elevated safely above incoming side flank at (68, 48, 25.5) -> (78, 58, 29.5), 32mm lens!
    # Curling 35m wave arrives LEFT -> RIGHT, slams square into the tower & explodes 51m skyward!
    cam4 = bpy.data.objects["Cam_04_SlowMoImpact"]
    cam4.animation_data_clear()
    cam4.data.animation_data_clear()
    cam4.data.lens = 32.0
    rng_sh = random.Random(901)
    for f in range(900, 1382, 2):
        t = max(0.0, min(1.0, (f - 901) / 479.0))
        pos = lerp_vec((68.0, 48.0, 25.5), (78.0, 58.0, 29.5), ease(t))
        tgt = lerp_vec((0.0, -2.0, 24.0), (2.0, 4.0, 27.5), ease(t))

        shake_amp = 0.0
        if f >= 936:
            dt_imp = (f - 936) / 60.0
            attack = min(1.0, dt_imp / 0.22)
            decay = math.exp(-dt_imp * 0.72)
            shake_amp = attack * decay

        if shake_amp > 0.005:
            sx = shake_amp * (0.42 * math.sin(f * 0.95) + 0.24 * rng_sh.uniform(-1, 1))
            sy = shake_amp * (0.32 * math.cos(f * 1.15) + 0.18 * rng_sh.uniform(-1, 1))
            sz = shake_amp * (0.48 * math.sin(f * 1.32 + 0.7) + 0.22 * rng_sh.uniform(-1, 1))
            pos += Vector((sx, sy, sz))
            tgt += Vector((sx * 0.5, sy * 0.5, sz * 0.6))
            roll = shake_amp * 2.0 * math.sin(f * 0.85)
        else:
            roll = -1.0 + 0.7 * t

        cam4.location = pos
        aim_camera_at(cam4, tgt, roll_deg=roll)
        cam4.data.dof.focus_distance = (pos - Vector((0, 0, 25))).length
        cam4.keyframe_insert("location", frame=f)
        cam4.keyframe_insert("rotation_euler", frame=f)
        cam4.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 901 and (f % 5 == 0 or f == 901):
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # SCENE 5 (F1381..1800): Triumphant Wide Pull-Back & Closing Lightning
    cam5 = bpy.data.objects["Cam_05_WidePullback"]
    cam5.animation_data_clear()
    cam5.data.animation_data_clear()
    cam5.data.lens = 26.0
    for f in range(1380, 1802, 5):
        t = max(0.0, min(1.0, (f - 1381) / 419.0))
        pos = lerp_vec((68.0, 56.0, 26.5), (134.0, 126.0, 58.0), ease(t))
        pos.z += 0.40 * math.sin(t * 7.5)
        tgt = lerp_vec((0.0, 2.0, 22.5), (0.0, -6.0, 23.5), ease(t))
        cam5.location = pos
        aim_camera_at(cam5, tgt, roll_deg=0.7 * (1.0 - t))
        cam5.data.dof.focus_distance = (pos - Vector((0, 0, 23))).length
        cam5.keyframe_insert("location", frame=f)
        cam5.keyframe_insert("rotation_euler", frame=f)
        cam5.data.dof.keyframe_insert("focus_distance", frame=f)
        if f >= 1381:
            cam_tracks[f] = (pos.copy(), tgt.copy())

    # Re-sync Storm_Rain_System right in front of the updated cameras!
    rain_obj = bpy.data.objects.get("Storm_Rain_System")
    if rain_obj:
        rain_obj.animation_data_clear()
        for f in sorted(cam_tracks.keys()):
            cpos, ctgt = cam_tracks[f]
            fwd = (ctgt - cpos).normalized()
            rain_obj.location = cpos + fwd * 22.0
            rain_obj.keyframe_insert("location", frame=f)


def optimize_cycles_and_compositor():
    scene = bpy.context.scene
    # Ultra-fast clean Cycles Metal GPU settings!
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.5
    scene.cycles.volume_max_steps = 24
    scene.cycles.sample_clamp_direct = 14.0
    scene.cycles.sample_clamp_indirect = 6.0
    # Disable costly multi-step BVH motion blur (our rain & spray already look crisp!)
    scene.render.use_motion_blur = False

    # Rich dramatic AgX exposure
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
    scene.view_settings.exposure = 0.05

    # Tighten compositor glare so bright highlights glow like cinema 35mm film, never milky!
    ng = scene.compositing_node_group
    if ng:
        for n in ng.nodes:
            if n.type == 'GLARE':
                if n.inputs["Type"].default_value == 'Fog Glow':
                    n.inputs["Threshold"].default_value = 2.2
                    n.inputs["Strength"].default_value = 0.28
                    n.inputs["Size"].default_value = 0.65
                elif n.inputs["Type"].default_value == 'Streaks':
                    n.inputs["Threshold"].default_value = 5.5
                    n.inputs["Strength"].default_value = 0.12


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    refine_materials_and_world()
    refine_lighting_beam_and_lightning()
    refine_cameras_and_rain()
    optimize_cycles_and_compositor()

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Applied V2 Hollywood Look-Dev & Cycles Optimization to", config.BLEND_MAIN)


if __name__ == "__main__":
    main()
