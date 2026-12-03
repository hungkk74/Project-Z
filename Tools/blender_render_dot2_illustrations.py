"""Blender 5.3 Monumental Architectural & Organic 3D Stage Renderer (Moebius x Blasphemous x SE-Asia).

Generates textured, brick-jointed, stratified, bump-lit 3D environment & cutscene plates
with guaranteed vertical Window-Y pastel skies, calibrated cel light ramps (zero whiteout),
and Freestyle ink contours. Painterly Ligne Claire character anatomy & story relics are
layered in post-processing by process_dot2_illustrations.py.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_dot2_common as B

ROOT = Path(r"d:\Project z")
RAW_ILLUST = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw_illus")
RAW_ILLUST.mkdir(parents=True, exist_ok=True)


def _make_textured_cel_mat(
    name: str,
    c_deep: str,
    c_shadow: str,
    c_mid: str,
    c_lit: str,
    tex_kind: str = "sand",
    emit: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if emit > 0.0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = B.col_lin(c_lit)
        em.inputs["Strength"].default_value = emit
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return mat

    tc = nt.nodes.new("ShaderNodeTexCoord")
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    # Calibrated 0.48 albedo gives vibrant sunlit ochre/terracotta without whiteout
    bsdf.inputs["Color"].default_value = (0.48, 0.48, 0.48, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.05

    tex_val = None
    if tex_kind == "brick":
        # Map horizontal wall coordinates cleanly via (X+Y, Z) so bricks form real horizontal masonry!
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        add_xy = nt.nodes.new("ShaderNodeMath")
        add_xy.operation = "ADD"
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["X"], add_xy.inputs[0])
        nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
        nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
        nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
        brk = nt.nodes.new("ShaderNodeTexBrick")
        brk.inputs["Scale"].default_value = 2.6
        brk.inputs["Mortar Size"].default_value = 0.025
        brk.inputs["Mortar Smooth"].default_value = 0.15
        brk.inputs["Color1"].default_value = (0.95, 0.95, 0.95, 1.0)
        brk.inputs["Color2"].default_value = (0.76, 0.76, 0.76, 1.0)
        brk.inputs["Mortar"].default_value = (0.28, 0.28, 0.28, 1.0)
        nt.links.new(comb.outputs["Vector"], brk.inputs["Vector"])
        nt.links.new(brk.outputs["Fac"], bump.inputs["Height"])
        tex_val = brk.outputs["Color"]
    elif tex_kind == "strata":
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = 1.2
        wave.inputs["Distortion"].default_value = 2.8
        wave.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        tex_val = wave.outputs["Fac"]
    elif tex_kind == "bark":
        noise = nt.nodes.new("ShaderNodeTexNoise")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (4.5, 4.5, 1.0)
        noise.inputs["Scale"].default_value = 3.2
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Distortion"].default_value = 1.2
        nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tex_val = noise.outputs["Fac"]
    elif tex_kind == "salt":
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 2.6
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
        tex_val = vor.outputs["Distance"]
    else:  # Subtle organic wind-blown sand grain (no harsh bands!)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2.4
        noise.inputs["Detail"].default_value = 3.0
        noise.inputs["Distortion"].default_value = 0.8
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tex_val = noise.outputs["Fac"]

    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])

    # Delicate 3.5% micro-relief -> lush pastel cel washes with fine architectural grain!
    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.035
    nt.links.new(s2rgb.outputs["Color"], mix_f.inputs["A"])
    nt.links.new(tex_val, mix_f.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = B.col_lin(c_deep)
    e1 = ramp.color_ramp.elements.new(0.24)
    e1.color = B.col_lin(c_shadow)
    e2 = ramp.color_ramp.elements.new(0.50)
    e2.color = B.col_lin(c_mid)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = B.col_lin(c_lit)

    nt.links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], out.inputs["Surface"])
    return mat


def _make_sky_mat(name: str, cols: list[tuple[float, str]]) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = cols[0][0]
    ramp.color_ramp.elements[0].color = B.col_lin(cols[0][1])
    ramp.color_ramp.elements[1].position = cols[-1][0]
    ramp.color_ramp.elements[1].color = B.col_lin(cols[-1][1])
    for pos, cname in cols[1:-1]:
        el = ramp.color_ramp.elements.new(pos)
        el.color = B.col_lin(cname)

    # Window.Y runs strictly 0.0 (bottom horizon) -> 1.0 (top zenith) regardless of plane orientation!
    nt.links.new(tc.outputs["Window"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def setup_illus_scene(
    res_x: int,
    res_y: int,
    cam_loc: tuple[float, float, float],
    cam_target: tuple[float, float, float],
    lens_mm: float = 34.0,
    sky_stops: list[tuple[float, str]] | None = None,
    sun_rot_deg: tuple[float, float, float] = (52.0, 12.0, -35.0),
    sun_energy: float = 1.45,
    amb_col: str = "dusk_plum",
    ink_thick: float = 1.6,
) -> dict[str, bpy.types.Material]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_shadows = True

    world = bpy.data.worlds.new("MoebiusWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = B.col_lin(amb_col)
        bg.inputs["Strength"].default_value = 0.25

    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = sun_energy
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Euler([math.radians(a) for a in sun_rot_deg], "XYZ")

    fill_d = bpy.data.lights.new("SkyFill", type="AREA")
    fill_d.energy = 32.0
    fill_d.size = 24.0
    fill_o = bpy.data.objects.new("SkyFill", fill_d)
    scene.collection.objects.link(fill_o)
    fill_o.location = Vector((-10.0, -16.0, 14.0))
    fill_o.rotation_euler = Euler((math.radians(48), 0, math.radians(-30)), "XYZ")

    cam_d = bpy.data.cameras.new("MainCam")
    cam_d.type = "PERSP"
    cam_d.lens = lens_mm
    cam_d.clip_end = 600.0
    cam_o = bpy.data.objects.new("MainCam", cam_d)
    scene.collection.objects.link(cam_o)
    cam_o.location = Vector(cam_loc)
    direction = Vector(cam_target) - Vector(cam_loc)
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o

    if sky_stops is None:
        sky_stops = [(0.15, "sky_peach"), (0.45, "sky_blush"), (0.72, "dusk_pastel"), (0.98, "sky_slate")]
    sky_mat = _make_sky_mat("SkyGradient", sky_stops)
    fwd = direction.normalized()
    sky_center = Vector(cam_loc) + fwd * 180.0
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=220.0)
    mesh_sky = bpy.data.meshes.new("SkyPlaneMesh")
    bm.to_mesh(mesh_sky)
    bm.free()
    sky_obj = bpy.data.objects.new("SkyPlane", mesh_sky)
    scene.collection.objects.link(sky_obj)
    sky_obj.location = sky_center
    sky_obj.rotation_euler = (Vector(cam_loc) - sky_center).to_track_quat("Z", "Y").to_euler()
    sky_obj.data.materials.append(sky_mat)

    scene.render.use_freestyle = True
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fset = vl.freestyle_settings
    fset.crease_angle = math.radians(122.0)
    ls = fset.linesets.new("MoebiusInk")
    ls.select_silhouette = True
    ls.select_crease = True
    ls.select_border = True
    style = ls.linestyle
    r_i, g_i, b_i = B.PALETTE_RGB["ink_obsidian"]
    style.color = (r_i / 255.0, g_i / 255.0, b_i / 255.0)
    style.thickness = ink_thick
    style.caps = "ROUND"

    mats = {
        "sand": _make_textured_cel_mat("M_Sand", "sand_deep", "sand_umber", "sand_ochre", "sand_gold", "sand"),
        "sand_lit": _make_textured_cel_mat("M_SandLit", "sand_umber", "sand_sienna", "sand_copper", "sky_peach", "sand"),
        "sand_dark": _make_textured_cel_mat("M_SandDark", "ink_obsidian", "sand_deep", "sand_umber", "sand_sienna", "strata"),
        "salt": _make_textured_cel_mat("M_Salt", "dusk_indigo", "dusk_pastel", "ceramic_mid", "ceramic_lit", "salt"),
        "cham_brick": _make_textured_cel_mat("M_ChamBrick", "sand_deep", "coral_deep", "coral_mid", "coral_lit", "brick"),
        "cham_stone": _make_textured_cel_mat("M_ChamStone", "dusk_indigo", "vael_bronze_dark", "vael_khaki_dark", "sky_peach", "sand"),
        "bark": _make_textured_cel_mat("M_Bark", "ink_obsidian", "dusk_night", "coral_deep", "coral_mid", "bark"),
        "bark_lit": _make_textured_cel_mat("M_BarkLit", "coral_deep", "coral_mid", "coral_lit", "coral_peach", "bark"),
        "indigo": _make_textured_cel_mat("M_Indigo", "ink_obsidian", "dusk_night", "cham_deep", "cham_mid", "bark"),
        "terra": _make_textured_cel_mat("M_Terra", "sand_deep", "sand_sienna", "sand_ochre", "sand_copper", "bark"),
        "amber": _make_textured_cel_mat("M_Amber", "sand_sienna", "sand_ochre", "sand_amber", "sand_gold", "sand"),
        "ceramic": _make_textured_cel_mat("M_Ceramic", "dusk_indigo", "ceramic_shadow", "ceramic_mid", "ceramic_lit", "salt"),
        "steel": _make_textured_cel_mat("M_Steel", "ink_obsidian", "vael_iron_dark", "vael_iron_mid", "vael_iron_lit", "brick"),
        "brass": _make_textured_cel_mat("M_Brass", "ink_obsidian", "vael_bronze_dark", "vael_khaki_dark", "vael_brass", "brick"),
        "crystal": _make_textured_cel_mat("M_Crystal", "sap_abyss", "sap_verdigris", "sap_jade", "sap_neon", "salt"),
        "em_sap": _make_textured_cel_mat("M_EmSap", "sap_verdigris", "sap_jade", "sap_jade", "sap_neon", emit=0.88),
        "em_fire": _make_textured_cel_mat("M_EmFire", "fire_blood", "fire_orange", "fire_orange", "fire_yellow", emit=0.95),
        "haze_mesa": _make_textured_cel_mat("M_Mesa", "dusk_night", "dusk_indigo", "dusk_lavender", "dusk_pastel", "strata"),
    }
    return mats


# ---------------------------------------------------------------------------
# Architectural & Organic Stage Helpers (Subdivided Smooth Terrain & Architecture)
# ---------------------------------------------------------------------------

def _spawn_bm(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, loc=(0, 0, 0), rot=(0, 0, 0), smooth: bool = False) -> bpy.types.Object:
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    return obj


def add_box(name, size, loc, mat, rot=(0, 0, 0), bevel: float = 0.04) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*size, 1.0)), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    return _spawn_bm(name, bm, mat, loc, rot)


def add_cyl(name, r1, r2, h, segs, loc, mat, rot=(0, 0, 0), smooth=True) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    return _spawn_bm(name, bm, mat, loc, rot, smooth=smooth)


def add_sphere(name, radii, loc, mat, segs=24, rings=14, rot=(0, 0, 0)) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*radii, 1.0)), verts=bm.verts)
    return _spawn_bm(name, bm, mat, loc, rot, smooth=True)


def add_terrain_dunes(name: str, w: float, d: float, amp: float, freq: float, seed: int, loc, mat, flat_center: bool = False) -> bpy.types.Object:
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=64, y_segments=42, size=0.5)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((w, d, 1.0, 1.0)), verts=bm.verts)
    ph1 = rng.uniform(0, 6.28)
    ph2 = rng.uniform(0, 6.28)
    for v in bm.verts:
        nx, ny = v.co.x, v.co.y
        z = amp * (math.sin(nx * freq + ph1) * math.cos(ny * freq * 0.7 + ph2) + 0.35 * math.sin(nx * freq * 2.1 - ny * freq * 1.3))
        if flat_center and abs(nx) < w * 0.25 and abs(ny) < d * 0.28:
            z *= 0.20
        v.co.z = z
    return _spawn_bm(name, bm, mat, loc, smooth=True)


def add_cham_tower(name: str, loc: tuple[float, float, float], scale: float, mats: dict, broken: bool = True) -> None:
    x, y, z = loc
    tiers = [(2.8, 2.5, 2.2), (2.3, 2.0, 1.8), (1.8, 1.5, 1.5), (1.2, 0.9, 1.2)]
    cur_z = z
    for idx, (wb, wt, h) in enumerate(tiers):
        if broken and idx == 3:
            add_box(f"{name}_T{idx}Ruin", (wb * scale * 0.85, wb * scale * 0.7, h * scale * 0.6), (x - 0.3 * scale, y, cur_z + h * scale * 0.3), mats["cham_brick"], rot=(0.08, -0.14, 0.05))
            break
        add_box(f"{name}_T{idx}", (wb * scale, wb * scale, h * scale), (x, y, cur_z + h * scale * 0.5), mats["cham_brick"])
        add_box(f"{name}_C{idx}", ((wb + 0.42) * scale, (wb + 0.42) * scale, 0.28 * scale), (x, y, cur_z + h * scale), mats["cham_stone"])
        for sx in (-1, 1):
            add_cyl(f"{name}_P{idx}_{sx}", 0.22 * scale, 0.05 * scale, 0.72 * scale, 6, (x + sx * wb * 0.46 * scale, y - wb * 0.46 * scale, cur_z + h * scale + 0.32 * scale), mats["cham_stone"], smooth=False)
        cur_z += h * scale * 0.96
    add_box(f"{name}_Door", (1.05 * scale, 2.85 * scale, 1.85 * scale), (x, y - 0.1 * scale, z + 0.92 * scale), mats["bark"])


def add_banyan_root_pillar(name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, sag: float, mat, seed: int = 1) -> None:
    bm = bmesh.new()
    segs, ring = 14, 10
    v0, v1 = Vector(p0), Vector(p1)
    mid = (v0 + v1) * 0.5 + Vector((math.sin(seed) * sag * 0.5, 0.0, sag))
    rings_v = []
    for i in range(segs + 1):
        t = i / segs
        pos = ((1 - t) ** 2) * v0 + 2 * (1 - t) * t * mid + (t ** 2) * v1
        tang = (2 * (1 - t) * (mid - v0) + 2 * t * (v1 - mid)).normalized()
        up = Vector((0, 1, 0)) if abs(tang.y) < 0.9 else Vector((1, 0, 0))
        u = tang.cross(up).normalized()
        v_ax = tang.cross(u).normalized()
        rad = r0 + (r1 - r0) * t + math.sin(t * math.pi * 4 + seed) * 0.10 * r0
        cur_r = []
        for j in range(ring):
            ang = 2 * math.pi * j / ring
            cur_r.append(bm.verts.new(pos + (math.cos(ang) * u + math.sin(ang) * v_ax) * rad))
        rings_v.append(cur_r)
    for i in range(segs):
        for j in range(ring):
            nj = (j + 1) % ring
            bm.faces.new((rings_v[i][j], rings_v[i][nj], rings_v[i + 1][nj], rings_v[i + 1][j]))
    bm.faces.new(tuple(reversed(rings_v[0])))
    bm.faces.new(tuple(rings_v[-1]))
    _spawn_bm(name, bm, mat, smooth=True)


def add_crystal_lotus(name: str, loc: tuple[float, float, float], scale: float, mats: dict, closed: bool = False) -> None:
    x, y, z = loc
    tilt = 0.20 if closed else 0.65
    add_sphere(f"{name}_Core", (0.28 * scale, 0.28 * scale, 0.36 * scale), (x, y, z + 0.32 * scale), mats["em_sap"])
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        px = x + math.cos(ang) * 0.22 * scale
        py = y + math.sin(ang) * 0.22 * scale
        add_cyl(
            f"{name}_P{k}", 0.24 * scale, 0.02 * scale, 0.96 * scale, 5,
            (px, py, z + 0.52 * scale), mats["crystal"],
            rot=(tilt * math.sin(ang), -tilt * math.cos(ang), 0), smooth=False,
        )


def add_wind_tower(name: str, loc: tuple[float, float, float], scale: float, mats: dict) -> None:
    x, y, z = loc
    add_cyl(f"{name}_Base", 3.5 * scale, 2.2 * scale, 7.2 * scale, 16, (x, y, z + 3.6 * scale), mats["steel"])
    add_cyl(f"{name}_Mid", 2.1 * scale, 1.3 * scale, 9.0 * scale, 16, (x, y, z + 11.2 * scale), mats["steel"])
    add_cyl(f"{name}_Top", 1.2 * scale, 0.72 * scale, 7.0 * scale, 16, (x, y, z + 18.6 * scale), mats["ceramic"])
    for hz in (4.8, 9.2, 13.8, 18.4):
        add_cyl(f"{name}_Ring{hz}", (3.3 - hz * 0.09) * scale, (3.3 - hz * 0.09) * scale, 0.55 * scale, 20, (x, y, z + hz * scale), mats["brass"])
    add_sphere(f"{name}_Beacon", (0.9 * scale, 0.9 * scale, 1.4 * scale), (x, y, z + 22.8 * scale), mats["em_sap"])


def add_distant_mesas(name: str, y_dist: float, count: int, mats: dict, seed: int = 1) -> None:
    rng = random.Random(seed)
    for i in range(count):
        mx = -38.0 + i * (76.0 / max(1, count - 1)) + rng.uniform(-3, 3)
        w = rng.uniform(5.0, 12.0)
        h = rng.uniform(3.5, 9.5)
        add_cyl(f"{name}_Mesa{i}", w, w * 0.55, h, 8, (mx, y_dist + rng.uniform(-6, 6), h * 0.42), mats["haze_mesa"], smooth=False)


# ---------------------------------------------------------------------------
# All 12 Architectural & Landscape Stages
# ---------------------------------------------------------------------------

def render_scene_to(name: str) -> Path:
    p = RAW_ILLUST / f"{name}.png"
    bpy.context.scene.render.filepath = str(p)
    bpy.ops.render.render(write_still=True)
    return p


def build_cutscenes() -> list[tuple[str, Path]]:
    out = []

    # 1. Cutscene 01: Burnt Outpost Architecture Stage (Sandstone Wall, Ruined Chăm Sanctuary, Mesas)
    mats = setup_illus_scene(
        1920, 1080, (0.0, -9.8, 2.2), (0.3, 4.0, 1.9), 32.0,
        sky_stops=[(0.22, "sky_peach"), (0.48, "sky_blush"), (0.72, "dusk_pastel"), (0.98, "sky_slate")],
        sun_rot_deg=(62, 5, 32), ink_thick=1.6,
    )
    add_terrain_dunes("G1", 55, 45, 0.42, 0.32, 1, (0, 10, 0), mats["sand_lit"], flat_center=True)
    add_distant_mesas("M1", 42.0, 7, mats, seed=11)
    add_cham_tower("RuinedTemple", (-5.6, 9.5, -0.2), 1.45, mats, broken=True)
    add_cham_tower("FarSpire", (7.6, 18.0, -0.2), 1.15, mats, broken=True)
    add_box("SandWall", (8.8, 0.65, 4.0), (1.0, 4.8, 1.85), mats["cham_stone"], rot=(0, 0, -0.15))
    add_box("WallBrokenTop", (3.6, 0.72, 0.85), (-1.4, 4.8, 4.0), mats["cham_brick"], rot=(0, -0.18, -0.15))
    out.append(("cutscene_01_prologue_repeat", render_scene_to("cutscene_01_prologue_repeat")))

    # 2. Cutscene 02: Zaru Sanctuary Cave (Twin Vaulted Roots + Severed Zaru Coral Trunk & Giant Lotus)
    mats = setup_illus_scene(
        1920, 1080, (0.0, -8.2, 2.0), (-0.2, 3.0, 1.75), 34.0,
        sky_stops=[(0.15, "sand_umber"), (0.45, "dusk_plum"), (0.75, "dusk_indigo"), (0.98, "dusk_night")],
        sun_rot_deg=(45, -10, -38), amb_col="dusk_indigo", ink_thick=1.7,
    )
    add_terrain_dunes("Floor2", 40, 35, 0.38, 0.45, 2, (0, 6, 0), mats["sand_dark"], flat_center=True)
    add_banyan_root_pillar("ArchRootL", (-5.8, 2.0, -0.2), (1.5, 7.5, 6.2), 0.92, 0.45, 1.4, mats["bark"], 3)
    add_banyan_root_pillar("ArchRootR", (5.8, 3.0, -0.2), (-1.2, 8.0, 6.5), 0.88, 0.42, 1.2, mats["bark_lit"], 7)
    add_banyan_root_pillar("ArchRootBack", (-3.2, 9.0, -0.2), (3.8, 10.0, 5.8), 0.75, 0.35, 1.6, mats["bark"], 12)
    # Segmented curved coral Zaru sprout stem rooted into mound + grounded sandstone stela
    add_sphere("ZaruMound", (1.65, 1.25, 0.45), (-2.6, 1.8, 0.08), mats["sand"])
    for si, (sx, sz, rad) in enumerate([(-2.7, 0.55, 0.72), (-2.55, 1.05, 0.62), (-2.38, 1.50, 0.55)]):
        add_sphere(f"ZaruSeg{si}", (rad, rad * 0.9, rad * 0.8), (sx, 1.8, sz), mats["bark_lit"])
    add_crystal_lotus("ZaruBloom", (-2.28, 1.65, 1.82), 1.45, mats, closed=True)
    add_box("StelaSlab", (0.95, 0.28, 1.25), (-0.75, 1.35, 0.55), mats["cham_stone"], rot=(-0.05, 0.0, 0.24))
    out.append(("cutscene_02_zaru_flower", render_scene_to("cutscene_02_zaru_flower")))

    # 3. Cutscene 03: Monumental Banyan Cathedral Hall (Engraved Tablets, Dais, Rose Skylight Beams)
    mats = setup_illus_scene(
        1920, 1080, (0.0, -11.5, 2.6), (0.0, 5.0, 2.8), 28.0,
        sky_stops=[(0.15, "sky_peach"), (0.45, "dusk_plum"), (0.78, "dusk_indigo"), (0.98, "dusk_night")],
        sun_rot_deg=(28, 0, -25), amb_col="dusk_plum", ink_thick=1.6,
    )
    add_terrain_dunes("CathedralFloor", 32, 32, 0.08, 0.6, 3, (0, 8, 0), mats["cham_stone"], flat_center=True)
    add_box("Dais", (5.6, 3.8, 0.55), (0, 3.5, 0.28), mats["cham_brick"])
    for px in (-5.0, -2.6, 2.6, 5.0):
        add_cyl(f"BanyanCol{px}", 0.98, 0.74, 9.8, 14, (px, 8.5, 4.6), mats["bark"])
        add_banyan_root_pillar(f"Rib{px}", (px, 8.5, 5.2), (0, 8.0, 9.4), 0.58, 0.26, 1.3, mats["bark_lit"], int(abs(px) * 10))
        add_box(f"NameTablet{px}", (0.82, 0.24, 4.4), (px, 7.5, 2.5), mats["cham_stone"])
    out.append(("cutscene_03_ashkar_hall", render_scene_to("cutscene_03_ashkar_hall")))

    # 4. Cutscene 04: Three Colossal Alabaster White Ships Floating Above Cracked Salt Flats
    mats = setup_illus_scene(
        1920, 1080, (0.0, -14.0, 2.2), (0.0, 18.0, 5.2), 26.0,
        sky_stops=[(0.22, "sky_peach"), (0.48, "sky_blush"), (0.74, "dusk_pastel"), (0.98, "sky_slate")],
        sun_rot_deg=(48, -18, 30), amb_col="sky_blush", ink_thick=1.5,
    )
    add_terrain_dunes("SaltFlats", 90, 90, 0.22, 0.25, 4, (0, 25, 0), mats["salt"], flat_center=True)
    add_distant_mesas("M4", 58.0, 8, mats, seed=41)
    for si, (ax, ay, az, sc) in enumerate([(-10.0, 29, 14.5, 1.35), (1.2, 19, 12.2, 1.85), (12.5, 35, 15.5, 1.15)]):
        add_sphere(f"ShipHull{si}", (4.8 * sc, 1.8 * sc, 1.45 * sc), (ax, ay, az), mats["ceramic"], segs=32, rings=16)
        add_box(f"ShipKeel{si}", (6.2 * sc, 0.55 * sc, 1.0 * sc), (ax, ay, az - 1.05 * sc), mats["steel"])
        add_cyl(f"ShipCrown{si}", 1.4 * sc, 0.8 * sc, 1.5 * sc, 16, (ax, ay, az + 1.2 * sc), mats["brass"])
        add_cyl(f"SiphonBeam{si}", 0.14 * sc, 0.14 * sc, az, 10, (ax, ay, az * 0.5), mats["em_sap"])
        add_cyl(f"SiphonRig{si}", 0.78 * sc, 1.08 * sc, 2.3 * sc, 12, (ax, ay, 1.05), mats["brass"])
    for fi, (fx, fy) in enumerate([(-3.5, -4.5), (-1.4, -2.5), (1.8, -5.2), (3.8, -3.1), (-0.2, 1.2), (-4.6, 2.5)]):
        add_crystal_lotus(f"SeveredFl{fi}", (fx, fy, -0.15), 0.55, mats, closed=(fi % 2 == 0))
    out.append(("cutscene_04_white_ships", render_scene_to("cutscene_04_white_ships")))

    # 5. Cutscene 05: Wide Stratified Canyon Cliffs Framing Colossal Wind Tower
    mats = setup_illus_scene(
        1920, 1080, (0.0, -12.0, 2.8), (0.0, 14.0, 4.4), 26.0,
        sky_stops=[(0.18, "sky_peach"), (0.45, "dusk_pastel"), (0.72, "dusk_lavender"), (0.98, "dusk_indigo")],
        sun_rot_deg=(58, 10, -25), amb_col="dusk_lavender", ink_thick=1.6,
    )
    add_terrain_dunes("ValleyFloor", 58, 68, 0.45, 0.3, 5, (0, 15, 0), mats["sand"])
    add_box("CanyonWallL", (9.5, 52.0, 14.0), (-15.0, 20, 4.8), mats["cham_brick"], rot=(0, 0.22, -0.14))
    add_box("CanyonLedgeL", (6.5, 48.0, 5.0), (-11.2, 18, 1.5), mats["cham_stone"], rot=(0, 0.15, -0.14))
    add_box("CanyonWallR", (9.5, 52.0, 14.0), (15.4, 20, 4.8), mats["sand_dark"], rot=(0, -0.22, 0.14))
    add_box("CanyonLedgeR", (6.5, 48.0, 5.0), (11.6, 18, 1.5), mats["cham_brick"], rot=(0, -0.15, 0.14))
    add_wind_tower("DistantTower", (0.4, 50.0, -0.5), 1.45, mats)
    out.append(("cutscene_05_bone_valley", render_scene_to("cutscene_05_bone_valley")))

    # 6a & 6b: Grand Plaza & Grounded Pedestal + High Orphanage Memorial Lintels
    for variant in ("a", "b"):
        mats = setup_illus_scene(
            1920, 1080, (0.0, -10.8, 2.3), (0.0, 5.5, 2.8), 30.0,
            sky_stops=[(0.22, "sky_peach"), (0.48, "sky_blush"), (0.76, "dusk_pastel"), (0.98, "sky_slate")],
            sun_rot_deg=(50, 8, -32), amb_col="sky_peach", ink_thick=1.6,
        )
        add_terrain_dunes("PlazaTile", 44, 44, 0.06, 0.5, 6, (0, 8, 0), mats["sand_lit"], flat_center=True)
        add_distant_mesas("M6", 46.0, 6, mats, seed=62)
        add_cham_tower("PlazaArchL", (-6.2, 12.0, 0.0), 1.25, mats, broken=False)
        add_cham_tower("PlazaArchR", (6.2, 12.0, 0.0), 1.25, mats, broken=False)
        add_box("PlazaPlaque", (7.4, 0.65, 1.25), (0.0, 10.5, 6.8), mats["ceramic"])
        add_box("StatuePlinth", (2.6, 2.6, 2.2), (0.0, 8.2, 1.1), mats["cham_stone"])
        add_box("StatueTier2", (1.8, 1.8, 0.9), (0.0, 8.2, 2.55), mats["cham_brick"])
        for bi, bx in enumerate((-4.5, -2.2, 0.0, 2.2, 4.5)):
            add_box(f"Pennant{bi}", (0.60, 0.12, 1.10), (bx, 5.8, 6.2 + abs(bx) * 0.12), mats["terra" if bi % 2 == 0 else "crystal"])
        if variant == "a":
            out.append(("cutscene_06a_ending_broken_compass", render_scene_to("cutscene_06a_ending_broken_compass")))
        else:
            out.append(("cutscene_06b_ending_closed_flower", render_scene_to("cutscene_06b_ending_closed_flower")))

    return out


def build_environments() -> list[tuple[str, Path]]:
    out = []

    mats = setup_illus_scene(
        1024, 512, (0.0, -11.0, 2.4), (0.0, 6.0, 2.3), 30.0,
        sky_stops=[(0.22, "sky_peach"), (0.48, "sky_blush"), (0.74, "dusk_pastel"), (0.98, "sky_slate")],
        ink_thick=1.5,
    )
    add_terrain_dunes("OutSand", 55, 45, 0.55, 0.32, 11, (0, 8, 0), mats["sand"])
    add_distant_mesas("E1_Mesa", 40.0, 7, mats, seed=101)
    add_cham_tower("B1_Main", (-2.6, 5.5, 0.0), 1.35, mats, broken=True)
    add_cham_tower("B1_Side", (3.8, 9.0, 0.0), 1.05, mats, broken=False)
    add_box("B1_Aqueduct", (11.0, 1.2, 1.4), (1.0, 13.0, 4.2), mats["cham_stone"])
    add_box("B1_Awning", (3.2, 1.8, 0.12), (-0.8, 3.2, 2.5), mats["indigo"], rot=(0.25, -0.18, 0))
    add_cyl("B1_Well", 0.95, 1.05, 0.90, 16, (1.5, 2.2, 0.45), mats["cham_brick"])
    out.append(("env_biome1_outpost_ruins", render_scene_to("env_biome1_outpost_ruins")))

    mats = setup_illus_scene(
        1024, 512, (0.0, -10.5, 2.2), (0.0, 5.0, 2.4), 28.0,
        sky_stops=[(0.12, "sap_abyss"), (0.42, "dusk_indigo"), (0.78, "dusk_night"), (0.98, "ink_obsidian")],
        sun_rot_deg=(35, 0, -20), amb_col="dusk_night", ink_thick=1.6,
    )
    add_terrain_dunes("CavFloor", 45, 38, 0.45, 0.4, 22, (0, 7, 0), mats["sand_dark"], flat_center=True)
    for rx in (-5.5, -2.5, 2.5, 5.5):
        add_banyan_root_pillar(f"VaultR{rx}", (rx, 2.0, -0.2), (-rx * 0.35, 9.0, 7.5), 0.95, 0.45, 1.5, mats["bark"], int(abs(rx) * 7))
        add_crystal_lotus(f"CaveSap{rx}", (rx * 0.7, 3.8, 0.1), 0.72, mats, closed=False)
    add_cham_tower("ShrineInRoot", (0.0, 7.2, 0.0), 1.15, mats, broken=True)
    add_cyl("AltarDrum", 1.1, 1.2, 0.65, 18, (0.0, 1.8, 0.32), mats["brass"])
    add_crystal_lotus("AltarBloom", (0.0, 1.8, 0.65), 1.10, mats, closed=False)
    out.append(("env_biome2_root_catacombs", render_scene_to("env_biome2_root_catacombs")))

    mats = setup_illus_scene(
        1024, 512, (0.0, -12.0, 2.5), (0.0, 8.0, 3.2), 28.0,
        sky_stops=[(0.22, "sky_peach"), (0.48, "sky_blush"), (0.74, "dusk_pastel"), (0.98, "sky_slate")],
        ink_thick=1.5,
    )
    add_terrain_dunes("SaltPlain3", 75, 65, 0.25, 0.25, 33, (0, 12, 0), mats["salt"], flat_center=True)
    add_distant_mesas("E3_Mesa", 48.0, 7, mats, seed=103)
    add_cyl("DerrickLegL", 0.35, 0.22, 9.5, 12, (-2.6, 6.5, 4.4), mats["steel"], rot=(0, 0.22, 0))
    add_cyl("DerrickLegR", 0.35, 0.22, 9.5, 12, (2.6, 6.5, 4.4), mats["steel"], rot=(0, -0.22, 0))
    add_box("Catwalk", (7.5, 1.6, 0.45), (0.0, 6.2, 4.8), mats["steel"])
    add_box("TopGantry", (5.2, 1.8, 0.75), (0.0, 6.5, 8.5), mats["brass"])
    add_cyl("DrillShaft", 0.45, 0.35, 9.0, 14, (0.0, 6.2, 4.2), mats["ceramic"])
    for tx in (-2.0, 2.0):
        add_cyl(f"SapVat{tx}", 0.85, 0.85, 2.6, 16, (tx, 4.8, 1.3), mats["em_sap"])
        add_cyl(f"VatCap{tx}", 0.95, 0.95, 0.35, 16, (tx, 4.8, 2.7), mats["brass"])
    out.append(("env_biome3_salt_extractor", render_scene_to("env_biome3_salt_extractor")))

    mats = setup_illus_scene(
        1024, 512, (0.0, -15.0, 3.0), (0.0, 16.0, 10.5), 25.0,
        sky_stops=[(0.20, "sky_peach"), (0.45, "dusk_pastel"), (0.72, "dusk_lavender"), (0.98, "dusk_indigo")],
        ink_thick=1.5,
    )
    add_terrain_dunes("CloudRidge", 75, 55, 0.85, 0.25, 44, (0, 12, 0), mats["sand_dark"])
    add_distant_mesas("E4_Mesa", 45.0, 6, mats, seed=104)
    add_wind_tower("GreatWindTower", (0.0, 16.0, 0.0), 1.0, mats)
    # Grounded flying buttresses anchored squarely into floor dunes (NO floating bars!)
    add_banyan_root_pillar("StrutL", (-8.5, 14.0, -0.2), (-2.2, 16.0, 6.2), 0.75, 0.45, -1.2, mats["cham_brick"], 15)
    add_banyan_root_pillar("StrutR", (8.5, 14.0, -0.2), (2.2, 16.0, 6.2), 0.75, 0.45, -1.2, mats["cham_brick"], 25)
    add_cyl("PylonL", 1.1, 0.8, 4.5, 8, (-9.2, 12.0, 2.0), mats["cham_stone"], smooth=False)
    add_cyl("PylonR", 1.1, 0.8, 4.5, 8, (9.2, 12.0, 2.0), mats["cham_stone"], smooth=False)
    out.append(("env_biome4_5_wind_tower", render_scene_to("env_biome4_5_wind_tower")))

    mats = setup_illus_scene(
        1920, 1080, (0.0, -13.0, 2.8), (0.0, 14.0, 3.8), 26.0,
        sky_stops=[(0.22, "sky_peach"), (0.46, "sky_blush"), (0.72, "dusk_pastel"), (0.98, "sky_slate")],
        ink_thick=1.6,
    )
    add_terrain_dunes("L_FarMesa", 120, 30, 3.5, 0.12, 51, (0, 48, 2.0), mats["haze_mesa"])
    add_wind_tower("L_FarTower", (12.0, 44.0, 0.0), 0.72, mats)
    add_sphere("L_FarAirship", (5.5, 1.6, 1.3), (-16.0, 38.0, 13.5), mats["ceramic"], segs=28, rings=14)
    add_terrain_dunes("L_MidRidge", 75, 25, 1.6, 0.22, 52, (0, 22, 0.5), mats["sand_lit"])
    add_cham_tower("L_MidTemple", (-7.5, 18.0, 0.0), 1.35, mats, broken=True)
    # Real grounded 4-pier arched aqueduct in midground (no floating slab!)
    add_box("L_AqueductDeck", (20.0, 1.3, 1.0), (1.0, 24.0, 6.2), mats["cham_stone"])
    for px in (-6.5, -1.5, 3.5, 8.5):
        add_box(f"L_Pier{px}", (1.3, 1.3, 7.2), (px, 24.0, 2.8), mats["cham_brick"])
    add_terrain_dunes("L_NearGround", 42, 18, 0.65, 0.35, 53, (0, 4.0, 0.0), mats["sand"])
    add_banyan_root_pillar("L_FgRootL", (-8.5, -2.0, -0.5), (-3.5, 4.5, 7.2), 0.95, 0.35, 1.4, mats["bark"], 9)
    add_crystal_lotus("L_FgSap", (4.8, 0.5, -0.15), 0.95, mats, closed=False)
    out.append(("env_parallax_layers", render_scene_to("env_parallax_layers")))

    return out


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "all"
    rendered = []
    if mode in ("cutscenes", "all"):
        rendered.extend(build_cutscenes())
    if mode in ("envs", "all"):
        rendered.extend(build_environments())
    manifest = {nm: str(p) for nm, p in rendered}
    (RAW_ILLUST / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Blender Freestyle rendered {len(rendered)} Group B architectural stages.")
