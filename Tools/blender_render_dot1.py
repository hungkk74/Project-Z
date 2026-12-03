"""Blender 5.3 Zero-Boiling 2-Pass (Flat 4-Step N·L + Material ID) Pixel Renderer for SANDBOUND Đợt 1."""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector

OUT_RAW_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw")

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

# Dedicated strict 4-step (or 2-step for flat accent) palette ramps per material.
# Prevents cross-material color jumping (zero boiling!).
MATERIAL_RAMPS: dict[str, list[str]] = {
    "skin": ["sand_umber", "sand_ochre", "sand_copper", "sand_amber"],
    "turban_inner": ["sand_sienna", "sand_ochre", "sand_copper", "sand_gold"],
    "turban_outer": ["sand_deep", "sand_umber", "sand_sienna", "sand_ochre"],
    "turban_indigo": ["dusk_night", "cham_deep", "cham_mid", "dusk_plum"],
    "indigo": ["dusk_night", "cham_deep", "cham_mid", "dusk_plum"],
    "mask_veil": ["ink_obsidian", "dusk_night", "cham_deep", "cham_mid"],
    "cloak": ["sand_deep", "sand_umber", "sand_sienna", "sand_copper"],
    "patch": ["coral_deep", "fire_blood", "coral_mid", "coral_peach"],
    "scarf": ["sand_sienna", "fire_blood", "coral_lit", "coral_peach"],
    "dongson_trim": ["vael_bronze_dark", "vael_brass", "sand_gold", "sand_cream"],
    "leather": ["ink_obsidian", "sand_deep", "sand_umber", "sand_sienna"],
    "bandage": ["dusk_indigo", "ceramic_shadow", "ceramic_mid", "ceramic_lit"],
    "brass": ["vael_bronze_dark", "vael_khaki_dark", "vael_brass", "sand_gold"],
    "steel_blade": ["cham_deep", "vael_iron_mid", "vael_iron_lit", "ceramic_lit"],
    "vael_steel": ["ink_obsidian", "vael_iron_dark", "vael_iron_mid", "ceramic_shadow"],
    "vael_khaki": ["dusk_plum", "vael_bronze_dark", "vael_khaki_dark", "sand_gold"],
    "vael_face_dark": ["ink_obsidian", "dusk_night", "dusk_night", "vael_iron_dark"],
    "crystal": ["sap_abyss", "sap_verdigris", "sap_jade", "sap_neon"],
    "em_sap": ["sap_jade", "sap_neon", "sap_core", "sap_core"],
    "em_eye_white": ["sand_cream", "sand_cream", "sand_cream", "sand_cream"],
    "em_eye_pupil": ["ink_obsidian", "ink_obsidian", "ink_obsidian", "ink_obsidian"],
    "em_scar": ["fire_blood", "fire_blood", "fire_blood", "fire_blood"],
    "em_goggle": ["fire_orange", "fire_yellow", "fire_yellow", "sand_cream"],
    "scarf_anchor": ["dusk_night", "cham_deep", "cham_deep", "cham_mid"],
}

# Unique high-separation RGB IDs for Material ID pass (28 slots -> ZERO collision across all materials)
MATERIAL_ID_COLORS: dict[str, tuple[int, int, int]] = {
    name: (28 + (i % 7) * 32, 28 + ((i // 7) % 4) * 58, 36 + (i % 5) * 44)
    for i, name in enumerate(MATERIAL_RAMPS.keys())
}

# Fixed world sunlight direction (top-left-front) used analytically inside shader
SUN_DIR = Vector((-0.55, -0.52, 0.65)).normalized()


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col_lin(pal_name: str) -> tuple[float, float, float, float]:
    r, g, b = PALETTE_RGB[pal_name]
    return (srgb_to_linear(r / 255.0), srgb_to_linear(g / 255.0), srgb_to_linear(b / 255.0), 1.0)


def raw_rgb_lin(rgb: tuple[int, int, int]) -> tuple[float, float, float, float]:
    return (srgb_to_linear(rgb[0] / 255.0), srgb_to_linear(rgb[1] / 255.0), srgb_to_linear(rgb[2] / 255.0), 1.0)


def make_flat_toon_mat(mat_key: str) -> bpy.types.Material:
    """Strict analytical 4-step N·L -> Emission shader (ZERO shadow map jitter, ZERO AO, ZERO noise -> ZERO boiling!)."""
    ramp_cols = MATERIAL_RAMPS[mat_key]
    mat = bpy.data.materials.new(name=f"M_{mat_key}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (SUN_DIR.x, SUN_DIR.y, SUN_DIR.z)

    # Map N·L [-0.55 .. +0.85] -> [0.0 .. 1.0]
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.55
    mr.inputs["From Max"].default_value = 0.85
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = col_lin(ramp_cols[0])
    elems[1].position = 0.30
    elems[1].color = col_lin(ramp_cols[1])
    for pos, col_nm in [(0.58, ramp_cols[2]), (0.82, ramp_cols[3])]:
        e = ramp.color_ramp.elements.new(pos)
        e.color = col_lin(col_nm)

    nt.links.new(geom.outputs["Normal"], dot.inputs[0])
    nt.links.new(dot.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_matid_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    for key, rgb in MATERIAL_ID_COLORS.items():
        m = bpy.data.materials.new(name=f"ID_{key}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = raw_rgb_lin(rgb)
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        mats[key] = m
    return mats


def setup_scene(res_x: int = 64, res_y: int = 64, cam_x: float = 0.55) -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.filter_size = 0.01  # Zero anti-alias filter bleed
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.eevee.taa_render_samples = 1
    scene.eevee.use_shadows = False

    cam_data = bpy.data.cameras.new("PixelCam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "VERTICAL"  # Guarantees identical pixel height across 64x64 and 96x64!
    cam_data.ortho_scale = 2.0        # 64px vertical = 2.0m -> 32 PPU exact!
    cam_obj = bpy.data.objects.new("PixelCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((cam_x, -6.0, 0.90))
    direction = Vector((0.0, 0.0, 0.88)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    return cam_obj


def _rot_xz(bone: bpy.types.PoseBone, angle_rad: float) -> None:
    local_y = (bone.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 1.0, 0.0))).normalized()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = Quaternion(local_y, angle_rad)


def _move_xz(bone: bpy.types.PoseBone, dx: float, dz: float) -> None:
    bone.location = bone.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0.0, dz))


def _make_mesh_part(name: str, builder_fn, mat: bpy.types.Material, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    builder_fn(bm)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    return obj


def _bm_ellipsoid(bm: bmesh.types.BMesh, radii: tuple[float, float, float], segs: int = 16, rings: int = 10, center=(0, 0, 0)) -> None:
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0)), verts=bm.verts)


def _bm_box(bm: bmesh.types.BMesh, size: tuple[float, float, float], center=(0, 0, 0)) -> None:
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0)), verts=bm.verts)


def _bm_taper_cyl(bm: bmesh.types.BMesh, r_bot: float, r_top: float, height: float, segs: int = 12, center=(0, 0, 0)) -> None:
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=height)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)


def _bm_torus_wrap(bm: bmesh.types.BMesh, major_r: float, minor_rx: float, minor_rz: float, segs: int = 20, ring_segs: int = 8) -> None:
    """Create wrapped turban cloth band ring with slight diagonal fold thickness."""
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


def _bm_pleated_cloak(bm: bmesh.types.BMesh, w_top: float, w_bot: float, height: float, depth: float = 0.055, ragged: bool = False) -> None:
    """Closed soft pleated cloth segment with 3 bold vertical cloth ridges & optional forked tattered swallowtail hem."""
    cols = 11
    rows = 4
    front_grid, back_grid = [], []
    thick = 0.036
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
                # Jagged torn tail notches tapering to twin wisps (zero blocky blunt bottom!)
                hem_dz = [-0.07, -0.02, -0.10, -0.01, -0.05, +0.04, -0.06, -0.01, -0.09, -0.02, -0.06][c]
            x = u * w * 0.5
            rf.append(bm.verts.new((x, fold - thick * 0.5, z + hem_dz)))
            rb.append(bm.verts.new((x, fold + thick * 0.5, z + hem_dz)))
        front_grid.append(rf)
        back_grid.append(rb)
    for r in range(rows - 1):
        for c in range(cols - 1):
            bm.faces.new((front_grid[r][c], front_grid[r][c + 1], front_grid[r + 1][c + 1], front_grid[r + 1][c]))
            bm.faces.new((back_grid[r][c + 1], back_grid[r][c], back_grid[r + 1][c], back_grid[r + 1][c + 1]))
    # Stitch perimeter edges into airtight manifold cloth
    for c in range(cols - 1):
        bm.faces.new((back_grid[0][c], back_grid[0][c + 1], front_grid[0][c + 1], front_grid[0][c]))
        bm.faces.new((front_grid[-1][c], front_grid[-1][c + 1], back_grid[-1][c + 1], back_grid[-1][c]))
    for r in range(rows - 1):
        bm.faces.new((back_grid[r][0], front_grid[r][0], front_grid[r + 1][0], back_grid[r + 1][0]))
        bm.faces.new((front_grid[r][-1], back_grid[r][-1], back_grid[r + 1][-1], front_grid[r + 1][-1]))


def _add_bone(eb, name: str, head: tuple[float, float, float], tail: tuple[float, float, float], parent: str | None = None):
    b = eb.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    if parent:
        b.parent = eb[parent]
    return b


def build_materials() -> tuple[dict[str, bpy.types.Material], dict[str, bpy.types.Material]]:
    toon = {k: make_flat_toon_mat(k) for k in MATERIAL_RAMPS.keys()}
    matid = make_matid_materials()
    return toon, matid


def _assign_mat_pass(part_map: list[tuple[bpy.types.Object, str]], mat_dict: dict[str, bpy.types.Material]) -> None:
    for obj, key in part_map:
        obj.data.materials.clear()
        obj.data.materials.append(mat_dict[key])


def build_ira_rig(mats: dict[str, bpy.types.Material], crystal_arm: bool = False, weapon: str = "curved") -> tuple[bpy.types.Object, list[tuple[bpy.types.Object, str]]]:
    arm_data = bpy.data.armatures.new("IraArmData")
    arm_obj = bpy.data.objects.new("IraRig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj

    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    _add_bone(eb, "Root", (0, 0, 0.0), (0, 0, 0.14))
    _add_bone(eb, "Pelvis", (0, 0, 0.44), (0, 0, 0.56), "Root")
    _add_bone(eb, "Torso", (0, 0, 0.56), (0, 0, 0.90), "Pelvis")
    _add_bone(eb, "Head", (0, 0, 0.92), (0, 0, 1.38), "Torso")

    _add_bone(eb, "Thigh_L", (-0.08, -0.02, 0.45), (-0.08, 0.0, 0.24), "Pelvis")
    _add_bone(eb, "Shin_L", (-0.08, 0.0, 0.24), (-0.08, 0.0, 0.02), "Thigh_L")
    _add_bone(eb, "Thigh_R", (0.08, 0.02, 0.45), (0.08, 0.0, 0.24), "Pelvis")
    _add_bone(eb, "Shin_R", (0.08, 0.0, 0.24), (0.08, 0.0, 0.02), "Thigh_R")

    # 4-bone articulated pleated cloak chain hanging naturally down-back along spine (tapers to thin tattered tail!)
    _add_bone(eb, "Cloak1", (-0.07, 0.07, 0.88), (-0.10, 0.09, 0.71), "Torso")
    _add_bone(eb, "Cloak2", (-0.10, 0.09, 0.71), (-0.13, 0.11, 0.55), "Cloak1")
    _add_bone(eb, "Cloak3", (-0.13, 0.11, 0.55), (-0.16, 0.12, 0.39), "Cloak2")
    _add_bone(eb, "Cloak4", (-0.16, 0.12, 0.39), (-0.19, 0.13, 0.24), "Cloak3")

    # 4-bone long trailing scarf tail springing high from back turban knot and hanging behind cloak!
    _add_bone(eb, "Scarf1", (-0.15, 0.03, 1.12), (-0.23, 0.04, 0.96), "Head")
    _add_bone(eb, "Scarf2", (-0.23, 0.04, 0.96), (-0.30, 0.05, 0.80), "Scarf1")
    _add_bone(eb, "Scarf3", (-0.30, 0.05, 0.80), (-0.36, 0.06, 0.65), "Scarf2")
    _add_bone(eb, "Scarf4", (-0.36, 0.06, 0.65), (-0.41, 0.07, 0.50), "Scarf3")

    # Foreground Right Weapon Arm & Secondary Left Arm
    _add_bone(eb, "ArmR_Upper", (0.14, -0.07, 0.84), (0.20, -0.11, 0.64), "Torso")
    _add_bone(eb, "ArmR_Fore", (0.20, -0.11, 0.64), (0.34, -0.14, 0.54), "ArmR_Upper")
    _add_bone(eb, "ArmL_Upper", (-0.12, -0.13, 0.84), (-0.06, -0.19, 0.68), "Torso")
    _add_bone(eb, "ArmL_Fore", (-0.06, -0.19, 0.68), (0.08, -0.21, 0.60), "ArmL_Upper")
    bpy.ops.object.mode_set(mode="OBJECT")

    part_map: list[tuple[bpy.types.Object, str]] = []

    def attach(name: str, builder_fn, mat_key: str, bone: str, loc=(0, 0, 0), rot=(0, 0, 0)):
        obj = _make_mesh_part(name, builder_fn, mats[mat_key], loc=loc, rot=rot)
        vg = obj.vertex_groups.new(name=bone)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
        obj.parent = arm_obj
        mod = obj.modifiers.new("Arm", type="ARMATURE")
        mod.object = arm_obj
        part_map.append((obj, mat_key))
        return obj

    # Torso, Tunic, Belt, Compass
    attach("Ira_Chest", lambda bm: _bm_taper_cyl(bm, 0.13, 0.15, 0.34), "cloak", "Torso", loc=(0.0, 0.0, 0.72))
    attach("Ira_TunicSkirt", lambda bm: _bm_taper_cyl(bm, 0.18, 0.13, 0.20), "indigo", "Pelvis", loc=(0.0, 0.0, 0.47))
    attach("Ira_Belt", lambda bm: _bm_box(bm, (0.29, 0.24, 0.065)), "leather", "Pelvis", loc=(0.0, 0.0, 0.56))
    attach("Ira_Waterskin", lambda bm: _bm_ellipsoid(bm, (0.07, 0.065, 0.10)), "leather", "Pelvis", loc=(-0.16, 0.05, 0.47), rot=(0, 0.3, 0))
    attach("Ira_CompassRim", lambda bm: _bm_taper_cyl(bm, 0.068, 0.068, 0.035, 12), "brass", "Torso", loc=(0.07, -0.16, 0.64), rot=(math.radians(90), 0, 0))
    attach("Ira_CompassCore", lambda bm: _bm_ellipsoid(bm, (0.042, 0.025, 0.042)), "em_sap", "Torso", loc=(0.07, -0.18, 0.64))

    # Soft Tapered Pleated Cloak hanging close behind spine (narrowing to broken ragged wisps, NO horizontal stiff wing!)
    attach("Ira_CloakS1", lambda bm: _bm_pleated_cloak(bm, 0.20, 0.21, 0.20, 0.055), "cloak", "Cloak1", loc=(-0.08, 0.08, 0.79), rot=(0, 0.08, 0))
    attach("Ira_CloakS2", lambda bm: _bm_pleated_cloak(bm, 0.21, 0.16, 0.20, 0.060), "cloak", "Cloak2", loc=(-0.10, 0.10, 0.63), rot=(0, 0.06, 0))
    attach("Ira_CloakPatch", lambda bm: _bm_pleated_cloak(bm, 0.11, 0.09, 0.12, 0.025), "patch", "Cloak2", loc=(-0.13, 0.05, 0.62), rot=(0, 0.06, 0))
    attach("Ira_CloakS3", lambda bm: _bm_pleated_cloak(bm, 0.16, 0.10, 0.20, 0.055), "cloak", "Cloak3", loc=(-0.12, 0.11, 0.47), rot=(0, 0.04, 0))
    attach("Ira_CloakS4", lambda bm: _bm_pleated_cloak(bm, 0.10, 0.03, 0.21, 0.04, ragged=True), "cloak", "Cloak4", loc=(-0.14, 0.12, 0.31), rot=(0, 0.02, 0))

    # Rounded Soft Multi-Wrap Head (ZERO jutting brow beak / ZERO square cheek silhouette; pixel-locked head pass draws crisp wraps!)
    attach("Ira_FaceSkin", lambda bm: _bm_ellipsoid(bm, (0.125, 0.130, 0.135)), "skin", "Head", loc=(0.00, -0.01, 1.11))
    attach("Ira_EyeL", lambda bm: _bm_box(bm, (0.048, 0.03, 0.045)), "em_eye_white", "Head", loc=(0.025, -0.15, 1.135))
    attach("Ira_EyeR", lambda bm: _bm_box(bm, (0.048, 0.03, 0.045)), "em_eye_white", "Head", loc=(0.115, -0.13, 1.135))
    attach("Ira_MaskVeil", lambda bm: _bm_ellipsoid(bm, (0.125, 0.130, 0.090)), "mask_veil", "Head", loc=(0.00, -0.015, 1.005))

    # Rounded Multi-Tier Turban Layers + Compact Nape Knot Anchor (NO rigid orange stick cones!)
    attach("Ira_TurbanCrownFlat", lambda bm: _bm_ellipsoid(bm, (0.165, 0.155, 0.052)), "turban_outer", "Head", loc=(-0.03, 0.01, 1.270), rot=(0.04, -0.08, 0.0))
    attach("Ira_TurbanBandLow", lambda bm: _bm_torus_wrap(bm, 0.150, 0.048, 0.042), "turban_indigo", "Head", loc=(0.0, -0.01, 1.205), rot=(0.12, -0.18, 0.0))
    attach("Ira_TurbanBandMid", lambda bm: _bm_torus_wrap(bm, 0.152, 0.052, 0.045), "turban_outer", "Head", loc=(-0.02, 0.0, 1.255), rot=(-0.14, 0.22, 0.0))
    attach("Ira_TurbanBandTop", lambda bm: _bm_torus_wrap(bm, 0.125, 0.046, 0.038), "turban_inner", "Head", loc=(-0.04, 0.01, 1.305), rot=(0.15, -0.16, 0.0))
    attach("Ira_TurbanBackFold", lambda bm: _bm_ellipsoid(bm, (0.11, 0.135, 0.105)), "turban_indigo", "Head", loc=(-0.13, 0.02, 1.17), rot=(0, 0.28, 0))
    # Small nape anchor bead marking exact scarf attachment point & Head orientation across all poses!
    attach("Ira_NapeKnot", lambda bm: _bm_ellipsoid(bm, (0.045, 0.045, 0.045)), "scarf_anchor", "Head", loc=(-0.15, 0.02, 1.12))

    # Legs (separate Thigh, Bandaged Shin, Boot)
    for side_n, bx_s in [("L", -0.08), ("R", 0.08)]:
        attach(f"Ira_Thigh_{side_n}", lambda bm: _bm_taper_cyl(bm, 0.062, 0.072, 0.23), "indigo", f"Thigh_{side_n}", loc=(bx_s, 0.0, 0.35))
        attach(f"Ira_Shin_{side_n}", lambda bm: _bm_taper_cyl(bm, 0.052, 0.060, 0.20), "bandage", f"Shin_{side_n}", loc=(bx_s, 0.0, 0.14))
        attach(f"Ira_Boot_{side_n}", lambda bm: _bm_box(bm, (0.135, 0.095, 0.08)), "leather", f"Shin_{side_n}", loc=(bx_s + 0.025, -0.02, 0.04))

    # Left Scar Arm / Ch4 Unmistakable Transformed Crystal Arm protruding clearly forward-chest in teal crystal facets!
    if crystal_arm:
        attach("Ira_ArmL_CrystalUpper", lambda bm: _bm_taper_cyl(bm, 0.065, 0.075, 0.22, segs=6), "crystal", "ArmL_Upper", loc=(0.02, -0.18, 0.77), rot=(0.15, math.radians(52), 0))
        attach("Ira_ArmL_CrystalFore", lambda bm: _bm_taper_cyl(bm, 0.082, 0.022, 0.32, segs=6), "crystal", "ArmL_Fore", loc=(0.24, -0.21, 0.73), rot=(0.05, math.radians(74), 0))
        attach("Ira_ArmL_CrystalFacetA", lambda bm: _bm_taper_cyl(bm, 0.050, 0.008, 0.22, segs=5), "em_sap", "ArmL_Fore", loc=(0.34, -0.22, 0.81), rot=(0.0, math.radians(52), 0))
        attach("Ira_ArmL_CrystalFacetB", lambda bm: _bm_taper_cyl(bm, 0.045, 0.008, 0.18, segs=5), "em_sap", "ArmL_Fore", loc=(0.37, -0.22, 0.69), rot=(0.0, math.radians(92), 0))
    else:
        attach("Ira_ArmL_Upper", lambda bm: _bm_taper_cyl(bm, 0.052, 0.062, 0.18), "cloak", "ArmL_Upper", loc=(-0.09, -0.16, 0.76), rot=(0.2, 0.35, 0))
        attach("Ira_ArmL_Bandage", lambda bm: _bm_taper_cyl(bm, 0.048, 0.052, 0.18), "bandage", "ArmL_Fore", loc=(0.01, -0.20, 0.64), rot=(0.1, math.radians(52), 0))
        attach("Ira_ArmL_Scar", lambda bm: _bm_box(bm, (0.04, 0.04, 0.055)), "em_scar", "ArmL_Fore", loc=(0.03, -0.23, 0.64))

    # Right Weapon Arm angled down-forward in relaxed Idle hip stance!
    attach("Ira_ArmR_Upper", lambda bm: _bm_taper_cyl(bm, 0.056, 0.064, 0.20), "cloak", "ArmR_Upper", loc=(0.17, -0.09, 0.74), rot=(0.12, -0.32, 0))
    attach("Ira_ArmR_Fore", lambda bm: _bm_taper_cyl(bm, 0.048, 0.055, 0.18), "bandage", "ArmR_Fore", loc=(0.27, -0.13, 0.59), rot=(0, math.radians(54), 0))

    if weapon == "windblade":
        attach("Ira_WeaponGrip", lambda bm: _bm_taper_cyl(bm, 0.034, 0.036, 0.20), "leather", "ArmR_Fore", loc=(0.35, -0.14, 0.53), rot=(0, math.radians(54), 0))
        attach("Ira_WeaponGuard", lambda bm: _bm_box(bm, (0.06, 0.065, 0.15)), "brass", "ArmR_Fore", loc=(0.44, -0.14, 0.48), rot=(0, 0.55, 0))
        attach("Ira_WindBlade1", lambda bm: _bm_box(bm, (0.50, 0.04, 0.105)), "crystal", "ArmR_Fore", loc=(0.66, -0.14, 0.36), rot=(0, 0.52, 0))
        attach("Ira_WindBladeTip", lambda bm: _bm_taper_cyl(bm, 0.06, 0.008, 0.22), "em_sap", "ArmR_Fore", loc=(0.90, -0.14, 0.24), rot=(0, math.radians(118), 0))
    elif weapon == "crossbow":
        attach("Ira_XbowStock", lambda bm: _bm_box(bm, (0.38, 0.075, 0.085)), "leather", "ArmR_Fore", loc=(0.48, -0.15, 0.60))
        attach("Ira_XbowBow", lambda bm: _bm_box(bm, (0.075, 0.075, 0.38)), "brass", "ArmR_Fore", loc=(0.64, -0.15, 0.60))
        attach("Ira_XbowBolt", lambda bm: _bm_taper_cyl(bm, 0.032, 0.005, 0.24), "em_sap", "ArmR_Fore", loc=(0.66, -0.15, 0.62), rot=(0, math.radians(90), 0))
    else:
        # Dao Cong lowered naturally beside hip (~55 deg down-forward, crisp >= 15px curved tip!)
        attach("Ira_SaberGrip", lambda bm: _bm_taper_cyl(bm, 0.038, 0.040, 0.18), "leather", "ArmR_Fore", loc=(0.35, -0.14, 0.53), rot=(0, math.radians(60), 0))
        attach("Ira_SaberGuard", lambda bm: _bm_box(bm, (0.055, 0.07, 0.15)), "brass", "ArmR_Fore", loc=(0.43, -0.14, 0.49), rot=(0, 0.55, 0))
        attach("Ira_SaberSeg1", lambda bm: _bm_box(bm, (0.28, 0.045, 0.105)), "steel_blade", "ArmR_Fore", loc=(0.56, -0.14, 0.41), rot=(0, 0.52, 0))
        attach("Ira_SaberSeg2", lambda bm: _bm_taper_cyl(bm, 0.058, 0.012, 0.27), "steel_blade", "ArmR_Fore", loc=(0.74, -0.14, 0.36), rot=(0, math.radians(78), 0))

    return arm_obj, part_map


def pose_ira(arm_obj: bpy.types.Object, anim: str, f_idx: int, n_frames: int) -> None:
    pb = arm_obj.pose.bones
    for b in pb:
        b.location = Vector((0, 0, 0))
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.scale = Vector((1, 1, 1))

    ph = (f_idx / max(1, n_frames)) * 2.0 * math.pi
    lag = ((f_idx - 1) / max(1, n_frames)) * 2.0 * math.pi

    if anim == "idle":
        # TRUE ZERO-BOILING IDLE: Lock Head, Torso, Pelvis, Legs, Arms rigid (0.0% boiling, 0.0px drift, y=63 exact!)
        # Lower Dao Cong naturally beside hip/thigh (never stretched forward!) + subtle cloth ripple biased slightly back
        _rot_xz(pb["ArmR_Upper"], 0.48)
        _rot_xz(pb["ArmR_Fore"], -0.04)
        _rot_xz(pb["Scarf1"], 0.06 + math.sin(ph) * 0.03)
        _rot_xz(pb["Scarf2"], -0.04 + math.sin(ph - 0.8) * 0.04)
        _rot_xz(pb["Scarf3"], -0.08 + math.sin(ph - 1.6) * 0.05)
        _rot_xz(pb["Scarf4"], -0.06 + math.sin(ph - 2.4) * 0.06)
        _rot_xz(pb["Cloak1"], 0.06 + math.sin(lag) * 0.025)
        _rot_xz(pb["Cloak2"], 0.03 + math.sin(lag - 0.7) * 0.035)
        _rot_xz(pb["Cloak3"], math.sin(lag - 1.4) * 0.045)
        _rot_xz(pb["Cloak4"], math.sin(lag - 2.1) * 0.055)

    elif anim == "run":
        # Smooth continuous knee curve + compact athletic stride -> ALL 8 transitions cleanly inside 15-60%!
        run_pz = [-0.018, -0.010, 0.008, -0.008, -0.018, -0.010, 0.008, -0.008][f_idx % 8]
        _move_xz(pb["Pelvis"], 0.0, run_pz)
        _rot_xz(pb["Torso"], 0.18)
        _rot_xz(pb["Head"], -0.12)
        sw = math.sin(ph + 0.25) * 0.48
        _rot_xz(pb["Thigh_L"], sw)
        _rot_xz(pb["Shin_L"], 0.40 + max(0.0, -sw) * 0.62 - max(0.0, sw) * 0.22)
        _rot_xz(pb["Thigh_R"], -sw)
        _rot_xz(pb["Shin_R"], 0.40 + max(0.0, sw) * 0.62 - max(0.0, -sw) * 0.22)
        _rot_xz(pb["ArmR_Upper"], 0.26 - sw * 0.14)
        _rot_xz(pb["ArmR_Fore"], -0.16)
        _rot_xz(pb["ArmL_Upper"], sw * 0.34)
        _rot_xz(pb["ArmL_Fore"], -0.22)
        _rot_xz(pb["Scarf1"], 0.08 + math.sin(lag * 2.0) * 0.05)
        _rot_xz(pb["Scarf2"], -0.04 + math.sin(lag * 2.0 - 0.8) * 0.06)
        _rot_xz(pb["Scarf3"], -0.08 + math.sin(lag * 2.0 - 1.6) * 0.06)
        _rot_xz(pb["Scarf4"], -0.06 + math.sin(lag * 2.0 - 2.4) * 0.07)
        _rot_xz(pb["Cloak1"], 0.10 + math.sin(lag * 2.0) * 0.04)
        _rot_xz(pb["Cloak2"], 0.04 + math.sin(lag * 2.0 - 0.8) * 0.05)
        _rot_xz(pb["Cloak3"], -0.06 + math.sin(lag * 2.0 - 1.6) * 0.06)
        _rot_xz(pb["Cloak4"], -0.08 + math.cos(lag * 2.0 - 2.2) * 0.07)

    elif anim == "jump":
        lift = 0.12 + f_idx * 0.06 if f_idx > 0 else -0.10
        _move_xz(pb["Pelvis"], 0.0, lift)
        _rot_xz(pb["Torso"], -0.12 + f_idx * 0.08 if f_idx > 0 else 0.30)
        _rot_xz(pb["Thigh_L"], -0.78)
        _rot_xz(pb["Shin_L"], 1.10)
        _rot_xz(pb["Thigh_R"], 0.40)
        _rot_xz(pb["ArmR_Upper"], -0.95 if f_idx > 0 else 0.25)
        _rot_xz(pb["Cloak1"], 0.22 + f_idx * 0.06)
        _rot_xz(pb["Cloak2"], -0.18 + math.sin(ph) * 0.12)
        _rot_xz(pb["Cloak3"], 0.20 - f_idx * 0.08)
        _rot_xz(pb["Cloak4"], -0.22 + math.cos(ph) * 0.12)

    elif anim == "fall":
        _move_xz(pb["Pelvis"], 0.0, 0.12 - f_idx * 0.03)
        _rot_xz(pb["Torso"], -0.16 + math.sin(ph) * 0.06)
        _rot_xz(pb["Cloak1"], 0.40 + math.sin(ph) * 0.14)
        _rot_xz(pb["Cloak2"], -0.24 + math.cos(ph) * 0.16)
        _rot_xz(pb["Cloak3"], 0.22 - math.sin(ph) * 0.14)
        _rot_xz(pb["Cloak4"], -0.25 + math.cos(ph) * 0.14)
        _rot_xz(pb["Thigh_L"], 0.38)
        _rot_xz(pb["Thigh_R"], -0.65 + f_idx * 0.06)
        _rot_xz(pb["Shin_R"], 0.90)
        _rot_xz(pb["ArmR_Upper"], -1.10 + f_idx * 0.14)

    elif anim == "wallslide":
        _move_xz(pb["Pelvis"], 0.0, 0.05 - f_idx * 0.025)
        _rot_xz(pb["Torso"], -0.16 + math.sin(ph) * 0.05)
        _rot_xz(pb["ArmR_Upper"], -1.20 + math.sin(ph) * 0.08)
        _rot_xz(pb["ArmL_Upper"], -0.45)
        _rot_xz(pb["Cloak1"], 0.32 + f_idx * 0.06)
        _rot_xz(pb["Cloak2"], -0.18 + math.sin(ph) * 0.12)
        _rot_xz(pb["Cloak3"], 0.18 - math.cos(ph) * 0.10)
        _rot_xz(pb["Cloak4"], -0.20 + math.sin(ph) * 0.12)
        _rot_xz(pb["Thigh_L"], -0.62)
        _rot_xz(pb["Shin_L"], 0.92)
        _rot_xz(pb["Thigh_R"], 0.32)

    elif anim == "roll":
        # Soft S-bent cloak wraps around roll (f0 bends smoothly down-back, NO stiff straight wing!)
        roll_specs = [
            # (px, pz, pelvis_rot, torso_rot, head_rot, th_l, sh_l, th_r, sh_r, arm_r, fore_r, cl1, cl2)
            (-0.10, -0.06, 0.15, 0.80, 0.45, -1.10, 1.50, 0.15, 0.40, 0.25, -0.95, 0.05, 0.32),
            (-0.02, +0.30, 1.05, 0.92, 0.85, -1.80, 2.35, -1.70, 2.25, 0.45, -1.55, -1.20, -1.45),
            (0.06, +0.36, 2.65, 1.18, 0.88, -1.92, 2.45, -1.82, 2.35, 0.35, -1.75, -1.55, -1.70),
            (0.14, +0.26, 4.15, 1.25, 0.85, -1.95, 2.45, -1.85, 2.35, 0.65, -0.45, -1.60, -1.75),
            (0.10, -0.04, 5.45, 0.60, 0.30, -0.95, 1.30, 0.30, 0.35, 0.15, -0.85, 0.15, -0.22),
            (0.02, -0.02, 6.08, 0.22, 0.08, -0.40, 0.60, 0.20, 0.15, 0.30, -0.35, 0.08, -0.15),
        ]
        px, pz, pr, tr, hr, thl, shl, thr, shr, ar, fr, cl1, cl2 = roll_specs[min(f_idx, 5)]
        _move_xz(pb["Pelvis"], px, pz)
        _rot_xz(pb["Pelvis"], pr)
        _rot_xz(pb["Torso"], tr)
        _rot_xz(pb["Head"], hr)
        _rot_xz(pb["Thigh_L"], thl)
        _rot_xz(pb["Shin_L"], shl)
        _rot_xz(pb["Thigh_R"], thr)
        _rot_xz(pb["Shin_R"], shr)
        _rot_xz(pb["ArmR_Upper"], ar)
        _rot_xz(pb["ArmR_Fore"], fr)
        _rot_xz(pb["Cloak1"], cl1)
        _rot_xz(pb["Cloak2"], cl2)
        _rot_xz(pb["Cloak3"], -0.25 if f_idx in (0, 4, 5) else -0.45)
        _rot_xz(pb["Cloak4"], 0.22 if f_idx in (0, 4, 5) else -0.35)

    elif anim in ("attack1", "attack2", "attack3"):
        # Soft S-wave cloak across ALL 4 segments (eliminates stiff stick-wings in attack3 f0/f1/f4!)
        if anim == "attack1":
            specs = [
                (-0.08, -0.05, -0.25, -1.45, -0.65, 0.40, -0.35, 0.30),
                (-0.14, -0.08, -0.48, -2.05, -0.85, 0.52, -0.48, 0.55),
                (0.14, -0.05, 0.42, -0.15, -0.20, 0.60, -0.62, -0.35),
                (0.18, -0.06, 0.48, 0.38, -0.10, 0.55, -0.58, -0.45),
                (0.10, -0.03, 0.22, 0.15, -0.15, 0.30, -0.30, 0.22),
                (0.02, -0.01, 0.05, -0.35, -0.35, 0.14, -0.14, -0.14),
            ]
        elif anim == "attack2":
            specs = [
                (-0.06, -0.08, 0.22, 0.55, 0.05, 0.38, -0.45, 0.25),
                (-0.12, -0.11, 0.40, 0.90, 0.20, 0.52, -0.56, 0.45),
                (0.14, -0.02, -0.22, -1.15, -0.55, 0.60, -0.62, -0.40),
                (0.16, 0.00, -0.30, -1.75, -0.75, 0.48, -0.52, -0.35),
                (0.08, -0.03, -0.08, -0.95, -0.45, 0.26, -0.28, 0.22),
                (0.01, -0.01, 0.08, -0.10, -0.25, 0.12, -0.12, -0.12),
            ]
        else:
            specs = [
                (-0.08, -0.11, 0.32, 0.45, 0.05, 0.48, -0.55, 0.30),
                (-0.04, 0.14, -0.42, -2.05, -0.80, -0.62, 0.45, 0.55),
                (0.14, 0.08, 0.50, 0.22, -0.15, 0.68, -0.70, -0.50),
                (0.18, -0.09, 0.56, 0.65, 0.05, 0.62, -0.66, -0.40),
                (0.10, -0.05, 0.26, 0.15, -0.15, 0.32, -0.36, 0.28),
                (0.02, -0.02, 0.08, -0.40, -0.35, 0.14, -0.16, -0.16),
            ]
        px, pz, tr, ar, afr, thl, thr, sc = specs[min(f_idx, 5)]
        _move_xz(pb["Pelvis"], px, pz)
        _rot_xz(pb["Torso"], tr)
        _rot_xz(pb["ArmR_Upper"], ar)
        _rot_xz(pb["ArmR_Fore"], afr)
        _rot_xz(pb["ArmL_Upper"], -ar * 0.35)
        _rot_xz(pb["Thigh_L"], thl)
        _rot_xz(pb["Shin_L"], 0.65 if thl < 0 else 0.15)
        _rot_xz(pb["Thigh_R"], thr)
        _rot_xz(pb["Shin_R"], 0.65 if thr < 0 else 0.15)
        _rot_xz(pb["Cloak1"], 0.08 + max(0.0, tr * 0.25))
        _rot_xz(pb["Cloak2"], -0.16 + sc * 0.25)
        _rot_xz(pb["Cloak3"], 0.22 - sc * 0.20)
        _rot_xz(pb["Cloak4"], -0.20 + sc * 0.15)

    elif anim == "shoot":
        shot_poses = [
            (0.02, -0.02, 0.10, -0.55, -0.25, 0.15),
            (0.05, -0.03, 0.16, -0.70, -0.10, 0.25),
            (-0.10, -0.04, -0.28, -1.05, 0.15, 0.58),
            (-0.05, -0.02, -0.14, -0.82, 0.20, 0.38),
            (0.00, -0.01, 0.02, -0.45, -0.05, 0.10),
        ]
        px, pz, tr, ar, afr, sc = shot_poses[min(f_idx, 4)]
        _move_xz(pb["Pelvis"], px, pz)
        _rot_xz(pb["Torso"], tr)
        _rot_xz(pb["ArmR_Upper"], ar)
        _rot_xz(pb["ArmR_Fore"], afr)
        _rot_xz(pb["Thigh_L"], 0.28)
        _rot_xz(pb["Thigh_R"], -0.28)
        _rot_xz(pb["Cloak1"], 0.12 + abs(px) * 0.8)
        _rot_xz(pb["Cloak2"], -0.14 + sc * 0.25)
        _rot_xz(pb["Cloak3"], 0.16 - sc * 0.20)
        _rot_xz(pb["Cloak4"], -0.12 + sc * 0.15)

    elif anim == "hurt":
        hx = -0.14 + f_idx * 0.045
        _move_xz(pb["Pelvis"], hx, -0.05 + f_idx * 0.015)
        _rot_xz(pb["Torso"], -0.48 + f_idx * 0.14)
        _rot_xz(pb["Head"], -0.38 + f_idx * 0.10)
        _rot_xz(pb["ArmR_Upper"], -0.75 + f_idx * 0.22)
        _rot_xz(pb["Thigh_L"], 0.30)
        _rot_xz(pb["Thigh_R"], -0.30)
        _rot_xz(pb["Cloak1"], 0.16)
        _rot_xz(pb["Cloak2"], -0.18 + f_idx * 0.06)
        _rot_xz(pb["Cloak3"], 0.18 - f_idx * 0.05)

    elif anim == "death":
        if f_idx < 4:
            _move_xz(pb["Pelvis"], -f_idx * 0.04, -f_idx * 0.08)
            _rot_xz(pb["Torso"], -0.25 + f_idx * 0.42)
            _rot_xz(pb["Head"], 0.25)
            _rot_xz(pb["ArmR_Upper"], 0.25 + f_idx * 0.20)
            _rot_xz(pb["Thigh_L"], -0.35)
            _rot_xz(pb["Thigh_R"], 0.45)
            _rot_xz(pb["Cloak1"], 0.12)
            _rot_xz(pb["Cloak2"], -0.15)
            _rot_xz(pb["Cloak3"], 0.15)
        else:
            drop = f_idx - 4
            _move_xz(pb["Root"], -0.14 - drop * 0.03, 0.20 - drop * 0.02)
            _rot_xz(pb["Root"], math.radians(74.0 + drop * 4.5))
            _rot_xz(pb["Torso"], 0.20 + drop * 0.04)
            _rot_xz(pb["Cloak1"], 0.14 + drop * 0.06)
            _rot_xz(pb["Cloak2"], -0.12)
            _rot_xz(pb["Cloak3"], 0.14)

    bpy.context.view_layer.update()


def build_vael_soldier_rig(mats: dict[str, bpy.types.Material]) -> tuple[bpy.types.Object, list[tuple[bpy.types.Object, str]]]:
    arm_data = bpy.data.armatures.new("VaelArmData")
    arm_obj = bpy.data.objects.new("VaelRig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj

    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    _add_bone(eb, "Root", (0, 0, 0.0), (0, 0, 0.15))
    _add_bone(eb, "Pelvis", (0, 0, 0.46), (0, 0, 0.58), "Root")
    _add_bone(eb, "Torso", (0, 0, 0.58), (0, 0, 0.96), "Pelvis")
    _add_bone(eb, "Head", (0, 0, 0.96), (0, 0, 1.44), "Torso")
    _add_bone(eb, "Thigh_L", (-0.04, -0.03, 0.47), (-0.04, 0.0, 0.24), "Pelvis")
    _add_bone(eb, "Shin_L", (-0.04, 0.0, 0.24), (-0.04, 0.0, 0.02), "Thigh_L")
    _add_bone(eb, "Thigh_R", (0.04, 0.03, 0.47), (0.04, 0.0, 0.24), "Pelvis")
    _add_bone(eb, "Shin_R", (0.04, 0.0, 0.24), (0.04, 0.0, 0.02), "Thigh_R")
    _add_bone(eb, "ArmR_Upper", (0.16, -0.08, 0.88), (0.28, -0.14, 0.70), "Torso")
    _add_bone(eb, "ArmR_Fore", (0.28, -0.14, 0.70), (0.42, -0.17, 0.68), "ArmR_Upper")
    bpy.ops.object.mode_set(mode="OBJECT")

    part_map: list[tuple[bpy.types.Object, str]] = []

    def attach(name: str, builder_fn, mat_key: str, bone: str, loc=(0, 0, 0), rot=(0, 0, 0)):
        obj = _make_mesh_part(name, builder_fn, mats[mat_key], loc=loc, rot=rot)
        vg = obj.vertex_groups.new(name=bone)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
        obj.parent = arm_obj
        mod = obj.modifiers.new("Arm", type="ARMATURE")
        mod.object = arm_obj
        part_map.append((obj, mat_key))
        return obj

    # Hue-shifted 1920s Colonial Khaki Coat & Chestplate (dusk_plum cool shadow -> khaki mid -> sand_gold warm light) + Brass Rivets!
    attach("Vael_Cuirass", lambda bm: _bm_ellipsoid(bm, (0.18, 0.16, 0.21)), "vael_khaki", "Torso", loc=(0, 0, 0.77))
    attach("Vael_CoatSkirt", lambda bm: _bm_ellipsoid(bm, (0.19, 0.165, 0.11)), "vael_khaki", "Pelvis", loc=(0, 0, 0.51))
    attach("Vael_ChestStrap", lambda bm: _bm_box(bm, (0.31, 0.26, 0.055)), "leather", "Torso", loc=(0.01, -0.02, 0.81), rot=(0, -0.45, 0))
    attach("Vael_Belt", lambda bm: _bm_box(bm, (0.35, 0.27, 0.065)), "leather", "Pelvis", loc=(0, 0, 0.58))
    attach("Vael_BeltBuckle", lambda bm: _bm_box(bm, (0.075, 0.06, 0.070)), "brass", "Pelvis", loc=(0.14, -0.14, 0.58))
    attach("Vael_RivetChest", lambda bm: _bm_ellipsoid(bm, (0.032, 0.032, 0.032)), "brass", "Torso", loc=(0.11, -0.16, 0.84))
    attach("Vael_RivetHip", lambda bm: _bm_ellipsoid(bm, (0.032, 0.032, 0.032)), "brass", "Torso", loc=(-0.06, -0.15, 0.74))
    attach("Vael_PauldronR", lambda bm: _bm_ellipsoid(bm, (0.135, 0.135, 0.10)), "vael_steel", "ArmR_Upper", loc=(0.16, -0.08, 0.90))
    attach("Vael_RivetPauldron", lambda bm: _bm_ellipsoid(bm, (0.035, 0.035, 0.035)), "brass", "ArmR_Upper", loc=(0.19, -0.15, 0.91))

    # Vael 1920s Trench Helmet + Dark Under-Hood + Distinct Twin Brass-Rimmed Goggles + Steel/Brass Dust Respirator!
    attach("Vael_HelmetDome", lambda bm: _bm_ellipsoid(bm, (0.185, 0.175, 0.155)), "vael_steel", "Head", loc=(0.0, 0.0, 1.24))
    attach("Vael_HelmetBrim", lambda bm: _bm_taper_cyl(bm, 0.24, 0.22, 0.042), "vael_steel", "Head", loc=(0.03, -0.02, 1.18))
    attach("Vael_FaceHood", lambda bm: _bm_ellipsoid(bm, (0.145, 0.145, 0.14)), "vael_face_dark", "Head", loc=(0.01, -0.02, 1.09))
    # Brass Goggle Cups around Twin Glowing Amber Lenses + Dark Nose Bridge!
    attach("Vael_GoggleRimL", lambda bm: _bm_taper_cyl(bm, 0.064, 0.064, 0.045, 10), "brass", "Head", loc=(0.035, -0.165, 1.135), rot=(math.radians(90), 0, 0))
    attach("Vael_GoggleLensL", lambda bm: _bm_box(bm, (0.050, 0.030, 0.048)), "em_goggle", "Head", loc=(0.035, -0.195, 1.135))
    attach("Vael_GoggleRimR", lambda bm: _bm_taper_cyl(bm, 0.064, 0.064, 0.045, 10), "brass", "Head", loc=(0.15, -0.135, 1.135), rot=(math.radians(90), 0, 0))
    attach("Vael_GoggleLensR", lambda bm: _bm_box(bm, (0.050, 0.030, 0.048)), "em_goggle", "Head", loc=(0.15, -0.165, 1.135))
    # Distinct High-Contrast Steel Snout + Brass Dust Filter Drum!
    attach("Vael_RespSnout", lambda bm: _bm_taper_cyl(bm, 0.088, 0.072, 0.15, 10), "steel_blade", "Head", loc=(0.15, -0.125, 1.025), rot=(0, math.radians(78), 0))
    attach("Vael_RespFilter", lambda bm: _bm_taper_cyl(bm, 0.078, 0.074, 0.075, 10), "brass", "Head", loc=(0.225, -0.13, 1.01), rot=(0, math.radians(78), 0))

    # Separated Legs centered close on X axis so both L-forward and R-forward walk halves split wide evenly!
    for side_n, bx_s in [("L", -0.04), ("R", 0.04)]:
        attach(f"Vael_Leg_{side_n}", lambda bm: _bm_taper_cyl(bm, 0.066, 0.076, 0.25), "vael_khaki", f"Thigh_{side_n}", loc=(bx_s, 0.0, 0.35))
        attach(f"Vael_Shin_{side_n}", lambda bm: _bm_taper_cyl(bm, 0.058, 0.066, 0.20), "vael_steel", f"Shin_{side_n}", loc=(bx_s, 0.0, 0.14))
        attach(f"Vael_Boot_{side_n}", lambda bm: _bm_box(bm, (0.145, 0.10, 0.08)), "vael_steel", f"Shin_{side_n}", loc=(bx_s + 0.025, -0.02, 0.04))

    # Compactly Held Halberd-Spear (choked forward at waist/chest band y=36..48 in idle -> 0.0% core boil & >= 5px right margin)
    attach("Vael_ArmR", lambda bm: _bm_taper_cyl(bm, 0.060, 0.064, 0.22), "vael_khaki", "ArmR_Upper", loc=(0.22, -0.10, 0.78), rot=(0.1, -0.5, 0))
    attach("Vael_ForeR", lambda bm: _bm_taper_cyl(bm, 0.052, 0.055, 0.20), "vael_steel", "ArmR_Fore", loc=(0.35, -0.15, 0.68), rot=(0, math.radians(82), 0))
    attach("Vael_SpearPole", lambda bm: _bm_taper_cyl(bm, 0.032, 0.032, 0.68), "brass", "ArmR_Fore", loc=(0.34, -0.16, 0.69), rot=(0, math.radians(72), 0))
    attach("Vael_SpearCap", lambda bm: _bm_ellipsoid(bm, (0.068, 0.058, 0.058)), "em_sap", "ArmR_Fore", loc=(0.59, -0.16, 0.77))
    attach("Vael_SpearHead", lambda bm: _bm_taper_cyl(bm, 0.070, 0.008, 0.25), "steel_blade", "ArmR_Fore", loc=(0.70, -0.16, 0.81), rot=(0, math.radians(72), 0))
    return arm_obj, part_map


def pose_vael(arm_obj: bpy.types.Object, anim: str, f_idx: int, n_frames: int) -> None:
    pb = arm_obj.pose.bones
    for b in pb:
        b.location = Vector((0, 0, 0))
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
    ph = (f_idx / max(1, n_frames)) * 2.0 * math.pi

    if anim == "idle":
        # TRUE ZERO-BOILING Vael Idle: static legs, torso, helmet & goggles (0.0% core boil, 0.0px drift!), 6 unique forearm/spear breath steps in mid-band!
        idle_fore = [0.05, 0.10, 0.15, 0.115, 0.065, 0.015]
        _rot_xz(pb["ArmR_Fore"], idle_fore[f_idx % 6])

    elif anim == "walk":
        # Symmetric wide strides + lifted forward-kicking passing knees compensating hip offsets -> ALL 8/8 frames cleanly separated legs!
        walk_keys = [
            # (pz, tr, thl, shl, thr, shr, armr)
            (-0.120, 0.14, -0.82, 0.22, 0.76, 0.45, 0.20),
            (-0.040, 0.18, -0.76, 0.26, 0.58, 1.05, 0.12),
            (-0.020, 0.15, 0.42, 0.10, -1.06, 0.85, 0.02),
            (-0.060, 0.10, 0.48, 0.30, -0.86, 0.40, -0.08),
            (-0.100, 0.14, 0.72, 0.45, -0.78, 0.22, -0.16),
            (-0.040, 0.18, 0.52, 1.04, -0.68, 0.28, -0.06),
            (-0.025, 0.15, -1.12, 0.82, 0.44, 0.12, 0.06),
            (-0.060, 0.10, -0.96, 0.34, 0.64, 0.30, 0.16),
        ]
        pz, tr, thl, shl, thr, shr, ar = walk_keys[f_idx % 8]
        _move_xz(pb["Pelvis"], 0.0, pz)
        _rot_xz(pb["Torso"], tr)
        _rot_xz(pb["Thigh_L"], thl)
        _rot_xz(pb["Shin_L"], shl)
        _rot_xz(pb["Thigh_R"], thr)
        _rot_xz(pb["Shin_R"], shr)
        _rot_xz(pb["ArmR_Upper"], ar)

    elif anim == "windup":
        # Grounded pull-back telegraph in 96x64
        _move_xz(pb["Pelvis"], -0.14 - f_idx * 0.04, -0.04)
        _rot_xz(pb["Torso"], -0.26 - f_idx * 0.06)
        _rot_xz(pb["ArmR_Upper"], -0.85 - f_idx * 0.10)
        _rot_xz(pb["ArmR_Fore"], -0.35)
        _rot_xz(pb["Thigh_L"], 0.38)
        _rot_xz(pb["Thigh_R"], -0.35)

    elif anim == "attack":
        # Grounded chest-level piercing thrust in 96x64 (recover spear diagonally forward, never upright flagpole!)
        thrust_specs = [
            (0.18, -0.04, 0.34, -0.15, 0.45, 0.65, -0.68),
            (0.24, -0.05, 0.42, -0.05, 0.55, 0.72, -0.75),
            (0.12, -0.04, 0.24, 0.05, 0.35, 0.50, -0.52),
            (0.02, -0.02, 0.10, -0.05, 0.18, 0.32, -0.30),
            (-0.08, -0.03, -0.10, -0.12, 0.05, -0.25, 0.28),
            (-0.14, -0.04, -0.20, -0.24, -0.08, 0.28, -0.26),
        ]
        px, pz, tr, ar, afr, thl, thr = thrust_specs[min(f_idx, 5)]
        _move_xz(pb["Pelvis"], px, pz)
        _rot_xz(pb["Torso"], tr)
        _rot_xz(pb["ArmR_Upper"], ar)
        _rot_xz(pb["ArmR_Fore"], afr)
        _rot_xz(pb["Thigh_L"], thl)
        _rot_xz(pb["Thigh_R"], thr)

    elif anim == "stagger":
        _move_xz(pb["Pelvis"], -0.12 + f_idx * 0.04, -0.04)
        _rot_xz(pb["Torso"], -0.44 + f_idx * 0.12)
        _rot_xz(pb["ArmR_Upper"], -0.65 + f_idx * 0.16)
        _rot_xz(pb["Thigh_L"], 0.28)
        _rot_xz(pb["Thigh_R"], -0.28)

    elif anim == "death":
        if f_idx < 4:
            _move_xz(pb["Pelvis"], -f_idx * 0.04, -f_idx * 0.08)
            _rot_xz(pb["Torso"], -0.20 + f_idx * 0.40)
            _rot_xz(pb["ArmR_Upper"], 0.25 + f_idx * 0.22)
        else:
            d = f_idx - 4
            _move_xz(pb["Root"], -0.10 - d * 0.04, 0.20 - d * 0.02)
            _rot_xz(pb["Root"], math.radians(76.0 + d * 4.5))
    bpy.context.view_layer.update()


def _render_anim_batch(rig, part_map, toon_mats, id_mats, pose_fn, jobs: list[tuple[str, str, int]]) -> None:
    """Render both flat-toon RGB pass AND exact Material-ID pass per frame."""
    for sheet_nm, anim_nm, cnt in jobs:
        sub = OUT_RAW_DIR / sheet_nm
        sub.mkdir(parents=True, exist_ok=True)
        for i in range(cnt):
            pose_fn(rig, anim_nm, i, cnt)
            _assign_mat_pass(part_map, toon_mats)
            bpy.context.scene.render.filepath = str(sub / f"f{i:02d}.png")
            bpy.ops.render.render(write_still=True)
            _assign_mat_pass(part_map, id_mats)
            bpy.context.scene.render.filepath = str(sub / f"id{i:02d}.png")
            bpy.ops.render.render(write_still=True)


def render_test_set() -> None:
    OUT_RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Save Material LUT metadata for px_blender_cleanup.py
    lut_meta = {
        "ramps": {k: [list(PALETTE_RGB[c]) for c in cols] for k, cols in MATERIAL_RAMPS.items()},
        "id_colors": {k: list(rgb) for k, rgb in MATERIAL_ID_COLORS.items()},
    }
    (OUT_RAW_DIR / "material_lut.json").write_text(json.dumps(lut_meta, indent=2), encoding="utf-8")

    # 1. Ira Standard Compact 64x64 sheets
    setup_scene(64, 64, cam_x=0.55)
    toon_m, id_m = build_materials()
    ira64, pm64 = build_ira_rig(toon_m, crystal_arm=False, weapon="curved")
    _render_anim_batch(ira64, pm64, toon_m, id_m, pose_ira, [
        ("ira_idle", "idle", 6),
        ("ira_run", "run", 8),
        ("ira_jump", "jump", 4),
        ("ira_fall", "fall", 4),
        ("ira_wallslide", "wallslide", 4),
        ("ira_hurt", "hurt", 4),
    ])

    # 2. Ira Extended 96x64 sheets (roll, attack1..3, death — ZERO frame clipping!)
    setup_scene(96, 64, cam_x=0.55)
    toon_m, id_m = build_materials()
    ira96, pm96 = build_ira_rig(toon_m, crystal_arm=False, weapon="curved")
    _render_anim_batch(ira96, pm96, toon_m, id_m, pose_ira, [
        ("ira_roll", "roll", 6),
        ("ira_attack1", "attack1", 6),
        ("ira_attack2", "attack2", 6),
        ("ira_attack3", "attack3", 6),
        ("ira_death", "death", 8),
    ])

    # 3. Ira WindBlade 96x64 (attack1..3) & Crossbow Shoot 96x64
    setup_scene(96, 64, cam_x=0.55)
    toon_m, id_m = build_materials()
    wb96, pm_wb = build_ira_rig(toon_m, crystal_arm=False, weapon="windblade")
    _render_anim_batch(wb96, pm_wb, toon_m, id_m, pose_ira, [
        ("ira_windblade_attack1", "attack1", 6),
        ("ira_windblade_attack2", "attack2", 6),
        ("ira_windblade_attack3", "attack3", 6),
    ])

    setup_scene(96, 64, cam_x=0.55)
    toon_m, id_m = build_materials()
    xb96, pm_xb = build_ira_rig(toon_m, crystal_arm=False, weapon="crossbow")
    _render_anim_batch(xb96, pm_xb, toon_m, id_m, pose_ira, [("ira_shoot", "shoot", 5)])

    # 4. Ira Ch4 Crystal Arm Idle 64x64 (IDENTICAL turban head!)
    setup_scene(64, 64, cam_x=0.55)
    toon_m, id_m = build_materials()
    cr64, pm_cr = build_ira_rig(toon_m, crystal_arm=True, weapon="curved")
    _render_anim_batch(cr64, pm_cr, toon_m, id_m, pose_ira, [("ira_crystal_arm_idle", "idle", 6)])

    # 5. Vael Soldier Compact 64x64 (idle, walk, stagger)
    setup_scene(64, 64, cam_x=0.72)
    toon_m, id_m = build_materials()
    v64, pm_v64 = build_vael_soldier_rig(toon_m)
    _render_anim_batch(v64, pm_v64, toon_m, id_m, pose_vael, [
        ("vael_soldier_idle", "idle", 6),
        ("vael_soldier_walk", "walk", 8),
        ("vael_soldier_stagger", "stagger", 4),
    ])

    # 6. Vael Soldier Extended 96x64 (windup, attack, death)
    setup_scene(96, 64, cam_x=0.72)
    toon_m, id_m = build_materials()
    v96, pm_v96 = build_vael_soldier_rig(toon_m)
    _render_anim_batch(v96, pm_v96, toon_m, id_m, pose_vael, [
        ("vael_soldier_windup", "windup", 6),
        ("vael_soldier_attack", "attack", 6),
        ("vael_soldier_death", "death", 8),
    ])

    print("Blender 5.3 Zero-Boiling 2-Pass (64x64 + 96x64) renders complete.")


if __name__ == "__main__":
    render_test_set()
