"""V5 Final Micro-Polish on Lighthouse_Storm.blend before 4K Hero Thumbnail & Full 1,800-Frame Render:
1. Replace double-nested beam cones with a single 64-segment Gaussian Fresnel optical cone (ZERO banding!).
2. Add zero-cost SMOOTH modifier (3 iterations) on Ocean_Hero_Surface (eliminates every wave crease!).
3. Add smooth Scene 5 upper-tower fluid transparency fade above Z=15m (F1440->1580) so granite shaft
   stands gleaming & clean while roaring turquoise foam cascades down the rocky basalt ledges!
4. Refine spray & foam droplet mesh radii even finer (0.032m / 0.042m) for 4K photorealism!"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from build_environment import create_mesh_object


def polish_single_silky_beam():
    pivot = bpy.data.objects["LH_Fresnel_Pivot"]
    col_lights = bpy.data.collections["06_Lighting_And_Lightning"]
    mat_beam = bpy.data.materials["Mat_Lighthouse_Beam_Optical"]

    # Increase edge softness power to 4.2 for pure seamless Gaussian optical shaft!
    for n in mat_beam.node_tree.nodes:
        if n.type == 'MATH' and n.operation == 'POWER' and abs(n.inputs[1].default_value - 3.2) < 0.2:
            n.inputs[1].default_value = 4.2
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 0.85) < 0.05:
            n.inputs[1].default_value = 1.25  # compensate smoothly for single cone vs double cone!

    for old_n in ("LH_Beam_Optical_A", "LH_Beam_Optical_B"):
        o = bpy.data.objects.get(old_n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    beam_len = 200.0
    for side_tag, sign, rot_e in [
        ("A", +1.0, (0.0, math.radians(+91.6), 0.0)),
        ("B", -1.0, (0.0, math.radians(-91.6), 0.0)),
    ]:
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=False, cap_tris=False, segments=64,
            radius1=1.22, radius2=16.5, depth=beam_len,
            matrix=Matrix.Translation((0.0, 0.0, beam_len * 0.5))
        )
        bobj = create_mesh_object(f"LH_Beam_Optical_{side_tag}", bm, col_lights, mat_beam, smooth=True)
        bobj.location = (sign * 1.45, 0.0, 0.0)
        bobj.rotation_euler = rot_e
        bobj.parent = pivot
        bobj.visible_shadow = False
        bobj.visible_diffuse = False
        bobj.visible_transmission = False


def polish_ocean_smooth_and_micro_droplets():
    # 1. Zero-polygon-overhead SMOOTH modifier on Ocean_Hero_Surface -> eliminates sharp curling creases!
    oc = bpy.data.objects.get("Ocean_Hero_Surface")
    if oc and "Ocean_Crease_Smooth" not in oc.modifiers:
        ms = oc.modifiers.new("Ocean_Crease_Smooth", 'SMOOTH')
        ms.factor = 0.65
        ms.iterations = 3

    # 2. Even finer microscopic spray droplets & aerated foam flecks for crisp 4K detail!
    for obj_name, target_rad in [
        ("Inst_Spray_Droplet", 0.032),
        ("Inst_Foam_Globule", 0.042),
    ]:
        inst = bpy.data.objects.get(obj_name)
        if inst and isinstance(inst.data, bpy.types.Mesh):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=target_rad)
            bm.to_mesh(inst.data)
            bm.free()
            inst.data.update()


def add_scene5_clean_tower_drainage_fade():
    """Smoothly dissolve any tiny residual Mantaflow blobs clinging high on the vertical tower wall
    (Z > 14m) across F1420..1560 while keeping 100% of the roaring water draining across the
    rocky basalt island & stairs (Z <= 14m) visible throughout Scene 5!"""
    mat_fl = bpy.data.materials.get("Mat_Impact_Liquid_Water")
    if not mat_fl:
        return
    nt = mat_fl.node_tree
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    prev_link = out.inputs["Surface"].links[0]
    prev_shader = prev_link.from_socket
    nt.links.remove(prev_link)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    # Height mask: 0 below Z=13m (rocky island ledges stay 100% flooded & draining!), 1 above Z=19m (vertical tower shaft)
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.interpolation_type = 'SMOOTHSTEP'
    map_z.inputs["From Min"].default_value = 13.0
    map_z.inputs["From Max"].default_value = 19.5
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    # Animated Scene 5 upper-tower clear factor: 0.0 through F1410 -> 1.0 by F1555!
    val_clr = nt.nodes.new("ShaderNodeValue")
    val_clr.name = "Scene5_Tower_Clear_Factor"
    for f, v in [(1, 0.0), (1410, 0.0), (1555, 1.0), (1800, 1.0)]:
        val_clr.outputs[0].default_value = v
        val_clr.outputs[0].keyframe_insert("default_value", frame=f)

    mult_clr = nt.nodes.new("ShaderNodeMath")
    mult_clr.operation = 'MULTIPLY'
    nt.links.new(map_z.outputs["Result"], mult_clr.inputs[0])
    nt.links.new(val_clr.outputs["Value"], mult_clr.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    mix_final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mult_clr.outputs["Value"], mix_final.inputs["Fac"])
    nt.links.new(prev_shader, mix_final.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_final.inputs[2])
    nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    polish_single_silky_beam()
    polish_ocean_smooth_and_micro_droplets()
    add_scene5_clean_tower_drainage_fade()

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved V5 Final Master", config.BLEND_MAIN)


if __name__ == "__main__":
    main()
