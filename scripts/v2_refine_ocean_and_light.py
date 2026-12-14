"""V2.1 Surgical Photorealism Refinement on v2_03_pre_fluid.blend:
1. Smooth organic curling wave crest (eliminate sawtooth mountain spikes via Subsurf + smooth FBM chop).
2. Replace geometric Voronoi cobweb foam with 100% organic multi-scale wind-streaked Atlantic sea froth
   (zero repeating foam tiles on open ocean, zero spiderweb hexagons!).
3. Airy, translucent, rich golden volumetric lighthouse beams (volume_factor=0 on lightning backlight so
   Scene 3 lightning NEVER creates a white fog washout ball!).
4. Multi-scale dark Atlantic micro-chop bump so troughs shimmer realistically instead of looking glassy-smooth.
5. Cloud-occluded atmospheric lightning channels with organic brightness variation along the bolt."""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import create_mesh_object


def refine_ocean_mesh_and_shader():
    oc = bpy.data.objects["Ocean_Real_FFT_Surface"]

    # 1. Tune dual FFT modifiers: natural sharp chaotic seas WITHOUT over-pinched sawtooth spikes!
    oc1 = oc.modifiers["Ocean_JONSWAP_Swell"]
    oc1.wave_scale = 1.65
    oc1.choppiness = 1.12
    oc1.foam_coverage = -0.15  # Only sharpest real breaking swells foam (eliminates tiled oval foam blobs!)

    oc2 = oc.modifiers["Ocean_PHILLIPS_Chop"]
    oc2.wave_scale = 1.10
    oc2.choppiness = 1.18
    oc2.foam_coverage = -0.10

    # 2. Smooth the 35m wave crest ridge noise inside GN_Real_35m_Rogue_Wave (FBM instead of spiky MULTIFRACTAL!)
    ng = oc.modifiers["Rogue_Wave_GN"].node_group
    for n in ng.nodes:
        if n.type == 'TEX_NOISE':
            n.noise_type = 'FBM'
            n.inputs["Scale"].default_value = 0.48
            n.inputs["Detail"].default_value = 5.0
            n.inputs["Roughness"].default_value = 0.52
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 3.6) < 0.1:
            n.inputs[1].default_value = 1.65  # organic natural wave undulations, ZERO jagged paper triangles!

    # Add 1 level of Catmull-Clark Subsurf AFTER Rogue_Wave_GN so the 35m curling barrel has liquid-smooth ~0.35m resolution!
    if "Ocean_Liquid_Subsurf" not in oc.modifiers:
        ms = oc.modifiers.new("Ocean_Liquid_Subsurf", 'SUBSURF')
        ms.levels = 0
        ms.render_levels = 1

    # 3. Rebuild Mat_Real_Atlantic_Ocean with 100% ORGANIC multi-scale lacy foam (ZERO Voronoi cobwebs!)
    #    and 3-octave dark Atlantic capillary chop so water NEVER looks glassy or repetitive!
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
    m_dr = nt.nodes.new("ShaderNodeMath"); m_dr.operation = 'MULTIPLY'
    m_dr.inputs[1].default_value = -0.65
    nt.links.new(val_t.outputs[0], m_dr.inputs[0])
    nt.links.new(m_dr.outputs[0], comb_dr.inputs["Y"])

    p_anim = nt.nodes.new("ShaderNodeVectorMath"); p_anim.operation = 'ADD'
    nt.links.new(geom.outputs["Position"], p_anim.inputs[0])
    nt.links.new(comb_dr.outputs["Vector"], p_anim.inputs[1])

    # 3-Octave Rich North Atlantic Wave Chop & Capillary Ripples (breaks all broad reflections into photographic shimmer!)
    m_r1 = nt.nodes.new("ShaderNodeMapping"); m_r1.inputs["Scale"].default_value = (0.18, 0.12, 0.18)
    nt.links.new(p_anim.outputs["Vector"], m_r1.inputs["Vector"])
    n_r1 = nt.nodes.new("ShaderNodeTexNoise")
    n_r1.inputs["Scale"].default_value = 2.4; n_r1.inputs["Detail"].default_value = 10.0; n_r1.inputs["Roughness"].default_value = 0.64
    nt.links.new(m_r1.outputs["Vector"], n_r1.inputs["Vector"])

    m_r2 = nt.nodes.new("ShaderNodeMapping"); m_r2.inputs["Scale"].default_value = (0.95, 0.65, 0.95)
    nt.links.new(p_anim.outputs["Vector"], m_r2.inputs["Vector"])
    n_r2 = nt.nodes.new("ShaderNodeTexNoise")
    n_r2.inputs["Scale"].default_value = 3.8; n_r2.inputs["Detail"].default_value = 8.0; n_r2.inputs["Roughness"].default_value = 0.68
    nt.links.new(m_r2.outputs["Vector"], n_r2.inputs["Vector"])

    m_r3 = nt.nodes.new("ShaderNodeMapping"); m_r3.inputs["Scale"].default_value = (4.5, 3.2, 4.5)
    nt.links.new(p_anim.outputs["Vector"], m_r3.inputs["Vector"])
    n_r3 = nt.nodes.new("ShaderNodeTexNoise")
    n_r3.inputs["Scale"].default_value = 3.5; n_r3.inputs["Detail"].default_value = 6.0; n_r3.inputs["Roughness"].default_value = 0.62
    nt.links.new(m_r3.outputs["Vector"], n_r3.inputs["Vector"])

    b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = 0.65; b1.inputs["Distance"].default_value = 0.28
    nt.links.new(n_r1.outputs["Fac"], b1.inputs["Height"])
    b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 0.45; b2.inputs["Distance"].default_value = 0.08
    nt.links.new(n_r2.outputs["Fac"], b2.inputs["Height"]); nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    b3 = nt.nodes.new("ShaderNodeBump"); b3.inputs["Strength"].default_value = 0.25; b3.inputs["Distance"].default_value = 0.02
    nt.links.new(n_r3.outputs["Fac"], b3.inputs["Height"]); nt.links.new(b2.outputs["Normal"], b3.inputs["Normal"])

    # Deep Stormy Atlantic Water BSDF (velvety dark black-green-slate!)
    bsdf_w = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_wc = nt.nodes.new("ShaderNodeMix"); mix_wc.data_type = 'RGBA'
    mix_wc.inputs[6].default_value = (0.0015, 0.0040, 0.0052, 1.0)
    mix_wc.inputs[7].default_value = (0.008, 0.038, 0.036, 1.0)
    nt.links.new(attr_crest.outputs["Fac"], mix_wc.inputs["Factor"])
    nt.links.new(mix_wc.outputs[2], bsdf_w.inputs["Base Color"])

    map_wr = nt.nodes.new("ShaderNodeMapRange"); map_wr.clamp = True
    map_wr.inputs["From Min"].default_value = 0.25; map_wr.inputs["From Max"].default_value = 0.80
    map_wr.inputs["To Min"].default_value = 0.055; map_wr.inputs["To Max"].default_value = 0.14
    nt.links.new(n_r2.outputs["Fac"], map_wr.inputs["Value"])
    nt.links.new(map_wr.outputs["Result"], bsdf_w.inputs["Roughness"])
    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.65
    nt.links.new(b3.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Subtle realistic dark sea-green translucency ONLY on thinnest upper breaking crest lip
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.028, 0.145, 0.132, 1.0)
    nt.links.new(b3.outputs["Normal"], transl.inputs["Normal"])
    map_tr = nt.nodes.new("ShaderNodeMapRange"); map_tr.clamp = True
    map_tr.inputs["From Min"].default_value = 0.50; map_tr.inputs["From Max"].default_value = 0.94
    map_tr.inputs["To Min"].default_value = 0.0; map_tr.inputs["To Max"].default_value = 0.42
    nt.links.new(attr_crest.outputs["Fac"], map_tr.inputs["Value"])
    mix_wt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_tr.outputs["Result"], mix_wt.inputs["Fac"])
    nt.links.new(bsdf_w.outputs["BSDF"], mix_wt.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_wt.inputs[2])

    # 100% ORGANIC MULTI-SCALE WIND-DRIVEN ATLANTIC SEA FOAM (ZERO Voronoi cobwebs, ZERO tiled spots!)
    # Wind-elongated FBM froth + fine turbulent sea-foam breakup + non-repeating macro clouding mask!
    m_f1 = nt.nodes.new("ShaderNodeMapping"); m_f1.inputs["Scale"].default_value = (0.28, 0.075, 0.25)
    nt.links.new(p_anim.outputs["Vector"], m_f1.inputs["Vector"])
    n_f1 = nt.nodes.new("ShaderNodeTexNoise")
    n_f1.noise_type = 'FBM'; n_f1.inputs["Scale"].default_value = 1.8
    n_f1.inputs["Detail"].default_value = 12.0; n_f1.inputs["Roughness"].default_value = 0.72
    n_f1.inputs["Distortion"].default_value = 0.35
    nt.links.new(m_f1.outputs["Vector"], n_f1.inputs["Vector"])

    # Non-repeating world-space macro variance (completely breaks up any 215m FFT foam periodicity!)
    n_fmacro = nt.nodes.new("ShaderNodeTexNoise")
    n_fmacro.inputs["Scale"].default_value = 0.014; n_fmacro.inputs["Detail"].default_value = 5.0
    nt.links.new(geom.outputs["Position"], n_fmacro.inputs["Vector"])

    # Fine lacy foam filigree
    n_ffine = nt.nodes.new("ShaderNodeTexNoise")
    n_ffine.inputs["Scale"].default_value = 2.6; n_ffine.inputs["Detail"].default_value = 10.0; n_ffine.inputs["Roughness"].default_value = 0.75
    nt.links.new(p_anim.outputs["Vector"], n_ffine.inputs["Vector"])

    # Combine FFT breaking foam (masked by macro variance) + rogue wave breaking lip/rock surf
    add_fft = nt.nodes.new("ShaderNodeMath"); add_fft.operation = 'ADD'
    nt.links.new(attr_f1.outputs["Fac"], add_fft.inputs[0])
    nt.links.new(attr_f2.outputs["Fac"], add_fft.inputs[1])

    fft_broken = nt.nodes.new("ShaderNodeMath"); fft_broken.operation = 'MULTIPLY'
    nt.links.new(add_fft.outputs[0], fft_broken.inputs[0])
    nt.links.new(n_fmacro.outputs["Fac"], fft_broken.inputs[1])

    max_src = nt.nodes.new("ShaderNodeMath"); max_src.operation = 'MAXIMUM'
    nt.links.new(fft_broken.outputs[0], max_src.inputs[0])
    nt.links.new(attr_wfoam.outputs["Fac"], max_src.inputs[1])

    # Subtle ambient gale-driven Langmuir foam streaks across open ocean (authentic storm photography!)
    ramp_lang = nt.nodes.new("ShaderNodeValToRGB")
    ramp_lang.color_ramp.elements[0].position = 0.64
    ramp_lang.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_lang.color_ramp.elements[1].position = 0.84
    ramp_lang.color_ramp.elements[1].color = (0.32, 0.32, 0.32, 1.0)
    nt.links.new(n_f1.outputs["Fac"], ramp_lang.inputs["Fac"])

    # Multiply crest/surf foam by rich organic FBM breakup + fine lace
    m_fo1 = nt.nodes.new("ShaderNodeMath"); m_fo1.operation = 'MULTIPLY'
    nt.links.new(max_src.outputs[0], m_fo1.inputs[0])
    nt.links.new(n_f1.outputs["Fac"], m_fo1.inputs[1])

    m_fo2 = nt.nodes.new("ShaderNodeMath"); m_fo2.operation = 'MULTIPLY'
    nt.links.new(m_fo1.outputs[0], m_fo2.inputs[0])
    nt.links.new(n_ffine.outputs["Fac"], m_fo2.inputs[1])

    ramp_fo = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fo.color_ramp.elements[0].position = 0.09
    ramp_fo.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_m = ramp_fo.color_ramp.elements.new(0.24)
    e_m.color = (0.52, 0.52, 0.52, 1.0)
    ramp_fo.color_ramp.elements[-1].position = 0.44
    ramp_fo.color_ramp.elements[-1].color = (0.94, 0.94, 0.94, 1.0)
    nt.links.new(m_fo2.outputs[0], ramp_fo.inputs["Fac"])

    max_final_f = nt.nodes.new("ShaderNodeMath"); max_final_f.operation = 'MAXIMUM'
    nt.links.new(ramp_fo.outputs["Color"], max_final_f.inputs[0])
    nt.links.new(ramp_lang.outputs["Color"], max_final_f.inputs[1])

    bsdf_fm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_fm.inputs["Base Color"].default_value = (0.62, 0.66, 0.68, 1.0)
    bsdf_fm.inputs["Roughness"].default_value = 0.64
    b_fm = nt.nodes.new("ShaderNodeBump"); b_fm.inputs["Strength"].default_value = 0.42; b_fm.inputs["Distance"].default_value = 0.04
    nt.links.new(n_ffine.outputs["Fac"], b_fm.inputs["Height"])
    nt.links.new(b_fm.outputs["Normal"], bsdf_fm.inputs["Normal"])

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(max_final_f.outputs[0], mix_final.inputs["Fac"])
    nt.links.new(mix_wt.outputs["Shader"], mix_final.inputs[1])
    nt.links.new(bsdf_fm.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])


def refine_volumetric_beams_and_lightning():
    # 1. Airy, Translucent, Golden Volumetric Lighthouse Beam (NEVER solid cream-white!)
    mat_mist = bpy.data.materials["Mat_Real_Storm_Mist"]
    pvol = [n for n in mat_mist.node_tree.nodes if n.bl_idname == 'ShaderNodeVolumePrincipled'][0]
    pvol.inputs["Density"].default_value = 0.00085     # subtle realistic ocean mist!
    pvol.inputs["Anisotropy"].default_value = 0.72     # clean smooth Mie beam scattering!

    for name in ("LH_Beam_Spot_A", "LH_Beam_Spot_B"):
        so = bpy.data.objects[name]
        so.data.energy = 15_000_000.0                  # rich warm translucent golden beam (see storm through it!)
        so.data.color = (1.0, 0.74, 0.38)
        so.data.spot_size = math.radians(10.5)
        so.data.spot_blend = 0.86                      # silky soft atmospheric edges!
        so.data.volume_factor = 1.0

    # 2. CRITICAL: Disable Volume Scatter on Lightning Backlight & damp on Lightning Sun
    #    Eliminates 100% of white fog washout globes in Scene 2 & Scene 3!!
    wback = bpy.data.objects["Lightning_WaveCrest_Backlight"]
    wback.data.volume_factor = 0.0                     # ONLY backlights the emerald translucent wave crest!
    wback.data.color = (0.65, 0.85, 0.90)

    lsun = bpy.data.objects["Lightning_Flash_Sun"]
    lsun.data.volume_factor = 0.04                     # Crisp high-contrast lightning, ZERO milky whiteout!

    # Slightly darker atmospheric sky lightning flash so Scene 3 retains dramatic moody storm depth!
    w_fl = bpy.context.scene.world.node_tree.nodes.get("World_Lightning_Flash")
    if w_fl and bpy.context.scene.world.node_tree.animation_data:
        act = bpy.context.scene.world.node_tree.animation_data.action
        if act:
            for layer in act.layers:
                for strip in layer.strips:
                    cb = strip.channelbag(bpy.context.scene.world.node_tree.animation_data.action_slot)
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.co.y *= 0.62

    # 3. Make Distant Lightning Channel Cloud-Veiled (modulated brightness + misty fade at cloud base!)
    mat_bolt = bpy.data.materials["Mat_Real_Lightning_Channel"]
    nt = mat_bolt.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Cloud-veil noise obscuring segments of the distant bolt naturally!
    n_veil = nt.nodes.new("ShaderNodeTexNoise")
    n_veil.inputs["Scale"].default_value = 0.045; n_veil.inputs["Detail"].default_value = 6.0
    nt.links.new(geom.outputs["Position"], n_veil.inputs["Vector"])

    ramp_v = nt.nodes.new("ShaderNodeValToRGB")
    ramp_v.color_ramp.elements[0].position = 0.35
    ramp_v.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
    ramp_v.color_ramp.elements[1].position = 0.68
    ramp_v.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_veil.outputs["Fac"], ramp_v.inputs["Fac"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.78, 0.86, 1.0, 1.0)
    m_e = nt.nodes.new("ShaderNodeMath"); m_e.operation = 'MULTIPLY'
    m_e.inputs[1].default_value = 55.0
    nt.links.new(ramp_v.outputs["Color"], m_e.inputs[0])
    nt.links.new(m_e.outputs[0], em.inputs["Strength"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_b = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp_v.outputs["Color"], mix_b.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_b.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_b.inputs[2])
    nt.links.new(mix_b.outputs["Shader"], out.inputs["Surface"])

    # Slightly lift exposure of Scene 1/2/3 wet highlights cleanly while keeping blacks deep!
    bpy.context.scene.view_settings.exposure = 0.15


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "v2_03_pre_fluid.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)
    refine_ocean_mesh_and_shader()
    refine_volumetric_beams_and_lightning()
    bpy.ops.wm.save_as_mainfile(filepath=in_path)
    print("SUCCESS: Refined V2.1 Ocean, Foam, Beams & Lightning ->", in_path)


if __name__ == "__main__":
    main()
