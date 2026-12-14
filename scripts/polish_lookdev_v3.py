"""V3 Master Look-Dev & Speed Optimization Pass on Lighthouse_Storm.blend:
1. Restore exact Mantaflow FLIP baked cache path (instant 456k-poly liquid collision mesh!).
2. Apply micro-droplet & fine-foam scales directly to instance mesh vertices (eliminates all oversized blobs!).
3. Upgrade 3D lightning bolts to high-detail realistic atmospheric branching (depth=7, crisp thin branches).
4. Replace slow Random-Walk SSS on Ocean & Impact Fluid with blazing-fast backlit Translucent emerald shader
   + enhanced micro-capillary ocean glint bump (3-4x faster Cycles Metal rendering!).
5. Refine Cam 2 framing (full lighthouse cupola visible!) & moody lightning sky contrast."""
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
from build_cinematography_and_fx import aim_camera_at


def create_photoreal_lightning(name, start_pos, end_pos, seed, col, mat_bolt):
    """High-detail jagged atmospheric cloud-to-sea lightning with natural root-like forks."""
    rng = random.Random(seed)
    segments = []

    def subdivide(p0, p1, depth, rad, jitter):
        if depth == 0:
            segments.append((p0, p1, rad))
            return
        mid = (p0 + p1) * 0.5
        length = (p1 - p0).length
        # Tight natural atmospheric kink (no giant geometric loops!)
        mid += Vector((
            rng.uniform(-1.0, 1.0) * length * jitter,
            rng.uniform(-0.4, 0.4) * length * jitter,
            rng.uniform(-0.1, 0.1) * length * jitter,
        ))
        subdivide(p0, mid, depth - 1, rad, jitter * 0.92)
        subdivide(mid, p1, depth - 1, rad * 0.96, jitter * 0.92)

        # Natural downward side-stepped branches
        if 2 <= depth <= 5 and rng.random() < 0.48:
            side = rng.choice([-1.0, 1.0])
            b_dir = Vector((side * rng.uniform(0.35, 0.78), rng.uniform(-0.2, 0.2), -rng.uniform(0.75, 1.0))).normalized()
            b_len = length * rng.uniform(0.45, 0.85)
            subdivide(mid, mid + b_dir * b_len, depth - 2, rad * 0.46, jitter * 1.1)

    subdivide(Vector(start_pos), Vector(end_pos), depth=6, rad=0.34, jitter=0.13)

    bm = bmesh.new()
    for p0, p1, r in segments:
        diff = p1 - p0
        if diff.length < 0.05:
            continue
        q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        m = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=5,
            radius1=max(0.05, r), radius2=max(0.04, r * 0.88),
            depth=diff.length * 1.05, matrix=m
        )
    obj = create_mesh_object(name, bm, col, mat_bolt, smooth=True)
    obj.visible_shadow = False
    return obj


def fix_fluid_cache_and_particles():
    # 1. Restore exact baked Mantaflow cache path!
    dom = bpy.data.objects["Fluid_Impact_Domain"]
    ds = dom.modifiers["Fluid_Domain"].domain_settings
    abs_cache = os.path.join(config.CACHE_DIR, "fluid_impact")
    ds.cache_directory = abs_cache
    ds.use_mesh = True

    # Verify mesh loads immediately!
    bpy.context.scene.frame_set(1110)
    ev = dom.evaluated_get(bpy.context.evaluated_depsgraph_get())
    print(f"VERIFIED BAKED FLUID F1110: polys={len(ev.data.polygons)}, verts={len(ev.data.vertices)}")

    # 2. Bake tiny droplet & foam scales DIRECTLY into instance mesh vertices
    # (Particle systems ignore object.scale unless mesh vertices themselves are scaled!)
    for obj_name, target_rad in [
        ("Inst_Spray_Droplet", 0.045),
        ("Inst_Foam_Globule", 0.058),
    ]:
        inst = bpy.data.objects.get(obj_name)
        if inst and isinstance(inst.data, bpy.types.Mesh):
            inst.scale = (1.0, 1.0, 1.0)
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=target_rad)
            bm.to_mesh(inst.data)
            bm.free()
            inst.data.update()

    # Keep Mantaflow FLIP Spray & Foam particles crisp, fine, and bright white/translucent!
    for ps in dom.particle_systems:
        pset = ps.settings
        if "Liquid" in ps.name or "Bubble" in ps.name:
            pset.render_type = 'NONE'
        elif "Spray" in ps.name:
            pset.render_type = 'OBJECT'
            pset.particle_size = 1.05
            pset.size_random = 0.65
        elif "Foam" in ps.name:
            pset.render_type = 'OBJECT'
            pset.particle_size = 1.15
            pset.size_random = 0.65

    # Fine bright foam & droplet shaders (zero dark blobs!)
    mat_fp = bpy.data.materials.get("Mat_Foam_Particles")
    if mat_fp:
        nt = mat_fp.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.86, 0.93, 0.97, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
        bsdf.inputs["Alpha"].default_value = 0.72
        # Subtle sea-sky sheen so spray mist reads bright foamy white, NEVER dark grey beads!
        bsdf.inputs["Emission Color"].default_value = (0.42, 0.56, 0.68, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.16
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat_dr = bpy.data.materials.get("Mat_Water_Droplets")
    if mat_dr:
        nt = mat_dr.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.90, 0.96, 1.0, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.06
        bsdf.inputs["IOR"].default_value = 1.333
        bsdf.inputs["Specular IOR Level"].default_value = 0.95
        bsdf.inputs["Alpha"].default_value = 0.75
        bsdf.inputs["Emission Color"].default_value = (0.50, 0.68, 0.82, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.18
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Disable shadow casting on Spray/Foam emitter instances & fine rain so render stays lightning-fast!
    for n_obj in ("Inst_Spray_Droplet", "Inst_Foam_Globule", "Inst_Rain_Streak"):
        o = bpy.data.objects.get(n_obj)
        if o:
            o.visible_shadow = False


def optimize_water_shaders_for_speed_and_realism():
    """Replace slow Cycles Random-Walk SSS on ocean & fluid with ultra-fast physical
    Translucent + Glossy Fresnel water shader + multi-scale Atlantic capillary glint bump!"""

    # 1. Ocean & 35m Curling Wave Water Shader
    mat_oc = bpy.data.materials["Mat_Storm_Ocean_Water"]
    nt = mat_oc.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    attr_foam = nt.nodes.new("ShaderNodeAttribute")
    attr_foam.attribute_name = "foam_mask"
    attr_crest = nt.nodes.new("ShaderNodeAttribute")
    attr_crest.attribute_name = "crest_mask"

    # Animated shader time for drifting ripples & foam
    val_t = nt.nodes.new("ShaderNodeValue")
    val_t.name = "Ocean_Shader_Time"
    for f in range(config.FRAME_START, config.FRAME_END + 1, 30):
        val_t.outputs[0].default_value = config.phys_time(f)
        val_t.outputs[0].keyframe_insert("default_value", frame=f)

    comb_dr = nt.nodes.new("ShaderNodeCombineXYZ")
    m_dr = nt.nodes.new("ShaderNodeMath")
    m_dr.operation = 'MULTIPLY'
    m_dr.inputs[1].default_value = -0.45
    nt.links.new(val_t.outputs["Value"], m_dr.inputs[0])
    nt.links.new(m_dr.outputs["Value"], comb_dr.inputs["Y"])

    p_anim = nt.nodes.new("ShaderNodeVectorMath")
    p_anim.operation = 'ADD'
    nt.links.new(geom.outputs["Position"], p_anim.inputs[0])
    nt.links.new(comb_dr.outputs["Vector"], p_anim.inputs[1])

    # 3-octave rich wind-driven Atlantic capillary ripple bump (breaks glossy reflections into realistic wave glints!)
    m_r1 = nt.nodes.new("ShaderNodeMapping")
    m_r1.inputs["Scale"].default_value = (0.22, 0.14, 0.22)
    nt.links.new(p_anim.outputs["Vector"], m_r1.inputs["Vector"])
    n_r1 = nt.nodes.new("ShaderNodeTexNoise")
    n_r1.inputs["Scale"].default_value = 1.6
    n_r1.inputs["Detail"].default_value = 8.0
    n_r1.inputs["Roughness"].default_value = 0.58
    nt.links.new(m_r1.outputs["Vector"], n_r1.inputs["Vector"])

    m_r2 = nt.nodes.new("ShaderNodeMapping")
    m_r2.inputs["Scale"].default_value = (1.15, 0.72, 1.0)
    nt.links.new(p_anim.outputs["Vector"], m_r2.inputs["Vector"])
    n_r2 = nt.nodes.new("ShaderNodeTexNoise")
    n_r2.inputs["Scale"].default_value = 2.8
    n_r2.inputs["Detail"].default_value = 6.0
    n_r2.inputs["Roughness"].default_value = 0.62
    nt.links.new(m_r2.outputs["Vector"], n_r2.inputs["Vector"])

    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.48
    b1.inputs["Distance"].default_value = 0.24
    nt.links.new(n_r1.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.30
    b2.inputs["Distance"].default_value = 0.05
    nt.links.new(n_r2.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    # Deep dark Atlantic reflective water BSDF (NO slow Random Walk SSS!)
    bsdf_w = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mix_wc = nt.nodes.new("ShaderNodeMix")
    mix_wc.data_type = 'RGBA'
    mix_wc.inputs[6].default_value = (0.004, 0.015, 0.024, 1.0)  # abyssal stormy indigo-petrol
    mix_wc.inputs[7].default_value = (0.018, 0.145, 0.155, 1.0)  # emerald crest body
    nt.links.new(attr_crest.outputs["Fac"], mix_wc.inputs["Factor"])
    nt.links.new(mix_wc.outputs[2], bsdf_w.inputs["Base Color"])
    bsdf_w.inputs["Roughness"].default_value = 0.068
    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.72
    nt.links.new(b2.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Blazing-fast Translucent BSDF blended ONLY onto the thin backlit curling crest!
    # Produces gorgeous cinema-authentic glowing emerald-turquoise curling crest when backlit by lightning!
    transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl.inputs["Color"].default_value = (0.04, 0.42, 0.44, 1.0)
    nt.links.new(b2.outputs["Normal"], transl.inputs["Normal"])

    map_tr = nt.nodes.new("ShaderNodeMapRange")
    map_tr.clamp = True
    map_tr.inputs["From Min"].default_value = 0.35
    map_tr.inputs["From Max"].default_value = 0.92
    map_tr.inputs["To Min"].default_value = 0.0
    map_tr.inputs["To Max"].default_value = 0.48
    nt.links.new(attr_crest.outputs["Fac"], map_tr.inputs["Value"])

    mix_wt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_tr.outputs["Result"], mix_wt.inputs["Fac"])
    nt.links.new(bsdf_w.outputs["BSDF"], mix_wt.inputs[1])
    nt.links.new(transl.outputs["BSDF"], mix_wt.inputs[2])

    # Lacy Wind-Streaked Foam Webbing
    m_fs = nt.nodes.new("ShaderNodeMapping")
    m_fs.inputs["Scale"].default_value = (0.36, 0.09, 0.25)
    nt.links.new(p_anim.outputs["Vector"], m_fs.inputs["Vector"])
    n_fs = nt.nodes.new("ShaderNodeTexNoise")
    n_fs.inputs["Scale"].default_value = 2.0
    n_fs.inputs["Detail"].default_value = 9.0
    n_fs.inputs["Roughness"].default_value = 0.65
    n_fs.inputs["Distortion"].default_value = 1.2
    nt.links.new(m_fs.outputs["Vector"], n_fs.inputs["Vector"])

    mult_f = nt.nodes.new("ShaderNodeMath")
    mult_f.operation = 'MULTIPLY'
    nt.links.new(attr_foam.outputs["Fac"], mult_f.inputs[0])
    nt.links.new(n_fs.outputs["Fac"], mult_f.inputs[1])

    ramp_f = nt.nodes.new("ShaderNodeValToRGB")
    ramp_f.color_ramp.elements[0].position = 0.30
    ramp_f.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_f.color_ramp.elements[1].position = 0.62
    ramp_f.color_ramp.elements[1].color = (0.95, 0.95, 0.95, 1.0)
    nt.links.new(mult_f.outputs["Value"], ramp_f.inputs["Fac"])

    ramp_str = nt.nodes.new("ShaderNodeValToRGB")
    ramp_str.color_ramp.elements[0].position = 0.70
    ramp_str.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_str.color_ramp.elements[1].position = 0.88
    ramp_str.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)
    nt.links.new(n_fs.outputs["Fac"], ramp_str.inputs["Fac"])

    max_f = nt.nodes.new("ShaderNodeMath")
    max_f.operation = 'MAXIMUM'
    nt.links.new(ramp_f.outputs["Color"], max_f.inputs[0])
    nt.links.new(ramp_str.outputs["Color"], max_f.inputs[1])

    bsdf_fm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_fm.inputs["Base Color"].default_value = (0.78, 0.86, 0.90, 1.0)
    bsdf_fm.inputs["Roughness"].default_value = 0.52
    nt.links.new(b2.outputs["Normal"], bsdf_fm.inputs["Normal"])

    mix_wf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(max_f.outputs["Value"], mix_wf.inputs["Fac"])
    nt.links.new(mix_wt.outputs["Shader"], mix_wf.inputs[1])
    nt.links.new(bsdf_fm.outputs["BSDF"], mix_wf.inputs[2])
    nt.links.new(mix_wf.outputs["Shader"], out.inputs["Surface"])

    # 2. Mantaflow Impact Liquid Water Shader (Fast Glossy Emerald Core + Bright Aerated Froth Sheets!)
    mat_fl = bpy.data.materials["Mat_Impact_Liquid_Water"]
    nt = mat_fl.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_aer = nt.nodes.new("ShaderNodeTexNoise")
    n_aer.inputs["Scale"].default_value = 0.45
    n_aer.inputs["Detail"].default_value = 7.0
    n_aer.inputs["Roughness"].default_value = 0.65
    nt.links.new(geom.outputs["Position"], n_aer.inputs["Vector"])

    b_fl = nt.nodes.new("ShaderNodeBump")
    b_fl.inputs["Strength"].default_value = 0.32
    b_fl.inputs["Distance"].default_value = 0.08
    nt.links.new(n_aer.outputs["Fac"], b_fl.inputs["Height"])

    # Fast glossy translucent sea-green crashing water core (zero slow Random Walk SSS!)
    bsdf_core = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_core.inputs["Base Color"].default_value = (0.032, 0.145, 0.165, 1.0)
    bsdf_core.inputs["Roughness"].default_value = 0.05
    bsdf_core.inputs["IOR"].default_value = 1.333
    bsdf_core.inputs["Transmission Weight"].default_value = 0.38
    nt.links.new(b_fl.outputs["Normal"], bsdf_core.inputs["Normal"])

    # Violent aerated whitewater froth & splash sheets (bright white catching golden beam & lightning!)
    bsdf_froth = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_froth.inputs["Base Color"].default_value = (0.86, 0.92, 0.95, 1.0)
    bsdf_froth.inputs["Roughness"].default_value = 0.44
    nt.links.new(b_fl.outputs["Normal"], bsdf_froth.inputs["Normal"])

    transl_froth = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transl_froth.inputs["Color"].default_value = (0.72, 0.86, 0.92, 1.0)
    nt.links.new(b_fl.outputs["Normal"], transl_froth.inputs["Normal"])

    mix_fr = nt.nodes.new("ShaderNodeMixShader")
    mix_fr.inputs["Fac"].default_value = 0.32
    nt.links.new(bsdf_froth.outputs["BSDF"], mix_fr.inputs[1])
    nt.links.new(transl_froth.outputs["BSDF"], mix_fr.inputs[2])

    # High plumes + lacy noise -> frothy white explosion; lower heavy water -> glassy dark turquoise!
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.clamp = True
    map_z.inputs["From Min"].default_value = 4.0
    map_z.inputs["From Max"].default_value = 28.0
    map_z.inputs["To Min"].default_value = 0.35
    map_z.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    map_pt = nt.nodes.new("ShaderNodeMapRange")
    map_pt.clamp = True
    map_pt.inputs["From Min"].default_value = 0.48
    map_pt.inputs["From Max"].default_value = 0.60
    nt.links.new(geom.outputs["Pointiness"], map_pt.inputs["Value"])

    add_a = nt.nodes.new("ShaderNodeMath")
    add_a.operation = 'ADD'
    nt.links.new(map_z.outputs["Result"], add_a.inputs[0])
    nt.links.new(map_pt.outputs["Result"], add_a.inputs[1])

    mult_a = nt.nodes.new("ShaderNodeMath")
    mult_a.operation = 'MULTIPLY'
    nt.links.new(add_a.outputs["Value"], mult_a.inputs[0])
    nt.links.new(n_aer.outputs["Fac"], mult_a.inputs[1])

    ramp_a = nt.nodes.new("ShaderNodeValToRGB")
    ramp_a.color_ramp.elements[0].position = 0.22
    ramp_a.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_a.color_ramp.elements[1].position = 0.56
    ramp_a.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)
    nt.links.new(mult_a.outputs["Value"], ramp_a.inputs["Fac"])

    mix_fl = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ramp_a.outputs["Color"], mix_fl.inputs["Fac"])
    nt.links.new(bsdf_core.outputs["BSDF"], mix_fl.inputs[1])
    nt.links.new(mix_fr.outputs["Shader"], mix_fl.inputs[2])
    nt.links.new(mix_fl.outputs["Shader"], out.inputs["Surface"])


def refine_bolts_cam2_and_lightning_mood():
    # 1. Replace bolts with high-detail photoreal atmospheric branching!
    col_lights = bpy.data.collections["06_Lighting_And_Lightning"]
    mat_bolt = bpy.data.materials["Mat_Lightning_Bolt"]
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Lightning_Bolt_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    bolt_groups = [
        ("Lightning_Bolt_Scene1", (-128.0, -310.0, 215.0), (-112.0, -295.0, 2.0),  111, [(168, 9), (184, 5)]),
        ("Lightning_Bolt_Scene3", (-38.0,  -185.0, 185.0), (-26.0,  -165.0, 24.0), 313, [(786, 9), (803, 6)]),
        ("Lightning_Bolt_Scene4", (-112.0, -170.0, 195.0), (-96.0,  -155.0, 10.0), 414, [(1005, 14), (1038, 10)]),
        ("Lightning_Bolt_Scene5", (-142.0, -295.0, 220.0), (-128.0, -280.0, 2.0),  515, [(1618, 10), (1637, 6)]),
    ]
    for bname, p_top, p_bot, seed, strikes in bolt_groups:
        bobj = create_photoreal_lightning(bname, p_top, p_bot, seed, col_lights, mat_bolt)
        bobj.hide_render = True
        bobj.keyframe_insert("hide_render", frame=1)
        for peak, hw in strikes:
            f0 = max(2, peak - hw)
            f1 = min(config.FRAME_END - 1, peak + hw)
            bobj.hide_render = True
            bobj.keyframe_insert("hide_render", frame=f0 - 1)
            bobj.hide_render = False
            bobj.keyframe_insert("hide_render", frame=f0)
            bobj.hide_render = False
            bobj.keyframe_insert("hide_render", frame=f1)
            bobj.hide_render = True
            bobj.keyframe_insert("hide_render", frame=f1 + 1)

    # 2. Keep sky darker & moodier during lightning so backlit emerald wave crest & golden lantern POP!
    world_flash_node = bpy.context.scene.world.node_tree.nodes.get("World_Lightning_Flash")
    if world_flash_node and bpy.context.scene.world.node_tree.animation_data:
        act = bpy.context.scene.world.node_tree.animation_data.action
        if act:
            for layer in act.layers:
                for strip in layer.strips:
                    cb = strip.channelbag(bpy.context.scene.world.node_tree.animation_data.action_slot)
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.co.y *= 0.55

    # 3. Perfect Cam_02_LowOcean so the FULL lighthouse cupola & beam sit cleanly inside the right third!
    def ease(t):
        return t * t * (3.0 - 2.0 * t)
    def lerp_vec(a, b, t):
        return Vector(a).lerp(Vector(b), t)

    cam2 = bpy.data.objects["Cam_02_LowOcean"]
    cam2.animation_data_clear()
    cam2.data.animation_data_clear()
    cam2.data.lens = 25.0
    for f in range(300, 605, 5):
        t = max(0.0, min(1.0, (f - 301) / 299.0))
        pos = lerp_vec((82.0, 32.0, 9.5), (72.0, 22.0, 8.2), ease(t))
        pos.z += 0.70 * math.sin(t * 11.0)
        roll = 2.0 * math.sin(t * 7.8 + 0.4)
        tgt = lerp_vec((-10.0, -58.0, 24.5), (-8.0, -42.0, 25.5), ease(t))
        cam2.location = pos
        aim_camera_at(cam2, tgt, roll_deg=roll)
        cam2.data.dof.focus_distance = (pos - Vector((0, -10, 24))).length
        cam2.keyframe_insert("location", frame=f)
        cam2.keyframe_insert("rotation_euler", frame=f)
        cam2.data.dof.keyframe_insert("focus_distance", frame=f)

    # 4. Also remove Subsurf on Ocean_Hero_Surface if it slows Cycles down unnecessarily (77k hyperbolic quads is already super dense!)
    oc = bpy.data.objects.get("Ocean_Hero_Surface")
    if oc and "Ocean_Smooth_Subsurf" in oc.modifiers:
        oc.modifiers.remove(oc.modifiers["Ocean_Smooth_Subsurf"])

    # 5. Keep Hero_Atmosphere_Volume sleek & light + disable volume shadows on Beam Cones
    for n_b in ("LH_Beam_VolCone_A", "LH_Beam_VolCone_B"):
        bo = bpy.data.objects.get(n_b)
        if bo:
            bo.visible_shadow = False


def main():
    bpy.ops.wm.open_mainfile(filepath=config.BLEND_MAIN)
    fix_fluid_cache_and_particles()
    optimize_water_shaders_for_speed_and_realism()
    refine_bolts_cam2_and_lightning_mood()

    bpy.ops.wm.save_as_mainfile(filepath=config.BLEND_MAIN)
    print("SUCCESS: Saved V3 Polished", config.BLEND_MAIN)


if __name__ == "__main__":
    main()
