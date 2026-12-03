"""Shared Blender 5.3 Zero-Boiling 2-Pass (Crisp 4-Step N·L + Material ID) Engine for SANDBOUND Đợt 2."""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector

OUT_RAW_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw_dot2")


def _load_gpl_palette() -> dict[str, tuple[int, int, int]]:
    gpl = Path(r"d:\Project z\Assets\Art\Palette\sandbound_master.gpl").read_text(encoding="utf-8")
    out: dict[str, tuple[int, int, int]] = {}
    for line in gpl.splitlines():
        line = line.strip()
        if not line or line.startswith(("GIMP", "Name:", "Columns:", "#")):
            continue
        parts = line.split()
        if len(parts) >= 4:
            out[parts[3]] = (int(parts[0]), int(parts[1]), int(parts[2]))
    return out


PALETTE_RGB = _load_gpl_palette()

# Material 4-step hue-shifted ramps strictly inside 41-color master palette
MATERIAL_RAMPS: dict[str, list[str]] = {
    "sand_mound": ["sand_umber", "sand_sienna", "sand_copper", "sand_gold"],
    "coral_bark": ["ink_obsidian", "coral_deep", "coral_mid", "coral_lit"],
    "coral_thorn": ["coral_deep", "coral_mid", "coral_lit", "coral_peach"],
    "dongson_verdigris": ["ink_obsidian", "sap_abyss", "sap_verdigris", "sap_jade"],
    "chitin_dark": ["ink_obsidian", "dusk_night", "sand_umber", "coral_mid"],
    "chitin_warm": ["sand_deep", "sand_sienna", "sand_copper", "sand_amber"],
    "ember_sac": ["coral_deep", "fire_blood", "fire_orange", "fire_yellow"],
    "crystal": ["sap_abyss", "sap_verdigris", "sap_jade", "sap_neon"],
    "em_sap": ["sap_jade", "sap_neon", "sap_core", "sap_core"],
    "em_fire": ["fire_orange", "fire_yellow", "fire_yellow", "sand_cream"],
    "em_eye_white": ["sand_cream", "sand_cream", "sand_cream", "sand_cream"],
    "vael_steel": ["ink_obsidian", "vael_iron_dark", "vael_iron_mid", "vael_iron_lit"],
    "vael_chrome": ["vael_iron_dark", "cham_deep", "vael_iron_lit", "sky_slate"],
    "vael_khaki": ["dusk_plum", "vael_bronze_dark", "vael_khaki_dark", "vael_khaki_lit"],
    "vael_brass": ["vael_bronze_dark", "sand_umber", "vael_brass", "sand_gold"],
    "vael_rust": ["ink_obsidian", "coral_deep", "sand_ochre", "coral_lit"],
    "vael_face_dark": ["ink_obsidian", "dusk_night", "vael_iron_dark", "vael_iron_mid"],
    "blade_steel": ["cham_deep", "vael_iron_mid", "vael_iron_lit", "ceramic_lit"],
    "cloth_indigo": ["ink_obsidian", "dusk_night", "cham_deep", "cham_mid"],
    "cloth_terra": ["sand_deep", "coral_deep", "coral_mid", "coral_lit"],
    "cloth_crimson": ["sand_deep", "coral_deep", "fire_blood", "coral_lit"],
    "cloth_gold": ["sand_sienna", "sand_copper", "sand_amber", "sand_gold"],
    "cloth_white": ["dusk_indigo", "ceramic_shadow", "ceramic_mid", "ceramic_lit"],
    "skin_warm": ["sand_umber", "sand_sienna", "sand_copper", "sand_amber"],
    "skin_pale": ["dusk_plum", "ceramic_shadow", "ceramic_mid", "sand_cream"],
    "bone_ivory": ["dusk_indigo", "ceramic_shadow", "ceramic_mid", "ceramic_lit"],
    "leather": ["ink_obsidian", "sand_deep", "sand_umber", "sand_sienna"],
    "dust_vortex": ["ink_obsidian", "sand_deep", "sand_umber", "sand_ochre"],
}

# Unique high-separation ID RGB colors across all 28 material slots
MATERIAL_ID_COLORS: dict[str, tuple[int, int, int]] = {
    name: (20 + (i % 7) * 34, 24 + ((i // 7) % 4) * 58, 28 + (i % 5) * 48)
    for i, name in enumerate(MATERIAL_RAMPS.keys())
}

# Canonical top-left-front light source matching Dot 1 & CHECKLIST_DOT2
SUN_DIR = Vector((-0.60, -0.45, 0.66)).normalized()


def _srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col_lin(pal_name: str) -> tuple[float, float, float, float]:
    r, g, b = PALETTE_RGB[pal_name]
    return (_srgb_to_lin(r / 255.0), _srgb_to_lin(g / 255.0), _srgb_to_lin(b / 255.0), 1.0)


def raw_rgb_lin(rgb: tuple[int, int, int]) -> tuple[float, float, float, float]:
    return (_srgb_to_lin(rgb[0] / 255.0), _srgb_to_lin(rgb[1] / 255.0), _srgb_to_lin(rgb[2] / 255.0), 1.0)


def build_materials() -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
    toon_mats: dict[str, bpy.types.Material] = {}
    id_mats: dict[str, bpy.types.Material] = {}
    for k, ramp_cols in MATERIAL_RAMPS.items():
        mat = bpy.data.materials.new(name=f"M_{k}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = (SUN_DIR.x, SUN_DIR.y, SUN_DIR.z)
        mr = nt.nodes.new("ShaderNodeMapRange")
        # Tighter N·L window ensures front-facing curvature always displays all 4 hue-shifted tones
        mr.inputs["From Min"].default_value = -0.18
        mr.inputs["From Max"].default_value = 0.86
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = col_lin(ramp_cols[0])
        ramp.color_ramp.elements[1].position = 0.28
        ramp.color_ramp.elements[1].color = col_lin(ramp_cols[1])
        for pos, c_nm in ((0.56, ramp_cols[2]), (0.80, ramp_cols[3])):
            e = ramp.color_ramp.elements.new(pos)
            e.color = col_lin(c_nm)
        nt.links.new(geom.outputs["Normal"], dot.inputs[0])
        nt.links.new(dot.outputs["Value"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        toon_mats[k] = mat

        mid = bpy.data.materials.new(name=f"ID_{k}")
        mid.use_nodes = True
        nt2 = mid.node_tree
        nt2.nodes.clear()
        o2 = nt2.nodes.new("ShaderNodeOutputMaterial")
        e2 = nt2.nodes.new("ShaderNodeEmission")
        e2.inputs["Color"].default_value = raw_rgb_lin(MATERIAL_ID_COLORS[k])
        nt2.links.new(e2.outputs["Emission"], o2.inputs["Surface"])
        id_mats[k] = mid
    return toon_mats, id_mats


def setup_scene(res_x: int, res_y: int, ortho_height: float, cam_x: float = 0.0, cam_z: float | None = None) -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.filter_size = 0.01
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.eevee.taa_render_samples = 1
    scene.eevee.use_shadows = False

    if cam_z is None:
        cam_z = ortho_height * 0.48
    cam_data = bpy.data.cameras.new("PixelCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "VERTICAL"
    cam_data.ortho_scale = ortho_height
    cam_obj = bpy.data.objects.new("PixelCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((cam_x, -12.0, cam_z))
    direction = Vector((cam_x, 0.0, cam_z)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    return cam_obj


def make_armature(name: str, bone_specs: list[tuple[str, str | None, tuple[float, float, float], tuple[float, float, float]]]) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(name + "_Arm")
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    created: dict[str, bpy.types.EditBone] = {}
    for b_name, parent_nm, head, tail in bone_specs:
        b = eb.new(b_name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent_nm and parent_nm in created:
            b.parent = created[parent_nm]
        created[b_name] = b
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def attach_part(
    rig: bpy.types.Object,
    bone_name: str,
    part_name: str,
    builder_fn,
    mat_key: str,
    toon_mats: dict[str, bpy.types.Material],
    part_map: dict[bpy.types.Object, str],
    loc=(0.0, 0.0, 0.0),
    rot=(0.0, 0.0, 0.0),
    flat_shade: bool = False,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(part_name + "_Mesh")
    bm = bmesh.new()
    builder_fn(bm)
    if flat_shade:
        for f in bm.faces:
            f.smooth = False
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    b_tail = rig.data.bones[bone_name].tail_local
    obj = bpy.data.objects.new(part_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(toon_mats[mat_key])
    obj.location = b_tail + Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")

    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
    obj.parent = rig
    mod = obj.modifiers.new("Arm", type="ARMATURE")
    mod.object = rig

    part_map[obj] = mat_key
    return obj


P6 = (-1.0, -0.25, 0.50, 1.0, 0.25, -0.50)
Q6 = (-0.45, -1.0, -0.20, 0.45, 1.0, 0.20)
ATK6 = (0.15, 0.55, 1.0, 0.70, 0.32, -0.10)


def reset_rig(rig: bpy.types.Object) -> None:
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)


def rot_xz(bone: bpy.types.PoseBone, angle_rad: float) -> None:
    local_y = (bone.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 1.0, 0.0))).normalized()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = Quaternion(local_y, angle_rad)


def rot_xy(bone: bpy.types.PoseBone, angle_rad: float) -> None:
    local_z = (bone.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = Quaternion(local_z, angle_rad)


def move_xz(bone: bpy.types.PoseBone, dx: float, dz: float) -> None:
    bone.location = bone.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0.0, dz))


def _xf_new(bm: bmesh.types.BMesh, prev: set, mat: Matrix) -> None:
    new_v = [v for v in bm.verts if v not in prev]
    if new_v:
        bmesh.ops.transform(bm, matrix=mat, verts=new_v)


def bm_ellipsoid(bm: bmesh.types.BMesh, radii: tuple[float, float, float], segs: int = 16, rings: int = 10, center=(0, 0, 0), rot=(0, 0, 0)) -> None:
    prev = set(bm.verts)
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    m = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    _xf_new(bm, prev, m)


def bm_box(bm: bmesh.types.BMesh, size: tuple[float, float, float], center=(0, 0, 0), rot=(0, 0, 0), bevel: bool = False) -> None:
    prev = set(bm.verts)
    bmesh.ops.create_cube(bm, size=1.0)
    new_e = [e for e in bm.edges if e.verts[0] not in prev and e.verts[1] not in prev]
    if bevel and new_e:
        bmesh.ops.bevel(bm, geom=new_e, offset=0.10, segments=1, affect="EDGES")
    m = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    _xf_new(bm, prev, m)


def bm_cone(bm: bmesh.types.BMesh, r_bot: float, r_top: float, height: float, segs: int = 10, center=(0, 0, 0), rot=(0, 0, 0)) -> None:
    prev = set(bm.verts)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=height)
    m = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    _xf_new(bm, prev, m)


def bm_gnarled_root(bm: bmesh.types.BMesh, r_bot: float, r_top: float, height: float, segs: int = 8, rings: int = 5, bend_x: float = 0.08, twist: float = 0.9, center=(0, 0, 0)) -> None:
    """Create subtly knotted, organic curved coral-banyan root segment without harsh dark zebra ridges."""
    prev = set(bm.verts)
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for ri in range(rings + 1):
        t = ri / rings
        z = (t - 0.5) * height
        r_base = r_bot * (1.0 - t) + r_top * t
        bulge = 1.0 + 0.08 * math.sin(t * math.pi * 2.0)
        cx = bend_x * math.sin(t * math.pi)
        rv = []
        for si in range(segs):
            ang = (si / segs) * 2.0 * math.pi + t * twist * 0.35
            flute = 1.0 + 0.045 * math.cos(si * 2.0 + t * 1.4)
            rad = r_base * bulge * flute
            v = bm.verts.new((center[0] + cx + math.cos(ang) * rad, center[1] + math.sin(ang) * rad * 0.9, center[2] + z))
            rv.append(v)
        ring_verts.append(rv)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((ring_verts[ri][si], ring_verts[ri][sn], ring_verts[ri + 1][sn], ring_verts[ri + 1][si]))
    bm.faces.new(ring_verts[0][::-1])
    bm.faces.new(ring_verts[-1])


def bm_crystal_shard(bm: bmesh.types.BMesh, r: float, h: float, center=(0, 0, 0), rot=(0, 0, 0)) -> None:
    """Asymmetric 6-sided faceted crystal prism + stepped bevel crown so every facet catches a distinct ramp step."""
    prev = set(bm.verts)
    base_h = h * 0.62
    tip_h = h * 0.38
    segs = 6
    bot_v = []
    mid_v = []
    for i in range(segs):
        ang = (i / segs) * 2.0 * math.pi + 0.25
        asym = 1.15 if i % 2 == 0 else 0.85
        bot_v.append(bm.verts.new((math.cos(ang) * r * 0.82 * asym, math.sin(ang) * r * 0.72 * asym, 0.0)))
        mid_v.append(bm.verts.new((math.cos(ang) * r * 1.05 * asym, math.sin(ang) * r * 0.90 * asym, base_h)))
    tip = bm.verts.new((r * 0.12, -r * 0.05, base_h + tip_h))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot_v[i], bot_v[j], mid_v[j], mid_v[i]))
        bm.faces.new((mid_v[i], mid_v[j], tip))
    bm.faces.new(bot_v[::-1])
    for f in bm.faces:
        if any(v not in prev for v in f.verts):
            f.smooth = False
    _xf_new(bm, prev, Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4())


def bm_segmented_leg(bm: bmesh.types.BMesh, reach_x: float, side_y: float, height: float, r_femur: float = 0.048, r_tibia: float = 0.036) -> None:
    """Two-jointed insectoid/arachnid femur + tibia bent cleanly at the knee."""
    knee = (reach_x * 0.55, side_y * 0.25, height * 0.65)
    foot = (reach_x, side_y * 0.45, -height)
    # Femur from (0,0,0) up to knee
    d1 = Vector(knee)
    mid1 = d1 * 0.5
    q1 = Vector((0, 0, 1)).rotation_difference(d1.normalized()).to_matrix().to_4x4()
    prev = set(bm.verts)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r_femur, radius2=r_femur * 0.78, depth=d1.length)
    _xf_new(bm, prev, Matrix.Translation(mid1) @ q1)
    # Tibia from knee down to foot
    d2 = Vector(foot) - Vector(knee)
    mid2 = Vector(knee) + d2 * 0.5
    q2 = Vector((0, 0, 1)).rotation_difference(d2.normalized()).to_matrix().to_4x4()
    prev2 = set(bm.verts)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r_tibia, radius2=r_tibia * 0.45, depth=d2.length)
    _xf_new(bm, prev2, Matrix.Translation(mid2) @ q2)


def bm_torus_wrap(
    bm: bmesh.types.BMesh,
    major_r: float,
    minor_rx: float,
    minor_rz: float,
    segs: int = 18,
    ring_segs: int = 8,
    center=(0.0, 0.0, 0.0),
    rot=(0.0, 0.0, 0.0),
) -> None:
    """Create wrapped layered turban cloth band with organic thickness."""
    prev = set(bm.verts)
    verts_grid = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(ring_segs):
            b = 2.0 * math.pi * j / ring_segs
            r_xy = major_r + math.cos(b) * minor_rx
            z = math.sin(b) * minor_rz
            row.append(bm.verts.new((r_xy * ca, r_xy * sa, z)))
        verts_grid.append(row)
    for i in range(segs):
        ni = (i + 1) % segs
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            bm.faces.new((verts_grid[i][j], verts_grid[ni][j], verts_grid[ni][nj], verts_grid[i][nj]))
    _xf_new(bm, prev, Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4())


def bm_pleated_cloak(
    bm: bmesh.types.BMesh,
    w_top: float,
    w_bot: float,
    height: float,
    depth: float = 0.06,
    ragged: bool = False,
    center=(0.0, 0.0, 0.0),
    rot=(0.0, 0.0, 0.0),
) -> None:
    """Closed manifold pleated fabric drapery with 3 vertical ridges & optional tattered notched hem (ZERO flat slabs)."""
    prev = set(bm.verts)
    cols = 11
    rows = 4
    front_grid, back_grid = [], []
    thick = 0.045
    for r in range(rows):
        v = r / (rows - 1)
        w = w_top + (w_bot - w_top) * (v ** 1.15)
        z = (0.5 - v) * height
        rf, rb = [], []
        for c in range(cols):
            u = (c / (cols - 1)) * 2.0 - 1.0
            fold = math.sin(u * math.pi * 2.5) * depth * (0.75 + 0.25 * v)
            hem_dz = 0.0
            if ragged and r == rows - 1:
                hem_dz = [-0.08, -0.02, -0.12, -0.01, -0.06, +0.05, -0.07, -0.01, -0.11, -0.02, -0.08][c] * height * 0.9
            x = u * w * 0.5
            rf.append(bm.verts.new((x, fold - thick * 0.5, z + hem_dz)))
            rb.append(bm.verts.new((x, fold + thick * 0.5, z + hem_dz)))
        front_grid.append(rf)
        back_grid.append(rb)
    for r in range(rows - 1):
        for c in range(cols - 1):
            bm.faces.new((front_grid[r][c], front_grid[r][c + 1], front_grid[r + 1][c + 1], front_grid[r + 1][c]))
            bm.faces.new((back_grid[r][c + 1], back_grid[r][c], back_grid[r + 1][c], back_grid[r + 1][c + 1]))
    for c in range(cols - 1):
        bm.faces.new((back_grid[0][c], back_grid[0][c + 1], front_grid[0][c + 1], front_grid[0][c]))
        bm.faces.new((front_grid[-1][c], front_grid[-1][c + 1], back_grid[-1][c + 1], back_grid[-1][c]))
    for r in range(rows - 1):
        bm.faces.new((back_grid[r][0], front_grid[r][0], front_grid[r + 1][0], back_grid[r + 1][0]))
        bm.faces.new((front_grid[r][-1], back_grid[r][-1], back_grid[r + 1][-1], front_grid[r + 1][-1]))
    _xf_new(bm, prev, Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4())


def bm_bevel_blade(
    bm: bmesh.types.BMesh,
    length: float,
    thickness: float,
    width_base: float,
    width_tip: float,
    curve_z: float = 0.0,
    center=(0.0, 0.0, 0.0),
    rot=(0.0, 0.0, 0.0),
) -> None:
    """Diamond-beveled steel blade along +X so N·L renders crisp 4-tone spine/edge highlights."""
    prev = set(bm.verts)
    segs = 5
    rings = []
    for i in range(segs + 1):
        t = i / segs
        x = (t - 0.5) * length
        w_cur = (width_base * (1.0 - t) + width_tip * t) * (1.0 if t < 0.85 else max(0.15, (1.0 - t) / 0.15))
        th = thickness * (1.0 - 0.45 * t)
        cz = curve_z * (t * t)
        v_top = bm.verts.new((x, 0.0, cz + w_cur * 0.55))
        v_front = bm.verts.new((x, -th, cz))
        v_bot = bm.verts.new((x, 0.0, cz - w_cur * 0.45))
        v_back = bm.verts.new((x, th, cz))
        rings.append((v_top, v_front, v_bot, v_back))
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    for f in bm.faces:
        if any(v not in prev for v in f.verts):
            f.smooth = False
    _xf_new(bm, prev, Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4())


def write_lut_json() -> None:
    OUT_RAW_DIR.mkdir(parents=True, exist_ok=True)
    lut = {
        "id_colors": {k: list(v) for k, v in MATERIAL_ID_COLORS.items()},
        "ramps": {k: [list(PALETTE_RGB[c]) for c in cols] for k, cols in MATERIAL_RAMPS.items()},
        "ramp_names": MATERIAL_RAMPS,
    }
    (OUT_RAW_DIR / "material_lut.json").write_text(json.dumps(lut, indent=2), encoding="utf-8")


def render_batch(rig, part_map, toon_mats, id_mats, pose_fn, jobs: list[tuple[str, str, int]]) -> None:
    for sheet_nm, anim_nm, cnt in jobs:
        sub = OUT_RAW_DIR / sheet_nm
        sub.mkdir(parents=True, exist_ok=True)
        for i in range(cnt):
            pose_fn(rig, anim_nm, i, cnt)
            bpy.context.view_layer.update()
            for obj, mk in part_map.items():
                obj.data.materials[0] = toon_mats[mk]
            bpy.context.scene.render.filepath = str(sub / f"f{i:02d}.png")
            bpy.ops.render.render(write_still=True)
            for obj, mk in part_map.items():
                obj.data.materials[0] = id_mats[mk]
            bpy.context.scene.render.filepath = str(sub / f"id{i:02d}.png")
            bpy.ops.render.render(write_still=True)
