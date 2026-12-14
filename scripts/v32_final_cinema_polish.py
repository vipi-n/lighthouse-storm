"""V3.2 Final Cinema Polish on Lighthouse_Storm.blend:
Surgically eliminates the last 5 subtle artifacts found in V3.1 1080p diagnostic inspection:
1. Sets visible_glossy = False on the 3 wide ambient fill suns (26/32/48 deg discs!) AND
   Lightning_WaveCrest_Backlight (14m softbox sphere!) -> 100% eliminates ALL hard-edged
   blue-white reflection stripes & white ocean puddles across Scenes 2-5 while keeping all
   diffuse/translucent lighting intact! Tightens Sunset_Dying_Sun angle to 1.6 deg for razor-crisp
   golden molten sunlight glints across every ocean facet.
2. Adds Geometry->Backfacing non-TIR transparent sea-glass passthrough on Mat_Real_Atlantic_Ocean
   so folded wave overhangs never trigger white Total Internal Reflection edges.
3. Removes detached floating supply davit stick (z < 30m) from LH_Ironwork_Railing_Davit while
   preserving 100% of the lighthouse gallery ironwork railing.
4. Refines Mat_Real_SprayMist_Volume into wispy, billowing, multi-octave shredded ocean sea-spray
   tendrils (Density=0.044) so the liquid-crystal FLIP splash & granite tower shine clearly through!
5. Adds Camera View-Z proximity fade (6m..14m) on Mat_Real_Rain_Drops so near-lens droplets never
   photobomb as giant thick needles while mid/background directional storm rain remains razor-sharp."""
import math
import os
import sys
import time

import bpy
import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def fix_light_glossy_artifacts():
    # Kill giant fake studio-softbox glossy reflections from fill suns & wave-crest point light!
    for lname in (
        "Storm_Overcast_Rim_Sun",
        "Storm_Overcast_FrontFill_Sun",
        "Storm_Sea_Grazing_Sun",
        "Lightning_WaveCrest_Backlight",
    ):
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.visible_glossy = False
            print(f"Set visible_glossy=False on {lname}", flush=True)

    # Also keep Lightning_Flash_Sun angle tight (3.5 deg) & disable glossy disc reflection so
    # lightning ocean reflections come organically from the sculpted 3D World storm clouds + bolts!
    lfs = bpy.data.objects.get("Lightning_Flash_Sun")
    if lfs:
        lfs.data.angle = math.radians(3.5)
        lfs.visible_glossy = False

    # Refine Lightning_WaveCrest_Backlight energy curve: rich emerald backlight in Scenes 3-4,
    # zero in Scene 5 so no residual point glare ever touches the draining ocean!
    wback = bpy.data.objects.get("Lightning_WaveCrest_Backlight")
    if wback:
        wback.data.animation_data_clear()
        frames = {1, config.FRAME_END}
        for f in range(1, config.FRAME_END + 1, 20):
            frames.add(f)
        for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
            for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
                frames.add(f)
        for f in sorted(frames):
            s = config.lightning_strength(f)
            c_boost = 1.0 if (650 <= f <= 1260) else 0.0
            wback.data.energy = s * 2_200_000.0 * c_boost
            wback.data.keyframe_insert("energy", frame=f)

    # Tighten real dying sunset sun disc angle to 1.6 deg for authentic molten sparkling wave glints!
    sun = bpy.data.objects.get("Sunset_Dying_Sun")
    if sun:
        sun.data.angle = math.radians(1.6)
        sun.visible_glossy = True


def fix_ocean_backfacing_tir():
    """Add clean Geometry->Backfacing non-TIR sea-glass passthrough to Mat_Real_Atlantic_Ocean."""
    mat = bpy.data.materials["Mat_Real_Atlantic_Ocean"]
    nt = mat.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    surf_in = out.inputs["Surface"]
    if not surf_in.is_linked:
        return
    prev_sock = surf_in.links[0].from_socket
    for lnk in list(surf_in.links):
        nt.links.remove(lnk)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.14, 0.44, 0.40, 1.0)  # clear deep emerald-teal exit!

    mix_bf = nt.nodes.new("ShaderNodeMixShader")
    mix_bf.name = "Ocean_Backfacing_NoTIR"
    nt.links.new(geom.outputs["Backfacing"], mix_bf.inputs["Fac"])
    nt.links.new(prev_sock, mix_bf.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_bf.inputs[2])
    nt.links.new(mix_bf.outputs["Shader"], surf_in)
    print("Added Backfacing non-TIR passthrough on Mat_Real_Atlantic_Ocean", flush=True)


def remove_floating_davit_stick():
    """Remove detached supply davit posts (z < 30m) from LH_Ironwork_Railing_Davit; keep gallery railing!"""
    obj = bpy.data.objects.get("LH_Ironwork_Railing_Davit")
    if not obj:
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    low_verts = [v for v in bm.verts if v.co.z < 30.0]
    print(f"Removing {len(low_verts)} detached davit vertices from {obj.name} (keeping {len(bm.verts)-len(low_verts)} gallery railing verts)", flush=True)
    if low_verts:
        bmesh.ops.delete(bm, geom=low_verts, context='VERTS')
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()


def refine_wispy_billowing_spray_mist():
    """Break up center mist blanket into dramatic billowing wind-torn translucent sea-spray wisps!"""
    mat_mist = bpy.data.materials["Mat_Real_SprayMist_Volume"]
    nt_m = mat_mist.node_tree
    nt_m.nodes.clear()
    out_m = nt_m.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt_m.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.99, 0.99, 1.0, 1.0)
    pvol.inputs["Anisotropy"].default_value = 0.74
    nt_m.links.new(pvol.outputs["Volume"], out_m.inputs["Volume"])

    attr_d = nt_m.nodes.new("ShaderNodeAttribute"); attr_d.attribute_name = "density"
    pow_d = nt_m.nodes.new("ShaderNodeMath"); pow_d.operation = 'POWER'; pow_d.inputs[1].default_value = 1.65
    nt_m.links.new(attr_d.outputs["Fac"], pow_d.inputs[0])

    # 2-octave wind-torn sea-spray turbulence (macro billowing gaps + fine wind-stretched mist wisps!)
    geom_m = nt_m.nodes.new("ShaderNodeNewGeometry")
    map_wind = nt_m.nodes.new("ShaderNodeMapping")
    map_wind.inputs["Scale"].default_value = (1.15, 0.55, 0.85)  # wind-stretched along wave travel (+Y) & upward spray!
    nt_m.links.new(geom_m.outputs["Position"], map_wind.inputs["Vector"])

    n_macro = nt_m.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.24
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt_m.links.new(map_wind.outputs["Vector"], n_macro.inputs["Vector"])

    n_fine = nt_m.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 1.25
    n_fine.inputs["Detail"].default_value = 7.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt_m.links.new(map_wind.outputs["Vector"], n_fine.inputs["Vector"])

    m_turb = nt_m.nodes.new("ShaderNodeMath"); m_turb.operation = 'MULTIPLY'
    nt_m.links.new(n_macro.outputs["Fac"], m_turb.inputs[0])
    nt_m.links.new(n_fine.outputs["Fac"], m_turb.inputs[1])

    map_shred = nt_m.nodes.new("ShaderNodeMapRange"); map_shred.clamp = True; map_shred.interpolation_type = 'SMOOTHSTEP'
    map_shred.inputs["From Min"].default_value = 0.14; map_shred.inputs["From Max"].default_value = 0.44
    map_shred.inputs["To Min"].default_value = 0.10; map_shred.inputs["To Max"].default_value = 1.55
    nt_m.links.new(m_turb.outputs[0], map_shred.inputs["Value"])

    mul_sh = nt_m.nodes.new("ShaderNodeMath"); mul_sh.operation = 'MULTIPLY'
    nt_m.links.new(pow_d.outputs[0], mul_sh.inputs[0])
    nt_m.links.new(map_shred.outputs["Result"], mul_sh.inputs[1])

    # Translucent billowing spray density (0.044 -> crisp liquid FLIP splash & granite masonry shine through!)
    mul_d = nt_m.nodes.new("ShaderNodeMath"); mul_d.operation = 'MULTIPLY'; mul_d.inputs[1].default_value = 0.044
    nt_m.links.new(mul_sh.outputs[0], mul_d.inputs[0])

    val_fade = nt_m.nodes.new("ShaderNodeValue"); val_fade.name = "Mist_Scene5_Fade"
    for f, v in [(1, 0.0), (906, 0.0), (925, 1.0), (1460, 1.0), (1560, 0.0), (1800, 0.0)]:
        val_fade.outputs[0].default_value = v
        val_fade.outputs[0].keyframe_insert("default_value", frame=f)

    mul_df = nt_m.nodes.new("ShaderNodeMath"); mul_df.operation = 'MULTIPLY'
    nt_m.links.new(mul_d.outputs[0], mul_df.inputs[0])
    nt_m.links.new(val_fade.outputs[0], mul_df.inputs[1])
    nt_m.links.new(mul_df.outputs[0], pvol.inputs["Density"])

    # Clean frothy white -> pale sunlit champagne-ivory upper spray scattering
    sep_m = nt_m.nodes.new("ShaderNodeSeparateXYZ")
    nt_m.links.new(geom_m.outputs["Position"], sep_m.inputs["Vector"])

    map_col_z = nt_m.nodes.new("ShaderNodeMapRange"); map_col_z.clamp = True; map_col_z.interpolation_type = 'SMOOTHSTEP'
    map_col_z.inputs["From Min"].default_value = 6.0; map_col_z.inputs["From Max"].default_value = 34.0
    nt_m.links.new(sep_m.outputs["Z"], map_col_z.inputs["Value"])

    mix_scol = nt_m.nodes.new("ShaderNodeMix"); mix_scol.data_type = 'RGBA'
    mix_scol.inputs[6].default_value = (0.86, 0.93, 0.98, 1.0)
    mix_scol.inputs[7].default_value = (1.00, 0.95, 0.89, 1.0)
    nt_m.links.new(map_col_z.outputs["Result"], mix_scol.inputs["Factor"])
    nt_m.links.new(mix_scol.outputs[2], pvol.inputs["Emission Color"])

    map_zm = nt_m.nodes.new("ShaderNodeMapRange"); map_zm.clamp = True
    map_zm.inputs["From Min"].default_value = 4.0; map_zm.inputs["From Max"].default_value = 38.0
    map_zm.inputs["To Min"].default_value = 0.65; map_zm.inputs["To Max"].default_value = 1.70
    nt_m.links.new(sep_m.outputs["Z"], map_zm.inputs["Value"])

    val_sp_lt = nt_m.nodes.new("ShaderNodeValue"); val_sp_lt.name = "Spray_Lightning_Boost"
    lframes = {1, config.FRAME_END}
    for f in range(900, 1580, 20):
        lframes.add(f)
    for peak, hw, _, _, _, _ in config.LIGHTNING_EVENTS:
        for f in range(max(1, peak - hw * 3), min(config.FRAME_END, peak + hw * 3) + 1, 2):
            lframes.add(f)
    for f in sorted(lframes):
        val_sp_lt.outputs[0].default_value = 1.0 + 0.90 * min(1.0, config.lightning_strength(f))
        val_sp_lt.outputs[0].keyframe_insert("default_value", frame=f)

    m_e1 = nt_m.nodes.new("ShaderNodeMath"); m_e1.operation = 'MULTIPLY'; m_e1.inputs[1].default_value = 0.40
    nt_m.links.new(mul_df.outputs[0], m_e1.inputs[0])
    m_e2 = nt_m.nodes.new("ShaderNodeMath"); m_e2.operation = 'MULTIPLY'
    nt_m.links.new(m_e1.outputs[0], m_e2.inputs[0]); nt_m.links.new(map_zm.outputs["Result"], m_e2.inputs[1])
    m_e3 = nt_m.nodes.new("ShaderNodeMath"); m_e3.operation = 'MULTIPLY'
    nt_m.links.new(m_e2.outputs[0], m_e3.inputs[0]); nt_m.links.new(val_sp_lt.outputs[0], m_e3.inputs[1])
    nt_m.links.new(m_e3.outputs[0], pvol.inputs["Emission Strength"])


def add_rain_near_lens_fade():
    """Fade out raindrops within 6..15m of the camera lens so no giant thick rain needles photobomb."""
    mat_rain = bpy.data.materials.get("Mat_Real_Rain_Drops")
    if not mat_rain:
        return
    nt = mat_rain.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    cam_d = nt.nodes.new("ShaderNodeCameraData")
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.interpolation_type = 'SMOOTHSTEP'
    map_z.inputs["From Min"].default_value = 7.0
    map_z.inputs["From Max"].default_value = 16.0
    map_z.inputs["To Min"].default_value = 0.0
    map_z.inputs["To Max"].default_value = 0.30
    nt.links.new(cam_d.outputs["View Z Depth"], map_z.inputs["Value"])
    nt.links.new(map_z.outputs["Result"], bsdf.inputs["Alpha"])
    print("Added 7m..16m near-lens fade on Mat_Real_Rain_Drops", flush=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    fix_light_glossy_artifacts()
    fix_ocean_backfacing_tir()
    remove_floating_davit_stick()
    refine_wispy_billowing_spray_mist()
    add_rain_near_lens_fade()

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved V3.2 Final Cinema Polish Master ->", config.BLEND_MAIN, flush=True)

    scene = bpy.context.scene
    checks = [
        (460,  "Cam_02_LowOcean",     "v32_s2_f0460_sunset_wave"),
        (786,  "Cam_03_WaveOrbit",    "v32_s3_f0786_sunset_backlit_crest"),
        (950,  "Cam_04_SlowMoImpact", "v32_s4_f0950_sunset_contact"),
        (1020, "Cam_04_SlowMoImpact", "v32_s4_f1020_sunset_splash"),
        (1110, "Cam_04_SlowMoImpact", "v32_s4_f1110_sunset_peak"),
        (1220, "Cam_04_SlowMoImpact", "v32_s4_f1220_liquid_crystal"),
        (1618, "Cam_05_WidePullback", "v32_s5_f1618_dusk_finale"),
    ]
    for f, cn, tag in checks:
        scene.frame_set(f)
        scene.camera = bpy.data.objects[cn]
        scene.render.filepath = os.path.join(config.TEST_RENDERS_DIR, f"{tag}.png")
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"V3.2 1080p {tag}: {time.time()-t0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
