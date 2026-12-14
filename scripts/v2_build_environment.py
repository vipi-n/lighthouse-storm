"""V2 Ground-Up Photorealistic Environment Builder:
- Jagged craggy volcanic basalt sea-stack with Cycles geometric micro-displacement (ZERO smooth clay blobs!)
- Monolithic La Jument / Fastnet Rock weathered granite lighthouse + armored circular stone bastion (ZERO toy cottage!)
- True perspective multi-layer dark Atlantic overcast storm sky (ZERO swirly marble / ZERO neon cyan!)
- Compact homogeneous atmospheric mist box for 100% REAL volumetric lighthouse spotlight beams (ZERO cardboard cones!)"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import (
    get_or_create_collection,
    link_to_collection,
    create_mesh_object,
    set_smooth,
)


# ---------------------------------------------------------------------------
# Photorealistic Desaturated Atlantic PBR Materials (with True Displacement!)
# ---------------------------------------------------------------------------
def build_real_materials():
    mats = {}

    # 1. Craggy Wet North-Atlantic Volcanic Basalt Rock (TRUE Geometric Displacement!)
    mat_rock = bpy.data.materials.new("Mat_Real_Basalt_Cliff")
    mat_rock.displacement_method = 'BOTH'
    nt = mat_rock.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Stratified volcanic basalt coordinate scaling (horizontal rock fractures + vertical cleavage)
    map_s = nt.nodes.new("ShaderNodeMapping")
    map_s.inputs["Scale"].default_value = (0.18, 0.18, 0.42)
    nt.links.new(geom.outputs["Position"], map_s.inputs["Vector"])

    # Sharp Voronoi fracture facets (crisp angular broken basalt rock faces!)
    vor_f = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_f.feature = 'DISTANCE_TO_EDGE'
    vor_f.inputs["Scale"].default_value = 0.85
    nt.links.new(map_s.outputs["Vector"], vor_f.inputs["Vector"])

    vor_c = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_c.feature = 'F1'
    vor_c.inputs["Scale"].default_value = 0.65
    nt.links.new(map_s.outputs["Vector"], vor_c.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.noise_type = 'MULTIFRACTAL'
    n_macro.inputs["Scale"].default_value = 0.35
    n_macro.inputs["Detail"].default_value = 12.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 3.2
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_micro.inputs["Vector"])

    # Authentic wet dark obsidian-basalt palette (desaturated charcoal-slate + subtle iron/mineral tone)
    ramp_r = nt.nodes.new("ShaderNodeValToRGB")
    ramp_r.color_ramp.elements[0].position = 0.15
    ramp_r.color_ramp.elements[0].color = (0.010, 0.011, 0.013, 1.0)  # deep wet black crevices
    e1 = ramp_r.color_ramp.elements.new(0.55)
    e1.color = (0.028, 0.030, 0.033, 1.0)                              # dark wet slate-basalt
    ramp_r.color_ramp.elements[-1].position = 0.88
    ramp_r.color_ramp.elements[-1].color = (0.062, 0.060, 0.055, 1.0)  # damp mineral highlight
    nt.links.new(n_macro.outputs["Fac"], ramp_r.inputs["Fac"])

    # Darken crevices along Voronoi fracture edges
    ramp_crev = nt.nodes.new("ShaderNodeValToRGB")
    ramp_crev.color_ramp.elements[0].position = 0.0
    ramp_crev.color_ramp.elements[0].color = (0.25, 0.25, 0.25, 1.0)
    ramp_crev.color_ramp.elements[1].position = 0.18
    ramp_crev.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(vor_f.outputs["Distance"], ramp_crev.inputs["Fac"])

    mix_rc = nt.nodes.new("ShaderNodeMix")
    mix_rc.data_type = 'RGBA'
    mix_rc.blend_type = 'MULTIPLY'
    mix_rc.inputs["Factor"].default_value = 0.85
    nt.links.new(ramp_r.outputs["Color"], mix_rc.inputs[6])
    nt.links.new(ramp_crev.outputs["Color"], mix_rc.inputs[7])
    nt.links.new(mix_rc.outputs[2], bsdf.inputs["Base Color"])

    # Realistic wet rock roughness (0.14 on drenched lower cliffs -> 0.42 on upper crags) + glistening rainwater coat
    map_rgh = nt.nodes.new("ShaderNodeMapRange")
    map_rgh.clamp = True
    map_rgh.inputs["From Min"].default_value = 0.0
    map_rgh.inputs["From Max"].default_value = 1.0
    map_rgh.inputs["To Min"].default_value = 0.15
    map_rgh.inputs["To Max"].default_value = 0.42
    nt.links.new(n_micro.outputs["Fac"], map_rgh.inputs["Value"])
    nt.links.new(map_rgh.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Specular IOR Level"].default_value = 0.62
    bsdf.inputs["Coat Weight"].default_value = 0.88
    bsdf.inputs["Coat Roughness"].default_value = 0.045
    bsdf.inputs["Coat IOR"].default_value = 1.333

    # TRUE Cycles Material Geometric Displacement (sharp chipped angular basalt crags!)
    m_d1 = nt.nodes.new("ShaderNodeMath"); m_d1.operation = 'MULTIPLY'
    m_d1.inputs[1].default_value = 0.65
    nt.links.new(vor_f.outputs["Distance"], m_d1.inputs[0])

    m_d2 = nt.nodes.new("ShaderNodeMath"); m_d2.operation = 'MULTIPLY'
    m_d2.inputs[1].default_value = 0.35
    nt.links.new(n_macro.outputs["Fac"], m_d2.inputs[0])

    m_dsum = nt.nodes.new("ShaderNodeMath"); m_dsum.operation = 'ADD'
    nt.links.new(m_d1.outputs["Value"], m_dsum.inputs[0])
    nt.links.new(m_d2.outputs["Value"], m_dsum.inputs[1])

    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Midlevel"].default_value = 0.35
    disp.inputs["Scale"].default_value = 0.72  # 72cm true jagged rock relief!
    nt.links.new(m_dsum.outputs["Value"], disp.inputs["Height"])
    nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])

    # Fine micro-grain bump on top of geometric displacement
    bump_m = nt.nodes.new("ShaderNodeBump")
    bump_m.inputs["Strength"].default_value = 0.38
    bump_m.inputs["Distance"].default_value = 0.06
    nt.links.new(n_micro.outputs["Fac"], bump_m.inputs["Height"])
    nt.links.new(bump_m.outputs["Normal"], bsdf.inputs["Normal"])
    mats["rock"] = mat_rock

    # 2. Storm-Drenched Historic Weathered Breton Granite (La Jument / Fastnet Rock!)
    # Pure authentic weathered dressed granite: dark wet lower algae/wave zone, salt-stained mid-shaft,
    # vertical rain runoff streaks, recessed mortar grime, micro-displacement!
    mat_gran = bpy.data.materials.new("Mat_Real_Lighthouse_Granite")
    mat_gran.displacement_method = 'BOTH'
    nt = mat_gran.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Stone block grain & weathered mineral mottling
    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.noise_type = 'MULTIFRACTAL'
    n_grain.inputs["Scale"].default_value = 1.4
    n_grain.inputs["Detail"].default_value = 12.0
    n_grain.inputs["Roughness"].default_value = 0.70
    nt.links.new(geom.outputs["Position"], n_grain.inputs["Vector"])

    # Fine granite speckle
    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 8.5
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    # Vertical rain runoff & rust/salt drip staining
    m_st = nt.nodes.new("ShaderNodeMapping")
    m_st.inputs["Scale"].default_value = (1.8, 1.8, 0.14)
    nt.links.new(geom.outputs["Position"], m_st.inputs["Vector"])
    n_st = nt.nodes.new("ShaderNodeTexNoise")
    n_st.inputs["Scale"].default_value = 1.0
    n_st.inputs["Detail"].default_value = 8.0
    n_st.inputs["Roughness"].default_value = 0.62
    nt.links.new(m_st.outputs["Vector"], n_st.inputs["Vector"])

    # Desaturated historic sea-weathered ashlar granite palette (damp dark grey -> pale salt-bleached grey-buff)
    ramp_g = nt.nodes.new("ShaderNodeValToRGB")
    ramp_g.color_ramp.elements[0].position = 0.18
    ramp_g.color_ramp.elements[0].color = (0.048, 0.050, 0.052, 1.0)
    e_g1 = ramp_g.color_ramp.elements.new(0.55)
    e_g1.color = (0.118, 0.118, 0.112, 1.0)
    ramp_g.color_ramp.elements[-1].position = 0.88
    ramp_g.color_ramp.elements[-1].color = (0.215, 0.210, 0.195, 1.0)
    nt.links.new(n_grain.outputs["Fac"], ramp_g.inputs["Fac"])

    # Dark storm-soaked algae/wave-splash darkening on lower bastion & plinth (Z < 19m)
    map_base = nt.nodes.new("ShaderNodeMapRange")
    map_base.clamp = True
    map_base.inputs["From Min"].default_value = 10.0
    map_base.inputs["From Max"].default_value = 21.0
    map_base.inputs["To Min"].default_value = 0.34
    map_base.inputs["To Max"].default_value = 1.0
    nt.links.new(sep_p.outputs["Z"], map_base.inputs["Value"])

    # Vertical damp runoff darkening
    ramp_st = nt.nodes.new("ShaderNodeValToRGB")
    ramp_st.color_ramp.elements[0].position = 0.25
    ramp_st.color_ramp.elements[0].color = (0.48, 0.50, 0.50, 1.0)
    ramp_st.color_ramp.elements[1].position = 0.72
    ramp_st.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_st.outputs["Fac"], ramp_st.inputs["Fac"])

    mix_st = nt.nodes.new("ShaderNodeMix")
    mix_st.data_type = 'RGBA'
    mix_st.blend_type = 'MULTIPLY'
    mix_st.inputs["Factor"].default_value = 0.75
    nt.links.new(ramp_g.outputs["Color"], mix_st.inputs[6])
    nt.links.new(ramp_st.outputs["Color"], mix_st.inputs[7])

    mix_wet = nt.nodes.new("ShaderNodeMix")
    mix_wet.data_type = 'RGBA'
    mix_wet.blend_type = 'MULTIPLY'
    mix_wet.inputs["Factor"].default_value = 0.85
    nt.links.new(mix_st.outputs[2], mix_wet.inputs[6])
    nt.links.new(map_base.outputs["Result"], mix_wet.inputs[7])
    nt.links.new(mix_wet.outputs[2], bsdf.inputs["Base Color"])

    # Rain-slicked masonry roughness + realistic wet rainwater sheen
    map_gr = nt.nodes.new("ShaderNodeMapRange")
    map_gr.clamp = True
    map_gr.inputs["From Min"].default_value = 0.0
    map_gr.inputs["From Max"].default_value = 1.0
    map_gr.inputs["To Min"].default_value = 0.26
    map_gr.inputs["To Max"].default_value = 0.62
    nt.links.new(n_st.outputs["Fac"], map_gr.inputs["Value"])
    nt.links.new(map_gr.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Coat Weight"].default_value = 0.78
    bsdf.inputs["Coat Roughness"].default_value = 0.07
    bsdf.inputs["Coat IOR"].default_value = 1.333

    # Subtle micro-displacement & pitted weathered granite bump
    disp_g = nt.nodes.new("ShaderNodeDisplacement")
    disp_g.inputs["Midlevel"].default_value = 0.5
    disp_g.inputs["Scale"].default_value = 0.045
    nt.links.new(n_grain.outputs["Fac"], disp_g.inputs["Height"])
    nt.links.new(disp_g.outputs["Displacement"], out.inputs["Displacement"])

    b_g = nt.nodes.new("ShaderNodeBump")
    b_g.inputs["Strength"].default_value = 0.32
    b_g.inputs["Distance"].default_value = 0.03
    nt.links.new(n_fine.outputs["Fac"], b_g.inputs["Height"])
    nt.links.new(b_g.outputs["Normal"], bsdf.inputs["Normal"])
    mats["granite"] = mat_gran

    # 3. Dark Wet Dressed Stone Trim / Parapet / Steps
    mat_trim = mat_gran.copy()
    mat_trim.name = "Mat_Real_Dark_Granite_Trim"
    bsdf_t = [n for n in mat_trim.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for lnk in list(bsdf_t.inputs["Base Color"].links):
        mat_trim.node_tree.links.remove(lnk)
    bsdf_t.inputs["Base Color"].default_value = (0.042, 0.045, 0.048, 1.0)
    bsdf_t.inputs["Roughness"].default_value = 0.28
    bsdf_t.inputs["Coat Weight"].default_value = 0.88
    mats["trim"] = mat_trim

    # 4. Weathered Rusted Cast Iron (railings, watch room drum, lantern astragals, storm davit)
    mat_iron = bpy.data.materials.new("Mat_Real_Rusted_Iron")
    nt = mat_iron.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_r = nt.nodes.new("ShaderNodeTexNoise")
    n_r.inputs["Scale"].default_value = 3.2
    n_r.inputs["Detail"].default_value = 9.0
    n_r.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_r.inputs["Vector"])

    ramp_ir = nt.nodes.new("ShaderNodeValToRGB")
    ramp_ir.color_ramp.elements[0].position = 0.36
    ramp_ir.color_ramp.elements[0].color = (0.022, 0.025, 0.028, 1.0)
    e_ir = ramp_ir.color_ramp.elements.new(0.62)
    e_ir.color = (0.095, 0.040, 0.020, 1.0)
    ramp_ir.color_ramp.elements[-1].position = 0.82
    ramp_ir.color_ramp.elements[-1].color = (0.18, 0.068, 0.024, 1.0)
    nt.links.new(n_r.outputs["Fac"], ramp_ir.inputs["Fac"])
    nt.links.new(ramp_ir.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.72
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    b_i = nt.nodes.new("ShaderNodeBump")
    b_i.inputs["Strength"].default_value = 0.25
    b_i.inputs["Distance"].default_value = 0.015
    nt.links.new(n_r.outputs["Fac"], b_i.inputs["Height"])
    nt.links.new(b_i.outputs["Normal"], bsdf.inputs["Normal"])
    mats["iron"] = mat_iron

    # 5. Dark Oxidized Maritime Copper Dome
    mat_cop = bpy.data.materials.new("Mat_Real_Copper_Dome")
    nt = mat_cop.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_c = nt.nodes.new("ShaderNodeTexNoise")
    n_c.inputs["Scale"].default_value = 2.4
    n_c.inputs["Detail"].default_value = 8.0
    nt.links.new(geom.outputs["Position"], n_c.inputs["Vector"])
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.elements[0].position = 0.28
    ramp_c.color_ramp.elements[0].color = (0.028, 0.052, 0.048, 1.0)
    ramp_c.color_ramp.elements[1].position = 0.78
    ramp_c.color_ramp.elements[1].color = (0.068, 0.115, 0.098, 1.0)
    nt.links.new(n_c.outputs["Fac"], ramp_c.inputs["Fac"])
    nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["copper"] = mat_cop

    # 6. Lantern Room Thin Wet Glass (transparent to shadow/volume rays so real Spot beams exit cleanly!)
    mat_lglass = bpy.data.materials.new("Mat_Real_Lantern_Glass")
    nt = mat_lglass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.85, 0.90, 0.95, 1.0)
    glossy.inputs["Roughness"].default_value = 0.05
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.18
    mix_v = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_v.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_v.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_v.inputs[2])
    m_byp = nt.nodes.new("ShaderNodeMath"); m_byp.operation = 'MAXIMUM'
    nt.links.new(lp.outputs["Is Shadow Ray"], m_byp.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], m_byp.inputs[1])
    mix_f = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_byp.outputs["Value"], mix_f.inputs["Fac"])
    nt.links.new(mix_v.outputs["Shader"], mix_f.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_f.inputs[2])
    nt.links.new(mix_f.outputs["Shader"], out.inputs["Surface"])
    mats["lantern_glass"] = mat_lglass

    # 7. Realistic Warm Halogen Fresnel Lamp Core & Optical Prism Rings (luminous, NOT blown white blob!)
    mat_lamp = bpy.data.materials.new("Mat_Real_Fresnel_Core")
    nt = mat_lamp.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.78, 0.44, 1.0)
    em.inputs["Strength"].default_value = 110.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mats["lamp_core"] = mat_lamp

    mat_prism = bpy.data.materials.new("Mat_Real_Fresnel_Prism")
    nt = mat_prism.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.90, 0.70, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Transmission Weight"].default_value = 0.85
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.76, 0.40, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 14.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["fresnel_glass"] = mat_prism

    # 8. Subtle Dim Realistic Warm Interior Window Backing (NEVER loud neon yellow boxes!)
    mat_wlit = bpy.data.materials.new("Mat_Real_Window_Interior_Dim")
    nt = mat_wlit.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.03, 0.02, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.60, 0.24, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 5.5  # warm, understated, photographic!
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["win_glow"] = mat_wlit

    mat_wdark = bpy.data.materials.new("Mat_Real_Window_Dark")
    nt = mat_wdark.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.010, 0.014, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["win_dark"] = mat_wdark

    # 9. Tarnished Brass & Heavy Storm Oak
    mat_brass = bpy.data.materials.new("Mat_Real_Brass")
    nt = mat_brass.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.45, 0.32, 0.14, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.26
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["brass"] = mat_brass

    mat_wood = bpy.data.materials.new("Mat_Real_Oak")
    nt = mat_wood.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.028, 0.016, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Coat Weight"].default_value = 0.85
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["wood"] = mat_wood

    return mats


# ---------------------------------------------------------------------------
# 1. Razor-Craggy Fractured Volcanic Basalt Sea Stack (NO Smooth Clay Blobs!)
# ---------------------------------------------------------------------------
def build_craggy_basalt_island(col, mats):
    """High-density fractured angular volcanic sea stack with sharp terraced cliffs,
    jagged waveward prow ridges, and submerged offshore reef teeth."""
    bm = bmesh.new()
    rings_r = 72
    segs = 108
    max_r = 42.0

    center_v = bm.verts.new((0.0, 0.0, 10.6))
    grid = []

    for ir in range(1, rings_r + 1):
        u = ir / float(rings_r)
        ring = []
        for iseg in range(segs):
            ang = 2.0 * math.pi * iseg / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)

            # Irregular craggy sea-stack outline with sharp rocky spurs
            lobe = (
                1.0
                + 0.28 * math.sin(2.0 * ang + 0.5)
                + 0.22 * math.cos(3.0 * ang - 0.9)
                + 0.14 * math.sin(5.0 * ang + 1.4)
                + 0.10 * math.cos(7.0 * ang + 0.3)
            )
            r_eff = max_r * (u ** 1.18) * lobe
            x = r_eff * ca
            y = r_eff * sa

            dist = math.hypot(x, y)
            # Clean rocky foundation summit under the circular stone bastion (r < 7.8m)
            if dist < 7.8:
                z_base = 10.5
            else:
                t_c = min(1.0, max(0.0, (dist - 7.8) / 28.0))
                # Dramatic sheer craggy basalt drop-off with coastal ledges
                z_base = 10.5 - 30.0 * (t_c ** 1.15)

            # Sharp ridged multi-fractal rock fracture outside the bastion pad
            pad_mask = min(1.0, max(0.0, (dist - 7.2) / 3.2))
            if pad_mask > 0.001:
                # Sharp ridged crag formula: (1 - |noise|)^2.8 creates realistic jagged cliff ridges!
                r1 = 1.0 - abs(noise.noise(Vector((x * 0.085 + 4.1, y * 0.085 - 2.3, 1.2))))
                r2 = 1.0 - abs(noise.noise(Vector((x * 0.21 - 1.7, y * 0.21 + 5.6, 3.4))))
                r3 = 1.0 - abs(noise.noise(Vector((x * 0.48 + 8.2, y * 0.48 - 4.1, 0.7))))
                crag = (r1 ** 2.6) * 6.8 + (r2 ** 2.8) * 3.1 + (r3 ** 2.5) * 1.1 - 3.6

                # Sharp horizontal geological basalt cliff terraces (stepped strata!)
                strata = math.sin(z_base * 1.35 + r1 * 3.0) * 0.85

                # Steep jagged rocky prow jutting out to Y = -18m taking wave impacts!
                prow_d = math.hypot(x * 0.85, y + 16.5)
                prow_lift = max(0.0, 1.0 - prow_d / 11.0) ** 1.8 * 6.4

                # Sharp secondary rocky sea-stack spur on leeward flank (+X/+Y)
                spur_d = math.hypot(x - 14.5, y - 8.0)
                spur_lift = max(0.0, 1.0 - spur_d / 9.5) ** 2.0 * 5.8

                # Sharp jagged offshore rock teeth around R = 22..35m
                tooth_raw = 1.0 - abs(noise.noise(Vector((x * 0.11 + 11.2, y * 0.11 + 6.4, 2.1))))
                tooth_ring = math.exp(-((dist - 26.0) / 7.5) ** 2) * (tooth_raw ** 4.0) * 12.5

                z_base += (crag + strata + prow_lift + spur_lift + tooth_ring) * pad_mask

                # Angular lateral cliff shear displacement
                tv = noise.turbulence_vector(Vector((x * 0.16, y * 0.16, z_base * 0.18)), 3, True)
                x += tv.x * 1.45 * pad_mask
                y += tv.y * 1.45 * pad_mask

            if ir == rings_r:
                z_base = min(z_base, -22.0)

            ring.append(bm.verts.new((x, y, z_base)))
        grid.append(ring)

    for iseg in range(segs):
        bm.faces.new((center_v, grid[0][iseg], grid[0][(iseg + 1) % segs]))
    for ir in range(rings_r - 1):
        r0, r1 = grid[ir], grid[ir + 1]
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            bm.faces.new((r0[iseg], r1[iseg], r1[jn], r0[jn]))

    # Close bottom cap cleanly so island is solid
    bm.faces.new(list(reversed(grid[-1])))

    island = create_mesh_object("Basalt_SeaStack_Hero", bm, col, mats["rock"], smooth=True)
    # Subdivision renders ~125k polygons for Cycles true displacement to carve razor-sharp cliff ledges!
    mod_sub = island.modifiers.new("Cliff_Subsurf", 'SUBSURF')
    mod_sub.levels = 1
    mod_sub.render_levels = 2

    # Build 12 jagged fractured angular sea-stack spire rocks around perimeter (NO smooth spheres!)
    rng = random.Random(314)
    spire_locs = [
        (-19.0, -19.5, 1.5, 6.2, 4.8, 5.8),
        (17.5, -21.0, 1.2, 5.5, 6.2, 5.2),
        (-24.5, -5.0, 0.6, 5.8, 4.5, 5.2),
        (25.0, -4.5, 1.0, 6.4, 5.0, 5.5),
        (-21.0, 16.0, 0.8, 5.4, 5.8, 4.8),
        (20.5, 18.0, 1.0, 5.2, 4.8, 4.6),
        (-12.5, -25.0, 0.4, 4.6, 4.2, 4.8),
        (11.0, -26.5, 0.2, 4.8, 4.5, 4.4),
        (-33.0, -18.0, -0.4, 7.2, 5.8, 6.2),
        (34.0, -15.0, -0.2, 6.8, 6.0, 5.8),
        (-13.0, 24.0, 0.5, 4.8, 5.2, 4.2),
        (13.5, 25.0, 0.4, 5.0, 4.4, 4.0),
    ]
    bm_sp = bmesh.new()
    for idx, (bx, by, bz, sx, sy, sz) in enumerate(spire_locs):
        ret = bmesh.ops.create_icosphere(bm_sp, subdivisions=3, radius=1.0)
        rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))).to_matrix()
        seed_v = Vector((idx * 9.7, idx * 4.3, idx * 2.9))
        for v in ret["verts"]:
            p = rot @ v.co
            # Sharp fractured planar cleavages (NOT rounded bubbles!)
            r_sharp = 1.0 - abs(noise.noise(p * 1.9 + seed_v))
            r_fine = 1.0 - abs(noise.noise(p * 3.8 - seed_v))
            sc = 0.52 + 0.55 * (r_sharp ** 2.2) + 0.25 * (r_fine ** 2.0)
            # Taper sharply upward like sea-worn jagged skerries
            taper = 1.0 - 0.35 * max(0.0, p.z)
            v.co = Vector((
                bx + p.x * sx * sc * taper,
                by + p.y * sy * sc * taper,
                bz + p.z * sz * sc,
            ))
    create_mesh_object("Basalt_SeaStack_Skerries", bm_sp, col, mats["rock"], smooth=False)
    return island


# ---------------------------------------------------------------------------
# 2. Monolithic La Jument / Fastnet Rock Granite Lighthouse (NO Toy Cottage!)
# ---------------------------------------------------------------------------
def tower_radius_at_z(z):
    """Authentic sweeping Eddystone/Fastnet parabolic wave-deflector profile."""
    if z <= 17.5:
        t = max(0.0, min(1.0, (z - 9.0) / 8.5))
        return 4.55 + 2.15 * ((1.0 - t) ** 2.25)
    else:
        t = max(0.0, min(1.0, (z - 17.5) / 17.0))
        return 4.55 - 1.38 * (t ** 0.94)


def build_monolithic_lighthouse(col, mats):
    rng = random.Random(2026)

    # A. Armored Circular Stone Sea-Bastion Base Terrace (wraps summit Z=7.0..12.8m, r=8.2m -> 7.4m!)
    # Authentic open-ocean rock-lighthouse masonry defense apron (NO boxy Minecraft cottage!)
    bm_bast = bmesh.new()
    n_b_courses = 12
    b_h = (12.8 - 7.0) / n_b_courses
    b_segs = 44
    for ic in range(n_b_courses):
        z0 = 7.0 + ic * b_h
        z1 = z0 + b_h - 0.025
        t = ic / float(n_b_courses)
        r0 = 8.4 - 0.85 * t
        r1 = 8.4 - 0.85 * (t + 1.0 / n_b_courses)
        off = (ic % 2) * (math.pi / b_segs)
        for ib in range(b_segs):
            a0 = off + 2.0 * math.pi * ib / b_segs
            a1 = off + 2.0 * math.pi * (ib + 1) / b_segs - 0.006
            jit = rng.uniform(-0.03, 0.04)
            ro0, ro1 = r0 + jit, r1 + jit
            ri0, ri1 = ro0 - 1.4, ro1 - 1.4
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            v = [
                bm_bast.verts.new((ro0*c0, ro0*s0, z0)), bm_bast.verts.new((ro0*c1, ro0*s1, z0)),
                bm_bast.verts.new((ro1*c1, ro1*s1, z1)), bm_bast.verts.new((ro1*c0, ro1*s0, z1)),
                bm_bast.verts.new((ri0*c0, ri0*s0, z0)), bm_bast.verts.new((ri0*c1, ri0*s1, z0)),
                bm_bast.verts.new((ri1*c1, ri1*s1, z1)), bm_bast.verts.new((ri1*c0, ri1*s0, z1)),
            ]
            bm_bast.faces.new((v[0], v[1], v[2], v[3]))
            bm_bast.faces.new((v[5], v[4], v[7], v[6]))
            bm_bast.faces.new((v[3], v[2], v[6], v[7]))
            bm_bast.faces.new((v[4], v[5], v[1], v[0]))
            bm_bast.faces.new((v[4], v[0], v[3], v[7]))
            bm_bast.faces.new((v[1], v[5], v[6], v[2]))
    # Solid paved top deck of stone bastion + heavy parapet coping ring on leeward arc
    bmesh.ops.create_cone(bm_bast, cap_ends=True, cap_tris=False, segments=48, radius1=7.8, radius2=7.5, depth=5.6, matrix=Matrix.Translation((0, 0, 9.95)))
    # Leeward curved stone buttress stairs descending from bastion deck down the basalt spine
    for i in range(18):
        t = i / 17.0
        ang = math.radians(52.0 + 38.0 * t)
        sr = 7.8 + 4.8 * t
        sz = 12.2 - 7.8 * t
        m_st = Matrix.Translation((sr * math.cos(ang), sr * math.sin(ang), sz - 1.1)) @ Matrix.Rotation(ang + math.pi*0.5, 4, 'Z') @ Matrix.Diagonal((1.65, 0.72, 2.4, 1.0))
        bmesh.ops.create_cube(bm_bast, size=1.0, matrix=m_st)
    create_mesh_object("LH_Stone_Bastion_Base", bm_bast, col, mats["granite"], smooth=False)

    # B. Monolithic Ashlar Granite Tower (52 staggered courses of heavy dressed granite blocks!)
    # Z = 10.0m -> 34.4m
    bm_tower = bmesh.new()
    z_start, z_end = 10.0, 34.4
    n_courses = 52
    c_h = (z_end - z_start) / n_courses
    blocks = 36

    # Deeply recessed narrow authentic maritime slit windows (6 staggered windows, only 3 dimly lit!)
    windows_spec = [
        (17.5,  32.0, False),
        (20.8, -18.0, True),    # subtle warm keeper room slit
        (24.6,  56.0, True),    # subtle warm spiral-staircase slit
        (28.0, -72.0, False),
        (30.6,  18.0, True),    # subtle warm upper watch slit
        (23.5, 148.0, False),
    ]

    for ic in range(n_courses):
        z0 = z_start + ic * c_h
        z1 = z0 + c_h - 0.022
        r0b = tower_radius_at_z(z0)
        r1b = tower_radius_at_z(z1)
        off = (ic % 2) * (math.pi / blocks)
        for ib in range(blocks):
            a0 = off + 2.0 * math.pi * ib / blocks
            a1 = off + 2.0 * math.pi * (ib + 1) / blocks - 0.006
            amid = 0.5 * (a0 + a1)
            zmid = 0.5 * (z0 + z1)

            in_win = False
            for wz, waz_d, _ in windows_spec:
                da = abs(((amid - math.radians(waz_d) + math.pi) % (2 * math.pi)) - math.pi)
                if abs(zmid - wz) < 0.72 and da < 0.115:
                    in_win = True
                    break

            jit = rng.uniform(-0.022, 0.032) - (0.52 if in_win else 0.0)
            ro0, ro1 = r0b + jit, r1b + jit
            ri0, ri1 = ro0 - 0.72, ro1 - 0.72
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            v = [
                bm_tower.verts.new((ro0*c0, ro0*s0, z0)), bm_tower.verts.new((ro0*c1, ro0*s1, z0)),
                bm_tower.verts.new((ro1*c1, ro1*s1, z1)), bm_tower.verts.new((ro1*c0, ro1*s0, z1)),
                bm_tower.verts.new((ri0*c0, ri0*s0, z0)), bm_tower.verts.new((ri0*c1, ri0*s1, z0)),
                bm_tower.verts.new((ri1*c1, ri1*s1, z1)), bm_tower.verts.new((ri1*c0, ri1*s0, z1)),
            ]
            bm_tower.faces.new((v[0], v[1], v[2], v[3]))
            bm_tower.faces.new((v[5], v[4], v[7], v[6]))
            bm_tower.faces.new((v[3], v[2], v[6], v[7]))
            bm_tower.faces.new((v[4], v[5], v[1], v[0]))
            bm_tower.faces.new((v[4], v[0], v[3], v[7]))
            bm_tower.faces.new((v[1], v[5], v[6], v[2]))

    # Solid inner masonry cylinder core
    bmesh.ops.create_cone(bm_tower, cap_ends=True, cap_tris=False, segments=48, radius1=5.6, radius2=2.92, depth=24.6, matrix=Matrix.Translation((0, 0, 22.1)))
    tower = create_mesh_object("LH_Main_Granite_Tower", bm_tower, col, mats["granite"], smooth=False)
    bev = tower.modifiers.new("Ashlar_Bevel", 'BEVEL')
    bev.width = 0.015
    bev.segments = 1
    bev.limit_method = 'ANGLE'

    # C. Deeply Recessed Narrow Maritime Storm Windows (detailed dark iron mullions + subtle dim warm interior!)
    bm_wf = bmesh.new()
    bm_wl = bmesh.new()
    bm_wd = bmesh.new()
    for idx, (wz, waz_d, is_lit) in enumerate(windows_spec):
        waz = math.radians(waz_d)
        rs = tower_radius_at_z(wz)
        ctr = Vector((rs * math.cos(waz), rs * math.sin(waz), wz))
        mb = Matrix.Translation(ctr) @ Matrix.Rotation(waz, 4, 'Z')

        # Heavy projecting carved stone lintel & sloped sill
        bmesh.ops.create_cube(bm_wf, size=1.0, matrix=mb @ Matrix.Translation((0.06, 0, 0.78)) @ Matrix.Diagonal((0.46, 0.94, 0.22, 1.0)))
        bmesh.ops.create_cube(bm_wf, size=1.0, matrix=mb @ Matrix.Translation((0.10, 0, -0.78)) @ Matrix.Diagonal((0.52, 1.02, 0.20, 1.0)))
        for sy in (-0.42, 0.42):
            bmesh.ops.create_cube(bm_wf, size=1.0, matrix=mb @ Matrix.Translation((0.02, sy, 0)) @ Matrix.Diagonal((0.40, 0.14, 1.42, 1.0)))
        # Fine iron cross-mullions (dividing pane into authentic 6-pane marine storm window!)
        bmesh.ops.create_cube(bm_wf, size=1.0, matrix=mb @ Matrix.Translation((-0.18, 0, 0)) @ Matrix.Diagonal((0.07, 0.055, 1.38, 1.0)))
        for sz in (-0.26, 0.26):
            bmesh.ops.create_cube(bm_wf, size=1.0, matrix=mb @ Matrix.Translation((-0.18, 0, sz)) @ Matrix.Diagonal((0.07, 0.74, 0.055, 1.0)))

        pane_m = mb @ Matrix.Translation((-0.24, 0, 0)) @ Matrix.Diagonal((0.04, 0.72, 1.34, 1.0))
        if is_lit:
            bmesh.ops.create_cube(bm_wl, size=1.0, matrix=pane_m)
            ld = bpy.data.lights.new(f"LH_WinSpill_{idx}", 'POINT')
            ld.color = (1.0, 0.64, 0.26)
            ld.energy = 260.0  # understated photographic spill on wet sill!
            ld.shadow_soft_size = 0.35
            lo = bpy.data.objects.new(f"LH_WinSpill_{idx}", ld)
            lo.location = ctr + Vector((math.cos(waz) * 0.45, math.sin(waz) * 0.45, 0.0))
            link_to_collection(lo, col)
        else:
            bmesh.ops.create_cube(bm_wd, size=1.0, matrix=pane_m)

    create_mesh_object("LH_Window_Surrounds", bm_wf, col, mats["trim"], smooth=False)
    create_mesh_object("LH_Windows_Lit", bm_wl, col, mats["win_glow"], smooth=False)
    create_mesh_object("LH_Windows_Dark", bm_wd, col, mats["win_dark"], smooth=False)

    # D. Recessed Heavy Storm Entrance Doorway on leeward bastion deck (Z = 14.0m) + Dim Brass Bulkhead Lamp
    d_az = math.radians(60.0)
    rd = tower_radius_at_z(14.0)
    md = Matrix.Translation((rd * math.cos(d_az), rd * math.sin(d_az), 14.1)) @ Matrix.Rotation(d_az, 4, 'Z')
    bm_ds = bmesh.new(); bm_dw = bmesh.new()
    bmesh.ops.create_cube(bm_ds, size=1.0, matrix=md @ Matrix.Translation((0.18, 0, 1.42)) @ Matrix.Diagonal((0.85, 1.82, 0.36, 1.0)))
    for sy in (-0.80, 0.80):
        bmesh.ops.create_cube(bm_ds, size=1.0, matrix=md @ Matrix.Translation((0.14, sy, 0)) @ Matrix.Diagonal((0.76, 0.28, 2.65, 1.0)))
    bmesh.ops.create_cube(bm_dw, size=1.0, matrix=md @ Matrix.Translation((-0.08, 0, 0)) @ Matrix.Diagonal((0.20, 1.32, 2.52, 1.0)))
    create_mesh_object("LH_Storm_Door_Arch", bm_ds, col, mats["trim"], smooth=False)
    create_mesh_object("LH_Storm_Door_Oak", bm_dw, col, mats["wood"], smooth=False)

    sconce_p = md @ Vector((0.46, 0.0, 1.85))
    bm_sc = bmesh.new()
    bmesh.ops.create_icosphere(bm_sc, subdivisions=2, radius=0.14, matrix=Matrix.Translation(sconce_p))
    create_mesh_object("LH_Door_Bulkhead_Lamp", bm_sc, col, mats["win_glow"], smooth=True)
    sl_d = bpy.data.lights.new("LH_Door_Lamp_Light", 'POINT')
    sl_d.color = (1.0, 0.65, 0.28)
    sl_d.energy = 680.0
    sl_d.shadow_soft_size = 0.22
    sl = bpy.data.objects.new("LH_Door_Lamp_Light", sl_d)
    sl.location = sconce_p + Vector((0.35 * math.cos(d_az), 0.35 * math.sin(d_az), -0.15))
    link_to_collection(sl, col)

    # E. Corbeled Granite Gallery Deck (28 intricately stepped corbels + cantilevered stone platform)
    bm_gal = bmesh.new()
    bmesh.ops.create_cone(bm_gal, cap_ends=True, cap_tris=False, segments=56, radius1=3.20, radius2=3.42, depth=0.68, matrix=Matrix.Translation((0, 0, 34.05)))
    for i in range(28):
        ang = 2.0 * math.pi * i / 28
        rot = Matrix.Rotation(ang, 4, 'Z')
        bmesh.ops.create_cube(bm_gal, size=1.0, matrix=rot @ Matrix.Translation((3.52, 0, 34.38)) @ Matrix.Diagonal((0.90, 0.24, 0.48, 1.0)))
        bmesh.ops.create_cube(bm_gal, size=1.0, matrix=rot @ Matrix.Translation((3.78, 0, 34.76)) @ Matrix.Diagonal((1.18, 0.30, 0.40, 1.0)))
    bmesh.ops.create_cone(bm_gal, cap_ends=True, cap_tris=False, segments=56, radius1=4.34, radius2=4.40, depth=0.46, matrix=Matrix.Translation((0, 0, 35.15)))
    bmesh.ops.create_cone(bm_gal, cap_ends=True, cap_tris=False, segments=56, radius1=4.36, radius2=4.28, depth=0.18, matrix=Matrix.Translation((0, 0, 35.46)))
    bmesh.ops.bevel(bm_gal, geom=list(bm_gal.edges), offset=0.02, segments=1, affect='EDGES', clamp_overlap=True)
    create_mesh_object("LH_Gallery_Deck", bm_gal, col, mats["granite"], smooth=False)

    # F. Sleek Rusted Wrought-Iron Gallery Railing (realistic slender maritime ironwork!)
    bm_rail = bmesh.new()
    r_rl, z_rb, z_rt = 4.20, 35.42, 36.68
    n_p = 28
    for i in range(n_p):
        a0 = 2.0 * math.pi * i / n_p
        a1 = 2.0 * math.pi * ((i + 1) % n_p) / n_p
        p0 = Vector((r_rl * math.cos(a0), r_rl * math.sin(a0), z_rb))
        p1 = Vector((r_rl * math.cos(a1), r_rl * math.sin(a1), z_rb))
        bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=8, radius1=0.036, radius2=0.030, depth=(z_rt - z_rb), matrix=Matrix.Translation((p0.x, p0.y, 0.5*(z_rb+z_rt))))
        for zr, rad in [(z_rt, 0.032), (z_rb + 0.64, 0.022), (z_rb + 0.16, 0.022)]:
            va, vb = Vector((p0.x, p0.y, zr)), Vector((p1.x, p1.y, zr))
            diff = vb - va
            q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
            bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=6, radius1=rad, radius2=rad, depth=diff.length, matrix=Matrix.Translation(0.5*(va+vb)) @ q.to_matrix().to_4x4())
        for za, zb in [(z_rb + 0.16, z_rt - 0.04), (z_rt - 0.04, z_rb + 0.16)]:
            va, vb = Vector((p0.x, p0.y, za)), Vector((p1.x, p1.y, zb))
            diff = vb - va
            q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
            bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=6, radius1=0.016, radius2=0.016, depth=diff.length, matrix=Matrix.Translation(0.5*(va+vb)) @ q.to_matrix().to_4x4())
    # Also exterior supply davit crane & iron ladder mounted cleanly on the leeward stone bastion!
    bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=10, radius1=0.14, radius2=0.11, depth=5.6, matrix=Matrix.Translation((-4.8, 6.2, 14.8)))
    bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=10, radius1=0.10, radius2=0.08, depth=4.8, matrix=Matrix.Translation((-6.0, 7.6, 17.6)) @ Matrix.Rotation(math.radians(-42), 4, 'Y') @ Matrix.Rotation(math.radians(-38), 4, 'Z'))
    create_mesh_object("LH_Ironwork_Railing_Davit", bm_rail, col, mats["iron"], smooth=True)

    # G. Riveted Cast-Iron Watch Room Drum (Z = 35.38..37.75m)
    bm_w = bmesh.new()
    bmesh.ops.create_cone(bm_w, cap_ends=True, cap_tris=False, segments=40, radius1=2.94, radius2=2.90, depth=2.40, matrix=Matrix.Translation((0, 0, 36.58)))
    for i in range(16):
        ang = 2.0 * math.pi * i / 16
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((2.93, 0, 36.58)) @ Matrix.Diagonal((0.08, 0.10, 2.34, 1.0)))
    bmesh.ops.create_cone(bm_w, cap_ends=True, cap_tris=False, segments=40, radius1=3.08, radius2=3.04, depth=0.22, matrix=Matrix.Translation((0, 0, 37.78)))
    create_mesh_object("LH_Watch_Room_Drum", bm_w, col, mats["iron"], smooth=True)

    # H. Slender Helical Bronze Lantern Astragal Cage (Z = 37.85..41.35m)
    bm_cg = bmesh.new()
    r_ln, z_lb, z_lt = 2.84, 37.85, 41.35
    n_h = 16
    for dr in (-1.0, 1.0):
        for ih in range(n_h):
            a_st = 2.0 * math.pi * ih / n_h
            pts = [Vector((r_ln * math.cos(a_st + dr * (s/10.0) * (2*math.pi/n_h)*1.5),
                           r_ln * math.sin(a_st + dr * (s/10.0) * (2*math.pi/n_h)*1.5),
                           z_lb + (s/10.0) * (z_lt - z_lb))) for s in range(11)]
            for va, vb in zip(pts[:-1], pts[1:]):
                diff = vb - va
                q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
                bmesh.ops.create_cone(bm_cg, cap_ends=True, cap_tris=False, segments=6, radius1=0.032, radius2=0.032, depth=diff.length + 0.02, matrix=Matrix.Translation(0.5*(va+vb)) @ q.to_matrix().to_4x4())
    bmesh.ops.create_cone(bm_cg, cap_ends=True, cap_tris=False, segments=40, radius1=2.98, radius2=3.24, depth=0.34, matrix=Matrix.Translation((0, 0, 41.44)))
    create_mesh_object("LH_Lantern_Astragal_Cage", bm_cg, col, mats["iron"], smooth=True)

    # Curved Lantern Glass Cylinder (shadowless so real volumetric Spot beams pass at 100% crispness!)
    bm_lg = bmesh.new()
    bmesh.ops.create_cone(bm_lg, cap_ends=False, cap_tris=False, segments=48, radius1=r_ln - 0.04, radius2=r_ln - 0.04, depth=(z_lt - z_lb), matrix=Matrix.Translation((0, 0, 0.5*(z_lb+z_lt))))
    lglass = create_mesh_object("LH_Lantern_Glass", bm_lg, col, mats["lantern_glass"], smooth=True)
    lglass.visible_shadow = False

    # I. Oxidized Standing-Seam Copper Cupola, Vent Ball & Lightning Spire (Z = 41.58..46.2m)
    bm_dm = bmesh.new()
    d_rings, d_segs = 16, 40
    z_db, d_h, d_r = 41.58, 2.25, 2.98
    dg = []
    for ir in range(d_rings):
        t = ir / float(d_rings - 1)
        phi = t * (math.pi * 0.48)
        r = d_r * math.cos(phi)
        z = z_db + d_h * (math.sin(phi) ** 0.85)
        dg.append([bm_dm.verts.new(((r + (0.04 if (k % 4 == 0 and t < 0.9) else 0.0)) * math.cos(2*math.pi*k/d_segs),
                                    (r + (0.04 if (k % 4 == 0 and t < 0.9) else 0.0)) * math.sin(2*math.pi*k/d_segs), z))
                   for k in range(d_segs)])
    for ir in range(d_rings - 1):
        for k in range(d_segs):
            kn = (k + 1) % d_segs
            bm_dm.faces.new((dg[ir][k], dg[ir][kn], dg[ir+1][kn], dg[ir+1][k]))
    tz = z_db + d_h
    bmesh.ops.create_cone(bm_dm, cap_ends=True, cap_tris=False, segments=20, radius1=0.44, radius2=0.26, depth=0.52, matrix=Matrix.Translation((0, 0, tz + 0.16)))
    bmesh.ops.create_icosphere(bm_dm, subdivisions=3, radius=0.40, matrix=Matrix.Translation((0, 0, tz + 0.66)))
    bmesh.ops.create_cone(bm_dm, cap_ends=True, cap_tris=False, segments=10, radius1=0.055, radius2=0.010, depth=1.95, matrix=Matrix.Translation((0, 0, tz + 1.85)))
    bmesh.ops.create_cone(bm_dm, cap_ends=True, cap_tris=False, segments=8, radius1=0.022, radius2=0.022, depth=1.55, matrix=Matrix.Translation((0, 0, tz + 1.38)) @ Matrix.Rotation(math.pi*0.5, 4, 'X'))
    create_mesh_object("LH_Copper_Cupola", bm_dm, col, mats["copper"], smooth=True)

    # J. Intricate Rotating First-Order Fresnel Optic Assembly (Z = 39.6m)
    pivot = bpy.data.objects.new("LH_Fresnel_Pivot", None)
    pivot.location = (0.0, 0.0, 39.60)
    link_to_collection(pivot, col)

    bm_pd = bmesh.new()
    bmesh.ops.create_cone(bm_pd, cap_ends=True, cap_tris=False, segments=28, radius1=1.35, radius2=1.12, depth=1.60, matrix=Matrix.Translation((0, 0, -1.02)))
    for ang_d in (0, 60, 120, 180, 240, 300):
        bmesh.ops.create_cube(bm_pd, size=1.0, matrix=Matrix.Rotation(math.radians(ang_d), 4, 'Z') @ Matrix.Translation((1.24, 0, 0)) @ Matrix.Diagonal((0.09, 0.10, 2.22, 1.0)))
    ped = create_mesh_object("LH_Fresnel_Brass_Frame", bm_pd, col, mats["brass"], smooth=True)
    ped.parent = pivot

    bm_fr = bmesh.new()
    for side in (-1.0, 1.0):
        for r_ring, thick in [(0.32, 0.12), (0.58, 0.11), (0.84, 0.10), (1.08, 0.09)]:
            mr = Matrix.Translation((side * 1.15, 0, 0)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
            segs_r = 28
            va, vb, vc, vd = [], [], [], []
            for k in range(segs_r):
                th = 2.0 * math.pi * k / segs_r
                ct, st = math.cos(th), math.sin(th)
                ri, ro = max(0.05, r_ring - thick), r_ring
                va.append(bm_fr.verts.new(mr @ Vector((ri*ct, ri*st, -0.07))))
                vb.append(bm_fr.verts.new(mr @ Vector((ro*ct, ro*st, -0.04))))
                vc.append(bm_fr.verts.new(mr @ Vector((ro*ct, ro*st,  0.08))))
                vd.append(bm_fr.verts.new(mr @ Vector((ri*ct, ri*st,  0.05))))
            for k in range(segs_r):
                kn = (k + 1) % segs_r
                bm_fr.faces.new((va[k], vb[k], vb[kn], va[kn]))
                bm_fr.faces.new((vb[k], vc[k], vc[kn], vb[kn]))
                bm_fr.faces.new((vc[k], vd[k], vd[kn], vc[kn]))
                bm_fr.faces.new((vd[k], va[k], va[kn], vd[kn]))
    fr = create_mesh_object("LH_Fresnel_Prisms", bm_fr, col, mats["fresnel_glass"], smooth=True)
    fr.parent = pivot
    fr.visible_shadow = False

    bm_cr = bmesh.new()
    bmesh.ops.create_icosphere(bm_cr, subdivisions=3, radius=0.42)
    core = create_mesh_object("LH_Lamp_Core", bm_cr, col, mats["lamp_core"], smooth=True)
    core.parent = pivot
    core.visible_shadow = False

    return pivot


# ---------------------------------------------------------------------------
# 3. True Perspective Overcast Atlantic Storm Sky + Real Volumetric Mist Box
# ---------------------------------------------------------------------------
def build_real_storm_sky_and_mist(col_atmo):
    """Build realistic desaturated North Atlantic overcast thunderclouds using
    TRUE 3D PERSPECTIVE PLANE PROJECTION (X/(Z+0.09), Y/(Z+0.09)) — ZERO swirly marble!
    Plus a clean HOMOGENEOUS mist volume box for 100% REAL ray-traced volumetric lighthouse beams!"""
    scene = bpy.context.scene
    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("Storm_Night_World")
    world.name = "Storm_Night_World"
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # TRUE PERSPECTIVE CLOUD PLANE PROJECTION:
    # u = X / max(Z + 0.085, 0.03), v = Y / max(Z + 0.085, 0.03)
    # Clouds stretch naturally across an infinite overhead ceiling and compress realistically toward the horizon!
    z_add = nt.nodes.new("ShaderNodeMath"); z_add.operation = 'ADD'
    z_add.inputs[1].default_value = 0.095
    nt.links.new(sep.outputs["Z"], z_add.inputs[0])

    z_denom = nt.nodes.new("ShaderNodeMath"); z_denom.operation = 'MAXIMUM'
    z_denom.inputs[1].default_value = 0.045
    nt.links.new(z_add.outputs["Value"], z_denom.inputs[0])

    u_proj = nt.nodes.new("ShaderNodeMath"); u_proj.operation = 'DIVIDE'
    nt.links.new(sep.outputs["X"], u_proj.inputs[0])
    nt.links.new(z_denom.outputs["Value"], u_proj.inputs[1])

    v_proj = nt.nodes.new("ShaderNodeMath"); v_proj.operation = 'DIVIDE'
    nt.links.new(sep.outputs["Y"], v_proj.inputs[0])
    nt.links.new(z_denom.outputs["Value"], v_proj.inputs[1])

    # Subtle animated cloud wind drift (keyframed later!)
    val_drift = nt.nodes.new("ShaderNodeValue")
    val_drift.name = "Sky_Cloud_Drift"
    val_drift.outputs[0].default_value = 0.0

    v_drift = nt.nodes.new("ShaderNodeMath"); v_drift.operation = 'ADD'
    nt.links.new(v_proj.outputs["Value"], v_drift.inputs[0])
    nt.links.new(val_drift.outputs["Value"], v_drift.inputs[1])

    comb_uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u_proj.outputs["Value"], comb_uv.inputs["X"])
    nt.links.new(v_drift.outputs["Value"], comb_uv.inputs["Y"])

    # Layer 1: Broad heavy overcast stratocumulus storm deck (ZERO Distortion -> realistic fluffy clouds!)
    n_deck = nt.nodes.new("ShaderNodeTexNoise")
    n_deck.noise_type = 'FBM'
    n_deck.inputs["Scale"].default_value = 0.42
    n_deck.inputs["Detail"].default_value = 10.0
    n_deck.inputs["Roughness"].default_value = 0.58
    n_deck.inputs["Distortion"].default_value = 0.0   # CRITICAL: ZERO marble swirls!
    nt.links.new(comb_uv.outputs["Vector"], n_deck.inputs["Vector"])

    # Layer 2: Finer tattered low dark scud clouds drifting faster
    m_scud = nt.nodes.new("ShaderNodeMapping")
    m_scud.inputs["Scale"].default_value = (1.15, 0.85, 1.0)
    nt.links.new(comb_uv.outputs["Vector"], m_scud.inputs["Vector"])
    n_scud = nt.nodes.new("ShaderNodeTexNoise")
    n_scud.noise_type = 'FBM'
    n_scud.inputs["Scale"].default_value = 1.05
    n_scud.inputs["Detail"].default_value = 8.0
    n_scud.inputs["Roughness"].default_value = 0.62
    n_scud.inputs["Distortion"].default_value = 0.0
    nt.links.new(m_scud.outputs["Vector"], n_scud.inputs["Vector"])

    # Combine heavy cloud layers
    mix_cl = nt.nodes.new("ShaderNodeMix")
    mix_cl.data_type = 'FLOAT'
    mix_cl.inputs["Factor"].default_value = 0.38
    nt.links.new(n_deck.outputs["Fac"], mix_cl.inputs[2])
    nt.links.new(n_scud.outputs["Fac"], mix_cl.inputs[3])

    # REALISTIC DESATURATED NIGHT-STORM OVERCAST PALETTE (cold dark charcoal -> moody steel-grey cloud breaks!)
    ramp_sky = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sky.color_ramp.elements[0].position = 0.25
    ramp_sky.color_ramp.elements[0].color = (0.004, 0.006, 0.009, 1.0)  # deep thunderhead charcoal-black
    e_m = ramp_sky.color_ramp.elements.new(0.55)
    e_m.color = (0.016, 0.022, 0.030, 1.0)                              # moody Atlantic slate-grey
    ramp_sky.color_ramp.elements[-1].position = 0.86
    ramp_sky.color_ramp.elements[-1].color = (0.044, 0.056, 0.072, 1.0) # pale moonlight-filtered storm breaks
    nt.links.new(mix_cl.outputs[0], ramp_sky.inputs["Fac"])

    # Soft misty atmospheric horizon fade (blends distant ocean seamlessly into rainy storm haze!)
    map_hor = nt.nodes.new("ShaderNodeMapRange")
    map_hor.clamp = True
    map_hor.interpolation_type = 'SMOOTHSTEP'
    map_hor.inputs["From Min"].default_value = -0.01
    map_hor.inputs["From Max"].default_value = 0.22
    map_hor.inputs["To Min"].default_value = 0.88
    map_hor.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], map_hor.inputs["Value"])

    mix_hor = nt.nodes.new("ShaderNodeMix")
    mix_hor.data_type = 'RGBA'
    mix_hor.inputs[7].default_value = (0.026, 0.034, 0.044, 1.0)  # cold rainy horizon haze
    nt.links.new(map_hor.outputs["Result"], mix_hor.inputs["Factor"])
    nt.links.new(ramp_sky.outputs["Color"], mix_hor.inputs[6])

    # REAL INTRA-CLOUD SHEET LIGHTNING GLOW (illuminates real thick cloud bellies along -Y storm horizon!)
    val_flash = nt.nodes.new("ShaderNodeValue")
    val_flash.name = "World_Lightning_Flash"
    val_flash.outputs[0].default_value = 0.0

    # Directional storm center mask (concentrated inside thunderheads along -Y, Z > 0.04!)
    map_y = nt.nodes.new("ShaderNodeMapRange")
    map_y.clamp = True
    map_y.inputs["From Min"].default_value = 0.1
    map_y.inputs["From Max"].default_value = -0.95
    nt.links.new(sep.outputs["Y"], map_y.inputs["Value"])

    map_z_lo = nt.nodes.new("ShaderNodeMapRange")
    map_z_lo.clamp = True
    map_z_lo.inputs["From Min"].default_value = 0.01
    map_z_lo.inputs["From Max"].default_value = 0.28
    nt.links.new(sep.outputs["Z"], map_z_lo.inputs["Value"])

    # Soft cloud-belly transmittance during sheet lightning (thin cloud gaps glow bright silver-blue!)
    ramp_sheet = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sheet.color_ramp.elements[0].position = 0.36
    ramp_sheet.color_ramp.elements[0].color = (0.04, 0.05, 0.07, 1.0)
    ramp_sheet.color_ramp.elements[1].position = 0.78
    ramp_sheet.color_ramp.elements[1].color = (0.62, 0.72, 0.86, 1.0)  # desaturated silver-blue electric glow!
    nt.links.new(mix_cl.outputs[0], ramp_sheet.inputs["Fac"])

    m_dir = nt.nodes.new("ShaderNodeMath"); m_dir.operation = 'MULTIPLY'
    nt.links.new(map_y.outputs["Result"], m_dir.inputs[0])
    nt.links.new(map_z_lo.outputs["Result"], m_dir.inputs[1])

    m_fl = nt.nodes.new("ShaderNodeMath"); m_fl.operation = 'MULTIPLY'
    nt.links.new(val_flash.outputs["Value"], m_fl.inputs[0])
    nt.links.new(m_dir.outputs["Value"], m_fl.inputs[1])

    mix_fl = nt.nodes.new("ShaderNodeMix")
    mix_fl.data_type = 'RGBA'
    mix_fl.blend_type = 'ADD'
    nt.links.new(m_fl.outputs["Value"], mix_fl.inputs["Factor"])
    nt.links.new(mix_hor.outputs[2], mix_fl.inputs[6])
    nt.links.new(ramp_sheet.outputs["Color"], mix_fl.inputs[7])
    nt.links.new(mix_fl.outputs[2], bg.inputs["Color"])

    # Controlled atmospheric sky strength
    m_str = nt.nodes.new("ShaderNodeMath"); m_str.operation = 'MULTIPLY_ADD'
    m_str.inputs[1].default_value = 1.25
    m_str.inputs[2].default_value = 0.78
    nt.links.new(val_flash.outputs["Value"], m_str.inputs[0])
    nt.links.new(m_str.outputs["Value"], bg.inputs["Strength"])

    # Compact HOMOGENEOUS Atmospheric Mist Volume for 100% REAL volumetric lighthouse spotlight beams!
    # Constant density = 1-step analytic equiangular sampling in Cycles (fast & noise-free!)
    mat_mist = bpy.data.materials.new("Mat_Real_Storm_Mist")
    nt_m = mat_mist.node_tree; nt_m.nodes.clear()
    out_m = nt_m.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt_m.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.68, 0.74, 0.80, 1.0)  # realistic desaturated misty air
    pvol.inputs["Density"].default_value = 0.00145               # crisp dramatic lighthouse shafts!
    pvol.inputs["Anisotropy"].default_value = 0.78               # authentic Mie rain/mist forward scatter!
    nt_m.links.new(pvol.outputs["Volume"], out_m.inputs["Volume"])

    bm_m = bmesh.new()
    bmesh.ops.create_cube(
        bm_m, size=1.0,
        matrix=Matrix.Translation((0.0, -30.0, 48.0)) @ Matrix.Diagonal((420.0, 480.0, 112.0, 1.0))
    )
    mist_obj = create_mesh_object("Storm_Mist_Volume", bm_m, col_atmo, mat_mist, smooth=False)
    mist_obj.display_type = 'WIRE'
    return mist_obj


def configure_photoreal_cycles():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')

    scene.render.fps = config.FPS
    scene.frame_start = config.FRAME_START
    scene.frame_end = config.FRAME_END
    scene.frame_current = 1

    scene.render.resolution_x = config.RES_X
    scene.render.resolution_y = config.RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15

    # Authentic cinema AgX Medium High Contrast (clean desaturated shadows & natural highlight rolloff!)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.10
    scene.view_settings.gamma = 1.0

    # Cycles Metal GPU settings
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.032
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = 'ACCURATE'
    scene.render.use_persistent_data = True
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = 'GPU'

    # Clean light paths + fast single-scatter volumetrics (for real lighthouse beam + Mantaflow mist!)
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 1.5
    scene.cycles.volume_max_steps = 64
    scene.cycles.sample_clamp_direct = 16.0
    scene.cycles.sample_clamp_indirect = 6.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    # Enable REAL Cycles Shutter Motion Blur for genuine cinema rain & crashing spray!
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45


def main():
    configure_photoreal_cycles()

    col_isl = get_or_create_collection("01_Rocky_Island")
    col_lh = get_or_create_collection("02_Lighthouse_Hero")
    col_atmo = get_or_create_collection("03_Storm_Atmosphere")

    mats = build_real_materials()
    build_craggy_basalt_island(col_isl, mats)
    build_monolithic_lighthouse(col_lh, mats)
    build_real_storm_sky_and_mist(col_atmo)

    out_path = os.path.join(config.CHECKPOINTS_DIR, "v2_01_environment.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SUCCESS: Saved V2 Photoreal Environment ->", out_path)


if __name__ == "__main__":
    main()
