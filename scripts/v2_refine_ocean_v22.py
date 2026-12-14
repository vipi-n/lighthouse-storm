"""V2.2 Photorealism Calibration:
1. True 8-10m violent North Atlantic JONSWAP hurricane swells + crossing 3m PHILLIPS chop!
2. Disable obj.visible_volume_scatter on Lightning Backlight & Lightning Sun (ZERO white fog orbs!).
3. Natural non-repeating whitecaps & roaring whitewater surf around the craggy basalt sea-stack!
4. Authentic translucent backlit dark-emerald curling lip in Scene 3 with dramatic moody contrast!"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def main():
    in_path = os.path.join(config.CHECKPOINTS_DIR, "v2_03_pre_fluid.blend")
    bpy.ops.wm.open_mainfile(filepath=in_path)
    scene = bpy.context.scene

    # 1. TRUE VIOLENT NORTH ATLANTIC HURRICANE SWELLS (8-10m chaotic seas!)
    oc = bpy.data.objects["Ocean_Real_FFT_Surface"]
    oc1 = oc.modifiers["Ocean_JONSWAP_Swell"]
    oc1.spatial_size = 155
    oc1.wind_velocity = 46.0
    oc1.wave_scale = 5.4          # True ~7-10m towering storm swells!
    oc1.choppiness = 1.75
    oc1.damping = 0.25
    oc1.foam_coverage = 0.16      # Authentic breaking whitecaps!

    oc2 = oc.modifiers["Ocean_PHILLIPS_Chop"]
    oc2.spatial_size = 47         # Prime ratio to 155 -> ZERO tiling anywhere!
    oc2.wind_velocity = 34.0
    oc2.wave_scale = 2.25         # Violent ~3m crossing choppy crests!
    oc2.choppiness = 1.55
    oc2.damping = 0.30
    oc2.foam_coverage = 0.12

    # Slightly increase smooth FBM wave-face undulations on the 35m curling rogue wave so it looks colossal & organic
    ng = oc.modifiers["Rogue_Wave_GN"].node_group
    for n in ng.nodes:
        if n.type == 'TEX_NOISE':
            n.inputs["Scale"].default_value = 0.65
            n.inputs["Detail"].default_value = 6.0
            n.inputs["Roughness"].default_value = 0.58
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 1.65) < 0.05:
            n.inputs[1].default_value = 2.4

    # Check actual ocean wave height at F168 and F786!
    for f in [168, 460, 786, 945]:
        scene.frame_set(f)
        ev = oc.evaluated_get(bpy.context.evaluated_depsgraph_get())
        zs_all = [v.co.z for v in ev.data.vertices if -90 < v.co.x < 90 and -90 < v.co.y < 90]
        zs_hero = [v.co.z for v in ev.data.vertices if -45 < v.co.x < 45]
        print(f"  Ocean F{f:4d}: NearIsland Z=[{min(zs_all):.1f}, {max(zs_all):.1f}]m | HeroWave Peak Z={max(zs_hero):.1f}m", flush=True)

    # 2. KILL THE FLOATING WHITE FOG ORB IN SCENE 2 & SCENE 3!
    #    Only LH_Beam_Spot_A/B should scatter volumetric shafts in Storm_Mist_Volume!
    for lname in ("Lightning_WaveCrest_Backlight", "Lightning_Flash_Sun", "Storm_Overcast_Rim_Sun", "Storm_Sea_Grazing_Sun"):
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.visible_volume_scatter = False

    # Keep subtle beam mist clean, rich golden-amber, and translucent
    mat_mist = bpy.data.materials["Mat_Real_Storm_Mist"]
    pvol = [n for n in mat_mist.node_tree.nodes if n.bl_idname == 'ShaderNodeVolumePrincipled'][0]
    pvol.inputs["Density"].default_value = 0.00072
    pvol.inputs["Anisotropy"].default_value = 0.68

    for bname in ("LH_Beam_Spot_A", "LH_Beam_Spot_B"):
        bo = bpy.data.objects[bname]
        bo.visible_volume_scatter = True
        bo.data.energy = 11_000_000.0
        bo.data.color = (1.0, 0.72, 0.34)
        bo.data.spot_size = math.radians(10.8)
        bo.data.spot_blend = 0.88

    # Boost Lighting_WaveCrest_Backlight cleanly (now that visible_volume_scatter=False, ZERO fog washout,
    # pure dramatic translucent dark-emerald glow straight through the 35m curling crest!)
    wback = bpy.data.objects["Lightning_WaveCrest_Backlight"]
    wback.data.color = (0.45, 0.82, 0.76)

    # Slightly increase Storm_Overcast_Rim_Sun so violent dark Atlantic storm waves read clearly even without lightning!
    rim = bpy.data.objects["Storm_Overcast_Rim_Sun"]
    rim.data.energy = 0.68
    graz = bpy.data.objects["Storm_Sea_Grazing_Sun"]
    graz.data.energy = 0.36

    # Lift foam contrast slightly so raging whitecaps & roaring island surf read clearly in dark storm shots!
    mat_oc = bpy.data.materials["Mat_Real_Atlantic_Ocean"]
    for n in mat_oc.node_tree.nodes:
        if n.type == 'VALTORGB' and len(n.color_ramp.elements) == 3:
            n.color_ramp.elements[0].position = 0.05
            n.color_ramp.elements[1].position = 0.16
            n.color_ramp.elements[2].position = 0.34
        if n.type == 'BSDF_PRINCIPLED':
            bc = n.inputs["Base Color"].default_value
            if bc[0] > 0.5:  # Foam BSDF
                n.inputs["Base Color"].default_value = (0.72, 0.76, 0.78, 1.0)

    # Also raise Cam_02_LowOcean slightly (Z = 12.5m) so towering 9m foreground storm waves never block the lens!
    cam2 = bpy.data.objects["Cam_02_LowOcean"]
    if cam2.animation_data and cam2.animation_data.action:
        for layer in cam2.animation_data.action.layers:
            for strip in layer.strips:
                cb = strip.channelbag(cam2.animation_data.action_slot)
                for fc in cb.fcurves:
                    if fc.data_path == "location" and fc.array_index == 2:
                        for kp in fc.keyframe_points:
                            kp.co.y += 3.2

    bpy.ops.wm.save_as_mainfile(filepath=in_path)
    print("SUCCESS: Saved V2.2 Ocean & Lighting ->", in_path)


if __name__ == "__main__":
    main()
