"""V3.1 Photorealistic Polish Pass on Lighthouse_Storm.blend:
Fixes all 5 visual defects spotted in the V3 diagnostic 1080p renders (ZERO re-baking needed!):
1. Realistic Storm-Cloud-Veiled Setting Sun (0.35 deg angular radius, NOT an 18x-oversized beach ball!)
   + wide warm atmospheric Mie sunset corona bleeding softly through dark storm clouds.
2. Cloud-Sculpted Dramatic Lightning (masks World_Lightning_Flash by 3D thunderhead cloud crevices
   + upper storm sector so lightning ignites brooding 3D storm clouds instead of washing the sky flat grey!).
3. Bright, Airy, Frothy Sunlit Silver-Ivory Sea-Spray Mist (fixes muddy brown-tan dust look in Scene 4;
   clean white scattering albedo, micro-turbulence wispy shredding, height-graded sunlit ocean-vapor glow
   + lightning flash sync).
4. Seamless Torn Lacy Sea Foam + Richer Liquid Emerald Translucency on the 35m Curling Wave
   (eliminates isolated bright white foam strips & giant sun reflection blobs; deepens wet liquid realism).
5. Balanced Cool-Twilight Front-Fill + Optimized GPU Cycles + GPU Compositor settings."""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def polish_sunset_world_and_lighting():
    scene = bpy.context.scene
    world = scene.world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Slowly sinking sun direction in -Y / -X quarter right behind the approaching storm wave!
    val_sun_elev = nt.nodes.new("ShaderNodeValue")
    val_sun_elev.name = "Sunset_Elevation_Z"
    val_sun_elev.outputs[0].default_value = 0.086

    comb_sundir = nt.nodes.new("ShaderNodeCombineXYZ")
    comb_sundir.inputs["X"].default_value = -0.46
    comb_sundir.inputs["Y"].default_value = -0.885
    nt.links.new(val_sun_elev.outputs[0], comb_sundir.inputs["Z"])

    norm_sun = nt.nodes.new("ShaderNodeVectorMath")
    norm_sun.operation = 'NORMALIZE'
    nt.links.new(comb_sundir.outputs["Vector"], norm_sun.inputs[0])

    norm_ray = nt.nodes.new("ShaderNodeVectorMath")
    norm_ray.operation = 'NORMALIZE'
    nt.links.new(tc.outputs["Generated"], norm_ray.inputs[0])

    sun_dot = nt.nodes.new("ShaderNodeVectorMath")
    sun_dot.operation = 'DOT_PRODUCT'
    nt.links.new(norm_ray.outputs["Vector"], sun_dot.inputs[0])
    nt.links.new(norm_sun.outputs["Vector"], sun_dot.inputs[1])

    # True 3D perspective cloud ceiling projection
    z_add = nt.nodes.new("ShaderNodeMath")
    z_add.operation = 'ADD'
    z_add.inputs[1].default_value = 0.085
    nt.links.new(sep.outputs["Z"], z_add.inputs[0])

    z_den = nt.nodes.new("ShaderNodeMath")
    z_den.operation = 'MAXIMUM'
    z_den.inputs[1].default_value = 0.042
    nt.links.new(z_add.outputs[0], z_den.inputs[0])

    u_p = nt.nodes.new("ShaderNodeMath")
    u_p.operation = 'DIVIDE'
    nt.links.new(sep.outputs["X"], u_p.inputs[0])
    nt.links.new(z_den.outputs[0], u_p.inputs[1])

    v_p = nt.nodes.new("ShaderNodeMath")
    v_p.operation = 'DIVIDE'
    nt.links.new(sep.outputs["Y"], v_p.inputs[0])
    nt.links.new(z_den.outputs[0], v_p.inputs[1])

    val_drift = nt.nodes.new("ShaderNodeValue")
    val_drift.name = "Sky_Cloud_Drift"
    v_dr = nt.nodes.new("ShaderNodeMath")
    v_dr.operation = 'ADD'
    nt.links.new(v_p.outputs[0], v_dr.inputs[0])
    nt.links.new(val_drift.outputs[0], v_dr.inputs[1])

    comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_p.outputs[0], comb_uv.inputs["X"])
    nt.links.new(v_dr.outputs[0], comb_uv.inputs["Y"])

    # Heavy multi-layered storm thunderhead clouds (zero swirls, crisp billowing cumulonimbus!)
    n_cl1 = nt.nodes.new("ShaderNodeTexNoise")
    n_cl1.noise_type = 'FBM'
    n_cl1.inputs["Scale"].default_value = 0.42
    n_cl1.inputs["Detail"].default_value = 11.0
    n_cl1.inputs["Roughness"].default_value = 0.59
    nt.links.new(comb_uv.outputs["Vector"], n_cl1.inputs["Vector"])

    n_cl2 = nt.nodes.new("ShaderNodeTexNoise")
    n_cl2.noise_type = 'FBM'
    n_cl2.inputs["Scale"].default_value = 1.25
    n_cl2.inputs["Detail"].default_value = 8.0
    n_cl2.inputs["Roughness"].default_value = 0.64
    nt.links.new(comb_uv.outputs["Vector"], n_cl2.inputs["Vector"])

    mix_cl = nt.nodes.new("ShaderNodeMix")
    mix_cl.data_type = 'FLOAT'
    mix_cl.inputs["Factor"].default_value = 0.35
    nt.links.new(n_cl1.outputs["Fac"], mix_cl.inputs[2])
    nt.links.new(n_cl2.outputs["Fac"], mix_cl.inputs[3])

    # Dark moody twilight storm cloud base palette
    ramp_storm = nt.nodes.new("ShaderNodeValToRGB")
    ramp_storm.color_ramp.elements[0].position = 0.24
    ramp_storm.color_ramp.elements[0].color = (0.012, 0.017, 0.028, 1.0)   # heavy dark thunderheads
    e1 = ramp_storm.color_ramp.elements.new(0.55)
    e1.color = (0.048, 0.065, 0.095, 1.0)                                  # stormy Atlantic slate twilight
    ramp_storm.color_ramp.elements[-1].position = 0.85
    ramp_storm.color_ramp.elements[-1].color = (0.140, 0.162, 0.198, 1.0)  # cool silver cloud breaks
    nt.links.new(mix_cl.outputs[0], ramp_storm.inputs["Fac"])

    # Dying Sunset Horizon Glow Band (burning amber-copper-crimson low near horizon)
    map_hor_z = nt.nodes.new("ShaderNodeMapRange")
    map_hor_z.clamp = True
    map_hor_z.interpolation_type = 'SMOOTHSTEP'
    map_hor_z.inputs["From Min"].default_value = -0.02
    map_hor_z.inputs["From Max"].default_value = 0.25
    map_hor_z.inputs["To Min"].default_value = 1.0
    map_hor_z.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_hor_z.inputs["Value"])

    map_sun_az = nt.nodes.new("ShaderNodeMapRange")
    map_sun_az.clamp = True
    map_sun_az.interpolation_type = 'SMOOTHSTEP'
    map_sun_az.inputs["From Min"].default_value = 0.12
    map_sun_az.inputs["From Max"].default_value = 0.992
    nt.links.new(sun_dot.outputs["Value"], map_sun_az.inputs["Value"])

    sun_glow_pow = nt.nodes.new("ShaderNodeMath")
    sun_glow_pow.operation = 'POWER'
    sun_glow_pow.inputs[1].default_value = 1.90
    nt.links.new(map_sun_az.outputs["Result"], sun_glow_pow.inputs[0])

    # Cloud-gap burning sunset rim fire
    ramp_fire_cl = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fire_cl.color_ramp.elements[0].position = 0.28
    ramp_fire_cl.color_ramp.elements[0].color = (0.16, 0.055, 0.035, 1.0)  # dark brooding crimson cloud base
    e_f1 = ramp_fire_cl.color_ramp.elements.new(0.56)
    e_f1.color = (0.95, 0.34, 0.09, 1.0)                                   # fiery copper-amber cloud rims
    ramp_fire_cl.color_ramp.elements[-1].position = 0.80
    ramp_fire_cl.color_ramp.elements[-1].color = (2.35, 1.12, 0.38, 1.0)   # molten golden sunset cloud tear
    nt.links.new(mix_cl.outputs[0], ramp_fire_cl.inputs["Fac"])

    val_sun_fade = nt.nodes.new("ShaderNodeValue")
    val_sun_fade.name = "Sunset_Dusk_Fade"
    val_sun_fade.outputs[0].default_value = 1.0

    m_s1 = nt.nodes.new("ShaderNodeMath")
    m_s1.operation = 'MULTIPLY'
    nt.links.new(map_hor_z.outputs["Result"], m_s1.inputs[0])
    nt.links.new(sun_glow_pow.outputs[0], m_s1.inputs[1])

    m_s2 = nt.nodes.new("ShaderNodeMath")
    m_s2.operation = 'MULTIPLY'
    nt.links.new(m_s1.outputs[0], m_s2.inputs[0])
    nt.links.new(val_sun_fade.outputs[0], m_s2.inputs[1])

    # ------------------------------------------------------------------
    # FIX 1: REALISTIC-SCALE SETTING SUN (0.35 deg angular radius, partially veiled by storm clouds!)
    #        + Soft Atmospheric Mie Sunset Corona Glow (ZERO giant beach ball!)
    # ------------------------------------------------------------------
    # Cloud veil transmittance: dark dense storm clouds partially obscure the sun disc organically
    map_cloud_trans = nt.nodes.new("ShaderNodeMapRange")
    map_cloud_trans.clamp = True
    map_cloud_trans.interpolation_type = 'SMOOTHSTEP'
    map_cloud_trans.inputs["From Min"].default_value = 0.36
    map_cloud_trans.inputs["From Max"].default_value = 0.72
    map_cloud_trans.inputs["To Min"].default_value = 0.14
    map_cloud_trans.inputs["To Max"].default_value = 1.0
    nt.links.new(mix_cl.outputs[0], map_cloud_trans.inputs["Value"])

    # Soft wide Mie solar corona glow through rain haze (~12 deg wide falloff, velvety smooth!)
    map_corona = nt.nodes.new("ShaderNodeMapRange")
    map_corona.clamp = True
    map_corona.interpolation_type = 'SMOOTHSTEP'
    map_corona.inputs["From Min"].default_value = 0.945
    map_corona.inputs["From Max"].default_value = 0.99985
    nt.links.new(sun_dot.outputs["Value"], map_corona.inputs["Value"])

    pow_corona = nt.nodes.new("ShaderNodeMath")
    pow_corona.operation = 'POWER'
    pow_corona.inputs[1].default_value = 3.2
    nt.links.new(map_corona.outputs["Result"], pow_corona.inputs[0])

    # Soften corona slightly by cloud veil (0.40..1.0 so haze still glows softly behind thinner cloud edges)
    map_cor_veil = nt.nodes.new("ShaderNodeMapRange")
    map_cor_veil.clamp = True
    map_cor_veil.inputs["From Min"].default_value = 0.30
    map_cor_veil.inputs["From Max"].default_value = 0.75
    map_cor_veil.inputs["To Min"].default_value = 0.38
    map_cor_veil.inputs["To Max"].default_value = 1.0
    nt.links.new(mix_cl.outputs[0], map_cor_veil.inputs["Value"])

    m_cor1 = nt.nodes.new("ShaderNodeMath")
    m_cor1.operation = 'MULTIPLY'
    nt.links.new(pow_corona.outputs[0], m_cor1.inputs[0])
    nt.links.new(map_cor_veil.outputs["Result"], m_cor1.inputs[1])

    m_cor2 = nt.nodes.new("ShaderNodeMath")
    m_cor2.operation = 'MULTIPLY'
    nt.links.new(m_cor1.outputs[0], m_cor2.inputs[0])
    nt.links.new(val_sun_fade.outputs[0], m_cor2.inputs[1])

    # True realistic sun disc (cos(0.65 deg)=0.999935, cos(0.24 deg)=0.999991 -> ~0.7 deg hazy sunset disc!)
    map_disc = nt.nodes.new("ShaderNodeMapRange")
    map_disc.clamp = True
    map_disc.interpolation_type = 'SMOOTHSTEP'
    map_disc.inputs["From Min"].default_value = 0.999935
    map_disc.inputs["From Max"].default_value = 0.999991
    nt.links.new(sun_dot.outputs["Value"], map_disc.inputs["Value"])

    # Also fade sun disc cleanly right below horizon (sep.Z < -0.002)
    map_above_hor = nt.nodes.new("ShaderNodeMapRange")
    map_above_hor.clamp = True
    map_above_hor.inputs["From Min"].default_value = -0.004
    map_above_hor.inputs["From Max"].default_value = 0.012
    nt.links.new(sep.outputs["Z"], map_above_hor.inputs["Value"])

    m_d1 = nt.nodes.new("ShaderNodeMath")
    m_d1.operation = 'MULTIPLY'
    nt.links.new(map_disc.outputs["Result"], m_d1.inputs[0])
    nt.links.new(map_cloud_trans.outputs["Result"], m_d1.inputs[1])

    m_d2 = nt.nodes.new("ShaderNodeMath")
    m_d2.operation = 'MULTIPLY'
    nt.links.new(m_d1.outputs[0], m_d2.inputs[0])
    nt.links.new(map_above_hor.outputs["Result"], m_d2.inputs[1])

    m_d3 = nt.nodes.new("ShaderNodeMath")
    m_d3.operation = 'MULTIPLY'
    nt.links.new(m_d2.outputs[0], m_d3.inputs[0])
    nt.links.new(val_sun_fade.outputs[0], m_d3.inputs[1])

    # Layer 1: Storm clouds + fiery sunset horizon glow
    mix_sunset = nt.nodes.new("ShaderNodeMix")
    mix_sunset.data_type = 'RGBA'
    mix_sunset.blend_type = 'ADD'
    nt.links.new(m_s2.outputs[0], mix_sunset.inputs["Factor"])
    nt.links.new(ramp_storm.outputs["Color"], mix_sunset.inputs[6])
    nt.links.new(ramp_fire_cl.outputs["Color"], mix_sunset.inputs[7])

    # Layer 2: Soft atmospheric Mie sunset corona halo
    mix_corona = nt.nodes.new("ShaderNodeMix")
    mix_corona.data_type = 'RGBA'
    mix_corona.blend_type = 'ADD'
    mix_corona.inputs[7].default_value = (2.8, 1.08, 0.30, 1.0)
    nt.links.new(m_cor2.outputs[0], mix_corona.inputs["Factor"])
    nt.links.new(mix_sunset.outputs[2], mix_corona.inputs[6])

    # Layer 3: Realistic small cloud-veiled dying sun core (never giant, never harsh white specular blob!)
    mix_disc = nt.nodes.new("ShaderNodeMix")
    mix_disc.data_type = 'RGBA'
    mix_disc.blend_type = 'ADD'
    mix_disc.inputs[7].default_value = (9.5, 4.2, 1.15, 1.0)
    nt.links.new(m_d3.outputs[0], mix_disc.inputs["Factor"])
    nt.links.new(mix_corona.outputs[2], mix_disc.inputs[6])

    # ------------------------------------------------------------------
    # FIX 2: CLOUD-SCULPTED DRAMATIC LIGHTNING (NO FLAT GREY SKY WASHOUT!)
    # ------------------------------------------------------------------
    val_flash = nt.nodes.new("ShaderNodeValue")
    val_flash.name = "World_Lightning_Flash"
    val_flash.outputs[0].default_value = 0.0

    # Sculpt lightning inside upper thunderhead cloud seams & crevices!
    ramp_cl_fl = nt.nodes.new("ShaderNodeValToRGB")
    ramp_cl_fl.color_ramp.elements[0].position = 0.40
    ramp_cl_fl.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)  # dark thunderheads stay dark!
    e_cf = ramp_cl_fl.color_ramp.elements.new(0.66)
    e_cf.color = (0.45, 0.45, 0.45, 1.0)
    ramp_cl_fl.color_ramp.elements[-1].position = 0.86
    ramp_cl_fl.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)    # bright crackling cloud breaks!
    nt.links.new(mix_cl.outputs[0], ramp_cl_fl.inputs["Fac"])

    # Bias lightning slightly above the lowest horizon band so sunset warmth stays rich!
    map_fl_z = nt.nodes.new("ShaderNodeMapRange")
    map_fl_z.clamp = True
    map_fl_z.interpolation_type = 'SMOOTHSTEP'
    map_fl_z.inputs["From Min"].default_value = 0.01
    map_fl_z.inputs["From Max"].default_value = 0.24
    map_fl_z.inputs["To Min"].default_value = 0.22
    map_fl_z.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], map_fl_z.inputs["Value"])

    m_fl1 = nt.nodes.new("ShaderNodeMath")
    m_fl1.operation = 'MULTIPLY'
    nt.links.new(val_flash.outputs[0], m_fl1.inputs[0])
    nt.links.new(ramp_cl_fl.outputs["Color"], m_fl1.inputs[1])

    m_fl2 = nt.nodes.new("ShaderNodeMath")
    m_fl2.operation = 'MULTIPLY'
    nt.links.new(m_fl1.outputs[0], m_fl2.inputs[0])
    nt.links.new(map_fl_z.outputs["Result"], m_fl2.inputs[1])

    mix_fl = nt.nodes.new("ShaderNodeMix")
    mix_fl.data_type = 'RGBA'
    mix_fl.blend_type = 'ADD'
    mix_fl.inputs[7].default_value = (0.85, 1.05, 1.55, 1.0)  # electric blue-white thunderhead sheet lightning
    nt.links.new(m_fl2.outputs[0], mix_fl.inputs["Factor"])
    nt.links.new(mix_disc.outputs[2], mix_fl.inputs[6])
    nt.links.new(mix_fl.outputs[2], bg.inputs["Color"])

    # Gentle world strength boost on lightning (0.28 instead of 0.85 -> zero flat grey washout!)
    m_bg = nt.nodes.new("ShaderNodeMath")
    m_bg.operation = 'MULTIPLY_ADD'
    m_bg.inputs[1].default_value = 0.26
    m_bg.inputs[2].default_value = 0.96
    nt.links.new(val_flash.outputs[0], m_bg.inputs[0])
    nt.links.new(m_bg.outputs[0], bg.inputs["Strength"])

    # Animate slowly sinking sunset across the 30s sequence (4.9 deg -> 1.0 deg!) + cloud drift
    for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
        t = (f - 1) / float(config.FRAME_END - 1)
        val_sun_elev.outputs[0].default_value = 0.086 - 0.068 * t
        val_sun_elev.outputs[0].keyframe_insert("default_value", frame=f)
        val_sun_fade.outputs[0].default_value = 1.08 - 0.50 * (t ** 1.15)
        val_sun_fade.outputs[0].keyframe_insert("default_value", frame=f)
        val_drift.outputs[0].default_value = -config.phys_time(f) * 0.032
        val_drift.outputs[0].keyframe_insert("default_value", frame=f)

    # Re-keyframe World_Lightning_Flash
    lframes = {1, config.FRAME_END}
    for f in range(1, config.FRAME_END + 1, 20):
        lframes.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
            lframes.add(f)
    for f in sorted(lframes):
        val_flash.outputs[0].default_value = min(0.95, config.lightning_strength(f) * 0.68)
        val_flash.outputs[0].keyframe_insert("default_value", frame=f)

    # Balance cool twilight rim & front-fill lights so shadow faces of wave & basalt show rich wet detail!
    for lname, col, en in [
        ("Storm_Overcast_Rim_Sun",       (0.46, 0.60, 0.86), 0.90),
        ("Storm_Sea_Grazing_Sun",        (0.48, 0.64, 0.88), 0.56),
        ("Storm_Overcast_FrontFill_Sun", (0.48, 0.62, 0.86), 0.85),
    ]:
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.data.color = col
            lo.data.energy = en
            lo.visible_volume_scatter = False


def polish_ocean_foam_and_translucency():
    """Fix 4: Eliminate isolated flat white foam strips & enrich emerald-jade liquid wave translucency."""
    mat = bpy.data.materials["Mat_Real_Atlantic_Ocean"]
    nt = mat.node_tree
    nt.nodes.clear()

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

    # Crisp 3-octave liquid water capillary chop bump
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

    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.56; b1.inputs["Distance"].default_value = 0.24
    nt.links.new(n_r1.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.42; b2.inputs["Distance"].default_value = 0.06
    nt.links.new(n_r2.outputs["Fac"], b2.inputs["Height"]); nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    b3 = nt.nodes.new("ShaderNodeBump"); b3.inputs["Strength"].default_value = 0.25; b3.inputs["Distance"].default_value = 0.015
    nt.links.new(n_r3.outputs["Fac"], b3.inputs["Height"]); nt.links.new(b2.outputs["Normal"], b3.inputs["Normal"])

    # TRUE REFRACTIVE LIQUID SEAWATER BSDF (IOR=1.333, glossy wet Fresnel, deep teal -> luminous emerald crest!)
    bsdf_w = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_wc = nt.nodes.new("ShaderNodeMix"); mix_wc.data_type = 'RGBA'
    mix_wc.inputs[6].default_value = (0.035, 0.155, 0.175, 1.0)
    mix_wc.inputs[7].default_value = (0.16, 0.56, 0.48, 1.0)
    nt.links.new(attr_crest.outputs["Fac"], mix_wc.inputs["Factor"])
    nt.links.new(mix_wc.outputs[2], bsdf_w.inputs["Base Color"])

    map_wr = nt.nodes.new("ShaderNodeMapRange"); map_wr.clamp = True
    map_wr.inputs["From Min"].default_value = 0.25; map_wr.inputs["From Max"].default_value = 0.80
    map_wr.inputs["To Min"].default_value = 0.022; map_wr.inputs["To Max"].default_value = 0.072
    nt.links.new(n_r2.outputs["Fac"], map_wr.inputs["Value"])
    nt.links.new(map_wr.outputs["Result"], bsdf_w.inputs["Roughness"])

    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Transmission Weight"].default_value = 0.86
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.80
    bsdf_w.inputs["Coat Weight"].default_value = 0.48
    bsdf_w.inputs["Coat Roughness"].default_value = 0.018
    nt.links.new(b3.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Rich backlit sea-glass emerald-jade translucency on upper curling wave wall!
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.11, 0.50, 0.42, 1.0)
    nt.links.new(b3.outputs["Normal"], transl.inputs["Normal"])

    map_tr = nt.nodes.new("ShaderNodeMapRange"); map_tr.clamp = True
    map_tr.inputs["From Min"].default_value = 0.30; map_tr.inputs["From Max"].default_value = 0.88
    map_tr.inputs["To Min"].default_value = 0.0; map_tr.inputs["To Max"].default_value = 0.62
    nt.links.new(attr_crest.outputs["Fac"], map_tr.inputs["Value"])

    mix_wt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_tr.outputs["Result"], mix_wt.inputs["Fac"])
    nt.links.new(bsdf_w.outputs["BSDF"], mix_wt.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_wt.inputs[2])

    # DELICATE, ORGANICALLY SHREDDED LACY SEA FOAM (both FFT foam & wave_foam broken up cleanly!)
    m_f1 = nt.nodes.new("ShaderNodeMapping"); m_f1.inputs["Scale"].default_value = (0.48, 0.14, 0.38)
    nt.links.new(p_anim.outputs["Vector"], m_f1.inputs["Vector"])
    n_f1 = nt.nodes.new("ShaderNodeTexNoise")
    n_f1.noise_type = 'FBM'; n_f1.inputs["Scale"].default_value = 2.8
    n_f1.inputs["Detail"].default_value = 12.0; n_f1.inputs["Roughness"].default_value = 0.78
    n_f1.inputs["Distortion"].default_value = 0.48
    nt.links.new(m_f1.outputs["Vector"], n_f1.inputs["Vector"])

    n_fmacro = nt.nodes.new("ShaderNodeTexNoise")
    n_fmacro.inputs["Scale"].default_value = 0.022; n_fmacro.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_fmacro.inputs["Vector"])

    n_ffine = nt.nodes.new("ShaderNodeTexNoise")
    n_ffine.inputs["Scale"].default_value = 5.5; n_ffine.inputs["Detail"].default_value = 10.0; n_ffine.inputs["Roughness"].default_value = 0.80
    nt.links.new(p_anim.outputs["Vector"], n_ffine.inputs["Vector"])

    # Break up BOTH FFT foam and rogue wave_foam by organic macro patchiness so zero sharp isolated strips form!
    add_fft = nt.nodes.new("ShaderNodeMath"); add_fft.operation = 'ADD'
    nt.links.new(attr_f1.outputs["Fac"], add_fft.inputs[0]); nt.links.new(attr_f2.outputs["Fac"], add_fft.inputs[1])

    max_raw = nt.nodes.new("ShaderNodeMath"); max_raw.operation = 'MAXIMUM'
    nt.links.new(add_fft.outputs[0], max_raw.inputs[0]); nt.links.new(attr_wfoam.outputs["Fac"], max_raw.inputs[1])

    map_mac = nt.nodes.new("ShaderNodeMapRange"); map_mac.clamp = True
    map_mac.inputs["From Min"].default_value = 0.25; map_mac.inputs["From Max"].default_value = 0.78
    map_mac.inputs["To Min"].default_value = 0.22; map_mac.inputs["To Max"].default_value = 1.0
    nt.links.new(n_fmacro.outputs["Fac"], map_mac.inputs["Value"])

    m_fo0 = nt.nodes.new("ShaderNodeMath"); m_fo0.operation = 'MULTIPLY'
    nt.links.new(max_raw.outputs[0], m_fo0.inputs[0]); nt.links.new(map_mac.outputs["Result"], m_fo0.inputs[1])
    m_fo1 = nt.nodes.new("ShaderNodeMath"); m_fo1.operation = 'MULTIPLY'
    nt.links.new(m_fo0.outputs[0], m_fo1.inputs[0]); nt.links.new(n_f1.outputs["Fac"], m_fo1.inputs[1])
    m_fo2 = nt.nodes.new("ShaderNodeMath"); m_fo2.operation = 'MULTIPLY'
    nt.links.new(m_fo1.outputs[0], m_fo2.inputs[0]); nt.links.new(n_ffine.outputs["Fac"], m_fo2.inputs[1])

    ramp_fo = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fo.color_ramp.elements[0].position = 0.19
    ramp_fo.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_m = ramp_fo.color_ramp.elements.new(0.35)
    e_m.color = (0.32, 0.32, 0.32, 1.0)
    ramp_fo.color_ramp.elements[-1].position = 0.58
    ramp_fo.color_ramp.elements[-1].color = (0.72, 0.72, 0.72, 1.0)
    nt.links.new(m_fo2.outputs[0], ramp_fo.inputs["Fac"])

    # Delicate wind-streaked Langmuir foam wisps across glassy swells
    ramp_lang = nt.nodes.new("ShaderNodeValToRGB")
    ramp_lang.color_ramp.elements[0].position = 0.72
    ramp_lang.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_lang.color_ramp.elements[1].position = 0.90
    ramp_lang.color_ramp.elements[1].color = (0.24, 0.24, 0.24, 1.0)
    nt.links.new(n_f1.outputs["Fac"], ramp_lang.inputs["Fac"])

    max_f = nt.nodes.new("ShaderNodeMath"); max_f.operation = 'MAXIMUM'
    nt.links.new(ramp_fo.outputs["Color"], max_f.inputs[0]); nt.links.new(ramp_lang.outputs["Color"], max_f.inputs[1])

    # Wet frothy backlit sea-foam BSDF (30% translucent -> airy bubbles, never flat white paint!)
    bsdf_fm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_fm.inputs["Base Color"].default_value = (0.84, 0.87, 0.90, 1.0)
    bsdf_fm.inputs["Roughness"].default_value = 0.45
    bsdf_fm.inputs["Coat Weight"].default_value = 0.32
    bsdf_fm.inputs["Coat Roughness"].default_value = 0.14
    nt.links.new(b3.outputs["Normal"], bsdf_fm.inputs["Normal"])

    transl_fm = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_fm.inputs["Color"].default_value = (0.80, 0.85, 0.88, 1.0)
    nt.links.new(b3.outputs["Normal"], transl_fm.inputs["Normal"])

    mix_fm_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_fm_sh.inputs["Fac"].default_value = 0.30
    nt.links.new(bsdf_fm.outputs["BSDF"], mix_fm_sh.inputs[1])
    nt.links.new(transl_fm.outputs["BSDF"], mix_fm_sh.inputs[2])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(max_f.outputs[0], mix_final.inputs["Fac"])
    nt.links.new(mix_wt.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(mix_fm_sh.outputs["Shader"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])

    # Physical Ocean Volume Absorption
    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value = (0.06, 0.34, 0.32, 1.0)
    v_abs.inputs["Density"].default_value = 0.14
    nt.links.new(v_abs.outputs["Volume"], out.inputs["Volume"])


def polish_spray_mist_and_impact_liquid():
    """Fix 3: Replace muddy brown-tan spray mist with bright, airy, wispy sunlit silver-white ocean mist,
    and add delicate frothy micro-bubble highlights to Mantaflow FLIP crests."""
    # 1. Bright Frothy Sunlit Silver-Ivory Volumetric Sea-Spray Mist!
    mat_mist = bpy.data.materials["Mat_Real_SprayMist_Volume"]
    nt_m = mat_mist.node_tree
    nt_m.nodes.clear()
    out_m = nt_m.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt_m.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.99, 0.99, 1.0, 1.0)   # pure clean water vapor scattering!
    pvol.inputs["Anisotropy"].default_value = 0.72
    nt_m.links.new(pvol.outputs["Volume"], out_m.inputs["Volume"])

    attr_d = nt_m.nodes.new("ShaderNodeAttribute"); attr_d.attribute_name = "density"
    pow_d = nt_m.nodes.new("ShaderNodeMath"); pow_d.operation = 'POWER'; pow_d.inputs[1].default_value = 1.48
    nt_m.links.new(attr_d.outputs["Fac"], pow_d.inputs[0])

    # Micro-turbulence wispy breakup so voxel plumes shred into fine wind-blown ocean mist!
    geom_m = nt_m.nodes.new("ShaderNodeNewGeometry")
    n_shred = nt_m.nodes.new("ShaderNodeTexNoise")
    n_shred.inputs["Scale"].default_value = 0.75
    n_shred.inputs["Detail"].default_value = 6.0
    n_shred.inputs["Roughness"].default_value = 0.72
    nt_m.links.new(geom_m.outputs["Position"], n_shred.inputs["Vector"])

    map_shred = nt_m.nodes.new("ShaderNodeMapRange"); map_shred.clamp = True
    map_shred.inputs["From Min"].default_value = 0.28; map_shred.inputs["From Max"].default_value = 0.74
    map_shred.inputs["To Min"].default_value = 0.35; map_shred.inputs["To Max"].default_value = 1.35
    nt_m.links.new(n_shred.outputs["Fac"], map_shred.inputs["Value"])

    mul_sh = nt_m.nodes.new("ShaderNodeMath"); mul_sh.operation = 'MULTIPLY'
    nt_m.links.new(pow_d.outputs[0], mul_sh.inputs[0])
    nt_m.links.new(map_shred.outputs["Result"], mul_sh.inputs[1])

    # Airy sea-spray density (0.062 -> translucent lacy ocean mist, NEVER thick brown smoke!)
    mul_d = nt_m.nodes.new("ShaderNodeMath"); mul_d.operation = 'MULTIPLY'; mul_d.inputs[1].default_value = 0.062
    nt_m.links.new(mul_sh.outputs[0], mul_d.inputs[0])

    val_fade = nt_m.nodes.new("ShaderNodeValue"); val_fade.name = "Mist_Scene5_Fade"
    for f, v in [(1, 0.0), (906, 0.0), (925, 1.0), (1470, 1.0), (1565, 0.0), (1800, 0.0)]:
        val_fade.outputs[0].default_value = v
        val_fade.outputs[0].keyframe_insert("default_value", frame=f)

    mul_df = nt_m.nodes.new("ShaderNodeMath"); mul_df.operation = 'MULTIPLY'
    nt_m.links.new(mul_d.outputs[0], mul_df.inputs[0])
    nt_m.links.new(val_fade.outputs[0], mul_df.inputs[1])
    nt_m.links.new(mul_df.outputs[0], pvol.inputs["Density"])

    # Height-graded clean silver-white -> sunlit pale champagne-ivory ambient spray scattering!
    sep_m = nt_m.nodes.new("ShaderNodeSeparateXYZ")
    nt_m.links.new(geom_m.outputs["Position"], sep_m.inputs["Vector"])

    map_col_z = nt_m.nodes.new("ShaderNodeMapRange"); map_col_z.clamp = True; map_col_z.interpolation_type = 'SMOOTHSTEP'
    map_col_z.inputs["From Min"].default_value = 6.0; map_col_z.inputs["From Max"].default_value = 34.0
    nt_m.links.new(sep_m.outputs["Z"], map_col_z.inputs["Value"])

    mix_scol = nt_m.nodes.new("ShaderNodeMix"); mix_scol.data_type = 'RGBA'
    mix_scol.inputs[6].default_value = (0.85, 0.92, 0.97, 1.0)   # crisp cool frothy sea-spray white near base!
    mix_scol.inputs[7].default_value = (1.00, 0.95, 0.89, 1.0)   # bright sunlit pale champagne-ivory upper spray!
    nt_m.links.new(map_col_z.outputs["Result"], mix_scol.inputs["Factor"])
    nt_m.links.new(mix_scol.outputs[2], pvol.inputs["Emission Color"])

    map_zm = nt_m.nodes.new("ShaderNodeMapRange"); map_zm.clamp = True
    map_zm.inputs["From Min"].default_value = 4.0; map_zm.inputs["From Max"].default_value = 38.0
    map_zm.inputs["To Min"].default_value = 0.65; map_zm.inputs["To Max"].default_value = 1.65
    nt_m.links.new(sep_m.outputs["Z"], map_zm.inputs["Value"])

    # Sync subtle bright silver boost inside sea spray during lightning flashes!
    val_sp_lt = nt_m.nodes.new("ShaderNodeValue"); val_sp_lt.name = "Spray_Lightning_Boost"
    lframes = {1, config.FRAME_END}
    for f in range(900, 1580, 20):
        lframes.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
            lframes.add(f)
    for f in sorted(lframes):
        val_sp_lt.outputs[0].default_value = 1.0 + 0.95 * min(1.0, config.lightning_strength(f))
        val_sp_lt.outputs[0].keyframe_insert("default_value", frame=f)

    m_e1 = nt_m.nodes.new("ShaderNodeMath"); m_e1.operation = 'MULTIPLY'; m_e1.inputs[1].default_value = 0.34
    nt_m.links.new(mul_df.outputs[0], m_e1.inputs[0])
    m_e2 = nt_m.nodes.new("ShaderNodeMath"); m_e2.operation = 'MULTIPLY'
    nt_m.links.new(m_e1.outputs[0], m_e2.inputs[0]); nt_m.links.new(map_zm.outputs["Result"], m_e2.inputs[1])
    m_e3 = nt_m.nodes.new("ShaderNodeMath"); m_e3.operation = 'MULTIPLY'
    nt_m.links.new(m_e2.outputs[0], m_e3.inputs[0]); nt_m.links.new(val_sp_lt.outputs[0], m_e3.inputs[1])
    nt_m.links.new(m_e3.outputs[0], pvol.inputs["Emission Strength"])

    # 2. Refine Mantaflow FLIP Liquid slightly: crisp liquid-crystal glass + subtle lacy aerated foam tips
    mat_liq = bpy.data.materials["Mat_Real_Impact_Liquid"]
    for n in mat_liq.node_tree.nodes:
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].position = 0.24
            n.color_ramp.elements[-1].position = 0.56
            n.color_ramp.elements[-1].color = (0.56, 0.56, 0.56, 1.0)


def configure_fast_clean_gpu_cycles():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')

    scene.cycles.max_bounces = 7
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 5
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 10.0
    scene.cycles.volume_max_steps = 12
    scene.cycles.samples = 18
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = 'FAST'
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = 'GPU'
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
    scene.view_settings.exposure = 0.05


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    polish_sunset_world_and_lighting()
    polish_ocean_foam_and_translucency()
    polish_spray_mist_and_impact_liquid()
    configure_fast_clean_gpu_cycles()

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved V3.1 Polished Stormy Sunset + Liquid Crystal Master ->", config.BLEND_MAIN, flush=True)

    # Render 8 FULL-1080p diagnostic stills across ALL 5 scenes to visually inspect every fix!
    scene = bpy.context.scene
    checks = [
        (115,  "Cam_01_WideAerial",   "v31_s1_f0115_sunset_aerial"),
        (460,  "Cam_02_LowOcean",     "v31_s2_f0460_sunset_wave"),
        (786,  "Cam_03_WaveOrbit",    "v31_s3_f0786_sunset_backlit_crest"),
        (950,  "Cam_04_SlowMoImpact", "v31_s4_f0950_sunset_contact"),
        (1020, "Cam_04_SlowMoImpact", "v31_s4_f1020_sunset_splash"),
        (1110, "Cam_04_SlowMoImpact", "v31_s4_f1110_sunset_peak"),
        (1220, "Cam_04_SlowMoImpact", "v31_s4_f1220_liquid_crystal"),
        (1618, "Cam_05_WidePullback", "v31_s5_f1618_dusk_finale"),
    ]
    for f, cn, tag in checks:
        scene.frame_set(f)
        scene.camera = bpy.data.objects[cn]
        scene.render.filepath = os.path.join(config.TEST_RENDERS_DIR, f"{tag}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"V3.1 1080p {tag}: {time.time()-t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
