"""V3 Stormy Sunset Dusk & True Transparent Liquid Water Overhaul on Lighthouse_Storm.blend:
1. Stormy Sunset Dusk World + Animated Slowly Setting Sun (4.8 deg -> 1.1 deg across 30s!):
   - Heavy dark brooding violet-charcoal storm thunderheads overhead
   - Fiery amber-copper-crimson horizon break where the dying sun sets behind the approaching wave (-Y/-X)
   - Molten golden-orange grazing light skimming across every choppy liquid wave crest & wet basalt crag!
2. True Liquid Transparent / Refractive Atlantic Ocean Shader (ZERO solid snow-blanket ridges!):
   - Dark abyssal ocean seabed plane (Z=-28m) + real physical Transmission (0.85) + Volume Absorption
     + crisp mirror-glossy micro-capillary Fresnel (IOR=1.333, Roughness=0.022..0.065)
   - Thin curling 35m wave crest transmits real dying sunset sunlight -> glowing translucent emerald-jade/amber sea glass!
   - Delicate torn lacy broken sea foam ONLY on sharpest breaking tips (never covering the wave like snow!).
3. True Liquid-Crystal Refractive Mantaflow FLIP Liquid Shader (Transmission=0.92, Volume Absorption,
   <20% lacy white froth -> ZERO solid grey concrete splashes!).
4. Airy, Wispy, Sun-Backlit Volumetric Sea-Spray Mist (Density=0.085, Anisotropy=0.78 -> glowing golden-silver spray!)."""
import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import create_mesh_object, link_to_collection


def build_stormy_sunset_world_and_sun():
    scene = bpy.context.scene
    col_lights = bpy.data.collections["06_Lighting_And_Lightning"]

    # ------------------------------------------------------------------
    # 1. Stormy Sunset Dusk Perspective Sky (Dark Storm Clouds + Dying Sun Horizon Break!)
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

    # Sun direction in world space (setting right behind the storm wave in -Y / -X quarter!)
    # Azimuth = -152 deg -> unit horizontal dir = (-0.47, -0.88)
    val_sun_elev = nt.nodes.new("ShaderNodeValue")
    val_sun_elev.name = "Sunset_Elevation_Z"
    val_sun_elev.outputs[0].default_value = 0.085  # ~4.8 deg at F1 -> 0.018 (~1.0 deg) at F1800!

    comb_sundir = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_sundir.inputs["X"].default_value = -0.46
    comb_sundir.inputs["Y"].default_value = -0.885
    nt.links.new(val_sun_elev.outputs[0], comb_sundir.inputs["Z"])

    norm_sun = nt.nodes.new("ShaderNodeVectorMath"); norm_sun.operation = 'NORMALIZE'
    nt.links.new(comb_sundir.outputs["Vector"], norm_sun.inputs[0])

    norm_ray = nt.nodes.new("ShaderNodeVectorMath"); norm_ray.operation = 'NORMALIZE'
    nt.links.new(tc.outputs["Generated"], norm_ray.inputs[0])

    # Dot product between sky ray and dying sun direction -> drives glowing sunset horizon break & sun disc!
    sun_dot = nt.nodes.new("ShaderNodeVectorMath"); sun_dot.operation = 'DOT_PRODUCT'
    nt.links.new(norm_ray.outputs["Vector"], sun_dot.inputs[0])
    nt.links.new(norm_sun.outputs["Vector"], sun_dot.inputs[1])

    # True 3D perspective cloud ceiling projection
    z_add = nt.nodes.new("ShaderNodeMath"); z_add.operation = 'ADD'; z_add.inputs[1].default_value = 0.085
    nt.links.new(sep.outputs["Z"], z_add.inputs[0])
    z_den = nt.nodes.new("ShaderNodeMath"); z_den.operation = 'MAXIMUM'; z_den.inputs[1].default_value = 0.042
    nt.links.new(z_add.outputs[0], z_den.inputs[0])

    u_p = nt.nodes.new("ShaderNodeMath"); u_p.operation = 'DIVIDE'
    nt.links.new(sep.outputs["X"], u_p.inputs[0]); nt.links.new(z_den.outputs[0], u_p.inputs[1])
    v_p = nt.nodes.new("ShaderNodeMath"); v_p.operation = 'DIVIDE'
    nt.links.new(sep.outputs["Y"], v_p.inputs[0]); nt.links.new(z_den.outputs[0], v_p.inputs[1])

    val_drift = nt.nodes.new("ShaderNodeValue"); val_drift.name = "Sky_Cloud_Drift"
    v_dr = nt.nodes.new("ShaderNodeMath"); v_dr.operation = 'ADD'
    nt.links.new(v_p.outputs[0], v_dr.inputs[0]); nt.links.new(val_drift.outputs[0], v_dr.inputs[1])

    comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_p.outputs[0], comb_uv.inputs["X"])
    nt.links.new(v_dr.outputs[0], comb_uv.inputs["Y"])

    # Heavy realistic overcast thunderhead clouds (ZERO Distortion -> real storm clouds!)
    n_cl1 = nt.nodes.new("ShaderNodeTexNoise")
    n_cl1.noise_type = 'FBM'; n_cl1.inputs["Scale"].default_value = 0.44
    n_cl1.inputs["Detail"].default_value = 10.0; n_cl1.inputs["Roughness"].default_value = 0.58
    nt.links.new(comb_uv.outputs["Vector"], n_cl1.inputs["Vector"])

    n_cl2 = nt.nodes.new("ShaderNodeTexNoise")
    n_cl2.noise_type = 'FBM'; n_cl2.inputs["Scale"].default_value = 1.15
    n_cl2.inputs["Detail"].default_value = 8.0; n_cl2.inputs["Roughness"].default_value = 0.62
    nt.links.new(comb_uv.outputs["Vector"], n_cl2.inputs["Vector"])

    mix_cl = nt.nodes.new("ShaderNodeMix"); mix_cl.data_type = 'FLOAT'; mix_cl.inputs["Factor"].default_value = 0.36
    nt.links.new(n_cl1.outputs["Fac"], mix_cl.inputs[2]); nt.links.new(n_cl2.outputs["Fac"], mix_cl.inputs[3])

    # Dark dramatic twilight storm cloud base colors (deep storm-indigo/charcoal underbellies -> cold steel-violet breaks)
    ramp_storm = nt.nodes.new("ShaderNodeValToRGB")
    ramp_storm.color_ramp.elements[0].position = 0.24
    ramp_storm.color_ramp.elements[0].color = (0.015, 0.020, 0.032, 1.0)  # heavy dark storm thunderheads
    e1 = ramp_storm.color_ramp.elements.new(0.56)
    e1.color = (0.052, 0.068, 0.095, 1.0)                                 # moody stormy twilight slate
    ramp_storm.color_ramp.elements[-1].position = 0.86
    ramp_storm.color_ramp.elements[-1].color = (0.145, 0.165, 0.195, 1.0) # pale silver twilight breaks
    nt.links.new(mix_cl.outputs[0], ramp_storm.inputs["Fac"])

    # Dying Sunset Horizon Glow Band (glowing burning amber-copper-crimson low near horizon in -Y/-X!)
    # Horizon band mask: peaks right near Z = 0.0..0.16, fades cleanly upward into dark storm anvil!
    map_hor_z = nt.nodes.new("ShaderNodeMapRange"); map_hor_z.clamp = True; map_hor_z.interpolation_type = 'SMOOTHSTEP'
    map_hor_z.inputs["From Min"].default_value = -0.02
    map_hor_z.inputs["From Max"].default_value = 0.26
    map_hor_z.inputs["To Min"].default_value = 1.0
    map_hor_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_hor_z.inputs["Value"])

    # Directional sunset glow cone around the dying sun azimuth (dot > 0.25 -> wide burning golden horizon!)
    map_sun_az = nt.nodes.new("ShaderNodeMapRange"); map_sun_az.clamp = True; map_sun_az.interpolation_type = 'SMOOTHSTEP'
    map_sun_az.inputs["From Min"].default_value = 0.15
    map_sun_az.inputs["From Max"].default_value = 0.985
    nt.links.new(sun_dot.outputs["Value"], map_sun_az.inputs["Value"])

    sun_glow_pow = nt.nodes.new("ShaderNodeMath"); sun_glow_pow.operation = 'POWER'; sun_glow_pow.inputs[1].default_value = 1.85
    nt.links.new(map_sun_az.outputs["Result"], sun_glow_pow.inputs[0])

    # Cloud-gap sunset rim fire (glowing fiery orange-copper along thin cloud breaks near horizon!)
    ramp_fire_cl = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fire_cl.color_ramp.elements[0].position = 0.28
    ramp_fire_cl.color_ramp.elements[0].color = (0.18, 0.06, 0.04, 1.0)   # dark brooding cloud undersides catching crimson
    e_f1 = ramp_fire_cl.color_ramp.elements.new(0.58)
    e_f1.color = (0.95, 0.34, 0.09, 1.0)                                  # burning copper-amber sunset cloud edges!
    ramp_fire_cl.color_ramp.elements[-1].position = 0.82
    ramp_fire_cl.color_ramp.elements[-1].color = (2.40, 1.15, 0.42, 1.0)  # molten golden sunset cloud tear!
    nt.links.new(mix_cl.outputs[0], ramp_fire_cl.inputs["Fac"])

    # Modulate sunset intensity over 30s as the sun slowly sinks into the sea (1.0 -> 0.42!)
    val_sun_fade = nt.nodes.new("ShaderNodeValue"); val_sun_fade.name = "Sunset_Dusk_Fade"
    val_sun_fade.outputs[0].default_value = 1.0

    m_s1 = nt.nodes.new("ShaderNodeMath"); m_s1.operation = 'MULTIPLY'
    nt.links.new(map_hor_z.outputs["Result"], m_s1.inputs[0])
    nt.links.new(sun_glow_pow.outputs[0], m_s1.inputs[1])

    m_s2 = nt.nodes.new("ShaderNodeMath"); m_s2.operation = 'MULTIPLY'
    nt.links.new(m_s1.outputs[0], m_s2.inputs[0])
    nt.links.new(val_sun_fade.outputs[0], m_s2.inputs[1])

    # Soft misty glowing sun disc peeking just through the stormy horizon tear!
    map_disc = nt.nodes.new("ShaderNodeMapRange"); map_disc.clamp = True; map_disc.interpolation_type = 'SMOOTHSTEP'
    map_disc.inputs["From Min"].default_value = 0.9965
    map_disc.inputs["From Max"].default_value = 0.9996
    nt.links.new(sun_dot.outputs["Value"], map_disc.inputs["Value"])

    m_disc = nt.nodes.new("ShaderNodeMath"); m_disc.operation = 'MULTIPLY'
    nt.links.new(map_disc.outputs["Result"], m_disc.inputs[0])
    nt.links.new(val_sun_fade.outputs[0], m_disc.inputs[1])

    # Blend storm sky + fiery sunset horizon cloud break
    mix_sunset = nt.nodes.new("ShaderNodeMix"); mix_sunset.data_type = 'RGBA'; mix_sunset.blend_type = 'ADD'
    nt.links.new(m_s2.outputs[0], mix_sunset.inputs["Factor"])
    nt.links.new(ramp_storm.outputs["Color"], mix_sunset.inputs[6])
    nt.links.new(ramp_fire_cl.outputs["Color"], mix_sunset.inputs[7])

    # Add molten veiled sunset sun core!
    mix_disc = nt.nodes.new("ShaderNodeMix"); mix_disc.data_type = 'RGBA'; mix_disc.blend_type = 'ADD'
    mix_disc.inputs[7].default_value = (12.0, 5.2, 1.4, 1.0)
    nt.links.new(m_disc.outputs[0], mix_disc.inputs["Factor"])
    nt.links.new(mix_sunset.outputs[2], mix_disc.inputs[6])

    # Lightning cloud sheet-flash (crisp silver-violet flashes inside dark upper storm clouds!)
    val_flash = nt.nodes.new("ShaderNodeValue"); val_flash.name = "World_Lightning_Flash"
    val_flash.outputs[0].default_value = 0.0
    mix_fl = nt.nodes.new("ShaderNodeMix"); mix_fl.data_type = 'RGBA'; mix_fl.blend_type = 'ADD'
    mix_fl.inputs[7].default_value = (0.55, 0.68, 0.95, 1.0)
    nt.links.new(val_flash.outputs[0], mix_fl.inputs["Factor"])
    nt.links.new(mix_disc.outputs[2], mix_fl.inputs[6])
    nt.links.new(mix_fl.outputs[2], bg.inputs["Color"])

    # Sky strength (bright enough for lush glossy ocean sunset reflections, dark enough for violent storm drama!)
    m_bg = nt.nodes.new("ShaderNodeMath"); m_bg.operation = 'MULTIPLY_ADD'
    m_bg.inputs[1].default_value = 0.85
    m_bg.inputs[2].default_value = 0.95
    nt.links.new(val_flash.outputs[0], m_bg.inputs[0])
    nt.links.new(m_bg.outputs[0], bg.inputs["Strength"])

    # Animate slowly sinking sunset across the 30s sequence (4.8 deg -> 1.1 deg!) + cloud drift + lightning!
    for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
        t = (f - 1) / float(config.FRAME_END - 1)
        val_sun_elev.outputs[0].default_value = 0.086 - 0.068 * t
        val_sun_elev.outputs[0].keyframe_insert("default_value", frame=f)
        val_sun_fade.outputs[0].default_value = 1.05 - 0.52 * (t ** 1.15)
        val_sun_fade.outputs[0].keyframe_insert("default_value", frame=f)
        val_drift.outputs[0].default_value = -config.phys_time(f) * 0.032
        val_drift.outputs[0].keyframe_insert("default_value", frame=f)

    # Re-keyframe World_Lightning_Flash
    lframes = set([1, config.FRAME_END])
    for f in range(1, config.FRAME_END + 1, 20): lframes.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2): lframes.add(f)
    for f in sorted(lframes):
        val_flash.outputs[0].default_value = min(0.85, config.lightning_strength(f) * 0.58)
        val_flash.outputs[0].keyframe_insert("default_value", frame=f)

    # ------------------------------------------------------------------
    # 2. REAL Physical Setting Sun Light (aligned right to the burning sunset break!)
    #    Skims golden-copper light across EVERY wave crest & backlights the translucent 35m wave!
    # ------------------------------------------------------------------
    old_s = bpy.data.objects.get("Sunset_Dying_Sun")
    if old_s:
        bpy.data.objects.remove(old_s, do_unlink=True)
    sd = bpy.data.lights.new("Sunset_Dying_Sun", 'SUN')
    sd.color = (1.0, 0.48, 0.18)    # molten dying sunset amber-copper!
    sd.energy = 5.5
    sd.angle = math.radians(3.8)    # warm soft cloud-diffused sunset disc!
    so = bpy.data.objects.new("Sunset_Dying_Sun", sd)
    # Direction FROM (-0.46, -0.885, +elev) TOWARD (+0.46, +0.885, -elev)!
    # Light shines along local -Z!
    link_to_collection(so, col_lights)
    so.visible_volume_scatter = False  # keeps global mist clean; we scatter it subtly on spray mist!

    for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
        t = (f - 1) / float(config.FRAME_END - 1)
        elev_z = 0.086 - 0.068 * t
        # Vector pointing FROM sun TO scene = (+0.46, +0.885, -elev_z)
        ray_dir = Vector((0.46, 0.885, -elev_z)).normalized()
        so.rotation_euler = ray_dir.to_track_quat('-Z', 'Y').to_euler()
        so.keyframe_insert("rotation_euler", frame=f)
        # Sun gradually dims & reddens as it sinks down into the storm horizon!
        sd.energy = 6.2 - 3.6 * (t ** 1.15)
        sd.keyframe_insert("energy", frame=f)
        sd.color = (1.0, 0.52 - 0.16 * t, 0.22 - 0.10 * t)
        sd.keyframe_insert("color", frame=f)

    # Balance cool stormy sky ambient rim lights so shadows are rich cool stormy blue-violet contrasting the warm sunset!
    for lname, col, en in [
        ("Storm_Overcast_Rim_Sun",      (0.45, 0.58, 0.82), 0.72),
        ("Storm_Sea_Grazing_Sun",       (0.48, 0.62, 0.84), 0.48),
        ("Storm_Overcast_FrontFill_Sun",(0.42, 0.54, 0.76), 0.58),
    ]:
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.data.color = col
            lo.data.energy = en
            lo.visible_volume_scatter = False

    # Keep rotating warm lighthouse beams dramatic & clear through the stormy dusk!
    mat_mist = bpy.data.materials["Mat_Real_Storm_Mist"]
    pvol = [n for n in mat_mist.node_tree.nodes if n.bl_idname == 'ShaderNodeVolumePrincipled'][0]
    pvol.inputs["Density"].default_value = 0.00052
    pvol.inputs["Anisotropy"].default_value = 0.74
    pvol.inputs["Color"].default_value = (0.76, 0.74, 0.78, 1.0)

    for bname in ("LH_Beam_Spot_A", "LH_Beam_Spot_B"):
        bo = bpy.data.objects[bname]
        bo.data.energy = 14_000_000.0
        bo.data.color = (1.0, 0.76, 0.36)
        bo.data.spot_size = math.radians(10.0)
        bo.data.spot_blend = 0.88
        bo.visible_volume_scatter = True


def build_transparent_liquid_ocean_and_seabed():
    """Make the Ocean & 35m Curling Wave 100% LIQUID, TRANSPARENT, REFRACTIVE GLASSY WATER
    (ZERO solid snow-blanket ridges!!):
    - Deep dark Ocean_Seabed_Floor at Z=-28m
    - Principled BSDF (Transmission=0.88, IOR=1.333, Roughness=0.022..0.068) + Volume Absorption
    - Translucent backlit sea-glass emerald-jade glow right on the thin upper curling crest!
    - Delicate torn lacy whitewater veins ONLY on sharpest crests (never opaque snow!)."""
    col_oc = bpy.data.collections["04_Ocean_And_Wave"]

    # 1. Add Dark Abyssal Ocean Seabed Floor at Z = -28m so refractive water has true physical depth!
    old_bed = bpy.data.objects.get("Ocean_Seabed_Floor")
    if old_bed:
        bpy.data.objects.remove(old_bed, do_unlink=True)
    mat_bed = bpy.data.materials.get("Mat_Abyssal_Seabed") or bpy.data.materials.new("Mat_Abyssal_Seabed")
    nt_b = mat_bed.node_tree; nt_b.nodes.clear()
    out_b = nt_b.nodes.new("ShaderNodeOutputMaterial")
    bsdf_b = nt_b.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_b.inputs["Base Color"].default_value = (0.002, 0.009, 0.014, 1.0)
    bsdf_b.inputs["Roughness"].default_value = 1.0
    nt_b.links.new(bsdf_b.outputs["BSDF"], out_b.inputs["Surface"])

    bm_bed = bmesh.new()
    bmesh.ops.create_grid(bm_bed, x_segments=4, y_segments=4, size=1400.0, matrix=Matrix.Translation((0.0, 0.0, -28.0)))
    bed = create_mesh_object("Ocean_Seabed_Floor", bm_bed, col_oc, mat_bed, smooth=False)
    bed.visible_shadow = False

    # 2. Reduce excessive lip_foam breadth inside GN_Real_35m_Rogue_Wave so the curling 35m wave
    #    shows 80% pure liquid glass/emerald water instead of a solid white snow cap!!
    oc = bpy.data.objects["Ocean_Real_FFT_Surface"]
    oc1 = oc.modifiers["Ocean_JONSWAP_Swell"]
    oc1.foam_coverage = 0.02
    oc2 = oc.modifiers["Ocean_PHILLIPS_Chop"]
    oc2.foam_coverage = 0.01

    ng = oc.modifiers["Rogue_Wave_GN"].node_group
    for n in ng.nodes:
        # Narrow lip_foam right to the ragged very top breaking edge (u_eff 0.80..0.98 instead of 0.58..0.96!)
        if n.type == 'MAP_RANGE' and abs(n.inputs["From Min"].default_value - 0.58) < 0.02:
            n.inputs["From Min"].default_value = 0.82
            n.inputs["From Max"].default_value = 0.99
            n.inputs["To Max"].default_value = 0.72
        # Slightly broaden crest_mask so the upper 14m of the 35m wave glows translucent sea-glass emerald-amber!
        if n.type == 'MAP_RANGE' and abs(n.inputs["From Min"].default_value - 0.48) < 0.02:
            n.inputs["From Min"].default_value = 0.34
            n.inputs["From Max"].default_value = 0.92

    # 3. Rebuild Mat_Real_Atlantic_Ocean as TRUE REFRACTIVE TRANSPARENT LIQUID GLASS SEAWATER!
    mat = bpy.data.materials["Mat_Real_Atlantic_Ocean"]
    nt = mat.node_tree; nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    attr_f1 = nt.nodes.new("ShaderNodeAttribute"); attr_f1.attribute_name = "foam_swell"
    attr_f2 = nt.nodes.new("ShaderNodeAttribute"); attr_f2.attribute_name = "foam_chop"
    attr_crest = nt.nodes.new("ShaderNodeAttribute"); attr_crest.attribute_name = "crest_mask"
    attr_wfoam = nt.nodes.new("ShaderNodeAttribute"); attr_wfoam.attribute_name = "wave_foam"

    val_t = nt.nodes.new("ShaderNodeValue"); val_t.name = "Ocean_Shader_Time"
    for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
        val_t.outputs[0].default_value = config.phys_time(f)
        val_t.outputs[0].keyframe_insert("default_value", frame=f)

    comb_dr = nt.nodes.new("ShaderNodeCombineXYZ")
    m_dr = nt.nodes.new("ShaderNodeMath"); m_dr.operation = 'MULTIPLY'; m_dr.inputs[1].default_value = -0.65
    nt.links.new(val_t.outputs[0], m_dr.inputs[0]); nt.links.new(m_dr.outputs[0], comb_dr.inputs["Y"])
    p_anim = nt.nodes.new("ShaderNodeVectorMath"); p_anim.operation = 'ADD'
    nt.links.new(geom.outputs["Position"], p_anim.inputs[0]); nt.links.new(comb_dr.outputs["Vector"], p_anim.inputs[1])

    # Razor-crisp 3-octave liquid water capillary chop bump (catches millions of sparkling sunset reflections!)
    m_r1 = nt.nodes.new("ShaderNodeMapping"); m_r1.inputs["Scale"].default_value = (0.20, 0.14, 0.20)
    nt.links.new(p_anim.outputs["Vector"], m_r1.inputs["Vector"])
    n_r1 = nt.nodes.new("ShaderNodeTexNoise")
    n_r1.inputs["Scale"].default_value = 2.6; n_r1.inputs["Detail"].default_value = 10.0; n_r1.inputs["Roughness"].default_value = 0.62
    nt.links.new(m_r1.outputs["Vector"], n_r1.inputs["Vector"])

    m_r2 = nt.nodes.new("ShaderNodeMapping"); m_r2.inputs["Scale"].default_value = (1.1, 0.75, 1.1)
    nt.links.new(p_anim.outputs["Vector"], m_r2.inputs["Vector"])
    n_r2 = nt.nodes.new("ShaderNodeTexNoise")
    n_r2.inputs["Scale"].default_value = 4.2; n_r2.inputs["Detail"].default_value = 8.0; n_r2.inputs["Roughness"].default_value = 0.66
    nt.links.new(m_r2.outputs["Vector"], n_r2.inputs["Vector"])

    m_r3 = nt.nodes.new("ShaderNodeMapping"); m_r3.inputs["Scale"].default_value = (5.2, 3.8, 5.2)
    nt.links.new(p_anim.outputs["Vector"], m_r3.inputs["Vector"])
    n_r3 = nt.nodes.new("ShaderNodeTexNoise")
    n_r3.inputs["Scale"].default_value = 3.8; n_r3.inputs["Detail"].default_value = 6.0; n_r3.inputs["Roughness"].default_value = 0.60
    nt.links.new(m_r3.outputs["Vector"], n_r3.inputs["Vector"])

    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.58; b1.inputs["Distance"].default_value = 0.24
    nt.links.new(n_r1.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.42; b2.inputs["Distance"].default_value = 0.06
    nt.links.new(n_r2.outputs["Fac"], b2.inputs["Height"]); nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    b3 = nt.nodes.new("ShaderNodeBump"); b3.inputs["Strength"].default_value = 0.24; b3.inputs["Distance"].default_value = 0.015
    nt.links.new(n_r3.outputs["Fac"], b3.inputs["Height"]); nt.links.new(b2.outputs["Normal"], b3.inputs["Normal"])

    # TRUE REFRACTIVE LIQUID SEAWATER BSDF (glossy wet Fresnel IOR=1.333 + real Transmission!)
    bsdf_w = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_wc = nt.nodes.new("ShaderNodeMix"); mix_wc.data_type = 'RGBA'
    mix_wc.inputs[6].default_value = (0.04, 0.16, 0.17, 1.0)  # transmissive deep teal-indigo ocean tint
    mix_wc.inputs[7].default_value = (0.14, 0.52, 0.46, 1.0)  # luminous translucent sea-glass emerald crest!
    nt.links.new(attr_crest.outputs["Fac"], mix_wc.inputs["Factor"])
    nt.links.new(mix_wc.outputs[2], bsdf_w.inputs["Base Color"])

    map_wr = nt.nodes.new("ShaderNodeMapRange"); map_wr.clamp = True
    map_wr.inputs["From Min"].default_value = 0.25; map_wr.inputs["From Max"].default_value = 0.80
    map_wr.inputs["To Min"].default_value = 0.018; map_wr.inputs["To Max"].default_value = 0.068  # true liquid mirror wet!
    nt.links.new(n_r2.outputs["Fac"], map_wr.inputs["Value"])
    nt.links.new(map_wr.outputs["Result"], bsdf_w.inputs["Roughness"])

    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Transmission Weight"].default_value = 0.86  # 86% TRUE REFRACTIVE TRANSPARENCY!
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.80
    bsdf_w.inputs["Coat Weight"].default_value = 0.50
    bsdf_w.inputs["Coat Roughness"].default_value = 0.015
    nt.links.new(b3.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Backlit Emerald-Jade & Warm Sunset Translucent Glow through the thin upper curling wave wall!
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.08, 0.44, 0.38, 1.0)  # real physical sunlit ocean wave glow!
    nt.links.new(b3.outputs["Normal"], transl.inputs["Normal"])

    map_tr = nt.nodes.new("ShaderNodeMapRange"); map_tr.clamp = True
    map_tr.inputs["From Min"].default_value = 0.35; map_tr.inputs["From Max"].default_value = 0.90
    map_tr.inputs["To Min"].default_value = 0.0; map_tr.inputs["To Max"].default_value = 0.52
    nt.links.new(attr_crest.outputs["Fac"], map_tr.inputs["Value"])

    mix_wt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_tr.outputs["Result"], mix_wt.inputs["Fac"])
    nt.links.new(bsdf_w.outputs["BSDF"], mix_wt.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_wt.inputs[2])

    # DELICATE, SHREDDED, BROKEN LACY SEA FOAM (NEVER a solid white snow blanket!)
    m_f1 = nt.nodes.new("ShaderNodeMapping"); m_f1.inputs["Scale"].default_value = (0.42, 0.12, 0.35)
    nt.links.new(p_anim.outputs["Vector"], m_f1.inputs["Vector"])
    n_f1 = nt.nodes.new("ShaderNodeTexNoise")
    n_f1.noise_type = 'FBM'; n_f1.inputs["Scale"].default_value = 2.4
    n_f1.inputs["Detail"].default_value = 12.0; n_f1.inputs["Roughness"].default_value = 0.78
    n_f1.inputs["Distortion"].default_value = 0.42
    nt.links.new(m_f1.outputs["Vector"], n_f1.inputs["Vector"])

    n_fmacro = nt.nodes.new("ShaderNodeTexNoise")
    n_fmacro.inputs["Scale"].default_value = 0.018; n_fmacro.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n_fmacro.inputs["Vector"])

    n_ffine = nt.nodes.new("ShaderNodeTexNoise")
    n_ffine.inputs["Scale"].default_value = 4.5; n_ffine.inputs["Detail"].default_value = 10.0; n_ffine.inputs["Roughness"].default_value = 0.78
    nt.links.new(p_anim.outputs["Vector"], n_ffine.inputs["Vector"])

    add_fft = nt.nodes.new("ShaderNodeMath"); add_fft.operation = 'ADD'
    nt.links.new(attr_f1.outputs["Fac"], add_fft.inputs[0]); nt.links.new(attr_f2.outputs["Fac"], add_fft.inputs[1])
    fft_br = nt.nodes.new("ShaderNodeMath"); fft_br.operation = 'MULTIPLY'
    nt.links.new(add_fft.outputs[0], fft_br.inputs[0]); nt.links.new(n_fmacro.outputs["Fac"], fft_br.inputs[1])

    max_src = nt.nodes.new("ShaderNodeMath"); max_src.operation = 'MAXIMUM'
    nt.links.new(fft_br.outputs[0], max_src.inputs[0]); nt.links.new(attr_wfoam.outputs["Fac"], max_src.inputs[1])

    # Delicate fine shredded foam mask (much higher threshold so dark glassy water shows through!)
    m_fo1 = nt.nodes.new("ShaderNodeMath"); m_fo1.operation = 'MULTIPLY'
    nt.links.new(max_src.outputs[0], m_fo1.inputs[0]); nt.links.new(n_f1.outputs["Fac"], m_fo1.inputs[1])
    m_fo2 = nt.nodes.new("ShaderNodeMath"); m_fo2.operation = 'MULTIPLY'
    nt.links.new(m_fo1.outputs[0], m_fo2.inputs[0]); nt.links.new(n_ffine.outputs["Fac"], m_fo2.inputs[1])

    ramp_fo = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fo.color_ramp.elements[0].position = 0.16
    ramp_fo.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_m = ramp_fo.color_ramp.elements.new(0.28)
    e_m.color = (0.38, 0.38, 0.38, 1.0)
    ramp_fo.color_ramp.elements[-1].position = 0.48
    ramp_fo.color_ramp.elements[-1].color = (0.78, 0.78, 0.78, 1.0)  # never 100% solid snow!
    nt.links.new(m_fo2.outputs[0], ramp_fo.inputs["Fac"])

    # Subtle wind-driven Langmuir lacy foam wisps across glassy swells
    ramp_lang = nt.nodes.new("ShaderNodeValToRGB")
    ramp_lang.color_ramp.elements[0].position = 0.70
    ramp_lang.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_lang.color_ramp.elements[1].position = 0.88
    ramp_lang.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(n_f1.outputs["Fac"], ramp_lang.inputs["Fac"])

    max_f = nt.nodes.new("ShaderNodeMath"); max_f.operation = 'MAXIMUM'
    nt.links.new(ramp_fo.outputs["Color"], max_f.inputs[0]); nt.links.new(ramp_lang.outputs["Color"], max_f.inputs[1])

    # Delicate backlit translucent sea foam BSDF (catches warm golden sunset glow!)
    bsdf_fm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_fm.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf_fm.inputs["Roughness"].default_value = 0.42
    bsdf_fm.inputs["Coat Weight"].default_value = 0.55
    bsdf_fm.inputs["Coat Roughness"].default_value = 0.08
    nt.links.new(b3.outputs["Normal"], bsdf_fm.inputs["Normal"])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(max_f.outputs[0], mix_final.inputs["Fac"])
    nt.links.new(mix_wt.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(bsdf_fm.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])

    # Real physical Ocean Volume Absorption (deep seawater absorbs light organically with thickness!)
    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value = (0.06, 0.34, 0.32, 1.0)
    v_abs.inputs["Density"].default_value = 0.14
    nt.links.new(v_abs.outputs["Volume"], out.inputs["Volume"])


def build_liquid_crystal_impact_and_airy_spray():
    """Transform Mantaflow FLIP Liquid from solid grey stone into 92% TRANSPARENT GLASSY
    REFRACTIVE SEAWATER + airy sun-backlit volumetric sea spray mist!"""

    # 1. TRUE LIQUID-CRYSTAL REFRACTIVE MANTAFLOW FLIP SHADER (ZERO solid concrete look!)
    mat_liq = bpy.data.materials["Mat_Real_Impact_Liquid"]
    nt = mat_liq.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_lo = nt.nodes.new("ShaderNodeTexNoise")
    n_lo.inputs["Scale"].default_value = 2.2; n_lo.inputs["Detail"].default_value = 10.0; n_lo.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_lo.inputs["Vector"])
    n_hi = nt.nodes.new("ShaderNodeTexNoise")
    n_hi.inputs["Scale"].default_value = 6.5; n_hi.inputs["Detail"].default_value = 8.0; n_hi.inputs["Roughness"].default_value = 0.70
    nt.links.new(geom.outputs["Position"], n_hi.inputs["Vector"])

    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.42; b1.inputs["Distance"].default_value = 0.09
    nt.links.new(n_lo.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.25; b2.inputs["Distance"].default_value = 0.025
    nt.links.new(n_hi.outputs["Fac"], b2.inputs["Height"]); nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    # 92% TRANSPARENT REFRACTIVE GLASSY WATER CORE!
    bsdf_glass = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_glass.inputs["Base Color"].default_value = (0.32, 0.68, 0.64, 1.0)  # crystal sea-glass transmission tint!
    bsdf_glass.inputs["Roughness"].default_value = 0.024
    bsdf_glass.inputs["IOR"].default_value = 1.333
    bsdf_glass.inputs["Transmission Weight"].default_value = 0.92
    bsdf_glass.inputs["Specular IOR Level"].default_value = 0.90
    bsdf_glass.inputs["Coat Weight"].default_value = 0.65
    bsdf_glass.inputs["Coat Roughness"].default_value = 0.015
    nt.links.new(b2.outputs["Normal"], bsdf_glass.inputs["Normal"])

    # Delicate backlit lacy aerated whitewater spray ONLY along sharpest high-energy crests (< 35%!)
    bsdf_f = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_f.inputs["Base Color"].default_value = (0.88, 0.90, 0.92, 1.0)
    bsdf_f.inputs["Roughness"].default_value = 0.38
    nt.links.new(b2.outputs["Normal"], bsdf_f.inputs["Normal"])

    transl_f = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_f.inputs["Color"].default_value = (0.82, 0.86, 0.88, 1.0)
    nt.links.new(b2.outputs["Normal"], transl_f.inputs["Normal"])

    mix_fm = nt.nodes.new("ShaderNodeMixShader"); mix_fm.inputs["Fac"].default_value = 0.45
    nt.links.new(bsdf_f.outputs["BSDF"], mix_fm.inputs[1]); nt.links.new(transl_f.outputs["BSDF"], mix_fm.inputs[2])

    mp_pt = nt.nodes.new("ShaderNodeMapRange"); mp_pt.clamp = True
    mp_pt.inputs["From Min"].default_value = 0.51; mp_pt.inputs["From Max"].default_value = 0.60
    nt.links.new(geom.outputs["Pointiness"], mp_pt.inputs["Value"])

    mul_a = nt.nodes.new("ShaderNodeMath"); mul_a.operation = 'MULTIPLY'
    nt.links.new(mp_pt.outputs["Result"], mul_a.inputs[0]); nt.links.new(n_lo.outputs["Fac"], mul_a.inputs[1])

    rmp_a = nt.nodes.new("ShaderNodeValToRGB")
    rmp_a.color_ramp.elements[0].position = 0.25; rmp_a.color_ramp.elements[0].color = (0, 0, 0, 1)
    rmp_a.color_ramp.elements[1].position = 0.58; rmp_a.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1)
    nt.links.new(mul_a.outputs[0], rmp_a.inputs["Fac"])

    mix_wf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rmp_a.outputs["Color"], mix_wf.inputs["Fac"])
    nt.links.new(bsdf_glass.outputs["BSDF"], mix_wf.inputs[1])
    nt.links.new(mix_fm.outputs["Shader"], mix_wf.inputs[2])

    # Keep Scene 5 clean upper-tower drainage dissolve above Z=13.5m!
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mp_cz = nt.nodes.new("ShaderNodeMapRange"); mp_cz.clamp = True; mp_cz.interpolation_type = 'SMOOTHSTEP'
    mp_cz.inputs["From Min"].default_value = 13.0; mp_cz.inputs["From Max"].default_value = 19.0
    nt.links.new(sep.outputs["Z"], mp_cz.inputs["Value"])

    val_clr = nt.nodes.new("ShaderNodeValue"); val_clr.name = "Scene5_Tower_Clear"
    for f, v in [(1, 0.0), (1380, 0.0), (1500, 1.0), (1800, 1.0)]:
        val_clr.outputs[0].default_value = v; val_clr.outputs[0].keyframe_insert("default_value", frame=f)

    m_clr = nt.nodes.new("ShaderNodeMath"); m_clr.operation = 'MULTIPLY'
    nt.links.new(mp_cz.outputs["Result"], m_clr.inputs[0]); nt.links.new(val_clr.outputs[0], m_clr.inputs[1])

    mix_out = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_clr.outputs[0], mix_out.inputs["Fac"])
    nt.links.new(mix_wf.outputs["Shader"], mix_out.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_out.inputs[2])
    nt.links.new(mix_out.outputs["Shader"], out.inputs["Surface"])

    # Physical seawater Volume Absorption inside the Mantaflow FLIP mesh!
    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value = (0.14, 0.48, 0.44, 1.0)
    v_abs.inputs["Density"].default_value = 0.22
    nt.links.new(v_abs.outputs["Volume"], out.inputs["Volume"])

    # 2. AIRY, WISPY, SUN-BACKLIT TRANSLUCENT SEA-SPRAY MIST (ZERO thick solid cotton wall!)
    mat_mist = bpy.data.materials["Mat_Real_SprayMist_Volume"]
    nt_m = mat_mist.node_tree; nt_m.nodes.clear()
    out_m = nt_m.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt_m.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.96, 0.94, 0.92, 1.0)  # catches warm burning sunset gold + silver!
    pvol.inputs["Anisotropy"].default_value = 0.78                # dramatic Mie sunlit silver-gold rim halo!
    nt_m.links.new(pvol.outputs["Volume"], out_m.inputs["Volume"])

    attr_d = nt_m.nodes.new("ShaderNodeAttribute"); attr_d.attribute_name = "density"
    pow_d = nt_m.nodes.new("ShaderNodeMath"); pow_d.operation = 'POWER'; pow_d.inputs[1].default_value = 1.35
    nt_m.links.new(attr_d.outputs["Fac"], pow_d.inputs[0])

    # Delicate airy sea-spray density (0.095 -> see the wet lighthouse & refractive splashing water right through it!)
    mul_d = nt_m.nodes.new("ShaderNodeMath"); mul_d.operation = 'MULTIPLY'; mul_d.inputs[1].default_value = 0.095
    nt_m.links.new(pow_d.outputs[0], mul_d.inputs[0])

    val_fade = nt_m.nodes.new("ShaderNodeValue"); val_fade.name = "Mist_Scene5_Fade"
    for f, v in [(1, 0.0), (906, 0.0), (925, 1.0), (1470, 1.0), (1565, 0.0), (1800, 0.0)]:
        val_fade.outputs[0].default_value = v; val_fade.outputs[0].keyframe_insert("default_value", frame=f)

    mul_df = nt_m.nodes.new("ShaderNodeMath"); mul_df.operation = 'MULTIPLY'
    nt_m.links.new(mul_d.outputs[0], mul_df.inputs[0]); nt_m.links.new(val_fade.outputs[0], mul_df.inputs[1])
    nt_m.links.new(mul_df.outputs[0], pvol.inputs["Density"])

    # Warm golden-silver sunset ambient bounce inside wispy upper spray plumes (zero dark smoke!)
    geom_m = nt_m.nodes.new("ShaderNodeNewGeometry")
    sep_m = nt_m.nodes.new("ShaderNodeSeparateXYZ")
    nt_m.links.new(geom_m.outputs["Position"], sep_m.inputs["Vector"])
    map_zm = nt_m.nodes.new("ShaderNodeMapRange"); map_zm.clamp = True
    map_zm.inputs["From Min"].default_value = 5.0; map_zm.inputs["From Max"].default_value = 38.0
    map_zm.inputs["To Min"].default_value = 0.40; map_zm.inputs["To Max"].default_value = 1.45
    nt_m.links.new(sep_m.outputs["Z"], map_zm.inputs["Value"])

    m_e1 = nt_m.nodes.new("ShaderNodeMath"); m_e1.operation = 'MULTIPLY'; m_e1.inputs[1].default_value = 0.085
    nt_m.links.new(mul_df.outputs[0], m_e1.inputs[0])
    m_e2 = nt_m.nodes.new("ShaderNodeMath"); m_e2.operation = 'MULTIPLY'
    nt_m.links.new(m_e1.outputs[0], m_e2.inputs[0]); nt_m.links.new(map_zm.outputs["Result"], m_e2.inputs[1])

    pvol.inputs["Emission Color"].default_value = (0.95, 0.72, 0.56, 1.0)  # warm sunlit sunset spray sheen!
    nt_m.links.new(m_e2.outputs[0], pvol.inputs["Emission Strength"])

    # Update hide_render on Fluid_SprayMist_Domain to match F1568
    gdom = bpy.data.objects.get("Fluid_SprayMist_Domain")
    if gdom:
        gdom.animation_data_clear()
        for f, hv in [(1, True), (906, True), (908, False), (1566, False), (1568, True), (1800, True)]:
            gdom.hide_render = hv; gdom.keyframe_insert("hide_render", frame=f)


def update_cycles_for_crystal_water():
    scene = bpy.context.scene
    # Enough transmission/glossy bounces so refractive seawater NEVER turns black!
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 8.0
    scene.cycles.volume_max_steps = 16
    scene.cycles.samples = 24
    scene.cycles.adaptive_threshold = 0.055
    scene.cycles.denoising_prefilter = 'FAST'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
    scene.view_settings.exposure = 0.05


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    build_stormy_sunset_world_and_sun()
    build_transparent_liquid_ocean_and_seabed()
    build_liquid_crystal_impact_and_airy_spray()
    update_cycles_for_crystal_water()

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved V3 Stormy Sunset + Liquid Transparent Water Master ->", config.BLEND_MAIN, flush=True)

    # Render 6 FULL-1080p diagnostic stills across ALL 5 scenes immediately!
    scene = bpy.context.scene
    checks = [
        (115,  "Cam_01_WideAerial",   "v3_s1_f0115_sunset_aerial"),
        (460,  "Cam_02_LowOcean",     "v3_s2_f0460_sunset_wave"),
        (786,  "Cam_03_WaveOrbit",    "v3_s3_f0786_sunset_backlit_crest"),
        (950,  "Cam_04_SlowMoImpact", "v3_s4_f0950_sunset_contact"),
        (1020, "Cam_04_SlowMoImpact", "v3_s4_f1020_sunset_splash"),
        (1220, "Cam_04_SlowMoImpact", "v3_s4_f1220_liquid_crystal"),
        (1618, "Cam_05_WidePullback", "v3_s5_f1618_dusk_finale"),
    ]
    for f, cn, tag in checks:
        scene.frame_set(f)
        scene.camera = bpy.data.objects[cn]
        scene.render.filepath = os.path.join(config.TEST_RENDERS_DIR, f"{tag}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"V3 Sunset 1080p {tag}: {time.time()-t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
