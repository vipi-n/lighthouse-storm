"""V2 Photorealistic North Atlantic Storm Ocean + Sharp Non-Rubbery 35.5m Curling Wave:
- Seamless 2,200m x 2,200m hyperbolic grid (300 x 360 = 108k quads; ~0.6m hero resolution!)
- Dual non-commensurate Tessendorf FFT OCEAN modifiers (JONSWAP 215m swell + PHILLIPS 61m chop)
  generating 100% chaotic non-repeating storm seas & physical Jacobian foam!
- Geometry Nodes 35.5m curling rogue wave deformation preserving ALL sharp FFT wave chop!
- Photorealistic desaturated dark Atlantic seawater shader + lacy cellular foam (ZERO marble swirls!)."""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import (
    get_or_create_collection,
    create_mesh_object,
)


def build_real_ocean_material():
    """Photorealistic desaturated North Atlantic storm seawater & lacy sea-foam shader."""
    mat = bpy.data.materials.new("Mat_Real_Atlantic_Ocean")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Physical FFT Jacobian foam layers + Geometry Nodes rogue wave attributes
    attr_f1 = nt.nodes.new("ShaderNodeAttribute"); attr_f1.attribute_name = "foam_swell"
    attr_f2 = nt.nodes.new("ShaderNodeAttribute"); attr_f2.attribute_name = "foam_chop"
    attr_crest = nt.nodes.new("ShaderNodeAttribute"); attr_crest.attribute_name = "crest_mask"
    attr_wfoam = nt.nodes.new("ShaderNodeAttribute"); attr_wfoam.attribute_name = "wave_foam"

    # Animated subtle drift for micro capillary ripples & foam bubbles
    val_t = nt.nodes.new("ShaderNodeValue")
    val_t.name = "Ocean_Shader_Time"
    for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
        val_t.outputs[0].default_value = config.phys_time(f)
        val_t.outputs[0].keyframe_insert("default_value", frame=f)

    comb_dr = nt.nodes.new("ShaderNodeCombineXYZ")
    m_dr = nt.nodes.new("ShaderNodeMath"); m_dr.operation = 'MULTIPLY'
    m_dr.inputs[1].default_value = -0.55
    nt.links.new(val_t.outputs["Value"], m_dr.inputs[0])
    nt.links.new(m_dr.outputs["Value"], comb_dr.inputs["Y"])

    p_anim = nt.nodes.new("ShaderNodeVectorMath"); p_anim.operation = 'ADD'
    nt.links.new(geom.outputs["Position"], p_anim.inputs[0])
    nt.links.new(comb_dr.outputs["Vector"], p_anim.inputs[1])

    # 3-octave fine wind-driven capillary ripples (ZERO Distortion -> realistic choppy liquid facets!)
    m_r1 = nt.nodes.new("ShaderNodeMapping")
    m_r1.inputs["Scale"].default_value = (0.35, 0.22, 0.35)
    nt.links.new(p_anim.outputs["Vector"], m_r1.inputs["Vector"])
    n_r1 = nt.nodes.new("ShaderNodeTexNoise")
    n_r1.inputs["Scale"].default_value = 2.2
    n_r1.inputs["Detail"].default_value = 9.0
    n_r1.inputs["Roughness"].default_value = 0.62
    nt.links.new(m_r1.outputs["Vector"], n_r1.inputs["Vector"])

    m_r2 = nt.nodes.new("ShaderNodeMapping")
    m_r2.inputs["Scale"].default_value = (1.6, 1.1, 1.4)
    nt.links.new(p_anim.outputs["Vector"], m_r2.inputs["Vector"])
    n_r2 = nt.nodes.new("ShaderNodeTexNoise")
    n_r2.inputs["Scale"].default_value = 4.2
    n_r2.inputs["Detail"].default_value = 8.0
    n_r2.inputs["Roughness"].default_value = 0.65
    nt.links.new(m_r2.outputs["Vector"], n_r2.inputs["Vector"])

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.55
    b1.inputs["Distance"].default_value = 0.16
    nt.links.new(n_r1.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.35
    b2.inputs["Distance"].default_value = 0.035
    nt.links.new(n_r2.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    # Deep Abyssal Stormy North Atlantic Water BSDF (very dark desaturated charcoal-green-black!)
    bsdf_w = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_wc = nt.nodes.new("ShaderNodeMix")
    mix_wc.data_type = 'RGBA'
    mix_wc.inputs[6].default_value = (0.0018, 0.0045, 0.0058, 1.0)  # abyssal black-slate ocean
    mix_wc.inputs[7].default_value = (0.008, 0.034, 0.032, 1.0)     # muted deep storm-green thin crest
    nt.links.new(attr_crest.outputs["Fac"], mix_wc.inputs["Factor"])
    nt.links.new(mix_wc.outputs[2], bsdf_w.inputs["Base Color"])

    # Micro-varied roughness (0.045..0.115) so specular breaks into realistic film shimmer, NOT white plastic!
    map_wr = nt.nodes.new("ShaderNodeMapRange")
    map_wr.clamp = True
    map_wr.inputs["From Min"].default_value = 0.25
    map_wr.inputs["From Max"].default_value = 0.78
    map_wr.inputs["To Min"].default_value = 0.048
    map_wr.inputs["To Max"].default_value = 0.115
    nt.links.new(n_r2.outputs["Fac"], map_wr.inputs["Value"])
    nt.links.new(map_wr.outputs["Result"], bsdf_w.inputs["Roughness"])

    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.62
    nt.links.new(b2.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Realistic Muted Dark Sea-Green Backlit Translucency ONLY on the very thinnest breaking upper lip!
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.022, 0.125, 0.115, 1.0)  # natural Atlantic green-slate, NOT neon cyan!
    nt.links.new(b2.outputs["Normal"], transl.inputs["Normal"])

    map_tr = nt.nodes.new("ShaderNodeMapRange")
    map_tr.clamp = True
    map_tr.inputs["From Min"].default_value = 0.55
    map_tr.inputs["From Max"].default_value = 0.96
    map_tr.inputs["To Min"].default_value = 0.0
    map_tr.inputs["To Max"].default_value = 0.36
    nt.links.new(attr_crest.outputs["Fac"], map_tr.inputs["Value"])

    mix_wt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_tr.outputs["Result"], mix_wt.inputs["Fac"])
    nt.links.new(bsdf_w.outputs["BSDF"], mix_wt.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_wt.inputs[2])

    # Realistic Cellular Lacy Sea Foam (driven by physical FFT Jacobian foam_swell + foam_chop + wave_foam!)
    # ZERO Distortion marble swirls -> authentic broken cellular ocean froth webbing!
    m_flace = nt.nodes.new("ShaderNodeMapping")
    m_flace.inputs["Scale"].default_value = (0.45, 0.18, 0.45)  # gently elongated along gale wind!
    nt.links.new(p_anim.outputs["Vector"], m_flace.inputs["Vector"])

    vor_web = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_web.feature = 'DISTANCE_TO_EDGE'
    vor_web.inputs["Scale"].default_value = 1.35
    nt.links.new(m_flace.outputs["Vector"], vor_web.inputs["Vector"])

    n_fbreak = nt.nodes.new("ShaderNodeTexNoise")
    n_fbreak.noise_type = 'FBM'
    n_fbreak.inputs["Scale"].default_value = 1.65
    n_fbreak.inputs["Detail"].default_value = 12.0
    n_fbreak.inputs["Roughness"].default_value = 0.72
    n_fbreak.inputs["Distortion"].default_value = 0.0  # ZERO fake marble!
    nt.links.new(m_flace.outputs["Vector"], n_fbreak.inputs["Vector"])

    # Combine physical FFT Jacobian foam + crest/rock whitewater
    add_fft_f = nt.nodes.new("ShaderNodeMath"); add_fft_f.operation = 'ADD'
    nt.links.new(attr_f1.outputs["Fac"], add_fft_f.inputs[0])
    nt.links.new(attr_f2.outputs["Fac"], add_fft_f.inputs[1])

    max_f_src = nt.nodes.new("ShaderNodeMath"); max_f_src.operation = 'MAXIMUM'
    nt.links.new(add_fft_f.outputs["Value"], max_f_src.inputs[0])
    nt.links.new(attr_wfoam.outputs["Fac"], max_f_src.inputs[1])

    # Modulate foam by high-detail cellular breakup so foam reads as lacy broken sea froth, NOT solid paint!
    ramp_web = nt.nodes.new("ShaderNodeValToRGB")
    ramp_web.color_ramp.elements[0].position = 0.02
    ramp_web.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_web.color_ramp.elements[1].position = 0.35
    ramp_web.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(vor_web.outputs["Distance"], ramp_web.inputs["Fac"])

    mult_f1 = nt.nodes.new("ShaderNodeMath"); mult_f1.operation = 'MULTIPLY'
    nt.links.new(max_f_src.outputs["Value"], mult_f1.inputs[0])
    nt.links.new(n_fbreak.outputs["Fac"], mult_f1.inputs[1])

    mult_f2 = nt.nodes.new("ShaderNodeMath"); mult_f2.operation = 'MULTIPLY'
    nt.links.new(mult_f1.outputs["Value"], mult_f2.inputs[0])
    nt.links.new(ramp_web.outputs["Color"], mult_f2.inputs[1])

    # Crisp photographic foam threshold (natural mottled aerated froth)
    ramp_f_out = nt.nodes.new("ShaderNodeValToRGB")
    ramp_f_out.color_ramp.elements[0].position = 0.08
    ramp_f_out.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_fm = ramp_f_out.color_ramp.elements.new(0.24)
    e_fm.color = (0.45, 0.45, 0.45, 1.0)
    ramp_f_out.color_ramp.elements[-1].position = 0.46
    ramp_f_out.color_ramp.elements[-1].color = (0.90, 0.90, 0.90, 1.0)
    nt.links.new(mult_f2.outputs["Value"], ramp_f_out.inputs["Fac"])

    # Realistic Aerated Sea Foam BSDF (cool off-white storm froth with fine bubble roughness!)
    bsdf_fm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_fm.inputs["Base Color"].default_value = (0.58, 0.63, 0.66, 1.0)
    bsdf_fm.inputs["Roughness"].default_value = 0.66
    bsdf_fm.inputs["Coat Weight"].default_value = 0.30
    bsdf_fm.inputs["Coat Roughness"].default_value = 0.14
    b_fm = nt.nodes.new("ShaderNodeBump")
    b_fm.inputs["Strength"].default_value = 0.45
    b_fm.inputs["Distance"].default_value = 0.05
    nt.links.new(n_fbreak.outputs["Fac"], b_fm.inputs["Height"])
    nt.links.new(b_fm.outputs["Normal"], bsdf_fm.inputs["Normal"])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp_f_out.outputs["Color"], mix_final.inputs["Fac"])
    nt.links.new(mix_wt.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(bsdf_fm.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_dual_fft_ocean_and_rogue_wave(col, mat_ocean):
    """Build seamless 2,200m x 2,200m high-res hyperbolic grid + Dual FFT OCEAN modifiers
    + Sharp Non-Smoothed 35.5m Curling Rogue Wave Geometry Nodes!"""
    nx, ny = 290, 350
    half_ext = 1120.0

    def hmap(u, stretch=3.65, shift=0.0):
        return (math.sinh(u * stretch) / math.sinh(stretch)) * half_ext + shift

    bm = bmesh.new()
    grid = []
    for iy in range(ny):
        vy = -1.0 + 2.0 * iy / float(ny - 1)
        y = hmap(vy, stretch=3.45, shift=-38.0)
        row = []
        for ix in range(nx):
            vx = -1.0 + 2.0 * ix / float(nx - 1)
            x = hmap(vx, stretch=3.65, shift=0.0)
            row.append(bm.verts.new((x, y, 0.0)))
        grid.append(row)
    for iy in range(ny - 1):
        r0, r1 = grid[iy], grid[iy + 1]
        for ix in range(nx - 1):
            bm.faces.new((r0[ix], r0[ix + 1], r1[ix + 1], r1[ix]))

    ocean = create_mesh_object("Ocean_Real_FFT_Surface", bm, col, mat_ocean, smooth=True)

    # 1. Primary North Atlantic Violent Storm Swell (Tessendorf JONSWAP FFT!)
    oc1 = ocean.modifiers.new("Ocean_JONSWAP_Swell", 'OCEAN')
    oc1.geometry_mode = 'DISPLACE'
    oc1.spectrum = 'JONSWAP'
    oc1.resolution = 26
    oc1.viewport_resolution = 10
    oc1.spatial_size = 215
    oc1.depth = 120.0
    oc1.wind_velocity = 34.0
    oc1.wave_scale = 2.35
    oc1.choppiness = 1.65
    oc1.wave_alignment = 0.42
    oc1.wave_direction = math.radians(90.0)
    oc1.wave_scale_min = 0.08
    oc1.damping = 0.35
    oc1.random_seed = 7
    oc1.use_foam = True
    oc1.foam_layer_name = "foam_swell"
    oc1.foam_coverage = 0.05

    # 2. Secondary Crossing Storm Chop (Non-Commensurate 61m PHILLIPS FFT -> ZERO Tiling!)
    oc2 = ocean.modifiers.new("Ocean_PHILLIPS_Chop", 'OCEAN')
    oc2.geometry_mode = 'DISPLACE'
    oc2.spectrum = 'PHILLIPS'
    oc2.resolution = 24
    oc2.viewport_resolution = 10
    oc2.spatial_size = 61
    oc2.depth = 90.0
    oc2.wind_velocity = 26.0
    oc2.wave_scale = 0.85
    oc2.choppiness = 1.45
    oc2.wave_alignment = 0.25
    oc2.wave_direction = math.radians(118.0)
    oc2.wave_scale_min = 0.04
    oc2.damping = 0.45
    oc2.random_seed = 31
    oc2.use_foam = True
    oc2.foam_layer_name = "foam_chop"
    oc2.foam_coverage = 0.04

    # Animate both FFT Ocean modifiers synced cleanly to config.phys_time (slows down smoothly in Scene 4!)
    sample_f = list(range(config.FRAME_START, config.FRAME_END + 1, 5))
    if config.FRAME_END not in sample_f:
        sample_f.append(config.FRAME_END)
    for f in sample_f:
        tp = config.phys_time(f)
        oc1.time = 10.0 + tp * 1.15
        oc2.time = 24.0 + tp * 1.35
        ocean.keyframe_insert(data_path=f'modifiers["{oc1.name}"].time', frame=f)
        ocean.keyframe_insert(data_path=f'modifiers["{oc2.name}"].time', frame=f)

    # 3. Geometry Nodes: Sharp Non-Rubbery 35.5-Meter Plunging Curling Rogue Wave
    # Layered DIRECTLY ON TOP OF THE DUAL FFT OCEAN so every square meter of the colossal
    # wave face bristles with genuine jagged chaotic FFT ocean ridges & foam!
    ng = bpy.data.node_groups.new("GN_Real_35m_Rogue_Wave", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes, links = ng.nodes, ng.links

    def mth(op, a=None, b=None):
        n = nodes.new("ShaderNodeMath"); n.operation = op
        if a is not None:
            if isinstance(a, (int, float)): n.inputs[0].default_value = float(a)
            else: links.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, (int, float)): n.inputs[1].default_value = float(b)
            else: links.new(b, n.inputs[1])
        return n.outputs["Value"]

    def mapr(val, f0, f1, t0, t1, interp='LINEAR'):
        n = nodes.new("ShaderNodeMapRange"); n.clamp = True; n.interpolation_type = interp
        links.new(val, n.inputs["Value"])
        n.inputs["From Min"].default_value = float(f0)
        n.inputs["From Max"].default_value = float(f1)
        n.inputs["To Min"].default_value = float(t0)
        n.inputs["To Max"].default_value = float(t1)
        return n.outputs["Result"]

    gin = nodes.new("NodeGroupInput")
    gout = nodes.new("NodeGroupOutput")
    val_tp = nodes.new("ShaderNodeValue"); val_tp.name = "Val_PhysTime"
    val_yc = nodes.new("ShaderNodeValue"); val_yc.name = "Val_WaveCrestY"
    val_wh = nodes.new("ShaderNodeValue"); val_wh.name = "Val_WaveHeight"
    val_cf = nodes.new("ShaderNodeValue"); val_cf.name = "Val_WaveCurl"

    pos = nodes.new("GeometryNodeInputPosition")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(pos.outputs["Position"], sep.inputs["Vector"])
    px, py = sep.outputs["X"], sep.outputs["Y"]
    tp_s, yc_s, wh_s, cf_s = val_tp.outputs[0], val_yc.outputs[0], val_wh.outputs[0], val_cf.outputs[0]

    # Irregular natural curved rogue crest line along X
    bow = mth('MULTIPLY', mth('MULTIPLY', px, px), -0.00028)
    u1 = mth('MULTIPLY', mth('SINE', mth('ADD', mth('MULTIPLY', px, 0.017), 0.7)), 5.5)
    u2 = mth('MULTIPLY', mth('SINE', mth('ADD', mth('MULTIPLY', px, 0.044), -1.3)), 2.6)
    y_cl = mth('ADD', mth('ADD', yc_s, bow), mth('ADD', u1, u2))

    # Signed distance ahead (+) / behind (-) the crest
    d_sig = mth('SUBTRACT', py, y_cl)

    # Steep asymmetric plunging-breaker envelope: sharp concave front wall (16m), heavy sloping back (56m)
    is_fr = mth('GREATER_THAN', d_sig, 0.0)
    sigma = mth('SUBTRACT', 56.0, mth('MULTIPLY', is_fr, 40.0))
    dn = mth('DIVIDE', d_sig, sigma)
    u_bell = mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', dn, dn), -1.25))

    # Deep pre-wave suction trough ahead of breaking face
    dt_n = mth('DIVIDE', mth('SUBTRACT', d_sig, 32.0), 20.0)
    trough_z = mth('MULTIPLY', mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', dt_n, dt_n), -1.0)), mth('MULTIPLY', wh_s, -0.16))

    # Lateral rogue peak focus around hero island (0.14 outer storm swell wall + 0.86 towering 35.5m rogue peak!)
    xe = mth('DIVIDE', px, 150.0)
    lat_g = mth('EXPONENT', mth('MULTIPLY', mth('MULTIPLY', xe, xe), -0.85))
    lat_f = mth('ADD', 0.14, mth('MULTIPLY', lat_g, 0.86))

    u_eff = mth('MULTIPLY', u_bell, lat_f)
    u_sharp = mth('POWER', mth('MAXIMUM', u_eff, 0.0), 1.18)

    # Fine ragged wind-torn breaking crest chop (3D multifractal ridges directly sculpting wave face!)
    comb_wn = nodes.new("ShaderNodeCombineXYZ")
    links.new(mth('MULTIPLY', px, 0.09), comb_wn.inputs["X"])
    links.new(mth('MULTIPLY', d_sig, 0.11), comb_wn.inputs["Y"])
    links.new(mth('MULTIPLY', tp_s, 0.35), comb_wn.inputs["Z"])
    n_wf = nodes.new("ShaderNodeTexNoise")
    n_wf.noise_type = 'MULTIFRACTAL'
    n_wf.inputs["Scale"].default_value = 1.65
    n_wf.inputs["Detail"].default_value = 7.0
    n_wf.inputs["Roughness"].default_value = 0.68
    links.new(comb_wn.outputs["Vector"], n_wf.inputs["Vector"])

    # Main vertical rogue lift (preserves full FFT chop underneath!)
    w_z = mth('MULTIPLY', mth('MULTIPLY', wh_s, 0.86), u_sharp)
    w_turb_z = mth('MULTIPLY', mth('SUBTRACT', n_wf.outputs["Fac"], 0.45), mth('MULTIPLY', u_sharp, 3.6))

    # Authentic plunging breaker overhang curl (+13.5m forward pitch + curling downward lip hook!)
    u_cp = mth('POWER', mth('MAXIMUM', u_eff, 0.0), 2.2)
    f_bias = mapr(d_sig, -22.0, 9.0, 0.22, 1.0, 'SMOOTHSTEP')
    lip_var = mth('ADD', 0.82, mth('MULTIPLY', n_wf.outputs["Fac"], 0.28))
    curl_y = mth('MULTIPLY', mth('MULTIPLY', cf_s, 13.5), mth('MULTIPLY', u_cp, mth('MULTIPLY', f_bias, lip_var)))

    tip_u = mapr(u_eff, 0.68, 0.98, 0.0, 1.0, 'SMOOTHSTEP')
    tip_f = mapr(d_sig, -5.0, 8.0, 0.0, 1.0, 'SMOOTHSTEP')
    curl_z = mth('MULTIPLY', mth('MULTIPLY', cf_s, -5.5), mth('MULTIPLY', mth('POWER', tip_u, 1.8), tip_f))

    # Gentle relief right inside solid tower masonry core (r < 6m) so Mantaflow liquid wraps outside cleanly
    r_xy = mth('SQRT', mth('ADD', mth('MULTIPLY', px, px), mth('MULTIPLY', py, py)))
    t_mask = mapr(r_xy, 4.5, 11.5, 0.28, 1.0, 'SMOOTHSTEP')

    disp_y = mth('MULTIPLY', curl_y, t_mask)
    disp_z = mth('ADD', mth('MULTIPLY', mth('ADD', mth('ADD', w_z, w_turb_z), curl_z), t_mask), trough_z)

    comb_off = nodes.new("ShaderNodeCombineXYZ")
    links.new(disp_y, comb_off.inputs["Y"])
    links.new(disp_z, comb_off.inputs["Z"])

    set_p = nodes.new("GeometryNodeSetPosition")
    links.new(gin.outputs["Geometry"], set_p.inputs["Geometry"])
    links.new(comb_off.outputs["Vector"], set_p.inputs["Offset"])

    # Store crest_mask (for thin backlit lip translucency) and wave_foam (breaking lip + rocky surf collar!)
    crest_m = mth('MULTIPLY', mapr(u_eff, 0.48, 0.96, 0.0, 1.0, 'SMOOTHSTEP'), mapr(wh_s, 14.0, 33.0, 0.1, 1.0))
    rock_surf = mapr(r_xy, 14.0, 29.0, 0.65, 0.0, 'SMOOTHSTEP')
    lip_foam = mth('MULTIPLY', mapr(u_eff, 0.58, 0.96, 0.0, 1.15, 'SMOOTHSTEP'), mth('ADD', 0.35, cf_s))
    w_foam = mth('MINIMUM', mth('ADD', lip_foam, rock_surf), 1.0)

    st_c = nodes.new("GeometryNodeStoreNamedAttribute")
    st_c.data_type = 'FLOAT'; st_c.domain = 'POINT'; st_c.inputs["Name"].default_value = "crest_mask"
    links.new(set_p.outputs["Geometry"], st_c.inputs["Geometry"])
    links.new(crest_m, st_c.inputs["Value"])

    st_f = nodes.new("GeometryNodeStoreNamedAttribute")
    st_f.data_type = 'FLOAT'; st_f.domain = 'POINT'; st_f.inputs["Name"].default_value = "wave_foam"
    links.new(st_c.outputs["Geometry"], st_f.inputs["Geometry"])
    links.new(w_foam, st_f.inputs["Value"])

    links.new(st_f.outputs["Geometry"], gout.inputs["Geometry"])

    mod = ocean.modifiers.new("Rogue_Wave_GN", 'NODES')
    mod.node_group = ng

    for f in sample_f:
        tp = config.phys_time(f)
        yc = config.wave_crest_y(f)
        wh = config.wave_height_at_y(yc)
        cf = config.wave_curl_factor(yc)
        val_tp.outputs[0].default_value = tp; val_tp.outputs[0].keyframe_insert("default_value", frame=f)
        val_yc.outputs[0].default_value = yc; val_yc.outputs[0].keyframe_insert("default_value", frame=f)
        val_wh.outputs[0].default_value = wh; val_wh.outputs[0].keyframe_insert("default_value", frame=f)
        val_cf.outputs[0].default_value = cf; val_cf.outputs[0].keyframe_insert("default_value", frame=f)

    return ocean


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "v2_01_environment.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)

    col_oc = get_or_create_collection("04_Ocean_And_Wave")
    mat_oc = build_real_ocean_material()
    oc = build_dual_fft_ocean_and_rogue_wave(col_oc, mat_oc)

    # Verify evaluated FFT ocean + 35m wave peak across key frames!
    scene = bpy.context.scene
    for f in [1, 450, 786, 945, 1110, 1600]:
        scene.frame_set(f)
        ev = oc.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pts = [v.co for v in ev.data.vertices if -45.0 <= v.co.x <= 45.0]
        pk = max(pts, key=lambda v: v.z)
        print(f"  Dual-FFT Ocean F{f:4d}: Hero Peak Z={pk.z:5.2f}m at (X={pk.x:5.1f}, Y={pk.y:6.1f})", flush=True)

    out_path = os.path.join(config.CHECKPOINTS_DIR, "v2_02_ocean.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SUCCESS: Saved V2 Dual-FFT Ocean ->", out_path)


if __name__ == "__main__":
    main()
