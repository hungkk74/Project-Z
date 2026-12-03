"""Blender 5.3 Zero-Boiling Renderer for New Ira Crystal Mechanics (ira_parry & ira_crystal_attack).

Reuses exact Đợt 1 Ira rig, analytical 4-band toon shader, orthogonal 32 PPU camera,
and separated material-ID pipeline without modifying any already-approved Đợt 1 assets.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_render_dot1 as D1

OUT_RAW_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw_ira_crystal")


def _attach_to_bone(arm_obj, name: str, builder_fn, mat, bone: str, part_map, mat_key: str, loc=(0, 0, 0), rot=(0, 0, 0)):
    obj = D1._make_mesh_part(name, builder_fn, mat, loc=loc, rot=rot)
    vg = obj.vertex_groups.new(name=bone)
    vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
    obj.parent = arm_obj
    mod = obj.modifiers.new("Arm", type="ARMATURE")
    mod.object = arm_obj
    part_map.append((obj, mat_key))
    return obj


def _build_crystal_parry_rig(toon_m):
    arm_obj, pm = D1.build_ira_rig(toon_m, crystal_arm=True, weapon="curved")
    bpy.context.view_layer.objects.active = arm_obj
    # Add compact bevel guard crystal fins on ArmL_Fore for clear shield-barrier silhouette when raised
    _attach_to_bone(
        arm_obj, "Ira_ParryCrystalFinUp",
        lambda bm: D1._bm_taper_cyl(bm, 0.052, 0.008, 0.20, segs=5),
        toon_m["em_sap"], "ArmL_Fore", pm, "em_sap",
        loc=(0.24, -0.23, 0.78), rot=(0.0, math.radians(15), 0.0),
    )
    _attach_to_bone(
        arm_obj, "Ira_ParryCrystalFinLo",
        lambda bm: D1._bm_taper_cyl(bm, 0.048, 0.008, 0.16, segs=5),
        toon_m["crystal"], "ArmL_Fore", pm, "crystal",
        loc=(0.21, -0.22, 0.64), rot=(0.0, math.radians(140), 0.0),
    )
    return arm_obj, pm


def _build_crystal_attack_rig(toon_m):
    arm_obj, pm = D1.build_ira_rig(toon_m, crystal_arm=True, weapon="curved")
    bpy.context.view_layer.objects.active = arm_obj
    eb = arm_obj.data.edit_bones
    bpy.ops.object.mode_set(mode="EDIT")
    D1._add_bone(eb, "CrystalBurst", (0.12, -0.21, 0.60), (0.65, -0.21, 0.64), "ArmL_Fore")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Protruding faceted crystal lance & twin secondary spikes parented to CrystalBurst (scaled smoothly by frame)
    _attach_to_bone(
        arm_obj, "Ira_AtkSpikeMain",
        lambda bm: D1._bm_taper_cyl(bm, 0.095, 0.006, 0.64, segs=5),
        toon_m["em_sap"], "CrystalBurst", pm, "em_sap",
        loc=(0.40, -0.21, 0.66), rot=(0.0, math.radians(88), 0.0),
    )
    _attach_to_bone(
        arm_obj, "Ira_AtkSpikeUp",
        lambda bm: D1._bm_taper_cyl(bm, 0.062, 0.006, 0.44, segs=5),
        toon_m["crystal"], "CrystalBurst", pm, "crystal",
        loc=(0.34, -0.22, 0.78), rot=(0.0, math.radians(66), 0.0),
    )
    _attach_to_bone(
        arm_obj, "Ira_AtkSpikeLo",
        lambda bm: D1._bm_taper_cyl(bm, 0.056, 0.006, 0.40, segs=5),
        toon_m["em_sap"], "CrystalBurst", pm, "em_sap",
        loc=(0.32, -0.22, 0.56), rot=(0.0, math.radians(110), 0.0),
    )
    return arm_obj, pm


def pose_ira_crystal(arm_obj: bpy.types.Object, anim: str, f_idx: int, n_frames: int) -> None:
    pb = arm_obj.pose.bones
    for b in pb:
        b.location = Vector((0, 0, 0))
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = Quaternion()
        b.scale = Vector((1, 1, 1))

    if anim == "parry":
        # f0 & f5 match idle standing height (y=19); f1-f3 deep knee-bent crouch (y=22..23, 3-4px below idle) with both boots flat on ground
        specs = [
            # (px, pz, head_dz, tr, hr, armL_u, armL_f, armR_u, armR_f, th_l, sh_l, th_r, sh_r, cl1, cl2)
            (0.00, 0.03, 0.035, 0.00, 0.00, -0.22, -0.32, 0.48, -0.04, 0.00, 0.00, 0.00, 0.00, 0.06, -0.04),
            (0.00, -0.15, -0.025, 0.34, 0.16, -0.58, -0.66, 0.44, 1.90, -0.96, 1.32, 0.88, -0.56, 0.16, -0.12),
            (0.00, -0.16, -0.030, 0.36, 0.18, -0.60, -0.70, 0.46, 1.94, -1.00, 1.36, 0.92, -0.58, 0.18, -0.14),
            (-0.035, -0.15, -0.030, 0.32, 0.20, -0.56, -0.66, 0.50, 1.98, -0.94, 1.30, 0.94, -0.58, 0.32, -0.24),
            (-0.015, -0.07, 0.000, 0.16, 0.06, -0.28, -0.38, 0.46, 1.15, -0.48, 0.66, 0.44, -0.24, 0.16, -0.12),
            (0.00, 0.03, 0.035, 0.00, 0.00, -0.04, -0.06, 0.48, -0.04, 0.00, 0.00, 0.00, 0.00, 0.06, -0.04),
        ]
        px, pz, hdz, tr, hr, alu, alf, aru, arf, thl, shl, thr, shr, cl1, cl2 = specs[min(f_idx, 5)]
        D1._move_xz(pb["Pelvis"], px, pz)
        D1._move_xz(pb["Head"], 0.0, hdz)
        D1._rot_xz(pb["Torso"], tr)
        D1._rot_xz(pb["Head"], hr)
        D1._rot_xz(pb["ArmL_Upper"], alu)
        D1._rot_xz(pb["ArmL_Fore"], alf)
        D1._rot_xz(pb["ArmR_Upper"], aru)
        D1._rot_xz(pb["ArmR_Fore"], arf)
        D1._rot_xz(pb["Thigh_L"], thl)
        D1._rot_xz(pb["Shin_L"], shl)
        D1._rot_xz(pb["Thigh_R"], thr)
        D1._rot_xz(pb["Shin_R"], shr)
        D1._rot_xz(pb["Cloak1"], cl1)
        D1._rot_xz(pb["Cloak2"], cl2)
        D1._rot_xz(pb["Cloak3"], -cl2 * 0.7)
        D1._rot_xz(pb["Cloak4"], cl2 * 0.5)

    elif anim == "crystal_attack":
        # 7 frames: f0-f1 deep anticipation coil back -> f2 explosive spike thrust -> f3 peak crystal surge -> f4 follow -> f5-f6 recovery
        specs = [
            # (px, pz, tr, hr, alu, alf, aru, arf, th_l, sh_l, th_r, sh_r, burst_scale, cl1, cl2)
            (-0.08, -0.04, -0.22, 0.12, 0.36, -0.30, 0.72, 0.15, -0.24, 0.32, 0.42, 0.24, 0.02, 0.26, -0.20),
            (-0.14, -0.07, -0.36, 0.18, 0.54, -0.44, 0.90, 0.25, -0.34, 0.44, 0.58, 0.42, 0.06, 0.44, -0.30),
            (0.12, -0.05, 0.34, -0.16, -0.22, -0.12, 0.96, 0.30, -0.56, 0.70, 0.56, 0.18, 0.92, -0.26, 0.20),
            (0.17, -0.06, 0.40, -0.20, -0.28, -0.06, 1.02, 0.35, -0.62, 0.76, 0.62, 0.16, 1.12, -0.34, 0.26),
            (0.10, -0.04, 0.22, -0.10, -0.18, -0.10, 0.84, 0.24, -0.42, 0.52, 0.42, 0.14, 0.58, 0.16, -0.12),
            (0.02, -0.02, 0.06, -0.03, -0.08, -0.08, 0.66, 0.10, -0.22, 0.26, 0.22, 0.10, 0.08, 0.12, -0.08),
            (-0.02, -0.01, -0.05, 0.02, 0.08, -0.12, 0.54, 0.02, -0.10, 0.14, 0.16, 0.08, 0.02, 0.06, -0.04),
        ]
        px, pz, tr, hr, alu, alf, aru, arf, thl, shl, thr, shr, bsc, cl1, cl2 = specs[min(f_idx, 6)]
        D1._move_xz(pb["Pelvis"], px, pz)
        D1._rot_xz(pb["Torso"], tr)
        D1._rot_xz(pb["Head"], hr)
        D1._rot_xz(pb["ArmL_Upper"], alu)
        D1._rot_xz(pb["ArmL_Fore"], alf)
        D1._rot_xz(pb["ArmR_Upper"], aru)
        D1._rot_xz(pb["ArmR_Fore"], arf)
        D1._rot_xz(pb["Thigh_L"], thl)
        D1._rot_xz(pb["Shin_L"], shl)
        D1._rot_xz(pb["Thigh_R"], thr)
        D1._rot_xz(pb["Shin_R"], shr)
        D1._rot_xz(pb["Cloak1"], cl1)
        D1._rot_xz(pb["Cloak2"], cl2)
        D1._rot_xz(pb["Cloak3"], -cl2 * 0.7)
        D1._rot_xz(pb["Cloak4"], cl2 * 0.5)
        if "CrystalBurst" in pb:
            pb["CrystalBurst"].scale = Vector((bsc, bsc, bsc))

    bpy.context.view_layer.update()


def _render_job(rig, part_map, toon_m, id_m, sheet_nm: str, anim_nm: str, cnt: int) -> None:
    sub = OUT_RAW_DIR / sheet_nm
    sub.mkdir(parents=True, exist_ok=True)
    for i in range(cnt):
        pose_ira_crystal(rig, anim_nm, i, cnt)
        D1._assign_mat_pass(part_map, toon_m)
        bpy.context.scene.render.filepath = str(sub / f"f{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        D1._assign_mat_pass(part_map, id_m)
        bpy.context.scene.render.filepath = str(sub / f"id{i:02d}.png")
        bpy.ops.render.render(write_still=True)


def main() -> None:
    OUT_RAW_DIR.mkdir(parents=True, exist_ok=True)
    lut_meta = {
        "ramps": {k: [list(D1.PALETTE_RGB[c]) for c in cols] for k, cols in D1.MATERIAL_RAMPS.items()},
        "id_colors": {k: list(rgb) for k, rgb in D1.MATERIAL_ID_COLORS.items()},
    }
    (OUT_RAW_DIR / "material_lut.json").write_text(json.dumps(lut_meta, indent=2), encoding="utf-8")

    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else set()

    # 1. ira_parry (96x64, 6 frames)
    if not only or "parry" in only:
        D1.setup_scene(96, 64, cam_x=0.55)
        toon_m, id_m = D1.build_materials()
        pr96, pm_pr = _build_crystal_parry_rig(toon_m)
        _render_job(pr96, pm_pr, toon_m, id_m, "ira_parry", "parry", 6)

    # 2. ira_crystal_attack (96x64, 7 frames)
    if not only or "crystal_attack" in only:
        D1.setup_scene(96, 64, cam_x=0.55)
        toon_m, id_m = D1.build_materials()
        ak96, pm_ak = _build_crystal_attack_rig(toon_m)
        _render_job(ak96, pm_ak, toon_m, id_m, "ira_crystal_attack", "crystal_attack", 7)

    print("Rendered selected Ira Crystal animations in Blender 5.3 cleanly.")


if __name__ == "__main__":
    main()
