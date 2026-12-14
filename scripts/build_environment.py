"""Build high-detail weathered stone lighthouse, basalt island, keeper's cottage, and storm atmosphere."""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_or_create_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_smooth(obj, auto_angle_deg=None):
    mesh = obj.data
    if not isinstance(mesh, bpy.types.Mesh):
        return
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()


def create_mesh_object(name, bm, col, material=None, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)
    if material is not None:
        obj.data.materials.append(material)
    if smooth:
        set_smooth(obj)
    return obj


# ---------------------------------------------------------------------------
# PBR Procedural Materials
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    # 1. Wet Basalt Island Rock (dark volcanic cliff, tide foam, glistening coat)
    mat_rock = bpy.data.materials.new("Mat_Wet_Basalt_Rock")
    nt = mat_rock.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geom.outputs["Position"], sep_xyz.inputs["Vector"])

    # Stratified basalt noise
    mapping_strat = nt.nodes.new("ShaderNodeMapping")
    mapping_strat.inputs["Scale"].default_value = (0.14, 0.14, 0.55)
    nt.links.new(tex_coord.outputs["Object"], mapping_strat.inputs["Vector"])

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.noise_type = 'MULTIFRACTAL'
    noise_macro.inputs["Scale"].default_value = 1.6
    noise_macro.inputs["Detail"].default_value = 10.0
    noise_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(mapping_strat.outputs["Vector"], noise_macro.inputs["Vector"])

    vor_cracks = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_cracks.feature = 'DISTANCE_TO_EDGE'
    vor_cracks.inputs["Scale"].default_value = 0.55
    nt.links.new(tex_coord.outputs["Object"], vor_cracks.inputs["Vector"])

    noise_micro = nt.nodes.new("ShaderNodeTexNoise")
    noise_micro.inputs["Scale"].default_value = 4.5
    noise_micro.inputs["Detail"].default_value = 8.0
    noise_micro.inputs["Roughness"].default_value = 0.7
    nt.links.new(tex_coord.outputs["Object"], noise_micro.inputs["Vector"])

    # Rock color ramp: deep wet slate-charcoal with subtle mossy-brown veins
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.15
    ramp_col.color_ramp.elements[0].color = (0.015, 0.018, 0.022, 1.0)
    e1 = ramp_col.color_ramp.elements.new(0.55)
    e1.color = (0.042, 0.046, 0.050, 1.0)
    ramp_col.color_ramp.elements[-1].position = 0.88
    ramp_col.color_ramp.elements[-1].color = (0.085, 0.082, 0.072, 1.0)
    nt.links.new(noise_macro.outputs["Fac"], ramp_col.inputs["Fac"])

    # Subtle wet darkening near sea level (Z < 14m)
    map_wet = nt.nodes.new("ShaderNodeMapRange")
    map_wet.inputs["From Min"].default_value = 2.0
    map_wet.inputs["From Max"].default_value = 16.0
    map_wet.inputs["To Min"].default_value = 0.45
    map_wet.inputs["To Max"].default_value = 1.0
    map_wet.clamp = True
    nt.links.new(sep_xyz.outputs["Z"], map_wet.inputs["Value"])

    mix_wet_col = nt.nodes.new("ShaderNodeMix")
    mix_wet_col.data_type = 'RGBA'
    mix_wet_col.blend_type = 'MULTIPLY'
    mix_wet_col.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp_col.outputs["Color"], mix_wet_col.inputs[6])
    nt.links.new(map_wet.outputs["Result"], mix_wet_col.inputs[7])

    # Subtle white sea-salt / foam film right at tide line (Z < 5m on upward normals)
    sep_norm = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])
    map_foam_z = nt.nodes.new("ShaderNodeMapRange")
    map_foam_z.inputs["From Min"].default_value = 6.5
    map_foam_z.inputs["From Max"].default_value = 1.0
    map_foam_z.clamp = True
    nt.links.new(sep_xyz.outputs["Z"], map_foam_z.inputs["Value"])

    mult_foam = nt.nodes.new("ShaderNodeMath")
    mult_foam.operation = 'MULTIPLY'
    nt.links.new(map_foam_z.outputs["Result"], mult_foam.inputs[0])
    nt.links.new(noise_micro.outputs["Fac"], mult_foam.inputs[1])

    ramp_foam = nt.nodes.new("ShaderNodeValToRGB")
    ramp_foam.color_ramp.elements[0].position = 0.45
    ramp_foam.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_foam.color_ramp.elements[1].position = 0.72
    ramp_foam.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1.0)
    nt.links.new(mult_foam.outputs["Value"], ramp_foam.inputs["Fac"])

    mix_final_col = nt.nodes.new("ShaderNodeMix")
    mix_final_col.data_type = 'RGBA'
    mix_final_col.inputs[7].default_value = (0.68, 0.74, 0.78, 1.0)
    nt.links.new(ramp_foam.outputs["Color"], mix_final_col.inputs["Factor"])
    nt.links.new(mix_wet_col.outputs[2], mix_final_col.inputs[6])
    nt.links.new(mix_final_col.outputs[2], bsdf.inputs["Base Color"])

    # Wet glossy roughness
    map_rough = nt.nodes.new("ShaderNodeMapRange")
    map_rough.inputs["From Min"].default_value = 0.0
    map_rough.inputs["From Max"].default_value = 1.0
    map_rough.inputs["To Min"].default_value = 0.12
    map_rough.inputs["To Max"].default_value = 0.36
    nt.links.new(noise_micro.outputs["Fac"], map_rough.inputs["Value"])
    nt.links.new(map_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    bsdf.inputs["Coat Weight"].default_value = 0.92
    bsdf.inputs["Coat Roughness"].default_value = 0.055
    bsdf.inputs["Coat IOR"].default_value = 1.333

    # Multi-scale bump (cracks + macro + micro)
    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.65
    bump1.inputs["Distance"].default_value = 0.35
    nt.links.new(vor_cracks.outputs["Distance"], bump1.inputs["Height"])

    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.45
    bump2.inputs["Distance"].default_value = 0.15
    nt.links.new(noise_macro.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])

    bump3 = nt.nodes.new("ShaderNodeBump")
    bump3.inputs["Strength"].default_value = 0.25
    bump3.inputs["Distance"].default_value = 0.04
    nt.links.new(noise_micro.outputs["Fac"], bump3.inputs["Height"])
    nt.links.new(bump2.outputs["Normal"], bump3.inputs["Normal"])
    nt.links.new(bump3.outputs["Normal"], bsdf.inputs["Normal"])
    mats["rock"] = mat_rock

    # 2. Weathered Wet Granite Lighthouse Masonry (with vertical rain streaks, cracks, salt crust)
    mat_stone = bpy.data.materials.new("Mat_Lighthouse_Granite")
    nt = mat_stone.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Stone grain & mottled granite variation
    n_stone = nt.nodes.new("ShaderNodeTexNoise")
    n_stone.noise_type = 'MULTIFRACTAL'
    n_stone.inputs["Scale"].default_value = 1.8
    n_stone.inputs["Detail"].default_value = 10.0
    n_stone.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_stone.inputs["Vector"])

    # Vertical rain runoff / rust & algae staining streaks
    map_streak = nt.nodes.new("ShaderNodeMapping")
    map_streak.inputs["Scale"].default_value = (1.6, 1.6, 0.18)
    nt.links.new(tc.outputs["Object"], map_streak.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 1.2
    n_streak.inputs["Detail"].default_value = 7.0
    n_streak.inputs["Roughness"].default_value = 0.58
    nt.links.new(map_streak.outputs["Vector"], n_streak.inputs["Vector"])

    # Fine cracks via Voronoi distance to edge
    v_crack = nt.nodes.new("ShaderNodeTexVoronoi")
    v_crack.feature = 'DISTANCE_TO_EDGE'
    v_crack.inputs["Scale"].default_value = 1.15
    nt.links.new(tc.outputs["Object"], v_crack.inputs["Vector"])

    ramp_crack = nt.nodes.new("ShaderNodeValToRGB")
    ramp_crack.color_ramp.elements[0].position = 0.0
    ramp_crack.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_crack.color_ramp.elements[1].position = 0.045
    ramp_crack.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(v_crack.outputs["Distance"], ramp_crack.inputs["Fac"])

    # Classic weathered Atlantic granite: warm buff-grey ashlar darkened by sea spray & streaks
    ramp_granite = nt.nodes.new("ShaderNodeValToRGB")
    ramp_granite.color_ramp.elements[0].position = 0.18
    ramp_granite.color_ramp.elements[0].color = (0.095, 0.098, 0.102, 1.0)
    e_mid = ramp_granite.color_ramp.elements.new(0.55)
    e_mid.color = (0.215, 0.212, 0.200, 1.0)
    ramp_granite.color_ramp.elements[-1].position = 0.88
    ramp_granite.color_ramp.elements[-1].color = (0.34, 0.325, 0.295, 1.0)
    nt.links.new(n_stone.outputs["Fac"], ramp_granite.inputs["Fac"])

    # Subtle weathered heritage crimson-rust band around upper mid-tower (Z = 22..28.5m) peeling/faded
    map_band_lo = nt.nodes.new("ShaderNodeMapRange")
    map_band_lo.inputs["From Min"].default_value = 21.8
    map_band_lo.inputs["From Max"].default_value = 22.4
    map_band_lo.clamp = True
    nt.links.new(sep_p.outputs["Z"], map_band_lo.inputs["Value"])

    map_band_hi = nt.nodes.new("ShaderNodeMapRange")
    map_band_hi.inputs["From Min"].default_value = 28.0
    map_band_hi.inputs["From Max"].default_value = 28.6
    map_band_hi.inputs["To Min"].default_value = 1.0
    map_band_hi.inputs["To Max"].default_value = 0.0
    map_band_hi.clamp = True
    nt.links.new(sep_p.outputs["Z"], map_band_hi.inputs["Value"])

    mult_band = nt.nodes.new("ShaderNodeMath")
    mult_band.operation = 'MULTIPLY'
    nt.links.new(map_band_lo.outputs["Result"], mult_band.inputs[0])
    nt.links.new(map_band_hi.outputs["Result"], mult_band.inputs[1])

    # Weathering mask so the faded maritime red band looks genuinely century-old & chipped
    mult_band_wear = nt.nodes.new("ShaderNodeMath")
    mult_band_wear.operation = 'MULTIPLY'
    nt.links.new(mult_band.outputs["Value"], mult_band_wear.inputs[0])
    nt.links.new(n_streak.outputs["Fac"], mult_band_wear.inputs[1])

    ramp_band = nt.nodes.new("ShaderNodeValToRGB")
    ramp_band.color_ramp.elements[0].position = 0.22
    ramp_band.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_band.color_ramp.elements[1].position = 0.58
    ramp_band.color_ramp.elements[1].color = (0.68, 0.68, 0.68, 1.0)
    nt.links.new(mult_band_wear.outputs["Value"], ramp_band.inputs["Fac"])

    mix_band = nt.nodes.new("ShaderNodeMix")
    mix_band.data_type = 'RGBA'
    mix_band.inputs[7].default_value = (0.28, 0.068, 0.048, 1.0)  # muted weathered maritime iron-oxide red
    nt.links.new(ramp_band.outputs["Color"], mix_band.inputs["Factor"])
    nt.links.new(ramp_granite.outputs["Color"], mix_band.inputs[6])

    # Darken lower wave-drenched plinth & vertical rain streaks
    map_base_wet = nt.nodes.new("ShaderNodeMapRange")
    map_base_wet.inputs["From Min"].default_value = 11.0
    map_base_wet.inputs["From Max"].default_value = 22.0
    map_base_wet.inputs["To Min"].default_value = 0.48
    map_base_wet.inputs["To Max"].default_value = 0.95
    map_base_wet.clamp = True
    nt.links.new(sep_p.outputs["Z"], map_base_wet.inputs["Value"])

    mix_streak_dark = nt.nodes.new("ShaderNodeMix")
    mix_streak_dark.data_type = 'RGBA'
    mix_streak_dark.blend_type = 'MULTIPLY'
    mix_streak_dark.inputs["Factor"].default_value = 0.65
    nt.links.new(mix_band.outputs[2], mix_streak_dark.inputs[6])
    nt.links.new(n_streak.outputs["Fac"], mix_streak_dark.inputs[7])

    mix_base_dark = nt.nodes.new("ShaderNodeMix")
    mix_base_dark.data_type = 'RGBA'
    mix_base_dark.blend_type = 'MULTIPLY'
    mix_base_dark.inputs["Factor"].default_value = 0.85
    nt.links.new(mix_streak_dark.outputs[2], mix_base_dark.inputs[6])
    nt.links.new(map_base_wet.outputs["Result"], mix_base_dark.inputs[7])

    # Darken fine cracks
    mix_crack_col = nt.nodes.new("ShaderNodeMix")
    mix_crack_col.data_type = 'RGBA'
    mix_crack_col.blend_type = 'MULTIPLY'
    mix_crack_col.inputs["Factor"].default_value = 0.75
    nt.links.new(mix_base_dark.outputs[2], mix_crack_col.inputs[6])
    nt.links.new(ramp_crack.outputs["Color"], mix_crack_col.inputs[7])

    nt.links.new(mix_crack_col.outputs[2], bsdf.inputs["Base Color"])

    # Rain-slicked stone roughness + wet clearcoat
    map_st_rough = nt.nodes.new("ShaderNodeMapRange")
    map_st_rough.inputs["From Min"].default_value = 0.0
    map_st_rough.inputs["From Max"].default_value = 1.0
    map_st_rough.inputs["To Min"].default_value = 0.22
    map_st_rough.inputs["To Max"].default_value = 0.56
    nt.links.new(n_streak.outputs["Fac"], map_st_rough.inputs["Value"])
    nt.links.new(map_st_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Coat Weight"].default_value = 0.82
    bsdf.inputs["Coat Roughness"].default_value = 0.075
    bsdf.inputs["Coat IOR"].default_value = 1.333

    # Multi-scale stone + crack bump
    b_crk = nt.nodes.new("ShaderNodeBump")
    b_crk.inputs["Strength"].default_value = 0.55
    b_crk.inputs["Distance"].default_value = 0.04
    nt.links.new(ramp_crack.outputs["Color"], b_crk.inputs["Height"])

    b_stn = nt.nodes.new("ShaderNodeBump")
    b_stn.inputs["Strength"].default_value = 0.35
    b_stn.inputs["Distance"].default_value = 0.05
    nt.links.new(n_stone.outputs["Fac"], b_stn.inputs["Height"])
    nt.links.new(b_crk.outputs["Normal"], b_stn.inputs["Normal"])
    nt.links.new(b_stn.outputs["Normal"], bsdf.inputs["Normal"])
    mats["granite"] = mat_stone

    # 3. Dark Granite Trim / Corbels / Stairs / Cottage Roof Slate
    mat_slate = mat_stone.copy()
    mat_slate.name = "Mat_Dark_Wet_Slate"
    nt_s = mat_slate.node_tree
    # Override base color to darker blue-grey slate
    bsdf_s = [n for n in nt_s.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    for lnk in list(bsdf_s.inputs["Base Color"].links):
        nt_s.links.remove(lnk)
    bsdf_s.inputs["Base Color"].default_value = (0.055, 0.062, 0.072, 1.0)
    bsdf_s.inputs["Roughness"].default_value = 0.26
    bsdf_s.inputs["Coat Weight"].default_value = 0.90
    bsdf_s.inputs["Coat Roughness"].default_value = 0.05
    mats["slate"] = mat_slate

    # 4. Rusted Wrought Iron (railings, watch room drum, davit, hinges)
    mat_iron = bpy.data.materials.new("Mat_Rusted_Iron")
    nt = mat_iron.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_rust = nt.nodes.new("ShaderNodeTexNoise")
    n_rust.inputs["Scale"].default_value = 3.8
    n_rust.inputs["Detail"].default_value = 9.0
    n_rust.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_rust.inputs["Vector"])

    ramp_rust = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rust.color_ramp.elements[0].position = 0.35
    ramp_rust.color_ramp.elements[0].color = (0.032, 0.038, 0.042, 1.0)  # dark wet cast iron
    e_r1 = ramp_rust.color_ramp.elements.new(0.58)
    e_r1.color = (0.14, 0.052, 0.022, 1.0)  # deep oxidized rust
    ramp_rust.color_ramp.elements[-1].position = 0.78
    ramp_rust.color_ramp.elements[-1].color = (0.28, 0.095, 0.030, 1.0)  # bright orange rust
    nt.links.new(n_rust.outputs["Fac"], ramp_rust.inputs["Fac"])
    nt.links.new(ramp_rust.outputs["Color"], bsdf.inputs["Base Color"])

    ramp_met = nt.nodes.new("ShaderNodeValToRGB")
    ramp_met.color_ramp.elements[0].position = 0.42
    ramp_met.color_ramp.elements[0].color = (0.85, 0.85, 0.85, 1.0)
    ramp_met.color_ramp.elements[1].position = 0.65
    ramp_met.color_ramp.elements[1].color = (0.15, 0.15, 0.15, 1.0)
    nt.links.new(n_rust.outputs["Fac"], ramp_met.inputs["Fac"])
    nt.links.new(ramp_met.outputs["Color"], bsdf.inputs["Metallic"])

    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    b_ir = nt.nodes.new("ShaderNodeBump")
    b_ir.inputs["Strength"].default_value = 0.28
    b_ir.inputs["Distance"].default_value = 0.02
    nt.links.new(n_rust.outputs["Fac"], b_ir.inputs["Height"])
    nt.links.new(b_ir.outputs["Normal"], bsdf.inputs["Normal"])
    mats["iron"] = mat_iron

    # 5. Patinated Verdigris Copper Dome
    mat_copper = bpy.data.materials.new("Mat_Copper_Verdigris")
    nt = mat_copper.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_pat = nt.nodes.new("ShaderNodeTexNoise")
    n_pat.inputs["Scale"].default_value = 2.6
    n_pat.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_pat.inputs["Vector"])

    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.elements[0].position = 0.25
    ramp_c.color_ramp.elements[0].color = (0.045, 0.095, 0.088, 1.0)  # deep wet verdigris
    e_c1 = ramp_c.color_ramp.elements.new(0.62)
    e_c1.color = (0.095, 0.195, 0.165, 1.0)  # bright patina
    ramp_c.color_ramp.elements[-1].position = 0.84
    ramp_c.color_ramp.elements[-1].color = (0.18, 0.11, 0.065, 1.0)  # exposed bronze
    nt.links.new(n_pat.outputs["Fac"], ramp_c.inputs["Fac"])
    nt.links.new(ramp_c.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    mats["copper"] = mat_copper

    # 6. Lantern Room Glass (architectural thin wet glass that lets spotlight shadow rays through cleanly!)
    mat_glass = bpy.data.materials.new("Mat_Lantern_Glass")
    nt = mat_glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.92, 0.96, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.06

    fresnel = nt.nodes.new("ShaderNodeLayerWeight")
    fresnel.inputs["Blend"].default_value = 0.22

    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fresnel.outputs["Fresnel"], mix_vis.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_vis.inputs[2])

    # Shadow / diffuse / volume rays pass straight through glass with zero noise!
    math_bypass = nt.nodes.new("ShaderNodeMath")
    math_bypass.operation = 'MAXIMUM'
    nt.links.new(lp.outputs["Is Shadow Ray"], math_bypass.inputs[0])
    nt.links.new(lp.outputs["Is Diffuse Ray"], math_bypass.inputs[1])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_bypass.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])
    mats["lantern_glass"] = mat_glass

    # 7. Blazing Fresnel Bulb / Optic Core (warm golden lighthouse lamp)
    mat_lamp = bpy.data.materials.new("Mat_Fresnel_Lamp_Core")
    nt = mat_lamp.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.76, 0.36, 1.0)
    em.inputs["Strength"].default_value = 420.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mats["lamp_core"] = mat_lamp

    # 8. Fresnel Prism Glass (glowing warm refracted glass rings)
    mat_fresnel = bpy.data.materials.new("Mat_Fresnel_Prism")
    nt = mat_fresnel.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.90, 0.68, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Transmission Weight"].default_value = 0.85
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.74, 0.32, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 32.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["fresnel_glass"] = mat_fresnel

    # 9. Warm Amber Interior Window Glow
    mat_win_glow = bpy.data.materials.new("Mat_Window_Warm_Glow")
    nt = mat_win_glow.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.56, 0.16, 1.0)
    em.inputs["Strength"].default_value = 26.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mats["win_glow"] = mat_win_glow

    # 10. Dark Unlit Window Glass
    mat_win_dark = bpy.data.materials.new("Mat_Window_Dark_Glass")
    nt = mat_win_dark.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.022, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 1.0
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["win_dark"] = mat_win_dark

    # 11. Polished / Tarnished Brass (Fresnel carriage, bell, door lantern)
    mat_brass = bpy.data.materials.new("Mat_Tarnished_Brass")
    nt = mat_brass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.55, 0.38, 0.14, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.28
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["brass"] = mat_brass

    # 12. Heavy Wet Oak Door
    mat_wood = bpy.data.materials.new("Mat_Wet_Storm_Oak")
    nt = mat_wood.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.065, 0.038, 0.022, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["wood"] = mat_wood

    return mats


# ---------------------------------------------------------------------------
# 1. Rocky Basalt Sea-Stack Island
# ---------------------------------------------------------------------------
def build_rocky_island(col, mats):
    """Build dramatic jagged volcanic basalt island with flat plateau at Z=10m for lighthouse."""
    bm = bmesh.new()
    # High-resolution radial + stratified mesh from sea bed Z=-24m up to plateau Z=10.5m
    rings_r = 44
    segs = 72
    max_r = 34.0

    # Create polar grid top + sides extending deep below sea floor
    verts_grid = []
    # Center vertex at plateau
    center_v = bm.verts.new((0.0, 0.0, 10.2))

    for ir in range(1, rings_r + 1):
        u = ir / float(rings_r)
        ring = []
        for iseg in range(segs):
            ang = 2.0 * math.pi * iseg / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)

            # Irregular rocky footprint: elongated slightly along Y (waveward spine & leeward ridge)
            # and jagged promontories
            lobe = (
                1.0
                + 0.24 * math.sin(2.0 * ang + 0.4)
                + 0.16 * math.cos(3.0 * ang - 0.8)
                + 0.11 * math.sin(5.0 * ang + 1.1)
                + 0.08 * math.cos(7.0 * ang)
            )
            # Slightly narrower on waveward -Y promontory so waves slam dramatically,
            # elongated slightly on leeward +Y for keeper's cottage & stone stairway
            y_bias = 1.18 if sa > 0 else 0.92
            r_eff = max_r * (u ** 1.15) * lobe * (0.9 + 0.1 * y_bias)
            x = r_eff * ca
            y = r_eff * sa

            # Base elevation profile:
            # Flat-ish strong plateau inside r < 7.5m (for lighthouse & cottage pad)
            # Steep terraced basalt cliffs dropping sharply from Z=10m down to Z=-22m
            dist_from_tower = math.hypot(x, y)
            dist_from_cottage = math.hypot(x, y - 7.5)

            if dist_from_tower < 6.4:
                z_base = 10.15
            elif dist_from_cottage < 5.2 and y > 2.0:
                z_base = 9.8
            else:
                # Smooth cliff drop-off with coastal ledges
                t_cliff = min(1.0, max(0.0, (u - 0.19) / 0.81))
                # Steep dramatic drop with mid-shelf terraces
                z_base = 10.2 - 33.0 * (t_cliff ** 1.45)

            # Add realistic jagged fractured basalt strata & crags outside the foundation pad
            pad_mask = min(1.0, max(0.0, (dist_from_tower - 5.8) / 4.2))
            cot_mask = min(1.0, max(0.0, (dist_from_cottage - 4.4) / 3.5))
            disp_mask = pad_mask * cot_mask

            if disp_mask > 0.001:
                p_macro = Vector((x * 0.085 + 3.1, y * 0.085 - 1.7, z_base * 0.11))
                n1 = noise.noise(p_macro)
                n2 = noise.turbulence_vector(Vector((x * 0.17, y * 0.17, z_base * 0.22)), 4, True)
                # Sharp basalt ridges (ridged multifractal)
                ridge = 1.0 - abs(noise.noise(Vector((x * 0.13 + 7.2, y * 0.13 + 2.4, 1.5))))
                ridge_sharp = (ridge ** 2.4) * 4.2 - 1.4

                # Stratified horizontal rock steps
                step_z = math.sin(z_base * 0.95 + n1 * 2.2) * 0.65

                z_disp = (n1 * 3.8 + ridge_sharp + step_z + n2.z * 1.4) * disp_mask
                x_disp = n2.x * 1.35 * disp_mask
                y_disp = n2.y * 1.35 * disp_mask

                # Add a dramatic wave-breaking jagged prow crag at front (-Y) around Y=-16m
                prow_d = math.hypot(x * 0.9, y + 15.5)
                if prow_d < 8.5:
                    z_disp += (1.0 - prow_d / 8.5) ** 1.6 * 4.8 * disp_mask

                x += x_disp
                y += y_disp
                z_base += z_disp

            # Lock outer rim deep under seabed
            if ir == rings_r:
                z_base = min(z_base, -24.0)

            ring.append(bm.verts.new((x, y, z_base)))
        verts_grid.append(ring)

    # Cap center fan
    for iseg in range(segs):
        bm.faces.new((center_v, verts_grid[0][iseg], verts_grid[0][(iseg + 1) % segs]))

    # Connect rings
    for ir in range(rings_r - 1):
        r0 = verts_grid[ir]
        r1 = verts_grid[ir + 1]
        for iseg in range(segs):
            jn = (iseg + 1) % segs
            bm.faces.new((r0[iseg], r1[iseg], r1[jn], r0[jn]))

    island_obj = create_mesh_object("Basalt_Island_Hero", bm, col, mats["rock"], smooth=True)
    # Add light Subdivision + Displace feel via sharp rock edges (autosmooth / weighted normals)
    mod_sub = island_obj.modifiers.new("Subsurf_Detail", 'SUBSURF')
    mod_sub.levels = 1
    mod_sub.render_levels = 1

    # Scatter 22 jagged offshore sea-stack boulders & rock teeth around the island
    rng = random.Random(42)
    boulder_specs = [
        # (x, y, z, sx, sy, sz) — dramatic jagged skerries breaking waves around island
        (-16.5, -18.0, 1.8, 5.2, 4.1, 4.6),
        (14.5, -19.5, 1.2, 4.6, 5.5, 4.0),
        (-22.0, -6.5, 0.8, 4.8, 3.6, 4.2),
        (21.5, -5.0, 1.5, 5.4, 4.2, 4.8),
        (-19.0, 14.5, 1.0, 4.5, 5.2, 3.8),
        (17.5, 16.0, 1.4, 4.2, 3.8, 3.9),
        (-31.0, -24.0, 0.2, 6.5, 5.2, 5.8),
        (29.0, -27.0, 0.5, 5.8, 6.2, 5.2),
        (-11.0, -24.5, -0.3, 4.2, 3.8, 4.4),
        (9.5, -25.5, -0.2, 4.0, 4.4, 3.9),
        (-9.5, 22.0, 0.8, 3.8, 4.2, 3.2),
        (11.5, 23.5, 0.4, 4.4, 3.6, 3.5),
        (-10.2, -9.8, 5.8, 2.8, 2.5, 2.6),
        (10.8, -8.5, 6.2, 2.9, 2.4, 2.5),
        (-11.5, 4.5, 5.2, 3.0, 2.7, 2.4),
        (10.2, 5.5, 6.0, 2.6, 3.1, 2.5),
        (-6.2, -13.5, 6.8, 2.4, 2.6, 2.2),
        (6.8, -12.8, 6.5, 2.5, 2.2, 2.3),
        (-36.0, 6.0, -0.5, 5.6, 4.8, 4.8),
        (38.0, 9.0, -0.4, 6.0, 4.6, 5.0),
    ]
    bm_b = bmesh.new()
    for idx, (bx, by, bz, sx, sy, sz) in enumerate(boulder_specs):
        ret = bmesh.ops.create_icosphere(bm_b, subdivisions=3, radius=1.0)
        bverts = ret["verts"]
        rot = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))).to_matrix()
        seed_off = Vector((idx * 11.3, idx * 5.7, idx * 3.1))
        for v in bverts:
            p = rot @ v.co
            # Angular fractured basalt rock shaping
            n = noise.noise(p * 1.45 + seed_off)
            ridge = 1.0 - abs(noise.noise(p * 2.1 - seed_off))
            sc = 0.72 + 0.35 * n + 0.28 * (ridge ** 2)
            # Flatten bottom slightly & sharpen top peaks
            v.co = Vector((
                bx + p.x * sx * sc,
                by + p.y * sy * sc,
                bz + p.z * sz * sc,
            ))
    boulders_obj = create_mesh_object("Island_Basalt_Boulders", bm_b, col, mats["rock"], smooth=True)

    # Stone Stairway & Battered Pier on leeward (+Y) side
    bm_st = bmesh.new()
    n_steps = 22
    for i in range(n_steps):
        t = i / float(n_steps - 1)
        # Curving path from cottage terrace (x=2.6, y=10.2, z=9.8) down to jetty (x=7.8, y=19.8, z=2.8)
        ang = t * 0.68
        sx = 2.6 + 5.6 * t + 1.4 * math.sin(ang * 2.0)
        sy = 10.6 + 9.4 * t
        sz = 9.7 - 6.8 * t
        step_mat = (
            Matrix.Translation((sx, sy, sz - 0.8))
            @ Matrix.Rotation(-0.45 - 0.15 * t, 4, 'Z')
            @ Matrix.Diagonal((2.1, 0.72, 1.9, 1.0))
        )
        bmesh.ops.create_cube(bm_st, size=1.0, matrix=step_mat)
    # Battered stone jetty pier at base of stairs
    pier_mat = Matrix.Translation((8.4, 21.8, 1.2)) @ Matrix.Rotation(-0.55, 4, 'Z') @ Matrix.Diagonal((3.8, 7.2, 4.6, 1.0))
    bmesh.ops.create_cube(bm_st, size=1.0, matrix=pier_mat)
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.06, segments=2, affect='EDGES', clamp_overlap=True)
    stairs_obj = create_mesh_object("Island_Stone_Stairs_Pier", bm_st, col, mats["slate"], smooth=True)

    # Iron handrails & bollards along stairs/pier
    bm_rail = bmesh.new()
    post_tops = []
    for i in range(0, n_steps, 3):
        t = i / float(n_steps - 1)
        ang = t * 0.68
        sx = 2.6 + 5.6 * t + 1.4 * math.sin(ang * 2.0) + 0.92
        sy = 10.6 + 9.4 * t - 0.25
        sz = 9.7 - 6.8 * t + 0.15
        m_p = Matrix.Translation((sx, sy, sz + 0.55))
        bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=8, radius1=0.045, radius2=0.04, depth=1.2, matrix=m_p)
        post_tops.append(Vector((sx, sy, sz + 1.1)))
    # Connect rail segments
    for a, b in zip(post_tops[:-1], post_tops[1:]):
        diff = b - a
        mid = (a + b) * 0.5
        q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        m_r = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=8, radius1=0.035, radius2=0.035, depth=diff.length, matrix=m_r)
    # Mooring bollards on jetty
    for bx, by in [(7.5, 21.2), (9.5, 23.8)]:
        bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.18, depth=0.9, matrix=Matrix.Translation((bx, by, 3.85)))
        bmesh.ops.create_cone(bm_rail, cap_ends=True, cap_tris=False, segments=12, radius1=0.28, radius2=0.28, depth=0.16, matrix=Matrix.Translation((bx, by, 4.3)))
    create_mesh_object("Island_Stair_Railings", bm_rail, col, mats["iron"], smooth=True)

    return island_obj, boulders_obj, stairs_obj


# ---------------------------------------------------------------------------
# 2. Hero Weathered Granite Lighthouse
# ---------------------------------------------------------------------------
def tower_radius_at_z(z):
    """Authentic Fastnet/Eddystone flared wave-deflector base tapering gracefully to gallery."""
    if z <= 15.5:
        # Concave exponential flare from r=5.8m at Z=8.5m to r=4.35m at Z=15.5m
        t = max(0.0, min(1.0, (z - 8.5) / 7.0))
        return 4.35 + 1.48 * ((1.0 - t) ** 2.15)
    else:
        # Graceful slight entasis taper from r=4.35m at Z=15.5m to r=3.12m at Z=33.5m
        t = max(0.0, min(1.0, (z - 15.5) / 18.0))
        return 4.35 - 1.23 * (t ** 0.92)


def build_lighthouse(col, mats):
    """Build hyper-detailed modular stone lighthouse with individual ashlar courses,
    recessed glowing windows, corbeled gallery, rusted railings, helical lantern,
    rotating Fresnel lens, copper cupola, keeper's annex, and supply davit."""
    rng = random.Random(108)
    objs = {}

    # A. Individual Ashlar Masonry Tower (courses of beveled granite blocks!)
    # Z = 8.5m (embedded in rock) up to Z = 33.4m (corbel line)
    bm_tower = bmesh.new()
    z_start = 8.5
    z_end = 33.4
    n_courses = 44
    course_h = (z_end - z_start) / n_courses
    blocks_per_ring = 32

    # Window cutouts: list of (z_center, azimuth_deg, is_lit)
    windows_spec = [
        (17.8, 35.0, False),
        (21.4, -30.0, True),    # warm lit keeper staircase window visible from Cam 1/3/4!
        (25.2, 62.0, True),     # warm lit mid-tower window visible from Cam 4 (+X,+Y)!
        (28.8, -80.0, False),
        (30.4, 20.0, True),     # warm lit upper watch window visible from Cam 1/3/4/5!
        (24.0, 145.0, False),
        (19.5, -145.0, False),
    ]

    for ic in range(n_courses):
        z0 = z_start + ic * course_h
        z1 = z0 + course_h - 0.028  # real mortar reveal gap between courses!
        r0_base = tower_radius_at_z(z0)
        r1_base = tower_radius_at_z(z1)
        az_offset = (ic % 2) * (math.pi / blocks_per_ring)

        for ib in range(blocks_per_ring):
            a0 = az_offset + (2.0 * math.pi * ib) / blocks_per_ring
            a1 = az_offset + (2.0 * math.pi * (ib + 1)) / blocks_per_ring - 0.008
            amid = 0.5 * (a0 + a1)
            zmid = 0.5 * (z0 + z1)

            # Check if this block falls inside a recessed window opening
            in_window = False
            for wz, waz_deg, _ in windows_spec:
                waz = math.radians(waz_deg)
                da = abs(((amid - waz + math.pi) % (2 * math.pi)) - math.pi)
                if abs(zmid - wz) < 0.85 and da < 0.16:
                    in_window = True
                    break

            # Subtle organic stone-dressing roughness per block
            jitter = rng.uniform(-0.025, 0.038)
            if in_window:
                jitter -= 0.42  # deeply recessed masonry embrasure!

            # Create curved trapezoid granite ashlar block (outer face + inner thickness 0.65m)
            ro0 = r0_base + jitter
            ro1 = r1_base + jitter
            ri0 = ro0 - 0.65
            ri1 = ro1 - 0.65

            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)

            v0 = bm_tower.verts.new((ro0 * c0, ro0 * s0, z0))
            v1 = bm_tower.verts.new((ro0 * c1, ro0 * s1, z0))
            v2 = bm_tower.verts.new((ro1 * c1, ro1 * s1, z1))
            v3 = bm_tower.verts.new((ro1 * c0, ro1 * s0, z1))

            v4 = bm_tower.verts.new((ri0 * c0, ri0 * s0, z0))
            v5 = bm_tower.verts.new((ri0 * c1, ri0 * s1, z0))
            v6 = bm_tower.verts.new((ri1 * c1, ri1 * s1, z1))
            v7 = bm_tower.verts.new((ri1 * c0, ri1 * s0, z1))

            bm_tower.faces.new((v0, v1, v2, v3))  # outer face
            bm_tower.faces.new((v5, v4, v7, v6))  # inner face
            bm_tower.faces.new((v3, v2, v6, v7))  # top
            bm_tower.faces.new((v4, v5, v1, v0))  # bottom
            bm_tower.faces.new((v4, v0, v3, v7))  # side 0
            bm_tower.faces.new((v1, v5, v6, v2))  # side 1

    # Inner solid waterproof core cylinder inside the mortar grooves (so no light leaks!)
    bmesh.ops.create_cone(
        bm_tower, cap_ends=True, cap_tris=False, segments=48,
        radius1=5.45, radius2=2.88, depth=25.0,
        matrix=Matrix.Translation((0.0, 0.0, 21.0))
    )
    objs["tower"] = create_mesh_object("LH_Main_Granite_Tower", bm_tower, col, mats["granite"], smooth=False)
    mod_bev = objs["tower"].modifiers.new("Ashlar_Bevel", 'BEVEL')
    mod_bev.width = 0.018
    mod_bev.segments = 1
    mod_bev.limit_method = 'ANGLE'

    # B. Deep-Set Storm Windows (carved stone lintels/sills, iron mullions, lit & unlit glass)
    bm_wframe = bmesh.new()
    bm_wlit = bmesh.new()
    bm_wdark = bmesh.new()
    win_lights = []

    for idx, (wz, waz_deg, is_lit) in enumerate(windows_spec):
        waz = math.radians(waz_deg)
        r_surf = tower_radius_at_z(wz)
        # Window local frame: +X points radially outward
        rot_z = Matrix.Rotation(waz, 4, 'Z')
        center = Vector((r_surf * math.cos(waz), r_surf * math.sin(waz), wz))
        m_base = Matrix.Translation(center) @ rot_z

        # Carved stone lintel & projecting sill
        bmesh.ops.create_cube(bm_wframe, size=1.0, matrix=m_base @ Matrix.Translation((0.08, 0.0, 0.88)) @ Matrix.Diagonal((0.42, 1.18, 0.22, 1.0)))
        bmesh.ops.create_cube(bm_wframe, size=1.0, matrix=m_base @ Matrix.Translation((0.12, 0.0, -0.88)) @ Matrix.Diagonal((0.50, 1.24, 0.20, 1.0)))
        # Side stone jambs
        for sy in (-0.52, 0.52):
            bmesh.ops.create_cube(bm_wframe, size=1.0, matrix=m_base @ Matrix.Translation((0.04, sy, 0.0)) @ Matrix.Diagonal((0.36, 0.16, 1.62, 1.0)))
        # Cross mullions
        bmesh.ops.create_cube(bm_wframe, size=1.0, matrix=m_base @ Matrix.Translation((-0.08, 0.0, 0.0)) @ Matrix.Diagonal((0.08, 0.07, 1.56, 1.0)))
        bmesh.ops.create_cube(bm_wframe, size=1.0, matrix=m_base @ Matrix.Translation((-0.08, 0.0, 0.08)) @ Matrix.Diagonal((0.08, 0.94, 0.07, 1.0)))
        bmesh.ops.create_cube(bm_wframe, size=1.0, matrix=m_base @ Matrix.Translation((-0.08, 0.0, -0.38)) @ Matrix.Diagonal((0.08, 0.94, 0.07, 1.0)))

        # Glass pane recessed inside
        pane_mat = m_base @ Matrix.Translation((-0.14, 0.0, 0.0)) @ Matrix.Diagonal((0.05, 0.90, 1.52, 1.0))
        if is_lit:
            bmesh.ops.create_cube(bm_wlit, size=1.0, matrix=pane_mat)
            # Subtle warm spill light outside lit windows
            ldata = bpy.data.lights.new(f"LH_WindowLight_{idx}", 'POINT')
            ldata.color = (1.0, 0.62, 0.22)
            ldata.energy = 1200.0
            ldata.shadow_soft_size = 0.45
            lobj = bpy.data.objects.new(f"LH_WindowLight_{idx}", ldata)
            lobj.location = center + Vector((math.cos(waz) * 0.55, math.sin(waz) * 0.55, 0.0))
            link_to_collection(lobj, col)
            win_lights.append(lobj)
        else:
            bmesh.ops.create_cube(bm_wdark, size=1.0, matrix=pane_mat)

    objs["window_frames"] = create_mesh_object("LH_Window_Frames", bm_wframe, col, mats["slate"], smooth=False)
    objs["windows_lit"] = create_mesh_object("LH_Windows_Lit", bm_wlit, col, mats["win_glow"], smooth=False)
    objs["windows_dark"] = create_mesh_object("LH_Windows_Dark", bm_wdark, col, mats["win_dark"], smooth=False)

    # C. Heavy Arched Storm Entrance Door (leeward side, azimuth = +72 deg -> facing +X/+Y toward stairs)
    door_az = math.radians(68.0)
    r_door = tower_radius_at_z(11.6)
    m_door = Matrix.Translation((r_door * math.cos(door_az), r_door * math.sin(door_az), 11.4)) @ Matrix.Rotation(door_az, 4, 'Z')
    bm_door_stone = bmesh.new()
    bm_door_wood = bmesh.new()
    # Stone surround arch
    bmesh.ops.create_cube(bm_door_stone, size=1.0, matrix=m_door @ Matrix.Translation((0.15, 0.0, 1.45)) @ Matrix.Diagonal((0.75, 1.85, 0.35, 1.0)))
    for sy in (-0.82, 0.82):
        bmesh.ops.create_cube(bm_door_stone, size=1.0, matrix=m_door @ Matrix.Translation((0.12, sy, 0.0)) @ Matrix.Diagonal((0.68, 0.28, 2.7, 1.0)))
    # Heavy bolted oak door
    bmesh.ops.create_cube(bm_door_wood, size=1.0, matrix=m_door @ Matrix.Translation((-0.05, 0.0, 0.0)) @ Matrix.Diagonal((0.22, 1.38, 2.55, 1.0)))
    create_mesh_object("LH_Door_Surround", bm_door_stone, col, mats["slate"], smooth=False)
    create_mesh_object("LH_Storm_Door", bm_door_wood, col, mats["wood"], smooth=False)

    # Warm brass bulkhead lantern beside storm door
    bm_sconce = bmesh.new()
    sconce_pos = (m_door @ Vector((0.42, 0.78, 1.15)))
    bmesh.ops.create_icosphere(bm_sconce, subdivisions=2, radius=0.16, matrix=Matrix.Translation(sconce_pos))
    create_mesh_object("LH_Door_Sconce_Bulb", bm_sconce, col, mats["win_glow"], smooth=True)
    sd = bpy.data.lights.new("LH_Door_Sconce_Light", 'POINT')
    sd.color = (1.0, 0.64, 0.24)
    sd.energy = 2600.0
    sd.shadow_soft_size = 0.25
    sobj = bpy.data.objects.new("LH_Door_Sconce_Light", sd)
    sobj.location = sconce_pos + Vector((0.25, 0.2, 0.0))
    link_to_collection(sobj, col)

    # D. Corbeled Granite Gallery Deck (24 carved brackets + overhanging stone platform)
    bm_gal = bmesh.new()
    # Lower cornice neck ring
    bmesh.ops.create_cone(
        bm_gal, cap_ends=True, cap_tris=False, segments=48,
        radius1=3.18, radius2=3.35, depth=0.65,
        matrix=Matrix.Translation((0.0, 0.0, 33.1))
    )
    # 24 carved stone corbel brackets flaring out to r=4.22m
    n_corbels = 24
    for i in range(n_corbels):
        ang = 2.0 * math.pi * i / n_corbels
        rot = Matrix.Rotation(ang, 4, 'Z')
        # Stepped two-tier corbel profile
        bmesh.ops.create_cube(bm_gal, size=1.0, matrix=rot @ Matrix.Translation((3.52, 0.0, 33.42)) @ Matrix.Diagonal((0.95, 0.28, 0.52, 1.0)))
        bmesh.ops.create_cube(bm_gal, size=1.0, matrix=rot @ Matrix.Translation((3.78, 0.0, 33.82)) @ Matrix.Diagonal((1.22, 0.34, 0.42, 1.0)))
    # Thick cantilevered gallery slab (r = 4.35m)
    bmesh.ops.create_cone(
        bm_gal, cap_ends=True, cap_tris=False, segments=48,
        radius1=4.32, radius2=4.38, depth=0.48,
        matrix=Matrix.Translation((0.0, 0.0, 34.22))
    )
    # Stone curb rim
    bmesh.ops.create_cone(
        bm_gal, cap_ends=True, cap_tris=False, segments=48,
        radius1=4.36, radius2=4.28, depth=0.18,
        matrix=Matrix.Translation((0.0, 0.0, 34.55))
    )
    bmesh.ops.bevel(bm_gal, geom=list(bm_gal.edges), offset=0.025, segments=1, affect='EDGES', clamp_overlap=True)
    objs["gallery"] = create_mesh_object("LH_Gallery_Corbels_Deck", bm_gal, col, mats["granite"], smooth=False)

    # E. Rusted Wrought-Iron Gallery Railing (24 posts, 3 rings, X-braces)
    bm_rail = bmesh.new()
    r_rail = 4.18
    z_rail_bot = 34.48
    z_rail_top = 35.72
    n_posts = 24
    for i in range(n_posts):
        a0 = 2.0 * math.pi * i / n_posts
        a1 = 2.0 * math.pi * ((i + 1) % n_posts) / n_posts
        p0 = Vector((r_rail * math.cos(a0), r_rail * math.sin(a0), z_rail_bot))
        p1 = Vector((r_rail * math.cos(a1), r_rail * math.sin(a1), z_rail_bot))
        # Vertical stanchion + spherical finial knob
        bmesh.ops.create_cone(
            bm_rail, cap_ends=True, cap_tris=False, segments=10,
            radius1=0.055, radius2=0.045, depth=(z_rail_top - z_rail_bot),
            matrix=Matrix.Translation((p0.x, p0.y, 0.5 * (z_rail_bot + z_rail_top)))
        )
        bmesh.ops.create_icosphere(bm_rail, subdivisions=1, radius=0.075, matrix=Matrix.Translation((p0.x, p0.y, z_rail_top + 0.05)))
        # Horizontal rails (top, mid, bottom)
        for zr, rad in [(z_rail_top, 0.048), (z_rail_bot + 0.62, 0.032), (z_rail_bot + 0.14, 0.032)]:
            a_pt = Vector((p0.x, p0.y, zr))
            b_pt = Vector((p1.x, p1.y, zr))
            diff = b_pt - a_pt
            q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
            bmesh.ops.create_cone(
                bm_rail, cap_ends=True, cap_tris=False, segments=8,
                radius1=rad, radius2=rad, depth=diff.length,
                matrix=Matrix.Translation(0.5 * (a_pt + b_pt)) @ q.to_matrix().to_4x4()
            )
        # Diagonal X-brace crossbars
        for za, zb in [(z_rail_bot + 0.14, z_rail_top - 0.05), (z_rail_top - 0.05, z_rail_bot + 0.14)]:
            a_pt = Vector((p0.x, p0.y, za))
            b_pt = Vector((p1.x, p1.y, zb))
            diff = b_pt - a_pt
            q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
            bmesh.ops.create_cone(
                bm_rail, cap_ends=True, cap_tris=False, segments=6,
                radius1=0.022, radius2=0.022, depth=diff.length,
                matrix=Matrix.Translation(0.5 * (a_pt + b_pt)) @ q.to_matrix().to_4x4()
            )
    objs["railing"] = create_mesh_object("LH_Gallery_Railing", bm_rail, col, mats["iron"], smooth=True)

    # F. Watch Room / Murette Parapet Drum (riveted cast-iron cylinder Z = 34.45..36.85m)
    bm_watch = bmesh.new()
    bmesh.ops.create_cone(
        bm_watch, cap_ends=True, cap_tris=False, segments=36,
        radius1=2.92, radius2=2.88, depth=2.45,
        matrix=Matrix.Translation((0.0, 0.0, 35.65))
    )
    # 12 vertical cast-iron flange ribs & rivet bosses + cornice molding
    for i in range(12):
        ang = 2.0 * math.pi * i / 12
        m = Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((2.92, 0.0, 35.65)) @ Matrix.Diagonal((0.12, 0.14, 2.38, 1.0))
        bmesh.ops.create_cube(bm_watch, size=1.0, matrix=m)
    # Upper windowsill ring of lantern
    bmesh.ops.create_cone(
        bm_watch, cap_ends=True, cap_tris=False, segments=36,
        radius1=3.06, radius2=3.02, depth=0.22,
        matrix=Matrix.Translation((0.0, 0.0, 36.85))
    )
    # Storm entrance hatch & brass vent louvres
    objs["watch_room"] = create_mesh_object("LH_Watch_Room_Drum", bm_watch, col, mats["iron"], smooth=True)

    # G. Helical / Diamond Astragal Lantern Room Cage (Z = 36.9..40.5m)
    bm_cage = bmesh.new()
    r_lan = 2.82
    z_lan_bot = 36.90
    z_lan_top = 40.45
    n_helical = 14
    steps_h = 10
    for direction in (-1.0, 1.0):
        for ih in range(n_helical):
            a_start = 2.0 * math.pi * ih / n_helical
            pts = []
            for s in range(steps_h + 1):
                t = s / float(steps_h)
                ang = a_start + direction * t * (2.0 * math.pi / n_helical) * 1.5
                z = z_lan_bot + t * (z_lan_top - z_lan_bot)
                pts.append(Vector((r_lan * math.cos(ang), r_lan * math.sin(ang), z)))
            for a_pt, b_pt in zip(pts[:-1], pts[1:]):
                diff = b_pt - a_pt
                q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
                bmesh.ops.create_cone(
                    bm_cage, cap_ends=True, cap_tris=False, segments=6,
                    radius1=0.042, radius2=0.042, depth=diff.length + 0.02,
                    matrix=Matrix.Translation(0.5 * (a_pt + b_pt)) @ q.to_matrix().to_4x4()
                )
    # Upper cornice ring + storm gutter
    bmesh.ops.create_cone(
        bm_cage, cap_ends=True, cap_tris=False, segments=36,
        radius1=2.98, radius2=3.22, depth=0.35,
        matrix=Matrix.Translation((0.0, 0.0, 40.52))
    )
    objs["lantern_cage"] = create_mesh_object("LH_Lantern_Astragal_Cage", bm_cage, col, mats["iron"], smooth=True)

    # Lantern Room Curved Glass Cylinder
    bm_lglass = bmesh.new()
    bmesh.ops.create_cone(
        bm_lglass, cap_ends=False, cap_tris=False, segments=40,
        radius1=r_lan - 0.04, radius2=r_lan - 0.04, depth=(z_lan_top - z_lan_bot),
        matrix=Matrix.Translation((0.0, 0.0, 0.5 * (z_lan_bot + z_lan_top)))
    )
    objs["lantern_glass"] = create_mesh_object("LH_Lantern_Glass", bm_lglass, col, mats["lantern_glass"], smooth=True)
    # Disable shadow casting on lantern glass so spotlights project razor-clean volumetric shafts!
    objs["lantern_glass"].visible_shadow = False

    # H. Oxidized Copper Cupola Dome, Ventilator Ball & Lightning Rod (Z = 40.65..45.2m)
    bm_dome = bmesh.new()
    dome_rings = 14
    dome_segs = 36
    z_dome_base = 40.65
    dome_h = 2.25
    dome_r = 2.95
    d_grid = []
    for ir in range(dome_rings):
        t = ir / float(dome_rings - 1)
        phi = t * (math.pi * 0.48)
        r = dome_r * math.cos(phi)
        # Slightly ogival classic maritime cupola curve
        z = z_dome_base + dome_h * (math.sin(phi) ** 0.85)
        ring = []
        for iseg in range(dome_segs):
            ang = 2.0 * math.pi * iseg / dome_segs
            # Standing-seam rib bump every 3rd segment
            r_mod = r + (0.045 if (iseg % 3 == 0 and t < 0.9) else 0.0)
            ring.append(bm_dome.verts.new((r_mod * math.cos(ang), r_mod * math.sin(ang), z)))
        d_grid.append(ring)
    for ir in range(dome_rings - 1):
        for iseg in range(dome_segs):
            jn = (iseg + 1) % dome_segs
            bm_dome.faces.new((d_grid[ir][iseg], d_grid[ir][jn], d_grid[ir + 1][jn], d_grid[ir + 1][iseg]))
    # Cap peak + ventilator neck + ventilator sphere + pointed lightning rod
    top_z = z_dome_base + dome_h
    bmesh.ops.create_cone(bm_dome, cap_ends=True, cap_tris=False, segments=20, radius1=0.45, radius2=0.28, depth=0.55, matrix=Matrix.Translation((0.0, 0.0, top_z + 0.15)))
    bmesh.ops.create_icosphere(bm_dome, subdivisions=3, radius=0.42, matrix=Matrix.Translation((0.0, 0.0, top_z + 0.68)))
    # Lightning spire reaching Z = 45.4m
    bmesh.ops.create_cone(bm_dome, cap_ends=True, cap_tris=False, segments=10, radius1=0.065, radius2=0.012, depth=1.85, matrix=Matrix.Translation((0.0, 0.0, top_z + 1.85)))
    # Weathervane crossbars
    bmesh.ops.create_cone(bm_dome, cap_ends=True, cap_tris=False, segments=8, radius1=0.025, radius2=0.025, depth=1.55, matrix=Matrix.Translation((0.0, 0.0, top_z + 1.38)) @ Matrix.Rotation(math.pi * 0.5, 4, 'X'))
    objs["cupola"] = create_mesh_object("LH_Copper_Cupola_Spire", bm_dome, col, mats["copper"], smooth=True)

    # I. Rotating First-Order Fresnel Lens Apparatus (Parented to Pivot Empty!)
    pivot = bpy.data.objects.new("LH_Fresnel_Pivot", None)
    pivot.location = (0.0, 0.0, 38.65)
    link_to_collection(pivot, col)
    objs["fresnel_pivot"] = pivot

    # Pedestal & brass lens frame
    bm_ped = bmesh.new()
    bmesh.ops.create_cone(bm_ped, cap_ends=True, cap_tris=False, segments=24, radius1=1.35, radius2=1.15, depth=1.55, matrix=Matrix.Translation((0.0, 0.0, -1.05)))
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        bmesh.ops.create_cube(bm_ped, size=1.0, matrix=Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((1.28, 0.0, 0.0)) @ Matrix.Diagonal((0.12, 0.14, 2.25, 1.0)))
    ped_obj = create_mesh_object("LH_Fresnel_Brass_Carriage", bm_ped, col, mats["brass"], smooth=True)
    ped_obj.parent = pivot

    # Twin opposing bullseye Fresnel glass prism rings (aligned along +X and -X of pivot)
    bm_fr = bmesh.new()
    for side in (-1.0, 1.0):
        for r_ring, thick in [(0.35, 0.14), (0.62, 0.12), (0.88, 0.10), (1.12, 0.09)]:
            m_ring = Matrix.Translation((side * 1.18, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
            # Create beveled torus-like prism ring via segmented extruded circle
            segs_r = 28
            ring_verts_a = []
            ring_verts_b = []
            ring_verts_c = []
            ring_verts_d = []
            for k in range(segs_r):
                th = 2.0 * math.pi * k / segs_r
                ct, st = math.cos(th), math.sin(th)
                ri = max(0.05, r_ring - thick)
                ro = r_ring
                ring_verts_a.append(bm_fr.verts.new(m_ring @ Vector((ri * ct, ri * st, -0.08))))
                ring_verts_b.append(bm_fr.verts.new(m_ring @ Vector((ro * ct, ro * st, -0.05))))
                ring_verts_c.append(bm_fr.verts.new(m_ring @ Vector((ro * ct, ro * st, 0.09))))
                ring_verts_d.append(bm_fr.verts.new(m_ring @ Vector((ri * ct, ri * st, 0.06))))
            for k in range(segs_r):
                kn = (k + 1) % segs_r
                bm_fr.faces.new((ring_verts_a[k], ring_verts_b[k], ring_verts_b[kn], ring_verts_a[kn]))
                bm_fr.faces.new((ring_verts_b[k], ring_verts_c[k], ring_verts_c[kn], ring_verts_b[kn]))
                bm_fr.faces.new((ring_verts_c[k], ring_verts_d[k], ring_verts_d[kn], ring_verts_c[kn]))
                bm_fr.faces.new((ring_verts_d[k], ring_verts_a[k], ring_verts_a[kn], ring_verts_d[kn]))
    fr_obj = create_mesh_object("LH_Fresnel_Lens_Optics", bm_fr, col, mats["fresnel_glass"], smooth=True)
    fr_obj.parent = pivot
    fr_obj.visible_shadow = False

    # Blazing central lamp core
    bm_core = bmesh.new()
    bmesh.ops.create_icosphere(bm_core, subdivisions=3, radius=0.52)
    core_obj = create_mesh_object("LH_Lamp_Core", bm_core, col, mats["lamp_core"], smooth=True)
    core_obj.parent = pivot
    core_obj.visible_shadow = False

    # J. Leeward Keeper's Stone Annex Cottage & Iron Supply Davit (HUGE sense of scale!)
    bm_cot = bmesh.new()
    # Main granite cottage block tucked against +Y base (y=4.8..10.4, x=-3.6..3.6, z=8.6..13.8)
    bmesh.ops.create_cube(bm_cot, size=1.0, matrix=Matrix.Translation((0.0, 7.6, 11.1)) @ Matrix.Diagonal((7.0, 5.4, 5.0, 1.0)))
    # Stone chimney stack
    bmesh.ops.create_cube(bm_cot, size=1.0, matrix=Matrix.Translation((-2.8, 9.5, 14.8)) @ Matrix.Diagonal((1.05, 1.05, 3.6, 1.0)))
    bmesh.ops.bevel(bm_cot, geom=list(bm_cot.edges), offset=0.05, segments=1, affect='EDGES', clamp_overlap=True)
    create_mesh_object("LH_Keepers_Cottage_Walls", bm_cot, col, mats["granite"], smooth=False)

    # Pitched dark wet slate roof for keeper's cottage
    bm_roof = bmesh.new()
    # Triangular gable roof prism along Y
    r_verts = [
        bm_roof.verts.new((-3.85, 4.6, 13.55)),
        bm_roof.verts.new((3.85, 4.6, 13.55)),
        bm_roof.verts.new((0.0, 4.6, 15.65)),
        bm_roof.verts.new((-3.85, 10.65, 13.55)),
        bm_roof.verts.new((3.85, 10.65, 13.55)),
        bm_roof.verts.new((0.0, 10.65, 15.65)),
    ]
    bm_roof.faces.new((r_verts[0], r_verts[1], r_verts[2]))
    bm_roof.faces.new((r_verts[4], r_verts[3], r_verts[5]))
    bm_roof.faces.new((r_verts[0], r_verts[2], r_verts[5], r_verts[3]))
    bm_roof.faces.new((r_verts[1], r_verts[4], r_verts[5], r_verts[2]))
    bm_roof.faces.new((r_verts[0], r_verts[3], r_verts[4], r_verts[1]))
    create_mesh_object("LH_Keepers_Cottage_Roof", bm_roof, col, mats["slate"], smooth=False)

    # Glowing warm cottage storm window (facing +X/+Y)
    bm_cwin = bmesh.new()
    bmesh.ops.create_cube(bm_cwin, size=1.0, matrix=Matrix.Translation((3.52, 7.8, 11.7)) @ Matrix.Diagonal((0.12, 1.15, 1.05, 1.0)))
    bmesh.ops.create_cube(bm_cwin, size=1.0, matrix=Matrix.Translation((0.0, 10.32, 11.7)) @ Matrix.Diagonal((1.25, 0.12, 1.05, 1.0)))
    create_mesh_object("LH_Cottage_Windows_Lit", bm_cwin, col, mats["win_glow"], smooth=False)
    cw_light_d = bpy.data.lights.new("LH_Cottage_Window_Light", 'POINT')
    cw_light_d.color = (1.0, 0.58, 0.18)
    cw_light_d.energy = 1800.0
    cw_light_d.shadow_soft_size = 0.5
    cw_light = bpy.data.objects.new("LH_Cottage_Window_Light", cw_light_d)
    cw_light.location = (4.2, 8.0, 11.7)
    link_to_collection(cw_light, col)

    # Rusted Iron Supply Crane / Davit on rock edge (X=-7.5, Y=11.5)
    bm_dav = bmesh.new()
    bmesh.ops.create_cone(bm_dav, cap_ends=True, cap_tris=False, segments=10, radius1=0.18, radius2=0.14, depth=5.8, matrix=Matrix.Translation((-7.4, 11.2, 9.2)))
    # Angled crane boom
    boom_m = Matrix.Translation((-8.8, 12.8, 12.2)) @ Matrix.Rotation(math.radians(-42), 4, 'Y') @ Matrix.Rotation(math.radians(-35), 4, 'Z')
    bmesh.ops.create_cone(bm_dav, cap_ends=True, cap_tris=False, segments=10, radius1=0.12, radius2=0.09, depth=5.2, matrix=boom_m)
    create_mesh_object("LH_Iron_Supply_Davit", bm_dav, col, mats["iron"], smooth=True)

    return objs


# ---------------------------------------------------------------------------
# 3. Storm World, 3D Volumetric Clouds & Hero Fog Box
# ---------------------------------------------------------------------------
def build_storm_atmosphere(col_atmo):
    """Build procedural night storm sky with animated lightning boost,
    3D volumetric thunderhead cloud banks, and bounded hero volumetric fog."""
    scene = bpy.context.scene

    # A. Procedural Storm World Shader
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

    # Storm cloud sky dome procedural noise
    map_sky = nt.nodes.new("ShaderNodeMapping")
    map_sky.inputs["Scale"].default_value = (2.8, 2.8, 8.5)
    nt.links.new(tc.outputs["Generated"], map_sky.inputs["Vector"])

    n_cloud1 = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud1.noise_type = 'FBM'
    n_cloud1.inputs["Scale"].default_value = 3.2
    n_cloud1.inputs["Detail"].default_value = 9.0
    n_cloud1.inputs["Roughness"].default_value = 0.62
    nt.links.new(map_sky.outputs["Vector"], n_cloud1.inputs["Vector"])

    n_cloud2 = nt.nodes.new("ShaderNodeTexNoise")
    n_cloud2.inputs["Scale"].default_value = 9.5
    n_cloud2.inputs["Detail"].default_value = 6.0
    nt.links.new(map_sky.outputs["Vector"], n_cloud2.inputs["Vector"])

    # Combine clouds + horizon elevation gradient
    map_hor = nt.nodes.new("ShaderNodeMapRange")
    map_hor.inputs["From Min"].default_value = -0.04
    map_hor.inputs["From Max"].default_value = 0.42
    map_hor.inputs["To Min"].default_value = 1.0
    map_hor.inputs["To Max"].default_value = 0.0
    map_hor.clamp = True
    nt.links.new(sep.outputs["Z"], map_hor.inputs["Value"])

    # Base night storm sky: deep cinematic steel-blue / petrol-indigo (NOT pitch black so water reflects sky!)
    ramp_sky = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sky.color_ramp.elements[0].position = 0.22
    ramp_sky.color_ramp.elements[0].color = (0.012, 0.022, 0.038, 1.0)
    e_s1 = ramp_sky.color_ramp.elements.new(0.55)
    e_s1.color = (0.045, 0.072, 0.112, 1.0)
    ramp_sky.color_ramp.elements[-1].position = 0.85
    ramp_sky.color_ramp.elements[-1].color = (0.095, 0.135, 0.185, 1.0)
    nt.links.new(n_cloud1.outputs["Fac"], ramp_sky.inputs["Fac"])

    # Horizon mist glow so dark silhouette of wave & lighthouse reads clearly against horizon!
    mix_hor = nt.nodes.new("ShaderNodeMix")
    mix_hor.data_type = 'RGBA'
    mix_hor.inputs[7].default_value = (0.068, 0.102, 0.145, 1.0)
    nt.links.new(map_hor.outputs["Result"], mix_hor.inputs["Factor"])
    nt.links.new(ramp_sky.outputs["Color"], mix_hor.inputs[6])

    # Named Value node for animated sheet-lightning sky flash!
    val_flash = nt.nodes.new("ShaderNodeValue")
    val_flash.name = "World_Lightning_Flash"
    val_flash.outputs[0].default_value = 0.0

    # Cloud-modulated lightning sky glow (brighter in upper thunderclouds along -Y!)
    map_flash_col = nt.nodes.new("ShaderNodeMix")
    map_flash_col.data_type = 'RGBA'
    map_flash_col.blend_type = 'ADD'
    map_flash_col.inputs["Factor"].default_value = 1.0

    # Multiply cloud density by lightning flash value
    mult_fl = nt.nodes.new("ShaderNodeMath")
    mult_fl.operation = 'MULTIPLY'
    nt.links.new(val_flash.outputs["Value"], mult_fl.inputs[0])
    nt.links.new(n_cloud1.outputs["Fac"], mult_fl.inputs[1])

    # Cyan-blue electric storm cloud illumination color
    mix_fl_rgb = nt.nodes.new("ShaderNodeMix")
    mix_fl_rgb.data_type = 'RGBA'
    mix_fl_rgb.inputs[6].default_value = (0.0, 0.0, 0.0, 1.0)
    mix_fl_rgb.inputs[7].default_value = (0.62, 0.82, 1.0, 1.0)
    nt.links.new(mult_fl.outputs["Value"], mix_fl_rgb.inputs["Factor"])

    nt.links.new(mix_hor.outputs[2], map_flash_col.inputs[6])
    nt.links.new(mix_fl_rgb.outputs[2], map_flash_col.inputs[7])
    nt.links.new(map_flash_col.outputs[2], bg.inputs["Color"])

    # Base sky exposure + lightning boost
    math_bg_str = nt.nodes.new("ShaderNodeMath")
    math_bg_str.operation = 'MULTIPLY_ADD'
    math_bg_str.inputs[1].default_value = 2.8
    math_bg_str.inputs[2].default_value = 0.52  # cinematic readable storm ambient!
    nt.links.new(val_flash.outputs["Value"], math_bg_str.inputs[0])
    nt.links.new(math_bg_str.outputs["Value"], bg.inputs["Strength"])

    # B. Bounded Hero Volumetric Fog / Ocean Mist Box (for razor-crisp golden lighthouse shafts & depth!)
    mat_fog = bpy.data.materials.new("Mat_Storm_Atmosphere_Volume")
    nt_f = mat_fog.node_tree
    nt_f.nodes.clear()
    out_f = nt_f.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt_f.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.58, 0.68, 0.78, 1.0)
    pvol.inputs["Anisotropy"].default_value = 0.62  # crisp forward scatter around lighthouse beam!
    nt_f.links.new(pvol.outputs["Volume"], out_f.inputs["Volume"])

    geom_f = nt_f.nodes.new("ShaderNodeNewGeometry")
    sep_f = nt_f.nodes.new("ShaderNodeSeparateXYZ")
    nt_f.links.new(geom_f.outputs["Position"], sep_f.inputs["Vector"])

    # Height falloff: denser ocean mist near waves (Z < 35m), softer haze higher up
    map_zf = nt_f.nodes.new("ShaderNodeMapRange")
    map_zf.inputs["From Min"].default_value = -2.0
    map_zf.inputs["From Max"].default_value = 95.0
    map_zf.inputs["To Min"].default_value = 0.0042
    map_zf.inputs["To Max"].default_value = 0.0007
    map_zf.clamp = True
    nt_f.links.new(sep_f.outputs["Z"], map_zf.inputs["Value"])

    # Subtle drifting 3D cloud-mist wisps so the lighthouse beam shows realistic atmospheric texture!
    map_drift = nt_f.nodes.new("ShaderNodeMapping")
    map_drift.name = "Mist_Drift_Mapping"
    map_drift.inputs["Scale"].default_value = (0.028, 0.028, 0.055)
    nt_f.links.new(geom_f.outputs["Position"], map_drift.inputs["Vector"])

    n_mist = nt_f.nodes.new("ShaderNodeTexNoise")
    n_mist.inputs["Scale"].default_value = 1.0
    n_mist.inputs["Detail"].default_value = 4.0
    n_mist.inputs["Roughness"].default_value = 0.55
    nt_f.links.new(map_drift.outputs["Vector"], n_mist.inputs["Vector"])

    map_nm = nt_f.nodes.new("ShaderNodeMapRange")
    map_nm.inputs["From Min"].default_value = 0.25
    map_nm.inputs["From Max"].default_value = 0.80
    map_nm.inputs["To Min"].default_value = 0.45
    map_nm.inputs["To Max"].default_value = 1.65
    map_nm.clamp = True
    nt_f.links.new(n_mist.outputs["Fac"], map_nm.inputs["Value"])

    mult_dens = nt_f.nodes.new("ShaderNodeMath")
    mult_dens.operation = 'MULTIPLY'
    nt_f.links.new(map_zf.outputs["Result"], mult_dens.inputs[0])
    nt_f.links.new(map_nm.outputs["Result"], mult_dens.inputs[1])
    nt_f.links.new(mult_dens.outputs["Value"], pvol.inputs["Density"])

    bm_fog = bmesh.new()
    bmesh.ops.create_cube(
        bm_fog, size=1.0,
        matrix=Matrix.Translation((0.0, -40.0, 52.0)) @ Matrix.Diagonal((520.0, 620.0, 128.0, 1.0))
    )
    fog_obj = create_mesh_object("Hero_Atmosphere_Volume", bm_fog, col_atmo, mat_fog, smooth=False)
    fog_obj.display_type = 'WIRE'

    # C. 3D Volumetric Storm Cloud Banks (dramatic billowing cumulonimbus thunderheads in sky)
    mat_cloud = bpy.data.materials.new("Mat_Volumetric_Storm_Clouds")
    nt_c = mat_cloud.node_tree
    nt_c.nodes.clear()
    out_c = nt_c.nodes.new("ShaderNodeOutputMaterial")
    pvol_c = nt_c.nodes.new("ShaderNodeVolumePrincipled")
    pvol_c.inputs["Color"].default_value = (0.34, 0.42, 0.52, 1.0)
    pvol_c.inputs["Anisotropy"].default_value = 0.45
    nt_c.links.new(pvol_c.outputs["Volume"], out_c.inputs["Volume"])

    tc_c = nt_c.nodes.new("ShaderNodeTexCoord")
    # Ellipsoidal soft fade from object center (so cloud bank has ZERO sharp box edges!)
    vec_len = nt_c.nodes.new("ShaderNodeVectorMath")
    vec_len.operation = 'LENGTH'
    nt_c.links.new(tc_c.outputs["Object"], vec_len.inputs[0])

    map_edge = nt_c.nodes.new("ShaderNodeMapRange")
    map_edge.inputs["From Min"].default_value = 0.48
    map_edge.inputs["From Max"].default_value = 0.98
    map_edge.inputs["To Min"].default_value = 1.0
    map_edge.inputs["To Max"].default_value = 0.0
    map_edge.clamp = True
    nt_c.links.new(vec_len.outputs["Value"], map_edge.inputs["Value"])

    n_cl = nt_c.nodes.new("ShaderNodeTexNoise")
    n_cl.inputs["Scale"].default_value = 2.6
    n_cl.inputs["Detail"].default_value = 5.0
    n_cl.inputs["Roughness"].default_value = 0.62
    nt_c.links.new(tc_c.outputs["Object"], n_cl.inputs["Vector"])

    ramp_cl = nt_c.nodes.new("ShaderNodeValToRGB")
    ramp_cl.color_ramp.elements[0].position = 0.36
    ramp_cl.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_cl.color_ramp.elements[1].position = 0.72
    ramp_cl.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt_c.links.new(n_cl.outputs["Fac"], ramp_cl.inputs["Fac"])

    mult_c1 = nt_c.nodes.new("ShaderNodeMath")
    mult_c1.operation = 'MULTIPLY'
    nt_c.links.new(map_edge.outputs["Result"], mult_c1.inputs[0])
    nt_c.links.new(ramp_cl.outputs["Color"], mult_c1.inputs[1])

    mult_c2 = nt_c.nodes.new("ShaderNodeMath")
    mult_c2.operation = 'MULTIPLY'
    mult_c2.inputs[1].default_value = 0.048
    nt_c.links.new(mult_c1.outputs["Value"], mult_c2.inputs[0])
    nt_c.links.new(mult_c2.outputs["Value"], pvol_c.inputs["Density"])

    cloud_specs = [
        # (name, loc, scale) — massive dark thunderheads framing the storm backdrop
        ("Storm_Cloud_Anvil_West",  (-210.0, -340.0, 165.0), (195.0, 130.0, 72.0)),
        ("Storm_Cloud_Anvil_Core",  (15.0,   -380.0, 175.0), (240.0, 145.0, 82.0)),
        ("Storm_Cloud_Anvil_East",  (235.0,  -310.0, 158.0), (185.0, 125.0, 68.0)),
        ("Storm_Cloud_Scud_Low1",   (-115.0, -225.0, 118.0), (120.0, 80.0,  36.0)),
        ("Storm_Cloud_Scud_Low2",   (135.0,  -205.0, 114.0), (115.0, 75.0,  34.0)),
        ("Storm_Cloud_Back_North",  (-80.0,   240.0, 160.0), (220.0, 135.0, 65.0)),
    ]
    for cname, cloc, cscale in cloud_specs:
        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=1.0)
        cobj = create_mesh_object(cname, bm_c, col_atmo, mat_cloud, smooth=True)
        cobj.location = cloc
        cobj.scale = cscale
        cobj.display_type = 'WIRE'

    return fog_obj


# ---------------------------------------------------------------------------
# Main Build Routine
# ---------------------------------------------------------------------------
def configure_base_scene():
    scene = bpy.context.scene
    # Clear default objects cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')

    # Frame rate & timeline
    scene.render.fps = config.FPS
    scene.frame_start = config.FRAME_START
    scene.frame_end = config.FRAME_END
    scene.frame_current = 1

    # Resolution
    scene.render.resolution_x = config.RES_X
    scene.render.resolution_y = config.RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'

    # AgX Cinematic Color Management
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.15
    scene.view_settings.gamma = 1.0

    # Performance-tuned Cycles quality settings
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = 'ACCURATE'
    scene.render.use_persistent_data = True

    # Smart light paths (fast clean water + crisp single-scatter volumetrics!)
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.volume_bounces = 0        # Single-scatter volume: ultra-fast & noise-free!
    scene.cycles.volume_step_rate = 1.8
    scene.cycles.volume_max_steps = 128
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    # Motion blur for dramatic rain streaks & splashing droplets
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42


def main():
    configure_base_scene()

    col_island = get_or_create_collection("01_Rocky_Island")
    col_lh = get_or_create_collection("02_Lighthouse_Hero")
    col_atmo = get_or_create_collection("03_Storm_Atmosphere")

    mats = build_materials()
    build_rocky_island(col_island, mats)
    build_lighthouse(col_lh, mats)
    build_storm_atmosphere(col_atmo)

    out_path = os.path.join(config.CHECKPOINTS_DIR, "01_environment.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SUCCESS: Saved", out_path)
    print("Collections:", [c.name for c in bpy.data.collections])
    print("Total objects:", len(bpy.data.objects))


if __name__ == "__main__":
    main()
