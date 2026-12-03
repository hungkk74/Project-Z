"""Moebius-Grade 3D Canyon Stage + Grounded Crystal-Arm Ira Renderer for Cutscene 05 (Bone Valley).

Uses smooth stratified dusk sunlight & real long cast shadows (no blocky binary floor blobs!),
textured canyon cliff ridges, Dong Son Wind Tower horizon monument, and grounded Ira figure —
with foreground anatomical Ligne-Claire child skeletons + Moebius pen crosshatching added in post-process.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_dot2_common as B

RAW_ILLUST = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw_illus")
RAW_ILLUST.mkdir(parents=True, exist_ok=True)


def _lit_gouache_mat(name: str, cols: tuple[str, str, str, str], tex: str = "sand", smooth_blend: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if tex == "sand" or smooth_blend:
        # Real lit Diffuse shader receiving long sunset shadows without heavy tiger-stripe bands
        bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns_g = nt.nodes.new("ShaderNodeTexNoise")
        ns_g.inputs["Scale"].default_value = 0.28 if tex == "sand" else 1.2
        ns_g.inputs["Detail"].default_value = 3.0
        ns_g.inputs["Distortion"].default_value = 0.6
        nt.links.new(tc.outputs["Object"], ns_g.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "LINEAR"
        ramp.color_ramp.elements[0].position = 0.30
        ramp.color_ramp.elements[0].color = B.col_lin("sand_copper" if tex == "sand" else cols[2])
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[1].color = B.col_lin("sand_amber" if tex == "sand" else cols[3])

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.05
        bmp.inputs["Distance"].default_value = 0.04
        nt.links.new(ns_g.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(ns_g.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Color"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    sun = Vector((-0.60, -0.45, 0.66)).normalized()
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (sun.x, sun.y, sun.z)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.5 if tex == "strata" else 10.0
    ns.inputs["Detail"].default_value = 4.0
    if tex == "strata":
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.4, 0.4, 4.8)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    else:
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    sc = nt.nodes.new("ShaderNodeMath")
    sc.operation = "MULTIPLY"
    sc.inputs[1].default_value = 0.25 if tex == "strata" else 0.12
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.35
    mr.inputs["From Max"].default_value = 0.88

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = B.col_lin(cols[0])
    ramp.color_ramp.elements[1].position = 0.28
    ramp.color_ramp.elements[1].color = B.col_lin(cols[1])
    for pos, ck in ((0.55, cols[2]), (0.80, cols[3])):
        e = ramp.color_ramp.elements.new(pos)
        e.color = B.col_lin(ck)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(geom.outputs["Normal"], dot.inputs[0])
    nt.links.new(ns.outputs["Fac"], sc.inputs[0])
    nt.links.new(dot.outputs["Value"], add.inputs[0])
    nt.links.new(sc.outputs["Value"], add.inputs[1])
    nt.links.new(add.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _build_terrain(mat_sand, mat_rock, mat_deadroot) -> None:
    mesh = bpy.data.meshes.new("ValleyFloorMesh")
    bm = bmesh.new()
    nx, ny = 140, 140
    verts = [[None] * nx for _ in range(ny)]
    for j in range(ny):
        v = j / (ny - 1)
        y = -8.0 + (v ** 1.35) * 145.0
        for i in range(nx):
            u = i / (nx - 1) - 0.5
            x = u * (24.0 + (v ** 1.2) * 115.0)
            path_dist = abs(x - math.sin(y * 0.06) * 2.2)
            bank = max(0.0, (path_dist - 1.9) * 0.16)
            rip = 0.08 * math.sin(y * 0.85 + x * 0.15) + 0.06 * noise.noise(Vector((x * 0.35, y * 0.35, 1.0)))
            strata = 0.20 * noise.multi_fractal(Vector((x * 0.14, y * 0.14, 0.3)), 1.0, 2.0, 3)
            z = min(2.8, bank * (0.4 + 0.6 * abs(noise.noise(Vector((x * 0.1, y * 0.1, 2.0)))))) + rip + (strata * min(1.0, bank * 0.45))
            if abs(x) < 1.6 and 7.5 <= y <= 14.0:
                z *= 0.14
            verts[j][i] = bm.verts.new((x, y, z))
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("ValleyFloor", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat_sand)

    # Tall Stratified Sandstone Canyon Walls & Distant Moebius Mesas
    mesa_specs = [
        (-15.5, 22.0, 7.5, 11.0, 10.2, 0.25),
        (17.0, 25.0, 8.2, 12.0, 11.2, -0.30),
        (-28.0, 52.0, 12.0, 14.0, 16.5, 0.15),
        (29.0, 56.0, 13.0, 15.0, 18.0, -0.20),
        (-42.0, 95.0, 18.0, 16.0, 22.0, 0.10),
        (44.0, 98.0, 19.0, 16.0, 23.0, -0.15),
    ]
    for idx, (mx, my, rx, ry, h, yaw) in enumerate(mesa_specs):
        m_mesh = bpy.data.meshes.new(f"Mesa{idx}")
        bm2 = bmesh.new()
        rings_n, segs_n = 18, 22
        ring_v = []
        for r_i in range(rings_n + 1):
            t = r_i / rings_n
            step_t = math.floor(t * 7.0) / 7.0 * 0.42 + t * 0.58
            rad_scale = 1.0 - step_t * 0.48 + 0.05 * math.sin(t * 22.0)
            rv = []
            for s_i in range(segs_n):
                ang = (s_i / segs_n) * 2.0 * math.pi + yaw
                flute = 1.0 + 0.15 * noise.noise(Vector((math.cos(ang) * 2.4, math.sin(ang) * 2.4, t * 4.5 + idx)))
                rv.append(bm2.verts.new((math.cos(ang) * rx * rad_scale * flute, math.sin(ang) * ry * rad_scale * flute, -1.2 + t * h)))
            ring_v.append(rv)
        for r_i in range(rings_n):
            for s_i in range(segs_n):
                sn = (s_i + 1) % segs_n
                bm2.faces.new((ring_v[r_i][s_i], ring_v[r_i][sn], ring_v[r_i + 1][sn], ring_v[r_i + 1][s_i]))
        bm2.faces.new(ring_v[-1])
        bm2.normal_update()
        bm2.to_mesh(m_mesh)
        bm2.free()
        mo = bpy.data.objects.new(f"Mesa_{idx}", m_mesh)
        bpy.context.scene.collection.objects.link(mo)
        mo.location = (mx, my, 0.0)
        mo.data.materials.append(mat_rock)

    # Cham steles & gnarled dead banyan root snags embedded in canyon sand
    rng = random.Random(505)
    for bi in range(18):
        side = -1 if bi % 2 == 0 else 1
        bx = side * rng.uniform(3.4, 11.5)
        by = rng.uniform(1.0, 40.0)
        bz = max(0.0, (abs(bx) - 1.9) * 0.11)
        bm_r = bmesh.new()
        if bi % 4 == 0:
            # Low rugged stratified rock shelf buried flush in dune sand
            B.bm_ellipsoid(bm_r, (rng.uniform(0.45, 0.85), rng.uniform(0.35, 0.65), rng.uniform(0.15, 0.26)), 8, 5, (0, 0, 0.02), rot=(0, rng.uniform(-0.12, 0.12), rng.uniform(0, 3.14)))
            mat_use = mat_rock
        elif bi % 4 == 1:
            B.bm_gnarled_root(bm_r, 0.22, 0.06, 0.95, 7, 4, 0.16 * side, 0.5, (0, 0, 0.22))
            mat_use = mat_deadroot
        else:
            B.bm_ellipsoid(bm_r, (rng.uniform(0.30, 0.65), rng.uniform(0.25, 0.55), rng.uniform(0.14, 0.28)), 8, 5, (0, 0, 0.03), rot=(0, rng.uniform(-0.15, 0.15), rng.uniform(0, 3.14)))
            mat_use = mat_rock
        mr = bpy.data.meshes.new(f"PropStone_{bi}")
        bm_r.normal_update()
        bm_r.to_mesh(mr)
        bm_r.free()
        po = bpy.data.objects.new(f"Prop_{bi}", mr)
        bpy.context.scene.collection.objects.link(po)
        po.location = (bx, by, bz)
        po.data.materials.append(mat_use)


def _build_wind_tower(mats: dict) -> None:
    mesh = bpy.data.meshes.new("WindTowerMesh")
    bm = bmesh.new()
    B.bm_cone(bm, 7.8, 5.4, 6.5, 12, (0, 0, 3.2))
    B.bm_cone(bm, 4.6, 2.5, 38.0, 16, (0, 0, 22.0))
    for rx in (-3.8, 3.8):
        B.bm_box(bm, (2.2, 3.6, 14.0), (rx, -0.5, 7.5), bevel=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    tower = bpy.data.objects.new("WindTower", mesh)
    bpy.context.scene.collection.objects.link(tower)
    tower.location = (2.2, 115.0, 0.0)
    tower.data.materials.append(mats["ceramic"])

    bm_r = bmesh.new()
    for rz, rr in ((14.0, 4.2), (24.5, 3.5), (34.5, 2.9)):
        B.bm_cone(bm_r, rr, rr, 1.2, 16, (0, 0, rz))
    # Concentric Dong Son astronomical rings on tower facade
    for rad, dep in ((3.2, 1.2), (2.2, 1.5), (1.0, 1.8)):
        B.bm_cone(bm_r, rad, rad, dep, 16, (0, -3.5, 19.5), rot=(1.57, 0, 0))
    B.bm_box(bm_r, (0.65, 1.4, 10.5), (0, -4.1, 9.5))
    for sx in (-1, 1):
        d_vec = Vector((sx * 16.5, 0, 0.0)) - Vector((sx * 2.9, 0, 24.5))
        q = Vector((0, 0, 1)).rotation_difference(d_vec.normalized()).to_matrix().to_4x4()
        prev = set(bm_r.verts)
        bmesh.ops.create_cone(bm_r, cap_ends=True, segments=6, radius1=0.16, radius2=0.16, depth=d_vec.length)
        B._xf_new(bm_r, prev, Matrix.Translation((sx * 9.7, 0, 12.2)) @ q)
        B.bm_box(bm_r, (2.4, 2.2, 3.0), (sx * 16.5, 0, 1.2), bevel=True)
    rm = bpy.data.meshes.new("WindTowerTrimMesh")
    bm_r.normal_update()
    bm_r.to_mesh(rm)
    bm_r.free()
    trim = bpy.data.objects.new("WindTowerTrim", rm)
    bpy.context.scene.collection.objects.link(trim)
    trim.location = (2.2, 115.0, 0.0)
    trim.data.materials.append(mats["brass"])


def _build_ira_grounded(pos: tuple[float, float, float], mats: dict) -> None:
    def make_obj(name, builder, mat):
        m = bpy.data.meshes.new(name + "_m")
        bm = bmesh.new()
        builder(bm)
        bm.normal_update()
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        bpy.context.scene.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = (0, 0, 0.22)
        o.data.materials.append(mat)
        return o

    # Solid grounded boots + shin gaiters
    make_obj("Ira_Boots", lambda bm: (
        B.bm_box(bm, (0.20, 0.13, 0.12), (-0.12, -0.05, 0.06), bevel=True),
        B.bm_box(bm, (0.20, 0.13, 0.12), (0.14, 0.07, 0.06), bevel=True),
        B.bm_cone(bm, 0.075, 0.095, 0.65, 8, (-0.12, -0.04, 0.39)),
        B.bm_cone(bm, 0.075, 0.095, 0.65, 8, (0.12, 0.05, 0.39)),
    ), mats["leather"])

    make_obj("Ira_Tunic", lambda bm: (
        B.bm_cone(bm, 0.29, 0.21, 0.88, 12, (0, 0, 0.94)),
        B.bm_box(bm, (0.35, 0.29, 0.08), (0, 0, 0.94), bevel=True),
    ), mats["indigo"])

    def _cloak(bm):
        for fi in range(6):
            ang = -1.2 + fi * 0.45
            cx = -0.08 + math.sin(ang) * 0.26
            cy = -0.14 + math.cos(ang) * 0.14
            h_f = 1.08 - (fi % 2) * 0.10
            B.bm_gnarled_root(bm, 0.14, 0.07, h_f, 7, 5, -0.06, 0.2, (cx, cy, 0.84))
        B.bm_cone(bm, 0.31, 0.23, 0.44, 10, (-0.02, -0.02, 1.35))
    make_obj("Ira_Cloak", _cloak, mats["terra"])

    make_obj("Ira_RightArm", lambda bm: (
        B.bm_cone(bm, 0.068, 0.082, 0.52, 8, (0.24, 0.02, 1.18), rot=(0, -0.25, 0)),
        B.bm_box(bm, (0.07, 0.05, 0.76), (0.30, -0.06, 0.82), rot=(0.2, 0.55, 0), bevel=True),
    ), mats["steel"])

    make_obj("Ira_VeilMask", lambda bm: B.bm_ellipsoid(bm, (0.16, 0.15, 0.18), 12, 8, (0.02, 0.02, 1.59)), mats["indigo"])
    make_obj("Ira_TurbanMid", lambda bm: (
        B.bm_cone(bm, 0.21, 0.19, 0.12, 12, (0, 0, 1.69)),
        B.bm_gnarled_root(bm, 0.11, 0.03, 0.68, 7, 5, 0.18, 0.2, (-0.28, -0.28, 1.40)),
    ), mats["terra"])
    make_obj("Ira_TurbanTop", lambda bm: B.bm_ellipsoid(bm, (0.18, 0.17, 0.11), 12, 8, (0.0, 0.0, 1.78)), mats["sand_matte"])

    def _cryst_arm(bm):
        B.bm_crystal_shard(bm, 0.12, 0.50, (-0.24, -0.08, 1.20), rot=(0.35, -0.85, 0))
        B.bm_crystal_shard(bm, 0.10, 0.44, (-0.38, -0.16, 1.02), rot=(0.45, -1.05, 0.2))
        B.bm_crystal_shard(bm, 0.065, 0.28, (-0.42, -0.20, 0.94), rot=(0.2, -1.35, -0.3))
        B.bm_crystal_shard(bm, 0.060, 0.26, (-0.34, -0.24, 0.98), rot=(0.6, -1.15, 0.1))
        B.bm_crystal_shard(bm, 0.085, 0.32, (-0.20, -0.02, 1.35), rot=(0.1, -0.45, 0))
    o_cr = make_obj("Ira_CrystalArm", _cryst_arm, mats["em_sap"])
    for f in o_cr.data.polygons:
        f.use_smooth = False


def render_bone_valley() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.eevee.taa_render_samples = 8
    sc.eevee.use_shadows = True

    # Low twilight sunset directional light casting grounded architectural & Ira shadows across desert floor
    sun_d = bpy.data.lights.new("Sunset", "SUN")
    sun_d.energy = 2.4
    sun_d.color = (1.0, 0.90, 0.78)
    sun_o = bpy.data.objects.new("Sunset", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(62), math.radians(-18), math.radians(-35)), "XYZ")

    world = bpy.data.worlds.new("DuskAmbient")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = B.col_lin("dusk_plum")
        bg.inputs["Strength"].default_value = 0.85

    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 2.0
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fset = vl.freestyle_settings
    if not fset.linesets:
        fset.linesets.new("MoebiusInk")
    ls = fset.linesets[0]
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("MoebiusInkStyle")
    ls.select_silhouette = True
    ls.select_crease = True
    ls.select_border = True
    ls.linestyle.color = (0.04, 0.02, 0.06)
    ls.linestyle.thickness = 1.9

    cam_d = bpy.data.cameras.new("ValleyCam")
    cam_d.lens = 30.0
    cam_o = bpy.data.objects.new("ValleyCam", cam_d)
    sc.collection.objects.link(cam_o)
    cam_o.location = Vector((-1.1, -3.0, 2.05))
    cam_o.rotation_euler = (Vector((0.2, 16.0, 1.80)) - cam_o.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o

    mats = {
        "sand": _lit_gouache_mat("M_Sand", ("sand_umber", "sand_sienna", "sand_copper", "sand_gold"), "sand", smooth_blend=True),
        "sand_matte": _lit_gouache_mat("M_SandMatte", ("sand_umber", "sand_sienna", "sand_copper", "sand_gold"), "cloth"),
        "rock": _lit_gouache_mat("M_Rock", ("ink_obsidian", "coral_deep", "coral_mid", "coral_lit"), "strata"),
        "deadroot": _lit_gouache_mat("M_DeadRoot", ("ink_obsidian", "sand_deep", "coral_deep", "coral_mid"), "strata"),
        "ceramic": _lit_gouache_mat("M_Ceramic", ("dusk_indigo", "ceramic_shadow", "ceramic_mid", "ceramic_lit"), "cloth"),
        "brass": _lit_gouache_mat("M_Brass", ("vael_bronze_dark", "sand_umber", "vael_brass", "sand_gold"), "cloth"),
        "indigo": _lit_gouache_mat("M_Indigo", ("ink_obsidian", "dusk_night", "cham_deep", "cham_mid"), "cloth"),
        "terra": _lit_gouache_mat("M_Terra", ("sand_deep", "coral_deep", "coral_mid", "coral_lit"), "cloth"),
        "leather": _lit_gouache_mat("M_Leather", ("ink_obsidian", "sand_deep", "sand_umber", "sand_sienna"), "cloth"),
        "steel": _lit_gouache_mat("M_Steel", ("ink_obsidian", "vael_iron_dark", "vael_iron_mid", "vael_iron_lit"), "cloth"),
        "em_sap": _lit_gouache_mat("M_EmSap", ("sap_abyss", "sap_jade", "sap_neon", "sap_core"), "cloth"),
    }

    _build_terrain(mats["sand"], mats["rock"], mats["deadroot"])
    _build_wind_tower(mats)
    # Note: 4 Ligne-Claire child skeletons (#12, #27, #33, #40) + cracked compasses are hand-drawn
    # in process_dot2_illustrations.py directly atop the desert trail with crisp anatomical line art!
    _build_ira_grounded((0.12, 8.9, 0.02), mats)

    sc.render.filepath = str(RAW_ILLUST / "cutscene_05_bone_valley_raw.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered Bone Valley stage with real long desert shadows cleanly.")


if __name__ == "__main__":
    render_bone_valley()
