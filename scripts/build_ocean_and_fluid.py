"""Build endless turbulent storm ocean, 35m curling rogue wave (Geometry Nodes),
photorealistic Atlantic water & foam shaders, Mantaflow FLIP impact fluid simulation,
and billowing impact sea-spray mist plumes."""
import math
import os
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
    set_smooth,
    tower_radius_at_z,
)


# ---------------------------------------------------------------------------
# Photorealistic Storm Ocean & Splash Materials
# ---------------------------------------------------------------------------
def build_water_materials():
    mats = {}

    # 1. Endless Storm Ocean & 35m Curling Wave Water Material
    # Features: Deep dark Atlantic absorption, crisp Fresnel sky/beam reflections,
    # backlit emerald-turquoise translucent curling crest, micro capillary ripple bump,
    # and multi-layered frothy wind-streaked foam!
    mat_ocean = bpy.data.materials.new("Mat_Storm_Ocean_Water")
    nt = mat_ocean.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf_water = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_foam = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_wf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bsdf_water.outputs["BSDF"], mix_wf.inputs[1])
    nt.links.new(bsdf_foam.outputs["BSDF"], mix_wf.inputs[2])
    nt.links.new(mix_wf.outputs["Shader"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Read Geometry Nodes attributes: foam_mask, crest_mask
    attr_foam = nt.nodes.new("ShaderNodeAttribute")
    attr_foam.attribute_name = "foam_mask"
    attr_crest = nt.nodes.new("ShaderNodeAttribute")
    attr_crest.attribute_name = "crest_mask"

    # Animated texture offset driven by Ocean_Tex_Drift (keyframed later)
    val_t = nt.nodes.new("ShaderNodeValue")
    val_t.name = "Ocean_Shader_Time"
    val_t.outputs[0].default_value = 0.0

    comb_drift = nt.nodes.new("ShaderNodeCombineXYZ")
    mult_drift_y = nt.nodes.new("ShaderNodeMath")
    mult_drift_y.operation = 'MULTIPLY'
    mult_drift_y.inputs[1].default_value = -0.35
    nt.links.new(val_t.outputs["Value"], mult_drift_y.inputs[0])
    nt.links.new(mult_drift_y.outputs["Value"], comb_drift.inputs["Y"])

    vec_add_p = nt.nodes.new("ShaderNodeVectorMath")
    vec_add_p.operation = 'ADD'
    nt.links.new(geom.outputs["Position"], vec_add_p.inputs[0])
    nt.links.new(comb_drift.outputs["Vector"], vec_add_p.inputs[1])

    # Deep Atlantic Water Color: very dark slate-petrol base -> luminous deep sea-green on thin curling crest!
    mix_wcol = nt.nodes.new("ShaderNodeMix")
    mix_wcol.data_type = 'RGBA'
    mix_wcol.inputs[6].default_value = (0.005, 0.018, 0.026, 1.0)  # abyssal stormy Atlantic
    mix_wcol.inputs[7].default_value = (0.022, 0.145, 0.155, 1.0)  # aerated emerald-teal wave crest
    nt.links.new(attr_crest.outputs["Fac"], mix_wcol.inputs["Factor"])
    nt.links.new(mix_wcol.outputs[2], bsdf_water.inputs["Base Color"])

    bsdf_water.inputs["Roughness"].default_value = 0.045
    bsdf_water.inputs["IOR"].default_value = 1.333
    bsdf_water.inputs["Specular IOR Level"].default_value = 0.65
    bsdf_water.inputs["Coat Weight"].default_value = 0.55
    bsdf_water.inputs["Coat Roughness"].default_value = 0.025
    bsdf_water.inputs["Coat IOR"].default_value = 1.333

    # Backlit Translucent Emerald-Turquoise Subsurface Scattering on the 35m Curling Crest!
    # When lightning strikes behind the wave in Scene 3 & 4, the curling lip glows eerily translucent!
    bsdf_water.inputs["Subsurface Radius"].default_value = (0.18, 0.85, 0.78)
    bsdf_water.inputs["Subsurface Scale"].default_value = 2.8
    bsdf_water.inputs["Subsurface Anisotropy"].default_value = 0.65
    map_sss = nt.nodes.new("ShaderNodeMapRange")
    map_sss.inputs["From Min"].default_value = 0.15
    map_sss.inputs["From Max"].default_value = 0.85
    map_sss.inputs["To Min"].default_value = 0.04
    map_sss.inputs["To Max"].default_value = 0.92
    map_sss.clamp = True
    nt.links.new(attr_crest.outputs["Fac"], map_sss.inputs["Value"])
    nt.links.new(map_sss.outputs["Result"], bsdf_water.inputs["Subsurface Weight"])

    # Also subtle real transmission on the thinnest upper crest tip for direct lightning backlight!
    map_tr = nt.nodes.new("ShaderNodeMapRange")
    map_tr.inputs["From Min"].default_value = 0.45
    map_tr.inputs["From Max"].default_value = 0.95
    map_tr.inputs["To Min"].default_value = 0.0
    map_tr.inputs["To Max"].default_value = 0.42
    map_tr.clamp = True
    nt.links.new(attr_crest.outputs["Fac"], map_tr.inputs["Value"])
    nt.links.new(map_tr.outputs["Result"], bsdf_water.inputs["Transmission Weight"])

    # Multi-scale Wind-Driven Micro-Capillary Ripples (2 octaves of stretched ocean chop bump!)
    map_rip1 = nt.nodes.new("ShaderNodeMapping")
    map_rip1.inputs["Scale"].default_value = (0.28, 0.16, 0.25)
    nt.links.new(vec_add_p.outputs["Vector"], map_rip1.inputs["Vector"])

    n_rip1 = nt.nodes.new("ShaderNodeTexNoise")
    n_rip1.noise_type = 'FBM'
    n_rip1.inputs["Scale"].default_value = 1.4
    n_rip1.inputs["Detail"].default_value = 8.0
    n_rip1.inputs["Roughness"].default_value = 0.56
    nt.links.new(map_rip1.outputs["Vector"], n_rip1.inputs["Vector"])

    map_rip2 = nt.nodes.new("ShaderNodeMapping")
    map_rip2.inputs["Scale"].default_value = (1.35, 0.85, 1.0)
    nt.links.new(vec_add_p.outputs["Vector"], map_rip2.inputs["Vector"])

    n_rip2 = nt.nodes.new("ShaderNodeTexNoise")
    n_rip2.inputs["Scale"].default_value = 2.6
    n_rip2.inputs["Detail"].default_value = 6.0
    n_rip2.inputs["Roughness"].default_value = 0.60
    nt.links.new(map_rip2.outputs["Vector"], n_rip2.inputs["Vector"])

    bump_r1 = nt.nodes.new("ShaderNodeBump")
    bump_r1.inputs["Strength"].default_value = 0.32
    bump_r1.inputs["Distance"].default_value = 0.18
    nt.links.new(n_rip1.outputs["Fac"], bump_r1.inputs["Height"])

    bump_r2 = nt.nodes.new("ShaderNodeBump")
    bump_r2.inputs["Strength"].default_value = 0.18
    bump_r2.inputs["Distance"].default_value = 0.04
    nt.links.new(n_rip2.outputs["Fac"], bump_r2.inputs["Height"])
    nt.links.new(bump_r1.outputs["Normal"], bump_r2.inputs["Normal"])
    nt.links.new(bump_r2.outputs["Normal"], bsdf_water.inputs["Normal"])

    # Lacy Wind-Streaked Ocean Foam & Whitewater Webbing
    # Wind stretches foam streaks along +Y!
    map_fstreak = nt.nodes.new("ShaderNodeMapping")
    map_fstreak.inputs["Scale"].default_value = (0.38, 0.095, 0.25)
    nt.links.new(vec_add_p.outputs["Vector"], map_fstreak.inputs["Vector"])

    n_foam_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_foam_streak.inputs["Scale"].default_value = 1.8
    n_foam_streak.inputs["Detail"].default_value = 9.0
    n_foam_streak.inputs["Roughness"].default_value = 0.65
    n_foam_streak.inputs["Distortion"].default_value = 1.15
    nt.links.new(map_fstreak.outputs["Vector"], n_foam_streak.inputs["Vector"])

    vor_lace = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_lace.feature = 'DISTANCE_TO_EDGE'
    vor_lace.inputs["Scale"].default_value = 0.65
    nt.links.new(vec_add_p.outputs["Vector"], vor_lace.inputs["Vector"])

    # Combine geometry foam_mask + wind streaks + lacy cellular bubbles
    mult_f1 = nt.nodes.new("ShaderNodeMath")
    mult_f1.operation = 'MULTIPLY'
    nt.links.new(attr_foam.outputs["Fac"], mult_f1.inputs[0])
    nt.links.new(n_foam_streak.outputs["Fac"], mult_f1.inputs[1])

    # Add subtle ambient storm foam streaks across dark ocean surface!
    ramp_amb_streak = nt.nodes.new("ShaderNodeValToRGB")
    ramp_amb_streak.color_ramp.elements[0].position = 0.66
    ramp_amb_streak.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_amb_streak.color_ramp.elements[1].position = 0.84
    ramp_amb_streak.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1.0)
    nt.links.new(n_foam_streak.outputs["Fac"], ramp_amb_streak.inputs["Fac"])

    ramp_f_main = nt.nodes.new("ShaderNodeValToRGB")
    ramp_f_main.color_ramp.elements[0].position = 0.14
    ramp_f_main.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_f_main.color_ramp.elements[1].position = 0.44
    ramp_f_main.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(mult_f1.outputs["Value"], ramp_f_main.inputs["Fac"])

    max_foam = nt.nodes.new("ShaderNodeMath")
    max_foam.operation = 'MAXIMUM'
    nt.links.new(ramp_f_main.outputs["Color"], max_foam.inputs[0])
    nt.links.new(ramp_amb_streak.outputs["Color"], max_foam.inputs[1])
    nt.links.new(max_foam.outputs["Value"], mix_wf.inputs["Factor"])

    # Frothy Sea Foam BSDF (cool bluish-white aerated foam with fine bubble bump + SSS)
    bsdf_foam.inputs["Base Color"].default_value = (0.76, 0.84, 0.88, 1.0)
    bsdf_foam.inputs["Roughness"].default_value = 0.58
    bsdf_foam.inputs["Subsurface Weight"].default_value = 0.38
    bsdf_foam.inputs["Subsurface Scale"].default_value = 0.35
    bsdf_foam.inputs["Coat Weight"].default_value = 0.35
    bsdf_foam.inputs["Coat Roughness"].default_value = 0.12
    bump_fm = nt.nodes.new("ShaderNodeBump")
    bump_fm.inputs["Strength"].default_value = 0.42
    bump_fm.inputs["Distance"].default_value = 0.06
    nt.links.new(vor_lace.outputs["Distance"], bump_fm.inputs["Height"])
    nt.links.new(bump_fm.outputs["Normal"], bsdf_foam.inputs["Normal"])
    mats["ocean"] = mat_ocean

    # 2. Mantaflow Impact Liquid Water Shader (Violently Aerated Whitewater + Glossy Translucent Sheets!)
    mat_fluid = bpy.data.materials.new("Mat_Impact_Liquid_Water")
    nt = mat_fluid.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf_fl = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_fm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_fl = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(bsdf_fl.outputs["BSDF"], mix_fl.inputs[1])
    nt.links.new(bsdf_fm.outputs["BSDF"], mix_fl.inputs[2])
    nt.links.new(mix_fl.outputs["Shader"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # High-energy turbulent liquid is dark glossy translucent sea-green at core,
    # transitioning to bright aerated whitewater froth at upper splash sheets & thin edges!
    bsdf_fl.inputs["Base Color"].default_value = (0.045, 0.155, 0.175, 1.0)
    bsdf_fl.inputs["Roughness"].default_value = 0.04
    bsdf_fl.inputs["IOR"].default_value = 1.333
    bsdf_fl.inputs["Transmission Weight"].default_value = 0.55
    bsdf_fl.inputs["Subsurface Weight"].default_value = 0.45
    bsdf_fl.inputs["Subsurface Radius"].default_value = (0.22, 0.85, 0.82)
    bsdf_fl.inputs["Subsurface Scale"].default_value = 1.2
    bsdf_fl.inputs["Coat Weight"].default_value = 0.75
    bsdf_fl.inputs["Coat Roughness"].default_value = 0.02

    n_aer = nt.nodes.new("ShaderNodeTexNoise")
    n_aer.inputs["Scale"].default_value = 0.42
    n_aer.inputs["Detail"].default_value = 8.0
    n_aer.inputs["Roughness"].default_value = 0.64
    nt.links.new(geom.outputs["Position"], n_aer.inputs["Vector"])

    # Higher splash plumes (Z > 12m) & pointy curvature become intensely aerated white foam!
    map_z_aer = nt.nodes.new("ShaderNodeMapRange")
    map_z_aer.inputs["From Min"].default_value = 4.0
    map_z_aer.inputs["From Max"].default_value = 28.0
    map_z_aer.inputs["To Min"].default_value = 0.28
    map_z_aer.inputs["To Max"].default_value = 0.96
    map_z_aer.clamp = True
    nt.links.new(sep.outputs["Z"], map_z_aer.inputs["Value"])

    # Pointiness highlights thin edges & splashing crowns with lacy white froth
    map_pt = nt.nodes.new("ShaderNodeMapRange")
    map_pt.inputs["From Min"].default_value = 0.48
    map_pt.inputs["From Max"].default_value = 0.62
    map_pt.clamp = True
    nt.links.new(geom.outputs["Pointiness"], map_pt.inputs["Value"])

    add_aer = nt.nodes.new("ShaderNodeMath")
    add_aer.operation = 'ADD'
    nt.links.new(map_z_aer.outputs["Result"], add_aer.inputs[0])
    nt.links.new(map_pt.outputs["Result"], add_aer.inputs[1])

    mult_aer = nt.nodes.new("ShaderNodeMath")
    mult_aer.operation = 'MULTIPLY'
    nt.links.new(add_aer.outputs["Value"], mult_aer.inputs[0])
    nt.links.new(n_aer.outputs["Fac"], mult_aer.inputs[1])

    ramp_aer = nt.nodes.new("ShaderNodeValToRGB")
    ramp_aer.color_ramp.elements[0].position = 0.16
    ramp_aer.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_aer.color_ramp.elements[1].position = 0.56
    ramp_aer.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(mult_aer.outputs["Value"], ramp_aer.inputs["Fac"])
    nt.links.new(ramp_aer.outputs["Color"], mix_fl.inputs["Factor"])

    bsdf_fm.inputs["Base Color"].default_value = (0.82, 0.89, 0.93, 1.0)
    bsdf_fm.inputs["Roughness"].default_value = 0.48
    bsdf_fm.inputs["Subsurface Weight"].default_value = 0.55
    bsdf_fm.inputs["Subsurface Scale"].default_value = 0.45
    bsdf_fm.inputs["Coat Weight"].default_value = 0.45
    bsdf_fm.inputs["Coat Roughness"].default_value = 0.08

    b_fl = nt.nodes.new("ShaderNodeBump")
    b_fl.inputs["Strength"].default_value = 0.25
    b_fl.inputs["Distance"].default_value = 0.08
    nt.links.new(n_aer.outputs["Fac"], b_fl.inputs["Height"])
    nt.links.new(b_fl.outputs["Normal"], bsdf_fl.inputs["Normal"])
    nt.links.new(b_fl.outputs["Normal"], bsdf_fm.inputs["Normal"])
    mats["impact_fluid"] = mat_fluid

    # 3. Spray Droplets Material (sparkling backlit translucent water beads)
    mat_drop = bpy.data.materials.new("Mat_Water_Droplets")
    nt = mat_drop.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.94, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.55
    bsdf.inputs["Subsurface Weight"].default_value = 0.45
    bsdf.inputs["Subsurface Scale"].default_value = 0.25
    bsdf.inputs["Alpha"].default_value = 0.85
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["droplets"] = mat_drop

    # 4. Foam & Bubble Particles Material (aerated bright sea foam)
    mat_fp = bpy.data.materials.new("Mat_Foam_Particles")
    nt = mat_fp.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.85, 0.92, 0.95, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Subsurface Weight"].default_value = 0.60
    bsdf.inputs["Subsurface Scale"].default_value = 0.35
    bsdf.inputs["Alpha"].default_value = 0.78
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["foam_particles"] = mat_fp

    # 5. Volumetric Impact Spray Mist Plumes (catching the golden beam & lightning!)
    mat_smist = bpy.data.materials.new("Mat_Impact_Spray_Mist")
    nt = mat_smist.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.86, 0.92, 0.96, 1.0)
    pvol.inputs["Anisotropy"].default_value = 0.52
    nt.links.new(pvol.outputs["Volume"], out.inputs["Volume"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = 'LENGTH'
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    map_ed = nt.nodes.new("ShaderNodeMapRange")
    map_ed.inputs["From Min"].default_value = 0.25
    map_ed.inputs["From Max"].default_value = 0.98
    map_ed.inputs["To Min"].default_value = 1.0
    map_ed.inputs["To Max"].default_value = 0.0
    map_ed.clamp = True
    nt.links.new(vlen.outputs["Value"], map_ed.inputs["Value"])

    n_sp = nt.nodes.new("ShaderNodeTexNoise")
    n_sp.inputs["Scale"].default_value = 2.8
    n_sp.inputs["Detail"].default_value = 6.0
    n_sp.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_sp.inputs["Vector"])

    ramp_sp = nt.nodes.new("ShaderNodeValToRGB")
    ramp_sp.color_ramp.elements[0].position = 0.32
    ramp_sp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_sp.color_ramp.elements[1].position = 0.72
    ramp_sp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_sp.outputs["Fac"], ramp_sp.inputs["Fac"])

    # Animated density scalar driven per plume (keyframed cleanly!)
    val_dens = nt.nodes.new("ShaderNodeValue")
    val_dens.name = "Mist_Plume_Density"
    val_dens.outputs[0].default_value = 0.0

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = 'MULTIPLY'
    nt.links.new(map_ed.outputs["Result"], m1.inputs[0])
    nt.links.new(ramp_sp.outputs["Color"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = 'MULTIPLY'
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(val_dens.outputs["Value"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], pvol.inputs["Density"])
    mats["spray_mist"] = mat_smist

    return mats


# ---------------------------------------------------------------------------
# Adaptive Seamless Horizon-to-Horizon Ocean Mesh + Geometry Nodes Wave Engine
# ---------------------------------------------------------------------------
def build_adaptive_ocean_mesh(col, mat_ocean):
    """Build a single seamless 2000m x 2000m ocean mesh with hyperbolic vertex clustering
    so the hero zone (-140..140 X, -220..120 Y) has ~0.85-1.3m resolution while
    stretching smoothly all the way to the storm horizon with ZERO tile seams!"""
    nx = 250
    ny = 310
    half_extent = 1050.0

    def map_coord(u, stretch=3.6, center_shift=0.0):
        # u in [-1, 1] -> dense near 0, exponential stretch to +/- half_extent
        raw = math.sinh(u * stretch) / math.sinh(stretch)
        return raw * half_extent + center_shift

    bm = bmesh.new()
    grid = []
    for iy in range(ny):
        vy_u = -1.0 + 2.0 * iy / float(ny - 1)
        # Shift highest density slightly toward -Y (wave approach path!)
        y = map_coord(vy_u, stretch=3.45, center_shift=-35.0)
        row = []
        for ix in range(nx):
            vx_u = -1.0 + 2.0 * ix / float(nx - 1)
            x = map_coord(vx_u, stretch=3.65, center_shift=0.0)
            row.append(bm.verts.new((x, y, 0.0)))
        grid.append(row)

    for iy in range(ny - 1):
        r0 = grid[iy]
        r1 = grid[iy + 1]
        for ix in range(nx - 1):
            bm.faces.new((r0[ix], r0[ix + 1], r1[ix + 1], r1[ix]))

    ocean_obj = create_mesh_object("Ocean_Hero_Surface", bm, col, mat_ocean, smooth=True)
    return ocean_obj


def add_ocean_and_rogue_wave_geonodes(ocean_obj):
    """Build pure Geometry Nodes modifier implementing:
    1) 7 non-commensurate directional Gerstner storm waves (trochoidal sharp crests, zero repetition!)
    2) Seamless 35.5-meter plunging curling rogue wave emerging out of the ocean
    3) High-frequency turbulent crest ridges & ragged breaking lip
    4) Gentle wake/parting relief right inside solid tower footprint so Mantaflow splash dominates
    5) Stored attributes: 'foam_mask' & 'crest_mask' for realistic translucent lip & foam shading!"""

    ng = bpy.data.node_groups.new("GN_Storm_Ocean_And_35m_Wave", 'GeometryNodeTree')

    # Group interface sockets (clean geometry in/out; animated drivers via named Value nodes!)
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

    nodes = ng.nodes
    links = ng.links

    val_t_node = nodes.new("ShaderNodeValue")
    val_t_node.name = "Val_PhysTime"
    val_yc_node = nodes.new("ShaderNodeValue")
    val_yc_node.name = "Val_WaveCrestY"
    val_wh_node = nodes.new("ShaderNodeValue")
    val_wh_node.name = "Val_WaveHeight"
    val_curl_node = nodes.new("ShaderNodeValue")
    val_curl_node.name = "Val_WaveCurl"

    def add_math(op, a=None, b=None, clamp=False):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        if a is not None:
            if isinstance(a, (int, float)):
                n.inputs[0].default_value = float(a)
            else:
                links.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, (int, float)):
                n.inputs[1].default_value = float(b)
            else:
                links.new(b, n.inputs[1])
        return n.outputs["Value"]

    def add_vec_math(op, a=None, b=None, scale=None):
        n = nodes.new("ShaderNodeVectorMath")
        n.operation = op
        if a is not None:
            if isinstance(a, tuple):
                n.inputs[0].default_value = a
            else:
                links.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, tuple):
                n.inputs[1].default_value = b
            else:
                links.new(b, n.inputs[1])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = float(scale)
            else:
                links.new(scale, n.inputs["Scale"])
        return n.outputs[0]

    def add_map_range(val, fmin, fmax, tmin, tmax, clamp=True, interp='LINEAR'):
        n = nodes.new("ShaderNodeMapRange")
        n.clamp = clamp
        n.interpolation_type = interp
        links.new(val, n.inputs["Value"])
        n.inputs["From Min"].default_value = float(fmin)
        n.inputs["From Max"].default_value = float(fmax)
        n.inputs["To Min"].default_value = float(tmin)
        n.inputs["To Max"].default_value = float(tmax)
        return n.outputs["Result"]

    gin = nodes.new("NodeGroupInput")
    gout = nodes.new("NodeGroupOutput")
    pos_node = nodes.new("GeometryNodeInputPosition")
    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    links.new(pos_node.outputs["Position"], sep_pos.inputs["Vector"])

    px = sep_pos.outputs["X"]
    py = sep_pos.outputs["Y"]
    t_in = val_t_node.outputs["Value"]
    yc_in = val_yc_node.outputs["Value"]
    wh_in = val_wh_node.outputs["Value"]
    curl_in = val_curl_node.outputs["Value"]

    # -----------------------------------------------------------------------
    # PART 1: 7 Multi-Directional Crossing Storm Gerstner Waves
    # (dx, dy, wavelength, amplitude, steepness, phase_offset)
    # -----------------------------------------------------------------------
    gerstner_trains = [
        (0.12,  0.99,  128.0, 2.95, 0.58, 0.3),   # Primary violent storm swell (+Y)
        (-0.34, 0.94,  82.0,  2.15, 0.62, 1.7),   # Crossing NW swell
        (0.48,  0.88,  53.0,  1.45, 0.65, 2.9),   # Crossing NE swell
        (-0.62, 0.78,  34.0,  0.95, 0.68, 4.1),   # Medium steep storm chop
        (0.76,  0.65,  21.5,  0.62, 0.65, 0.8),   # Cross-wind sharp chop
        (-0.18, 0.98,  13.2,  0.38, 0.60, 5.2),   # Rapid high-energy wind wave
        (0.88, -0.47,  9.4,   0.24, 0.55, 2.1),   # Reflected chaotic rebound chop
    ]

    sum_gx = None
    sum_gy = None
    sum_gz = None
    sum_g_foam = None

    for dx_dir, dy_dir, wl, amp, steep, ph0 in gerstner_trains:
        k = (2.0 * math.pi) / wl
        # Deep-water dispersion relation: omega = sqrt(g * k)
        omega = math.sqrt(9.81 * k)
        q_amp = (steep / k) * 0.45  # pinched sharp crest without self-intersection

        # phase = k * (dx * x + dy * y) - omega * t + ph0
        kx = add_math('MULTIPLY', px, k * dx_dir)
        ky = add_math('MULTIPLY', py, k * dy_dir)
        kdot = add_math('ADD', kx, ky)
        wt = add_math('MULTIPLY', t_in, omega)
        ph = add_math('ADD', add_math('SUBTRACT', kdot, wt), ph0)

        s_ph = add_math('SINE', ph)
        c_ph = add_math('COSINE', ph)

        # Trochoidal displacement: horizontal push = -q * dir * sin(ph), vertical = amp * cos(ph)
        wx = add_math('MULTIPLY', s_ph, -q_amp * dx_dir)
        wy = add_math('MULTIPLY', s_ph, -q_amp * dy_dir)
        wz = add_math('MULTIPLY', c_ph, amp)
        # Whitecap foam contribution on sharp crests (cos(ph) > 0.65)
        wf = add_math('POWER', add_math('MAXIMUM', c_ph, 0.0), 4.0)
        wf_weighted = add_math('MULTIPLY', wf, amp * 0.16)

        sum_gx = wx if sum_gx is None else add_math('ADD', sum_gx, wx)
        sum_gy = wy if sum_gy is None else add_math('ADD', sum_gy, wy)
        sum_gz = wz if sum_gz is None else add_math('ADD', sum_gz, wz)
        sum_g_foam = wf_weighted if sum_g_foam is None else add_math('ADD', sum_g_foam, wf_weighted)

    # Add multi-octave 3D turbulent noise chop on top of Gerstner waves
    comb_n_in = nodes.new("ShaderNodeCombineXYZ")
    links.new(add_math('MULTIPLY', px, 0.045), comb_n_in.inputs["X"])
    links.new(add_math('SUBTRACT', add_math('MULTIPLY', py, 0.045), add_math('MULTIPLY', t_in, 0.22)), comb_n_in.inputs["Y"])
    links.new(add_math('MULTIPLY', t_in, 0.18), comb_n_in.inputs["Z"])

    n_chop = nodes.new("ShaderNodeTexNoise")
    n_chop.inputs["Scale"].default_value = 1.6
    n_chop.inputs["Detail"].default_value = 5.0
    n_chop.inputs["Roughness"].default_value = 0.58
    links.new(comb_n_in.outputs["Vector"], n_chop.inputs["Vector"])
    chop_z = add_math('MULTIPLY', add_math('SUBTRACT', n_chop.outputs["Fac"], 0.5), 2.8)
    sum_gz = add_math('ADD', sum_gz, chop_z)

    # -----------------------------------------------------------------------
    # PART 2: Colossal 35.5-Meter Curling Plunging Rogue Wave
    # -----------------------------------------------------------------------
    # Organic curved wave crest line along X (gently bowed amphitheater wall + natural undulations)
    x_sq = add_math('MULTIPLY', px, px)
    bow = add_math('MULTIPLY', x_sq, -0.00032)
    und1 = add_math('MULTIPLY', add_math('SINE', add_math('ADD', add_math('MULTIPLY', px, 0.018), 0.6)), 4.5)
    und2 = add_math('MULTIPLY', add_math('SINE', add_math('ADD', add_math('MULTIPLY', px, 0.048), -1.1)), 2.2)
    y_crest_local = add_math('ADD', add_math('ADD', yc_in, bow), add_math('ADD', und1, und2))

    # Signed distance ahead (+) / behind (-) the rogue wave crest
    d_signed = add_math('SUBTRACT', py, y_crest_local)

    # Asymmetric rogue wave profile:
    # - Steep concave front wall (sigma_front = 17.5m for d > 0)
    # - Long heavy sloping back (sigma_back = 58.0m for d <= 0)
    is_front = add_math('GREATER_THAN', d_signed, 0.0)
    sigma = add_math('SUBTRACT', 58.0, add_math('MULTIPLY', is_front, 40.5))
    d_norm = add_math('DIVIDE', d_signed, sigma)
    u_bell = add_math('EXPONENT', add_math('MULTIPLY', add_math('MULTIPLY', d_norm, d_norm), -1.18))

    # Deep suction trough right ahead of the breaking face (d in [+14..+68m])
    d_trough = add_math('DIVIDE', add_math('SUBTRACT', d_signed, 34.0), 21.0)
    trough_env = add_math('EXPONENT', add_math('MULTIPLY', add_math('MULTIPLY', d_trough, d_trough), -1.0))
    trough_drop = add_math('MULTIPLY', trough_env, add_math('MULTIPLY', wh_in, -0.15))

    # Organic lateral envelope along X (max = 1.00 right around hero X=0, broad wall across horizon!)
    x_env_arg = add_math('DIVIDE', px, 235.0)
    lat_gauss = add_math('EXPONENT', add_math('MULTIPLY', add_math('MULTIPLY', x_env_arg, x_env_arg), -0.85))
    h_mod_noise = add_math('MULTIPLY', add_math('SINE', add_math('ADD', add_math('MULTIPLY', px, 0.036), 0.4)), 0.05)
    lat_factor = add_math('ADD', add_math('ADD', 0.40, add_math('MULTIPLY', lat_gauss, 0.55)), h_mod_noise)

    # Local crest elevation u_eff in [0..1]
    u_eff = add_math('MULTIPLY', u_bell, lat_factor)

    # Vertical wave lift calibrated so true peak Z reaches ~35-37m (right up to lighthouse gallery!)
    u_sharp = add_math('POWER', add_math('MAXIMUM', u_eff, 0.0), 1.15)
    wave_z_main = add_math('MULTIPLY', add_math('MULTIPLY', wh_in, 0.90), u_sharp)

    # Ragged wind-ripped irregular ridge noise sculpted right onto the steep wave face & lip!
    comb_wn = nodes.new("ShaderNodeCombineXYZ")
    links.new(add_math('MULTIPLY', px, 0.075), comb_wn.inputs["X"])
    links.new(add_math('MULTIPLY', d_signed, 0.095), comb_wn.inputs["Y"])
    links.new(add_math('MULTIPLY', t_in, 0.35), comb_wn.inputs["Z"])
    n_wface = nodes.new("ShaderNodeTexNoise")
    n_wface.noise_type = 'MULTIFRACTAL'
    n_wface.inputs["Scale"].default_value = 1.45
    n_wface.inputs["Detail"].default_value = 6.0
    n_wface.inputs["Roughness"].default_value = 0.65
    links.new(comb_wn.outputs["Vector"], n_wface.inputs["Vector"])

    wface_turb = add_math('MULTIPLY', add_math('SUBTRACT', n_wface.outputs["Fac"], 0.48), add_math('MULTIPLY', u_sharp, 3.4))

    # TRUE PLUNGING BREAKER CURL (Overhanging Hollow Barrel Lip, capped cleanly at +14.5m forward!)
    u_curl_pow = add_math('POWER', add_math('MAXIMUM', u_eff, 0.0), 2.15)
    front_bias = add_map_range(d_signed, -24.0, 10.0, 0.25, 1.0, clamp=True, interp='SMOOTHSTEP')
    lip_jagged = add_math('ADD', 0.85, add_math('MULTIPLY', n_wface.outputs["Fac"], 0.22))
    curl_push_y = add_math(
        'MULTIPLY',
        add_math('MULTIPLY', curl_in, 14.2),
        add_math('MULTIPLY', u_curl_pow, add_math('MULTIPLY', front_bias, lip_jagged))
    )

    # Plunging downward hook right at the overhanging crest tip (u_eff > 0.70 and d > -4m)
    tip_u = add_map_range(u_eff, 0.68, 0.98, 0.0, 1.0, clamp=True, interp='SMOOTHSTEP')
    tip_front = add_map_range(d_signed, -5.0, 9.0, 0.0, 1.0, clamp=True, interp='SMOOTHSTEP')
    curl_hook_z = add_math(
        'MULTIPLY',
        add_math('MULTIPLY', curl_in, -5.8),
        add_math('MULTIPLY', add_math('POWER', tip_u, 1.8), tip_front)
    )

    # Dampen ambient Gerstner vertical chop smoothly on top of the massive rogue wall so total Z stays ~35-37m!
    gerstner_z_damp = add_math('SUBTRACT', 1.0, add_math('MULTIPLY', u_bell, 0.65))
    sum_gz_damped = add_math('MULTIPLY', sum_gz, gerstner_z_damp)

    # -----------------------------------------------------------------------
    # PART 3: Clean Tower Interior Wake Relief
    # -----------------------------------------------------------------------
    r_tower_xy = add_math('SQRT', add_math('ADD', add_math('MULTIPLY', px, px), add_math('MULTIPLY', py, py)))
    tower_mask = add_map_range(r_tower_xy, 4.2, 11.5, 0.30, 1.0, clamp=True, interp='SMOOTHSTEP')

    total_wave_z = add_math('MULTIPLY', add_math('ADD', add_math('ADD', wave_z_main, wface_turb), curl_hook_z), tower_mask)
    final_dx = sum_gx
    final_dy = add_math('ADD', sum_gy, add_math('MULTIPLY', curl_push_y, tower_mask))
    final_dz = add_math('ADD', add_math('ADD', sum_gz_damped, total_wave_z), trough_drop)

    # Combine displacement vector & apply Set Position
    comb_disp = nodes.new("ShaderNodeCombineXYZ")
    links.new(final_dx, comb_disp.inputs["X"])
    links.new(final_dy, comb_disp.inputs["Y"])
    links.new(final_dz, comb_disp.inputs["Z"])

    set_pos = nodes.new("GeometryNodeSetPosition")
    links.new(gin.outputs["Geometry"], set_pos.inputs["Geometry"])
    links.new(comb_disp.outputs["Vector"], set_pos.inputs["Offset"])

    # -----------------------------------------------------------------------
    # PART 4: Store Shader Attributes ('crest_mask' and 'foam_mask')
    # -----------------------------------------------------------------------
    # crest_mask: high on the thin upper third of the 35m curling wave (drives emerald translucency!)
    crest_raw = add_map_range(u_eff, 0.42, 0.94, 0.0, 1.0, clamp=True, interp='SMOOTHSTEP')
    crest_height_scale = add_map_range(wh_in, 12.0, 32.0, 0.15, 1.0, clamp=True)
    crest_attr = add_math('MULTIPLY', crest_raw, crest_height_scale)

    # foam_mask: combines Gerstner whitecaps + massive churning foam on curling wave lip/face
    # + violent roaring whitewater surf collar around the rocky island (r < 34m)!
    island_collar = add_map_range(r_tower_xy, 14.0, 36.0, 1.0, 0.0, clamp=True, interp='SMOOTHSTEP')
    wave_lip_foam = add_math('MULTIPLY', add_map_range(u_eff, 0.55, 0.95, 0.0, 1.25, clamp=True), add_math('ADD', 0.35, curl_in))
    foam_total = add_math(
        'MINIMUM',
        add_math('ADD', add_math('ADD', sum_g_foam, wave_lip_foam), add_math('MULTIPLY', island_collar, 0.95)),
        1.0
    )

    store_crest = nodes.new("GeometryNodeStoreNamedAttribute")
    store_crest.data_type = 'FLOAT'
    store_crest.domain = 'POINT'
    store_crest.inputs["Name"].default_value = "crest_mask"
    links.new(set_pos.outputs["Geometry"], store_crest.inputs["Geometry"])
    links.new(crest_attr, store_crest.inputs["Value"])

    store_foam = nodes.new("GeometryNodeStoreNamedAttribute")
    store_foam.data_type = 'FLOAT'
    store_foam.domain = 'POINT'
    store_foam.inputs["Name"].default_value = "foam_mask"
    links.new(store_crest.outputs["Geometry"], store_foam.inputs["Geometry"])
    links.new(foam_total, store_foam.inputs["Value"])

    links.new(store_foam.outputs["Geometry"], gout.inputs["Geometry"])

    # Attach modifier to Ocean_Hero_Surface
    mod = ocean_obj.modifiers.new("Storm_Ocean_GN", 'NODES')
    mod.node_group = ng

    # Keyframe the ocean & 35m wave across all 1,800 frames (every 5 frames, smooth interpolation!)
    sample_frames = list(range(config.FRAME_START, config.FRAME_END + 1, 5))
    if config.FRAME_END not in sample_frames:
        sample_frames.append(config.FRAME_END)

    for f in sample_frames:
        tp = config.phys_time(f)
        yc = config.wave_crest_y(f)
        wh = config.wave_height_at_y(yc)
        cf = config.wave_curl_factor(yc)

        val_t_node.outputs[0].default_value = tp
        val_t_node.outputs[0].keyframe_insert("default_value", frame=f)

        val_yc_node.outputs[0].default_value = yc
        val_yc_node.outputs[0].keyframe_insert("default_value", frame=f)

        val_wh_node.outputs[0].default_value = wh
        val_wh_node.outputs[0].keyframe_insert("default_value", frame=f)

        val_curl_node.outputs[0].default_value = cf
        val_curl_node.outputs[0].keyframe_insert("default_value", frame=f)

    # Also animate Ocean_Shader_Time on water material for drifting capillary ripples & foam streaks
    mat_ocean = ocean_obj.data.materials[0]
    val_t = mat_ocean.node_tree.nodes.get("Ocean_Shader_Time")
    if val_t:
        for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
            val_t.outputs[0].default_value = config.phys_time(f)
            val_t.outputs[0].keyframe_insert("default_value", frame=f)
        val_t.outputs[0].default_value = config.phys_time(config.FRAME_END)
        val_t.outputs[0].keyframe_insert("default_value", frame=config.FRAME_END)

    return mod


# ---------------------------------------------------------------------------
# Wind-Torn Spindrift & Ambient Crashing Surf Spray (Geometry Nodes!)
# ---------------------------------------------------------------------------
def build_crest_spindrift_and_ambient_surf(col, mats):
    """Create:
    1) Wave_Crest_Spindrift: thousands of wind-ripped spray droplets flying continuously
       off the top lip of the approaching 35m wave throughout Scenes 2, 3, and 4!
    2) Island_Surf_Spray: continuous violent sea spray bursting up from the dark basalt
       prow throughout Scenes 1–3 before the mega-wave arrives."""

    # Small droplet instance mesh (shared)
    bm_d = bmesh.new()
    bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=0.14)
    drop_inst = create_mesh_object("Inst_Spray_Droplet", bm_d, col, mats["droplets"], smooth=True)
    drop_inst.hide_render = True
    drop_inst.hide_viewport = True
    drop_inst.location = (0, 0, -500)

    bm_f = bmesh.new()
    bmesh.ops.create_icosphere(bm_f, subdivisions=1, radius=0.22)
    foam_inst = create_mesh_object("Inst_Foam_Globule", bm_f, col, mats["foam_particles"], smooth=True)
    foam_inst.hide_render = True
    foam_inst.hide_viewport = True
    foam_inst.location = (0, 0, -500)

    # Build Wave Crest Spindrift Emitter Strip (follows the 35m crest!)
    bm_strip = bmesh.new()
    # A 160m wide, 6m thick emitter band riding right along the curling wave crest
    nx_s = 64
    for i in range(nx_s):
        x = -85.0 + 170.0 * (i / float(nx_s - 1))
        # Match curved wave crest profile along X
        y_bow = -0.00038 * x * x + 7.5 * math.sin(0.019 * x + 0.6) + 3.5 * math.sin(0.052 * x - 1.1)
        z_lat = 0.42 + 0.60 * math.exp(-((x / 230.0) ** 2)) + 0.08 * math.sin(0.036 * x + 0.4)
        # Emit along crest arc
        v0 = bm_strip.verts.new((x, y_bow - 2.0, z_lat * 32.0))
        v1 = bm_strip.verts.new((x, y_bow + 4.0, z_lat * 31.0))
        if i > 0:
            bm_strip.faces.new((prev_v0, v0, v1, prev_v1))
        prev_v0, prev_v1 = v0, v1

    spindrift_obj = create_mesh_object("Wave_Crest_Spindrift", bm_strip, col, mats["droplets"], smooth=False)
    spindrift_obj.show_instancer_for_render = False
    spindrift_obj.show_instancer_for_viewport = False

    # Animate emitter following the curling wave crest position & height!
    for f in range(config.FRAME_START, config.FRAME_END + 1, 5):
        yc = config.wave_crest_y(f)
        wh = config.wave_height_at_y(yc)
        cf = config.wave_curl_factor(yc)
        spindrift_obj.location = (0.0, yc + cf * 12.5, 0.0)
        spindrift_obj.scale = (1.0, 1.0, max(0.12, (wh / 35.5) * (1.0 - 0.12 * cf)))
        spindrift_obj.keyframe_insert("location", frame=f)
        spindrift_obj.keyframe_insert("scale", frame=f)

    # Particle system blowing thick wind-sheared spindrift plumes off the wave lip!
    ps_mod = spindrift_obj.modifiers.new("Spindrift_PS", 'PARTICLE_SYSTEM')
    ps = ps_mod.particle_system
    pset = ps.settings
    pset.count = 28000
    pset.frame_start = 200
    pset.frame_end = 1350
    pset.lifetime = 85
    pset.lifetime_random = 0.45
    pset.emit_from = 'FACE'
    pset.normal_factor = 3.5
    pset.object_align_factor = (2.5, 22.0, 5.5)  # fierce gale blowing spindrift forward & up!
    pset.factor_random = 6.5
    pset.effector_weights.gravity = 0.35
    pset.render_type = 'OBJECT'
    pset.instance_object = drop_inst
    pset.particle_size = 1.1
    pset.size_random = 0.72
    pset.use_scale_instance = True

    # Continuous ambient wave-battered rock spray emitter (active Scenes 1–3 & 5!)
    bm_surf = bmesh.new()
    # Semicircular rocky prow around Y = -18..-8m, X = -18..+18m
    for i in range(28):
        ang = math.radians(-165 + i * (150.0 / 27.0))
        r = 16.5 + 2.5 * math.sin(i * 1.3)
        x = r * math.cos(ang)
        y = r * math.sin(ang)
        v0 = bm_surf.verts.new((x, y, 2.5))
        v1 = bm_surf.verts.new((x * 0.85, y * 0.85, 5.5))
        if i > 0:
            bm_surf.faces.new((pv0, v0, v1, pv1))
        pv0, pv1 = v0, v1
    surf_obj = create_mesh_object("Island_Ambient_Surf_Spray", bm_surf, col, mats["foam_particles"], smooth=False)
    surf_obj.show_instancer_for_render = False
    surf_obj.show_instancer_for_viewport = False

    ps2_mod = surf_obj.modifiers.new("RockSurf_PS", 'PARTICLE_SYSTEM')
    ps2 = ps2_mod.particle_system
    pset2 = ps2.settings
    pset2.count = 36000
    pset2.frame_start = 1
    pset2.frame_end = 1800
    pset2.lifetime = 95
    pset2.lifetime_random = 0.50
    pset2.emit_from = 'FACE'
    pset2.normal_factor = 4.5
    pset2.object_align_factor = (2.2, 12.5, 11.5)  # violently splashing upward & leeward!
    pset2.factor_random = 7.5
    pset2.effector_weights.gravity = 0.75
    pset2.render_type = 'OBJECT'
    pset2.instance_object = foam_inst
    pset2.particle_size = 1.25
    pset2.size_random = 0.75
    pset2.use_scale_instance = True

    return drop_inst, foam_inst


# ---------------------------------------------------------------------------
# REAL Mantaflow FLIP Impact Fluid Simulation + Volumetric Impact Mist Plumes
# ---------------------------------------------------------------------------
def build_mantaflow_fluid_sim(col_fluid, mats, drop_inst, foam_inst):
    """Build genuine high-resolution Mantaflow FLIP liquid simulation colliding with
    the exact lighthouse & rocky island geometry, producing splitting liquid sheets,
    50m explosive splash plumes, physical Spray/Foam/Bubble particles, and realistic
    rock-ledge drainage waterfalls across Scene 4 & Scene 5!"""

    # 1. Build clean watertight Fluid_Collider_Proxy matching Island + Boulders + Lighthouse + Cottage
    bm_col = bmesh.new()

    # Copy Basalt_Island_Hero + Island_Basalt_Boulders + Island_Stone_Stairs_Pier geometry into proxy
    for src_name in ("Basalt_Island_Hero", "Island_Basalt_Boulders", "Island_Stone_Stairs_Pier"):
        src = bpy.data.objects.get(src_name)
        if src and src.data:
            deps = bpy.context.evaluated_depsgraph_get()
            ev = src.evaluated_get(deps)
            m_tmp = ev.to_mesh()
            m_tmp.transform(src.matrix_world)
            bm_col.from_mesh(m_tmp)
            ev.to_mesh_clear()

    # Add watertight flared lighthouse tower shaft + gallery overhang + watch room + lantern + cupola
    z_samples = [8.0, 10.0, 12.0, 14.0, 16.0, 20.0, 24.0, 28.0, 32.5, 33.6, 34.4, 34.6, 36.8, 40.5, 42.8]
    r_samples = [
        tower_radius_at_z(8.0), tower_radius_at_z(10.0), tower_radius_at_z(12.0),
        tower_radius_at_z(14.0), tower_radius_at_z(16.0), tower_radius_at_z(20.0),
        tower_radius_at_z(24.0), tower_radius_at_z(28.0), tower_radius_at_z(32.5),
        4.35, 4.35, 2.95, 2.90, 2.95, 0.35,
    ]
    segs_c = 32
    rings = []
    for zc, rc in zip(z_samples, r_samples):
        ring = []
        for k in range(segs_c):
            a = 2.0 * math.pi * k / segs_c
            ring.append(bm_col.verts.new((rc * math.cos(a), rc * math.sin(a), zc)))
        rings.append(ring)
    for ir in range(len(rings) - 1):
        for k in range(segs_c):
            kn = (k + 1) % segs_c
            bm_col.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k]))
    bm_col.faces.new(rings[-1])
    bm_col.faces.new(list(reversed(rings[0])))

    # Add watertight keeper's cottage box
    bmesh.ops.create_cube(bm_col, size=1.0, matrix=Matrix.Translation((0.0, 7.6, 11.4)) @ Matrix.Diagonal((7.2, 5.8, 6.2, 1.0)))

    collider_obj = create_mesh_object("Fluid_Collider_Proxy", bm_col, col_fluid, None, smooth=False)
    collider_obj.hide_render = True
    collider_obj.hide_viewport = False  # MUST stay viewport-visible so Mantaflow evaluates collision!
    collider_obj.display_type = 'WIRE'
    mod_eff = collider_obj.modifiers.new("Fluid_Effector", 'FLUID')
    mod_eff.fluid_type = 'EFFECTOR'
    mod_eff.effector_settings.effector_type = 'COLLISION'
    mod_eff.effector_settings.surface_distance = 0.25
    mod_eff.effector_settings.use_plane_init = True
    mod_eff.effector_settings.subframes = 1

    # 2. Build Curved Wave Inflow Emitters (Body Wall + Plunging Curling Lip!)
    bm_body = bmesh.new()
    bmesh.ops.create_cube(
        bm_body, size=1.0,
        matrix=Matrix.Translation((0.0, -27.5, 13.5)) @ Matrix.Diagonal((58.0, 8.0, 26.5, 1.0))
    )
    inflow_body = create_mesh_object("Fluid_Wave_Inflow_Body", bm_body, col_fluid, None, smooth=False)
    inflow_body.hide_render = True
    inflow_body.hide_viewport = False   # MUST stay viewport-visible so Mantaflow emits fluid!
    inflow_body.display_type = 'WIRE'
    m_ib = inflow_body.modifiers.new("Fluid_Inflow", 'FLUID')
    m_ib.fluid_type = 'FLOW'
    fs_b = m_ib.flow_settings
    fs_b.flow_type = 'LIQUID'
    fs_b.flow_behavior = 'INFLOW'
    fs_b.use_initial_velocity = True
    fs_b.velocity_coord = (0.0, 26.0, 5.2)  # violent forward + upward surge up the flared plinth!
    fs_b.subframes = 1

    # Upper Plunging Curling Lip Inflow: starts at Y=-21m, Z=23..35m -> slams tower shaft right at Frame 930!
    bm_lip = bmesh.new()
    bmesh.ops.create_cube(
        bm_lip, size=1.0,
        matrix=Matrix.Translation((0.0, -21.0, 29.0)) @ Matrix.Diagonal((52.0, 7.0, 11.5, 1.0))
    )
    inflow_lip = create_mesh_object("Fluid_Wave_Inflow_Lip", bm_lip, col_fluid, None, smooth=False)
    inflow_lip.hide_render = True
    inflow_lip.hide_viewport = False    # MUST stay viewport-visible so Mantaflow emits fluid!
    inflow_lip.display_type = 'WIRE'
    m_il = inflow_lip.modifiers.new("Fluid_Inflow", 'FLUID')
    m_il.fluid_type = 'FLOW'
    fs_l = m_il.flow_settings
    fs_l.flow_type = 'LIQUID'
    fs_l.flow_behavior = 'INFLOW'
    fs_l.use_initial_velocity = True
    fs_l.velocity_coord = (0.0, 28.5, -3.5)  # plunging curling lip slamming into upper tower!
    fs_l.subframes = 1

    # Keyframe inflow ON/OFF cleanly (active F875..1145 -> breaks & drains across F1145..1700!):
    for fs_obj, mod_flow in [(inflow_body, m_ib), (inflow_lip, m_il)]:
        for f, on_val in [(870, False), (875, True), (1140, True), (1145, False), (1700, False)]:
            mod_flow.flow_settings.use_inflow = on_val
            fs_obj.keyframe_insert(data_path=f'modifiers["{mod_flow.name}"].flow_settings.use_inflow', frame=f)

    # 3. High-Resolution Mantaflow FLIP Liquid Domain
    # Bounds: X [-36, +36] (72m), Y [-34, +34] (68m), Z [-2, +56] (58m)
    bm_dom = bmesh.new()
    bmesh.ops.create_cube(
        bm_dom, size=1.0,
        matrix=Matrix.Translation((0.0, 0.0, 27.0)) @ Matrix.Diagonal((72.0, 68.0, 58.0, 1.0))
    )
    domain_obj = create_mesh_object("Fluid_Impact_Domain", bm_dom, col_fluid, mats["impact_fluid"], smooth=True)
    # Hide domain completely before frame 877 so the bounding cube NEVER appears in Scenes 1-3!
    for f, hide_val in [(1, True), (876, True), (878, False), (1800, False)]:
        domain_obj.hide_render = hide_val
        domain_obj.keyframe_insert("hide_render", frame=f)

    mod_dom = domain_obj.modifiers.new("Fluid_Domain", 'FLUID')
    mod_dom.fluid_type = 'DOMAIN'
    ds = mod_dom.domain_settings
    ds.domain_type = 'LIQUID'
    ds.resolution_max = 96         # Crisp high-detail FLIP grid (mesh_scale=2 -> effective 192 surface mesh!)
    ds.use_mesh = True
    ds.mesh_scale = 2
    ds.mesh_particle_radius = 1.65
    ds.mesh_smoothen_pos = 1
    ds.mesh_smoothen_neg = 1
    ds.mesh_concave_upper = 3.5
    ds.mesh_concave_lower = 0.4

    # Open side & top boundaries so water splits and flows out naturally with ZERO box-wall bounce!
    ds.use_collision_border_front = False
    ds.use_collision_border_back = False
    ds.use_collision_border_left = False
    ds.use_collision_border_right = False
    ds.use_collision_border_top = False
    ds.use_collision_border_bottom = True

    # FLIP physics tuning for violent ocean splash!
    ds.flip_ratio = 0.96
    ds.particle_max = 12
    ds.particle_min = 5
    ds.particle_band_width = 3.0
    ds.cfl_condition = 3.0
    ds.timesteps_max = 4
    ds.timesteps_min = 1

    # Enable REAL secondary FLIP Spray, Foam, and Bubble particle systems (tuned for rich density + fast GPU BVH!)
    ds.use_spray_particles = True
    ds.use_foam_particles = True
    ds.use_bubble_particles = True
    ds.sndparticle_potential_min_wavecrest = 2.5
    ds.sndparticle_potential_max_wavecrest = 9.0
    ds.sndparticle_potential_min_trappedair = 6.0
    ds.sndparticle_potential_max_trappedair = 24.0
    ds.sndparticle_sampling_wavecrest = 22
    ds.sndparticle_sampling_trappedair = 12
    ds.sndparticle_life_min = 1.6
    ds.sndparticle_life_max = 4.2
    ds.sndparticle_bubble_buoyancy = 0.85
    ds.sndparticle_bubble_drag = 0.7

    # Cache configuration (set frame_end BEFORE frame_start so Blender doesn't clamp start to 250!)
    fluid_cache_dir = os.path.join(config.CACHE_DIR, "fluid_impact")
    os.makedirs(fluid_cache_dir, exist_ok=True)
    ds.cache_directory = fluid_cache_dir
    ds.cache_type = 'ALL'
    ds.cache_frame_end = 1700
    ds.cache_frame_start = 875
    ds.cache_data_format = 'OPENVDB'
    ds.cache_mesh_format = 'BOBJECT'

    # Synchronize Mantaflow time_scale to our exact Scene 4 slow-motion curve!
    for f in range(875, 1705, 10):
        ts = config.time_scale_at_video_sec((f - 1) / float(config.FPS))
        ds.time_scale = ts
        domain_obj.keyframe_insert(data_path=f'modifiers["{mod_dom.name}"].domain_settings.time_scale', frame=f)

    # Configure rendering of the auto-created FLIP particle systems!
    for ps in domain_obj.particle_systems:
        pset = ps.settings
        if "Liquid" in ps.name:
            pset.render_type = 'NONE'
        elif "Spray" in ps.name:
            pset.render_type = 'OBJECT'
            pset.instance_object = drop_inst
            pset.particle_size = 0.85
            pset.size_random = 0.72
            pset.use_scale_instance = True
        elif "Foam" in ps.name:
            pset.render_type = 'OBJECT'
            pset.instance_object = foam_inst
            pset.particle_size = 0.88
            pset.size_random = 0.65
            pset.use_scale_instance = True
        elif "Bubble" in ps.name:
            # Keep Bubbles subsurface/lightweight so GPU BVH stays ultra-fast while Spray & Foam shine!
            pset.render_type = 'NONE'

    # 4. Volumetric Billowing Impact Spray-Mist Plumes (4 sculpted clouds exploding on collision!)
    # Catch the golden rotating lighthouse beam & blue-white lightning for movie-grade atmosphere!
    plume_configs = [
        # (name, start_loc, peak_loc, end_loc, start_scale, peak_scale, end_scale, f_start, f_peak, f_end, max_dens)
        ("Impact_Mist_Crown_Main", (0.0, -8.0, 22.0), (2.0, 6.0, 42.0), (14.0, 48.0, 50.0),
         (6, 5, 5), (24, 22, 26), (38, 36, 30), 935, 1140, 1580, 0.055),
        ("Impact_Mist_Flank_Left", (-12.0, -4.0, 16.0), (-22.0, 10.0, 32.0), (-30.0, 52.0, 36.0),
         (5, 5, 5), (20, 18, 20), (34, 32, 26), 945, 1180, 1620, 0.048),
        ("Impact_Mist_Flank_Right", (12.0, -4.0, 16.0), (22.0, 12.0, 34.0), (34.0, 54.0, 38.0),
         (5, 5, 5), (20, 18, 22), (34, 32, 28), 945, 1180, 1620, 0.048),
        ("Impact_Mist_Leeward_Drift", (0.0, 10.0, 18.0), (4.0, 26.0, 32.0), (16.0, 75.0, 40.0),
         (6, 6, 6), (26, 28, 22), (46, 48, 32), 1020, 1340, 1780, 0.042),
    ]
    for pname, sloc, ploc, eloc, sscale, pscale, escale, fs, fp, fe, mdens in plume_configs:
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=3, radius=1.0)
        mat_p = mats["spray_mist"].copy()
        mat_p.name = f"Mat_{pname}"
        pobj = create_mesh_object(pname, bm_p, col_fluid, mat_p, smooth=True)
        pobj.display_type = 'WIRE'

        # Animate position, scale, and volumetric density
        val_d = mat_p.node_tree.nodes.get("Mist_Plume_Density")
        for f, loc, sc, dens in [
            (1, sloc, sscale, 0.0),
            (fs - 5, sloc, sscale, 0.0),
            (fp, ploc, pscale, mdens),
            (fe, eloc, escale, 0.0),
            (1800, eloc, escale, 0.0),
        ]:
            pobj.location = loc
            pobj.scale = sc
            pobj.keyframe_insert("location", frame=f)
            pobj.keyframe_insert("scale", frame=f)
            if val_d:
                val_d.outputs[0].default_value = dens
                val_d.outputs[0].keyframe_insert("default_value", frame=f)

    return domain_obj


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "01_environment.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)

    col_ocean = get_or_create_collection("04_Ocean_And_Wave")
    col_fluid = get_or_create_collection("05_Fluid_Simulation")

    mats = build_water_materials()
    ocean_obj = build_adaptive_ocean_mesh(col_ocean, mats["ocean"])
    add_ocean_and_rogue_wave_geonodes(ocean_obj)
    drop_inst, foam_inst = build_crest_spindrift_and_ambient_surf(col_ocean, mats)
    domain_obj = build_mantaflow_fluid_sim(col_fluid, mats, drop_inst, foam_inst)

    out_path = os.path.join(config.CHECKPOINTS_DIR, "02_ocean_fluid_unbaked.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SUCCESS: Saved", out_path)
    print("Ocean mesh verts/polys:", len(ocean_obj.data.vertices), len(ocean_obj.data.polygons))
    print("Fluid domain particle systems:", [ps.name for ps in domain_obj.particle_systems])


if __name__ == "__main__":
    main()
