"""Blender 5.3 High-Detail Pixel-Crafted Rigs & Animations for all 5 SANDBOUND Bosses (<= 256px height).

Replaces smooth geometric primitives with multi-layered gnarled coral-bark roots,
1920s Art-Deco riveted Vael machinery with exposed piping/chains, Sand-People multi-wrap turbans,
tattered cloth capes, faceted hexahedral crystals, and distinct breathing idle in no39!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_dot2_common as B


# =====================================================================
# 1. BOSS CH1: ZARU CHỒI NON (192x144, Gnarled Coral Sprout + 5-Petal Lotus)
# =====================================================================

def build_zaru_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.3)),
        ("Mound", "Root", (0, 0, 0), (0, 0, 0.35)),
        ("Seg1", "Root", (0, 0, 0.22), (-0.16, 0, 0.90)),
        ("Seg2", "Seg1", (-0.16, 0, 0.90), (-0.06, 0, 1.56)),
        ("Seg3", "Seg2", (-0.06, 0, 1.56), (0.18, 0, 2.26)),
        ("Seg4", "Seg3", (0.18, 0, 2.26), (0.42, 0, 2.94)),
        ("HeadBase", "Seg4", (0.42, 0, 2.94), (0.62, 0, 3.36)),
    ]
    for k in range(5):
        bones.append((f"Petal{k}", "HeadBase", (0.62, 0, 3.36), (0.62 + 0.35 * math.cos(k * 1.256), 0.35 * math.sin(k * 1.256), 3.76)))
    rig = B.make_armature("ZaruBoss", bones)
    pm: dict[bpy.types.Object, str] = {}

    def _mound(bm):
        B.bm_ellipsoid(bm, (1.42, 0.56, 0.30), 18, 10, (0, 0, -0.10))
        # Gnarled creeping roots burrowing into desert mound
        B.bm_gnarled_root(bm, 0.28, 0.08, 0.85, 7, 4, 0.14, 0.7, (-0.85, -0.12, 0.05))
        B.bm_gnarled_root(bm, 0.24, 0.06, 0.75, 7, 4, -0.12, 0.8, (0.82, 0.10, 0.02))
        B.bm_box(bm, (0.48, 0.34, 0.24), (-1.12, 0.08, 0.04), rot=(0.2, -0.4, 0.1), bevel=True)
        B.bm_box(bm, (0.42, 0.30, 0.20), (1.02, -0.05, 0.02), rot=(-0.1, 0.3, -0.2), bevel=True)
    B.attach_part(rig, "Mound", "ZR_Mound", _mound, "sand_mound", toon_mats, pm)

    # Fluted twisted coral-bark trunk segments + exposed cyan sap tissue collars + crooked thorns
    for idx, (bn, rb, rt, bend, dir_s) in enumerate([
        ("Seg1", 0.54, 0.45, -0.12, -1),
        ("Seg2", 0.46, 0.38, 0.14, 1),
        ("Seg3", 0.39, 0.33, -0.10, -1),
        ("Seg4", 0.34, 0.29, 0.08, 1),
    ]):
        B.attach_part(
            rig, bn, f"ZR_Seg{idx}",
            lambda bm, rb=rb, rt=rt, bnd=bend: B.bm_gnarled_root(bm, rb, rt, 0.76, 10, 5, bnd, 1.3, (0, 0, -0.34)),
            "coral_bark", toon_mats, pm, flat_shade=True,
        )
        # Tendril root vine wrapping trunk diagonally
        B.attach_part(
            rig, bn, f"ZR_Vine{idx}",
            lambda bm, r=rb * 0.42: B.bm_gnarled_root(bm, r, r * 0.75, 0.68, 6, 4, 0.12 * dir_s, 0.6, (rb * 0.55 * dir_s, -rb * 0.35, -0.34)),
            "coral_thorn", toon_mats, pm, flat_shade=True,
        )
        # Exposed crystal-sap joint glow
        B.attach_part(
            rig, bn, f"ZR_SapRing{idx}",
            lambda bm, r=rt * 0.90: B.bm_cone(bm, r, r * 0.95, 0.12, 8, (0, 0, 0.02)),
            "crystal", toon_mats, pm,
        )
        B.attach_part(rig, bn, f"ZR_SpA{idx}", lambda bm: B.bm_cone(bm, 0.12, 0.018, 0.48, 6), "coral_thorn", toon_mats, pm, loc=(rb * 0.85 * dir_s, -0.04, -0.28), rot=(0.15, 1.15 * dir_s, 0))
        B.attach_part(rig, bn, f"ZR_SpB{idx}", lambda bm: B.bm_cone(bm, 0.10, 0.015, 0.38, 6), "coral_thorn", toon_mats, pm, loc=(-rb * 0.75 * dir_s, 0.08, -0.44), rot=(-0.15, -1.1 * dir_s, 0))

    # Calyx base with ribbed coral sepals cradling luminous crystal core
    B.attach_part(rig, "HeadBase", "ZR_NeckCalyx", lambda bm: B.bm_gnarled_root(bm, 0.42, 0.34, 0.50, 10, 4, 0.05, 0.9, (0, 0, -0.18)), "coral_bark", toon_mats, pm, flat_shade=True)
    for si in range(4):
        ang = si * 1.57 + 0.4
        B.attach_part(
            rig, "HeadBase", f"ZR_Sepal{si}",
            lambda bm: B.bm_cone(bm, 0.14, 0.03, 0.44, 5),
            "coral_thorn", toon_mats, pm,
            loc=(0.24 * math.cos(ang), 0.24 * math.sin(ang), -0.06), rot=(0.45 * math.sin(ang), -0.45 * math.cos(ang), 0),
        )
    B.attach_part(rig, "HeadBase", "ZR_Core", lambda bm: B.bm_crystal_shard(bm, 0.24, 0.56, (0.04, 0, -0.08)), "em_sap", toon_mats, pm, flat_shade=True)
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        B.attach_part(
            rig, f"Petal{k}", f"ZR_Petal{k}",
            lambda bm: B.bm_crystal_shard(bm, 0.22, 0.86),
            "em_sap" if k in (0, 2) else "crystal", toon_mats, pm,
            loc=(0.0, 0.0, -0.35), rot=(0.35 * math.sin(ang), 0.35 * math.cos(ang), 0), flat_shade=True,
        )
    return rig, pm


def pose_zaru(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        B.rot_xz(pb["Seg1"], p * 0.004)
        B.rot_xz(pb["Seg2"], q * 0.006)
        B.rot_xz(pb["Seg4"], p * 0.008)
        for k in range(5):
            B.rot_xz(pb[f"Petal{k}"], q * 0.016 * (1 if k % 2 == 0 else -1))
    elif anim == "attack1_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["Seg1"], -0.32 * k, -0.15 * k)
        B.rot_xz(pb["Seg1"], -0.28 * k)
        B.rot_xz(pb["Seg2"], -0.35 * k)
        B.rot_xz(pb["Seg3"], 0.45 * k)
        B.rot_xz(pb["HeadBase"], 0.55 * k)
    elif anim == "attack1":
        arc = B.ATK6[f_idx % 6]
        B.move_xz(pb["Seg1"], 0.42 * arc, 0.06 * abs(arc))
        B.rot_xz(pb["Seg1"], 0.36 * arc)
        B.rot_xz(pb["Seg2"], 0.32 * arc)
        B.rot_xz(pb["Seg3"], 0.22 * arc)
        B.rot_xz(pb["HeadBase"], 0.42 * arc)
    elif anim == "attack2_windup":
        k = (f_idx + 1) / n_fr
        B.rot_xz(pb["Seg2"], -0.22 * k)
        B.rot_xz(pb["HeadBase"], 0.35 * k)
        for p_i in range(5):
            sign = 1 if p_i < 3 else -1
            B.rot_xz(pb[f"Petal{p_i}"], 0.58 * k * sign)
    elif anim == "attack2":
        s = B.ATK6[f_idx % 6]
        B.rot_xz(pb["Seg3"], 0.32 * s)
        B.rot_xz(pb["HeadBase"], 0.65 * s)
        for p_i in range(5):
            sign = 1 if p_i < 3 else -1
            B.rot_xz(pb[f"Petal{p_i}"], 0.72 * (0.4 + 0.6 * s) * sign)
    elif anim == "hurt":
        B.move_xz(pb["Seg1"], -0.22 + f_idx * 0.06, 0)
        B.rot_xz(pb["Seg2"], -0.34 + f_idx * 0.10)
        B.rot_xz(pb["HeadBase"], -0.45 + f_idx * 0.14)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Seg1"], -0.15 * k, -0.45 * k)
        B.rot_xz(pb["Seg1"], 0.92 * k)
        B.rot_xz(pb["Seg2"], 0.48 * k)
        for p_i in range(5):
            B.rot_xz(pb[f"Petal{p_i}"], -0.42 * k * (1 if p_i < 3 else -1))


# =====================================================================
# 2. BOSS CH2: CỖ MÁY ĐÀO HÀM SẮT (1920s Art-Deco Steam Excavator, 224x192)
# =====================================================================

def build_ironjaw_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.5)),
        ("Hull", "Root", (0, 0, 1.35), (0, 0, 2.8)),
        ("StackL", "Hull", (-0.85, 0.25, 2.95), (-1.10, 0.25, 4.18)),
        ("StackR", "Hull", (0.75, -0.25, 2.95), (0.95, -0.25, 4.18)),
        ("JawL", "Hull", (-0.95, 0, 1.40), (-1.45, 0, 0.20)),
        ("JawR", "Hull", (1.25, 0, 1.50), (1.85, 0, 0.20)),
        ("Drill", "Hull", (1.10, 0, 1.95), (2.25, 0, 1.95)),
        ("Treads", "Root", (0, 0, 0.45), (0, 0, 0.95)),
    ]
    rig = B.make_armature("BossIronjaw", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Articulated Tread Bogie: lower tread belt, bogie rail, rust-stained fender, 4 hubbed brass road-wheels + drive sprockets
    B.attach_part(rig, "Treads", "IJ_TreadBelt", lambda bm: B.bm_box(bm, (3.65, 1.10, 0.80), (0, 0, -0.42), bevel=True), "vael_steel", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Treads", "IJ_BogieBeam", lambda bm: B.bm_box(bm, (3.30, 1.24, 0.26), (0, 0, -0.42), bevel=True), "vael_rust", toon_mats, pm)
    # Central reinforced boiler-apron stabilizer column keeps Ironjaw's body center steady during idle
    B.attach_part(rig, "Treads", "IJ_CenterApron", lambda bm: B.bm_box(bm, (1.10, 1.32, 0.96), (-0.05, 0, -0.20), bevel=True), "vael_steel", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Treads", "IJ_Fender", lambda bm: B.bm_box(bm, (3.45, 1.28, 0.16), (0, 0, -0.02)), "vael_khaki", toon_mats, pm)
    for wx in (-1.35, -0.45, 0.45, 1.35):
        B.attach_part(rig, "Treads", f"IJ_WheelRim{wx:.1f}", lambda bm: B.bm_cone(bm, 0.36, 0.36, 1.28, 12), "vael_brass", toon_mats, pm, loc=(wx, 0, -0.46), rot=(1.57, 0, 0))
        B.attach_part(rig, "Treads", f"IJ_Hub{wx:.1f}", lambda bm: B.bm_cone(bm, 0.16, 0.12, 1.36, 8), "vael_steel", toon_mats, pm, loc=(wx, 0, -0.46), rot=(1.57, 0, 0))
    for tx in (-1.50, -0.90, -0.30, 0.30, 0.90, 1.50):
        B.attach_part(rig, "Treads", f"IJ_Cleat{tx:.1f}", lambda bm: B.bm_box(bm, (0.14, 1.18, 0.09), (tx, 0, -0.86)), "vael_chrome", toon_mats, pm)

    # Multi-layered 1920s Art-Deco Boiler Hull + Khaki Armor Plates + Brass Piping + Riveted Viewport Grille
    B.attach_part(rig, "Hull", "IJ_Chassis", lambda bm: B.bm_box(bm, (2.86, 1.24, 1.72), (-0.05, 0, -0.78), bevel=True), "vael_steel", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Hull", "IJ_SidePlateL", lambda bm: B.bm_box(bm, (0.72, 1.32, 1.28), (-1.05, 0, -0.78), bevel=True), "vael_khaki", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Hull", "IJ_SidePlateR", lambda bm: B.bm_box(bm, (0.72, 1.32, 1.28), (0.95, 0, -0.78), bevel=True), "vael_rust", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Hull", "IJ_SteppedCab", lambda bm: B.bm_cone(bm, 1.48, 0.95, 0.68, 8, (-0.05, 0, 0.34)), "vael_chrome", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Hull", "IJ_CrestFin", lambda bm: B.bm_box(bm, (0.28, 0.95, 0.42), (-0.05, 0, 0.72), bevel=True), "vael_brass", toon_mats, pm)
    # Central Brass Viewport Ring + Glowing Sap Tank Core + Vertical Iron Bars + Copper Side Conduit
    B.attach_part(rig, "Hull", "IJ_TankRim", lambda bm: B.bm_cone(bm, 0.74, 0.70, 0.32, 14), "vael_brass", toon_mats, pm, loc=(0.0, -0.56, -0.66), rot=(1.57, 0, 0), flat_shade=True)
    B.attach_part(rig, "Hull", "IJ_TankCore", lambda bm: B.bm_ellipsoid(bm, (0.56, 0.25, 0.56), 12, 8), "em_sap", toon_mats, pm, loc=(0.0, -0.62, -0.66))
    for bx in (-0.28, 0.0, 0.28):
        B.attach_part(rig, "Hull", f"IJ_Bar{bx:.2f}", lambda bm, x=bx: B.bm_box(bm, (0.09, 0.08, 1.05), (x, -0.78, -0.66)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Hull", "IJ_PipeH", lambda bm: B.bm_cone(bm, 0.12, 0.12, 1.20, 8), "vael_brass", toon_mats, pm, loc=(-0.72, -0.64, -1.25), rot=(0, 1.57, 0))
    B.attach_part(rig, "Hull", "IJ_PipeV", lambda bm: B.bm_cone(bm, 0.11, 0.11, 0.90, 8), "vael_brass", toon_mats, pm, loc=(-1.20, -0.64, -0.82))
    # Rivet grid along boiler face
    for rx in (-1.22, -0.92, 0.82, 1.12):
        for rz in (-0.30, -0.78, -1.26):
            B.attach_part(rig, "Hull", f"IJ_Rvt_{rx:.1f}_{rz:.1f}", lambda bm: B.bm_ellipsoid(bm, (0.06, 0.05, 0.06), 6, 4), "vael_brass", toon_mats, pm, loc=(rx, -0.66, rz))

    # Tiered Flared Smokestacks with Brass Rings & Valve Gauges
    for sn in ("StackL", "StackR"):
        B.attach_part(rig, sn, f"IJ_{sn}", lambda bm: B.bm_cone(bm, 0.24, 0.34, 1.25, 8, (0, 0, -0.55)), "vael_steel", toon_mats, pm, flat_shade=True)
        B.attach_part(rig, sn, f"IJ_Band{sn}", lambda bm: B.bm_cone(bm, 0.32, 0.32, 0.16, 8, (0, 0, -0.45)), "vael_rust", toon_mats, pm)
        B.attach_part(rig, sn, f"IJ_Cap{sn}", lambda bm: B.bm_cone(bm, 0.40, 0.28, 0.24, 8, (0, 0, 0.10)), "vael_brass", toon_mats, pm)

    # Hydraulic Clamping Jaws with Stepped Armor Plates, Brass Hinge Pistons & Bone-Steel Teeth
    for jn, sign in (("JawL", -1), ("JawR", 1)):
        B.attach_part(rig, jn, f"IJ_{jn}", lambda bm: B.bm_box(bm, (0.56, 0.86, 1.24), (0, 0, 0.56), bevel=True), "vael_chrome", toon_mats, pm, flat_shade=True)
        B.attach_part(rig, jn, f"IJ_JawRim{jn}", lambda bm: B.bm_box(bm, (0.60, 0.92, 0.20), (0, 0, 0.08)), "vael_brass", toon_mats, pm)
        for ti in range(4):
            B.attach_part(
                rig, jn, f"IJ_Tooth_{jn}_{ti}",
                lambda bm: B.bm_crystal_shard(bm, 0.12, 0.36),
                "em_sap" if ti == 0 else "bone_ivory", toon_mats, pm,
                loc=(-0.22 * sign, 0, 0.16 + ti * 0.28), rot=(0, -1.57 * sign, 0), flat_shade=True,
            )

    # Stepped Helical Spiral Boring Drill
    for di, (dr1, dr2, dx_off, mk) in enumerate([
        (0.56, 0.42, -0.82, "vael_brass"),
        (0.42, 0.26, -0.45, "blade_steel"),
        (0.26, 0.04, -0.10, "em_sap"),
    ]):
        B.attach_part(rig, "Drill", f"IJ_Drill{di}", lambda bm, r1=dr1, r2=dr2: B.bm_cone(bm, r1, r2, 0.42, 8), mk, toon_mats, pm, loc=(dx_off, 0, 0), rot=(0, 1.57, 0), flat_shade=True)
    return rig, pm


def pose_ironjaw(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        B.move_xz(pb["Hull"], 0, p * 0.016)
        B.rot_xz(pb["JawR"], q * 0.025)
        B.rot_xz(pb["JawL"], -q * 0.025)
        B.rot_xz(pb["Drill"], (f_idx / max(1, n_fr)) * 2.0 * math.pi)
    elif anim == "attack1_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["Hull"], -0.25 * k, 0.22 * k)
        B.rot_xz(pb["Hull"], -0.18 * k)
        B.rot_xz(pb["JawR"], -0.65 * k)
        B.rot_xz(pb["JawL"], 0.45 * k)
    elif anim == "attack1":
        arc = B.ATK6[f_idx % 6]
        B.move_xz(pb["Hull"], 0.45 * arc, -0.18 * abs(arc))
        B.rot_xz(pb["Hull"], 0.22 * arc)
        B.rot_xz(pb["JawR"], 0.58 * arc)
        B.rot_xz(pb["JawL"], -0.45 * arc)
    elif anim == "attack2_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["Hull"], -0.32 * k, 0.25 * k)
        B.rot_xz(pb["Hull"], -0.24 * k)
        B.rot_xz(pb["JawR"], -0.45 * k)
        B.rot_xz(pb["JawL"], 0.45 * k)
        B.rot_xz(pb["StackL"], -0.28 * k)
        B.rot_xz(pb["StackR"], -0.28 * k)
    elif anim == "attack2":
        s = B.ATK6[f_idx % 6]
        B.move_xz(pb["Hull"], -0.22 * s, 0.14 * s)
        B.rot_xz(pb["Hull"], -0.16 * s)
        B.rot_xz(pb["Drill"], (f_idx / max(1, n_fr)) * 8.0 * math.pi)
    elif anim == "hurt":
        B.move_xz(pb["Hull"], -0.24 + f_idx * 0.06, 0.06)
        B.rot_xz(pb["Hull"], -0.20 + f_idx * 0.06)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Hull"], -0.10 * k, -0.55 * k)
        B.rot_xz(pb["Hull"], 0.35 * k)
        B.rot_xz(pb["JawR"], 0.85 * k)
        B.rot_xz(pb["StackR"], 0.55 * k)


# =====================================================================
# 3. BOSS CH3: KAEL ZEALOT (128x128, Dân Cát Multi-Wrap Turban, Pleated Armor & Great Cleaver)
# =====================================================================

def build_kael_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.35)),
        ("Pelvis", "Root", (0, 0, 1.06), (0, 0, 1.26)),
        ("Torso", "Pelvis", (0, 0, 1.26), (0, 0, 2.04)),
        ("Head", "Torso", (0.03, 0, 2.04), (0.05, 0, 2.66)),
        ("Cloak1", "Torso", (-0.18, 0.14, 1.94), (-0.24, 0.16, 1.48)),
        ("Cloak2", "Cloak1", (-0.24, 0.16, 1.48), (-0.29, 0.18, 1.02)),
        ("Cloak3", "Cloak2", (-0.29, 0.18, 1.02), (-0.34, 0.20, 0.56)),
        ("ArmR_Up", "Torso", (0.20, -0.24, 1.88), (0.34, -0.26, 1.46)),
        ("ArmR_Fore", "ArmR_Up", (0.34, -0.26, 1.46), (0.56, -0.28, 1.28)),
        ("Cleaver", "ArmR_Fore", (0.56, -0.28, 1.28), (1.46, -0.28, 1.72)),
        ("ArmL_Up", "Torso", (-0.16, 0.20, 1.86), (-0.24, 0.22, 1.44)),
        ("ArmL_Fore", "ArmL_Up", (-0.24, 0.22, 1.44), (-0.08, -0.10, 1.28)),
        ("ThighL", "Pelvis", (-0.12, 0.11, 1.08), (-0.16, 0.11, 0.56)),
        ("ShinL", "ThighL", (-0.16, 0.11, 0.56), (-0.18, 0.11, 0.02)),
        ("ThighR", "Pelvis", (0.12, -0.11, 1.08), (0.16, -0.11, 0.56)),
        ("ShinR", "ThighR", (0.16, -0.11, 0.56), (0.20, -0.11, 0.02)),
    ]
    rig = B.make_armature("BossKael", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Articulated Tapered Tunic, Dual Cross-Belts, Brass Lock, Hip Satchel & Split Pleated Loin-Sash (NO flat boxes!)
    B.attach_part(rig, "Torso", "KL_ChestTunic", lambda bm: B.bm_cone(bm, 0.26, 0.34, 0.78, 12, (0, 0, -0.38)), "cloth_indigo", toon_mats, pm)
    B.attach_part(rig, "Torso", "KL_ChestFold", lambda bm: B.bm_pleated_cloak(bm, 0.44, 0.36, 0.44, 0.06, False), "cloth_terra", toon_mats, pm, loc=(0.04, -0.18, -0.28), rot=(0.10, -0.18, 0))
    B.attach_part(rig, "Torso", "KL_ShoulderMantle", lambda bm: B.bm_torus_wrap(bm, 0.30, 0.10, 0.075), "cloth_crimson", toon_mats, pm, loc=(-0.02, 0.0, -0.07), rot=(0.08, -0.14, 0))
    B.attach_part(rig, "Torso", "KL_StrapA", lambda bm: B.bm_box(bm, (0.52, 0.46, 0.08), (0.01, -0.02, -0.34), rot=(0, 0.46, 0), bevel=True), "leather", toon_mats, pm)
    B.attach_part(rig, "Torso", "KL_StrapB", lambda bm: B.bm_box(bm, (0.50, 0.46, 0.075), (0.01, -0.02, -0.36), rot=(0, -0.44, 0), bevel=True), "leather", toon_mats, pm)
    for bi, (bx, bz) in enumerate(((-0.12, -0.18), (0.0, -0.30), (0.12, -0.42), (-0.10, -0.46))):
        B.attach_part(rig, "Torso", f"KL_Bead{bi}", lambda bm: B.bm_ellipsoid(bm, (0.055, 0.055, 0.055), 8, 6), "vael_brass", toon_mats, pm, loc=(bx, -0.25, bz))
    B.attach_part(rig, "Torso", "KL_SideScabbard", lambda bm: B.bm_cone(bm, 0.07, 0.055, 0.92, 8), "leather", toon_mats, pm, loc=(-0.24, 0.10, -0.52), rot=(0, -0.38, 0))

    B.attach_part(rig, "Pelvis", "KL_WaistWrap", lambda bm: B.bm_cone(bm, 0.30, 0.27, 0.24, 12, (0, 0, -0.08)), "cloth_indigo", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "KL_WaistSash", lambda bm: B.bm_torus_wrap(bm, 0.26, 0.065, 0.055), "cloth_gold", toon_mats, pm, loc=(0, 0, -0.04), rot=(0.06, 0.08, 0))
    B.attach_part(rig, "Pelvis", "KL_WaistBelt", lambda bm: B.bm_box(bm, (0.52, 0.42, 0.10), (0, -0.01, 0.0), bevel=True), "leather", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "KL_BeltBuckle", lambda bm: B.bm_box(bm, (0.11, 0.09, 0.11), (0.18, -0.22, 0.0), bevel=True), "vael_brass", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "KL_HipPouch", lambda bm: B.bm_ellipsoid(bm, (0.10, 0.09, 0.14), 10, 6), "leather", toon_mats, pm, loc=(-0.22, -0.08, -0.14), rot=(0.1, 0.22, 0))
    # Narrow central pleated loin cloth leaving both articulated indigo trousers clearly exposed!
    B.attach_part(rig, "Pelvis", "KL_FrontSash", lambda bm: B.bm_pleated_cloak(bm, 0.22, 0.16, 0.56, 0.05, True), "cloth_crimson", toon_mats, pm, loc=(0.06, -0.20, -0.32), rot=(0.06, -0.10, 0))

    # 3-segment pleated tattered desert cape hanging dynamically down back (soft fabric ridges, depth=0.042)
    B.attach_part(rig, "Cloak1", "KL_Cloak1", lambda bm: B.bm_pleated_cloak(bm, 0.40, 0.44, 0.50, 0.042), "cloth_crimson", toon_mats, pm, loc=(0.02, 0.0, 0.23))
    B.attach_part(rig, "Cloak2", "KL_Cloak2", lambda bm: B.bm_pleated_cloak(bm, 0.44, 0.34, 0.50, 0.042), "cloth_terra", toon_mats, pm, loc=(0.02, 0.0, 0.23))
    B.attach_part(rig, "Cloak3", "KL_Cloak3", lambda bm: B.bm_pleated_cloak(bm, 0.34, 0.12, 0.52, 0.036, True), "cloth_crimson", toon_mats, pm, loc=(0.02, 0.0, 0.22))

    # Rounded Multi-Wrap Desert Turban + Veiled Face + Flowing Nape Anchor (seamless crown dome, ZERO flat pancake top!)
    B.attach_part(rig, "Head", "KL_Face", lambda bm: B.bm_ellipsoid(bm, (0.20, 0.19, 0.22), 12, 8, (0, 0, -0.28)), "skin_warm", toon_mats, pm)
    B.attach_part(rig, "Head", "KL_MaskVeil", lambda bm: B.bm_ellipsoid(bm, (0.205, 0.195, 0.15), 12, 8, (0.01, -0.01, -0.40)), "cloth_indigo", toon_mats, pm)
    B.attach_part(rig, "Head", "KL_TurbanBot", lambda bm: B.bm_torus_wrap(bm, 0.22, 0.075, 0.065), "cloth_indigo", toon_mats, pm, loc=(0, -0.01, -0.18), rot=(0.10, -0.16, 0))
    B.attach_part(rig, "Head", "KL_TurbanMid", lambda bm: B.bm_torus_wrap(bm, 0.215, 0.078, 0.068), "cloth_crimson", toon_mats, pm, loc=(-0.02, 0, -0.09), rot=(-0.12, 0.20, 0))
    B.attach_part(rig, "Head", "KL_TurbanTop", lambda bm: B.bm_torus_wrap(bm, 0.165, 0.065, 0.052), "cloth_gold", toon_mats, pm, loc=(-0.03, 0.01, -0.02), rot=(0.12, -0.14, 0))
    B.attach_part(rig, "Head", "KL_Crown", lambda bm: B.bm_ellipsoid(bm, (0.21, 0.19, 0.10), 10, 6, (-0.02, 0, -0.02)), "cloth_terra", toon_mats, pm)
    B.attach_part(rig, "Head", "KL_EyeR", lambda bm: B.bm_box(bm, (0.06, 0.05, 0.05)), "em_eye_white", toon_mats, pm, loc=(0.18, -0.10, -0.26))
    B.attach_part(rig, "Head", "KL_ScarfAnchor", lambda bm: B.bm_ellipsoid(bm, (0.065, 0.065, 0.065), 6, 4, (-0.21, 0, -0.22)), "cloth_indigo", toon_mats, pm)

    # Articulated Baggy Indigo Trousers + Brass Knee Guards + Layered Puttee Wraps + Cuffed Leather Boots
    for side_n in ("L", "R"):
        B.attach_part(rig, f"Thigh{side_n}", f"KL_Thigh{side_n}", lambda bm: B.bm_cone(bm, 0.115, 0.165, 0.56, 10, (0, 0, 0.26)), "cloth_indigo", toon_mats, pm)
        B.attach_part(rig, f"Thigh{side_n}", f"KL_Knee{side_n}", lambda bm: B.bm_box(bm, (0.16, 0.18, 0.13), (0.03, -0.02, 0.02), bevel=True), "vael_brass", toon_mats, pm, flat_shade=True)
        B.attach_part(rig, f"Shin{side_n}", f"KL_Shin{side_n}", lambda bm: B.bm_cone(bm, 0.095, 0.115, 0.44, 10, (0, 0, 0.28)), "bone_ivory", toon_mats, pm)
        B.attach_part(rig, f"Shin{side_n}", f"KL_StrapShin{side_n}", lambda bm: B.bm_cone(bm, 0.11, 0.11, 0.08, 8, (0, 0, 0.34)), "leather", toon_mats, pm)
        B.attach_part(rig, f"Shin{side_n}", f"KL_Boot{side_n}", lambda bm: B.bm_box(bm, (0.24, 0.15, 0.13), (0.05, 0, 0.05), bevel=True), "leather", toon_mats, pm)

    # Articulated Warrior Arms (Asymmetric Brass Pauldron, Forearm Bandages & Leather Bracer)
    B.attach_part(rig, "ArmR_Up", "KL_PauldR", lambda bm: B.bm_cone(bm, 0.18, 0.12, 0.20, 8, (-0.06, -0.04, 0.34), rot=(0, -0.35, 0)), "vael_brass", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "ArmR_Up", "KL_ArmRUp", lambda bm: B.bm_cone(bm, 0.105, 0.125, 0.44, 8, (-0.08, 0, 0.20), rot=(0, -0.34, 0)), "skin_warm", toon_mats, pm)
    B.attach_part(rig, "ArmR_Fore", "KL_ArmRFore", lambda bm: B.bm_cone(bm, 0.092, 0.105, 0.30, 8, (-0.11, 0, 0.09), rot=(0, 0.85, 0)), "bone_ivory", toon_mats, pm)
    B.attach_part(rig, "ArmR_Fore", "KL_BracerR", lambda bm: B.bm_cone(bm, 0.095, 0.100, 0.14, 8, (-0.04, 0, 0.04), rot=(0, 0.85, 0)), "leather", toon_mats, pm)

    B.attach_part(rig, "ArmL_Up", "KL_ArmLUp", lambda bm: B.bm_cone(bm, 0.10, 0.12, 0.42, 8, (0.04, 0, 0.20), rot=(0, 0.20, 0)), "skin_warm", toon_mats, pm)
    B.attach_part(rig, "ArmL_Fore", "KL_ArmLFore", lambda bm: B.bm_cone(bm, 0.088, 0.098, 0.28, 8, (-0.08, 0.16, 0.08), rot=(0.55, 0.45, 0)), "bone_ivory", toon_mats, pm)

    # Gnarled Root-Cleaver Greatsword with Beveled 4-Tone Curved Steel Blade, Bone Spikes & Bioluminescent Edge
    B.attach_part(rig, "Cleaver", "KL_HiltGuard", lambda bm: B.bm_box(bm, (0.12, 0.18, 0.36), bevel=True), "vael_brass", toon_mats, pm, loc=(-0.84, 0, -0.22), rot=(0, -0.45, 0), flat_shade=True)
    B.attach_part(rig, "Cleaver", "KL_SpineRoot", lambda bm: B.bm_gnarled_root(bm, 0.13, 0.09, 1.12, 7, 4, 0.06, 0.6), "coral_bark", toon_mats, pm, loc=(-0.38, 0, 0.04), rot=(0, 1.12, 0), flat_shade=True)
    B.attach_part(rig, "Cleaver", "KL_CleaverBlade", lambda bm: B.bm_bevel_blade(bm, 1.18, 0.075, 0.24, 0.28, curve_z=0.10), "blade_steel", toon_mats, pm, loc=(-0.34, 0, -0.06), rot=(0, -0.45, 0), flat_shade=True)
    for ti in range(4):
        B.attach_part(rig, "Cleaver", f"KL_ClTooth{ti}", lambda bm: B.bm_cone(bm, 0.065, 0.012, 0.20, 5), "bone_ivory", toon_mats, pm, loc=(-0.72 + ti * 0.24, 0, 0.17 - ti * 0.04), rot=(0, -0.45, 0))
    B.attach_part(rig, "Cleaver", "KL_SapEdge", lambda bm: B.bm_box(bm, (0.90, 0.055, 0.065)), "em_sap", toon_mats, pm, loc=(-0.30, -0.02, -0.17), rot=(0, -0.45, 0))
    return rig, pm


def pose_kael(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        # Grounded combat stance + gentle breathing cloth & weapon rhythm strictly inside 4-20% frame diff!
        B.rot_xz(pb["Torso"], p * 0.005)
        B.rot_xz(pb["ThighL"], -0.16)
        B.rot_xz(pb["ShinL"], 0.24)
        B.rot_xz(pb["ThighR"], 0.20)
        B.rot_xz(pb["ShinR"], 0.10)
        B.rot_xz(pb["ArmR_Up"], 0.06 + q * 0.009)
        B.rot_xz(pb["ArmR_Fore"], -0.08 + q * 0.009)
        B.rot_xz(pb["Cloak1"], 0.06 + q * 0.008)
        B.rot_xz(pb["Cloak2"], -0.04 + p * 0.012)
        B.rot_xz(pb["Cloak3"], 0.05 - q * 0.015)
    elif anim == "attack1_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["Pelvis"], -0.14 * k, -0.04 * k)
        B.rot_xz(pb["Torso"], -0.35 * k)
        B.rot_xz(pb["ArmR_Up"], -1.35 * k)
        B.rot_xz(pb["ArmR_Fore"], -0.45 * k)
        B.rot_xz(pb["Cleaver"], -0.55 * k)
        B.rot_xz(pb["ThighL"], -0.32 * k)
        B.rot_xz(pb["ShinL"], 0.42 * k)
        B.rot_xz(pb["ThighR"], 0.35 * k)
        B.rot_xz(pb["Cloak1"], 0.22 * k)
        B.rot_xz(pb["Cloak2"], -0.25 * k)
    elif anim == "attack1":
        arc = B.ATK6[f_idx % 6]
        B.move_xz(pb["Pelvis"], 0.42 * arc, -0.12 * abs(arc))
        B.rot_xz(pb["Torso"], 0.52 * arc)
        B.rot_xz(pb["ArmR_Up"], 0.95 * arc)
        B.rot_xz(pb["ArmR_Fore"], 0.25 * arc)
        B.rot_xz(pb["Cleaver"], 0.72 * arc)
        B.rot_xz(pb["ThighL"], 0.45 * arc)
        B.rot_xz(pb["ShinL"], 0.15)
        B.rot_xz(pb["ThighR"], -0.50 * arc)
        B.rot_xz(pb["ShinR"], 0.45 * abs(arc))
        B.rot_xz(pb["Cloak1"], 0.38 * arc)
        B.rot_xz(pb["Cloak2"], -0.30 * arc)
    elif anim == "attack2_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["Pelvis"], -0.22 * k, -0.20 * k)
        B.rot_xz(pb["Torso"], 0.35 * k)
        B.rot_xz(pb["ArmR_Up"], -0.85 * k)
        B.rot_xz(pb["ThighL"], 0.48 * k)
        B.rot_xz(pb["ShinL"], 0.35 * k)
        B.rot_xz(pb["ThighR"], -0.45 * k)
        B.rot_xz(pb["ShinR"], 0.55 * k)
        B.rot_xz(pb["Cloak1"], 0.28 * k)
    elif anim == "attack2":
        t = f_idx / max(1, n_fr)
        arc = B.ATK6[f_idx % 6]
        B.move_xz(pb["Pelvis"], 0.55 * t, -0.06 * abs(arc))
        B.rot_xz(pb["Torso"], 0.30 * q)
        B.rot_xz(pb["ArmR_Up"], -0.40 + 1.25 * arc)
        B.rot_xz(pb["Cleaver"], 0.48 * arc)
        B.rot_xz(pb["ThighL"], -0.48 * q)
        B.rot_xz(pb["ShinL"], 0.30)
        B.rot_xz(pb["ThighR"], 0.48 * q)
        B.rot_xz(pb["Cloak1"], 0.32)
        B.rot_xz(pb["Cloak2"], -0.28 * arc)
    elif anim == "hurt":
        B.move_xz(pb["Pelvis"], -0.18 + f_idx * 0.05, -0.04)
        B.rot_xz(pb["Torso"], -0.42 + f_idx * 0.13)
        B.rot_xz(pb["ThighL"], -0.25)
        B.rot_xz(pb["ShinL"], 0.35)
        B.rot_xz(pb["ThighR"], 0.25)
        B.rot_xz(pb["Cloak1"], 0.26)
        B.rot_xz(pb["Cloak2"], -0.22)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Pelvis"], -0.10 * k, -0.62 * k)
        B.rot_xz(pb["Torso"], 0.78 * k)
        B.rot_xz(pb["ThighL"], 1.05 * k)
        B.rot_xz(pb["ShinL"], 0.35 * k)
        B.rot_xz(pb["ThighR"], -1.10 * k)
        B.rot_xz(pb["ShinR"], 0.45 * k)
        B.rot_xz(pb["Cleaver"], 1.15 * k)
        B.rot_xz(pb["Cloak1"], 0.20 * k)


# =====================================================================
# 4. BOSS CH4: SỐ 39 MIRROR BOSS (128x128 — Exact Mirror Reflection of Ira at Boss Scale!)
# =====================================================================

def build_no39_rig(toon_mats):
    # Proportioned directly after Ira Dot 1 (~1.85x scale in 128x128 32-PPU space -> ~82px silhouette)
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.28)),
        ("Pelvis", "Root", (0, 0, 0.84), (0, 0, 1.06)),
        ("Torso", "Pelvis", (0, 0, 1.06), (0, 0, 1.72)),
        ("Head", "Torso", (0.02, 0, 1.74), (0.04, 0, 2.38)),
        ("Cloak1", "Torso", (-0.14, 0.12, 1.68), (-0.20, 0.15, 1.32)),
        ("Cloak2", "Cloak1", (-0.20, 0.15, 1.32), (-0.26, 0.18, 0.94)),
        ("Cloak3", "Cloak2", (-0.26, 0.18, 0.94), (-0.32, 0.20, 0.56)),
        ("ArmR_Up", "Torso", (0.20, -0.14, 1.60), (0.34, -0.20, 1.24)),
        ("ArmR_Fore", "ArmR_Up", (0.34, -0.20, 1.24), (0.58, -0.24, 1.04)),
        ("Blade", "ArmR_Fore", (0.58, -0.24, 1.04), (1.16, -0.24, 0.80)),
        ("ArmL_Up", "Torso", (-0.16, -0.22, 1.60), (0.06, -0.32, 1.44)),
        ("ArmL_Fore", "ArmL_Up", (0.06, -0.32, 1.44), (0.54, -0.36, 1.36)),
        ("ThighL", "Pelvis", (-0.12, 0.08, 0.86), (-0.14, 0.06, 0.44)),
        ("ShinL", "ThighL", (-0.14, 0.06, 0.44), (-0.15, 0.04, 0.02)),
        ("ThighR", "Pelvis", (0.12, -0.08, 0.86), (0.14, -0.06, 0.44)),
        ("ShinR", "ThighR", (0.14, -0.06, 0.44), (0.16, -0.04, 0.02)),
    ]
    rig = B.make_armature("BossNo39", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Exact Ira Silhouette Mirror: fitted torso, draped terracotta chest scarf, leather belt, glowing brass compass & waterskin!
    B.attach_part(rig, "Torso", "N39_Chest", lambda bm: B.bm_cone(bm, 0.24, 0.28, 0.66, 12, (0, 0, -0.32)), "cloth_indigo", toon_mats, pm)
    B.attach_part(rig, "Torso", "N39_ChestSash", lambda bm: B.bm_pleated_cloak(bm, 0.40, 0.32, 0.42, 0.055, False), "cloth_terra", toon_mats, pm, loc=(0.04, -0.15, -0.24), rot=(0.08, -0.20, 0))
    B.attach_part(rig, "Torso", "N39_ShoulderWrap", lambda bm: B.bm_torus_wrap(bm, 0.26, 0.08, 0.065), "cloth_terra", toon_mats, pm, loc=(-0.01, 0, -0.06), rot=(0.08, 0.14, 0))
    B.attach_part(rig, "Torso", "N39_CrossStrap", lambda bm: B.bm_box(bm, (0.44, 0.40, 0.065), (0, -0.02, -0.32), rot=(0, -0.48, 0), bevel=True), "leather", toon_mats, pm)

    B.attach_part(rig, "Pelvis", "N39_TunicSkirt", lambda bm: B.bm_cone(bm, 0.32, 0.24, 0.34, 12, (0, 0, -0.14)), "cloth_indigo", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "N39_Belt", lambda bm: B.bm_box(bm, (0.46, 0.38, 0.10), (0, 0, -0.01), bevel=True), "leather", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "N39_CompassRim", lambda bm: B.bm_cone(bm, 0.11, 0.11, 0.07, 12), "vael_brass", toon_mats, pm, loc=(0.12, -0.24, 0.04), rot=(1.57, 0, 0))
    B.attach_part(rig, "Pelvis", "N39_CompassCore", lambda bm: B.bm_ellipsoid(bm, (0.065, 0.04, 0.065), 8, 6), "em_sap", toon_mats, pm, loc=(0.12, -0.27, 0.04))
    B.attach_part(rig, "Pelvis", "N39_Waterskin", lambda bm: B.bm_ellipsoid(bm, (0.11, 0.10, 0.16), 10, 6), "leather", toon_mats, pm, loc=(-0.24, 0.08, -0.14), rot=(0, 0.30, 0))

    # 3-Segment Ira Pleated Cloak + Contrasting Dark Crimson Repair Patch + Tattered Hem (soft fabric depth=0.040!)
    B.attach_part(rig, "Cloak1", "N39_Cloak1", lambda bm: B.bm_pleated_cloak(bm, 0.36, 0.38, 0.38, 0.040), "cloth_terra", toon_mats, pm, loc=(0.02, 0.0, 0.18))
    B.attach_part(rig, "Cloak2", "N39_Cloak2", lambda bm: B.bm_pleated_cloak(bm, 0.38, 0.28, 0.40, 0.042), "cloth_terra", toon_mats, pm, loc=(0.02, 0.0, 0.18))
    B.attach_part(rig, "Cloak2", "N39_Patch", lambda bm: B.bm_pleated_cloak(bm, 0.20, 0.16, 0.22, 0.022), "cloth_crimson", toon_mats, pm, loc=(-0.03, -0.04, 0.16))
    B.attach_part(rig, "Cloak3", "N39_Cloak3", lambda bm: B.bm_pleated_cloak(bm, 0.28, 0.08, 0.42, 0.036, True), "cloth_terra", toon_mats, pm, loc=(0.02, 0.0, 0.16))

    # Ira Mirror Multi-Wrap Turban + Veiled Lower Face + Left-Temple Crystal Vein (compact crown shape like Ira Dot 1)
    B.attach_part(rig, "Head", "N39_Face", lambda bm: B.bm_ellipsoid(bm, (0.195, 0.185, 0.215), 12, 8, (0, 0, -0.28)), "skin_warm", toon_mats, pm)
    B.attach_part(rig, "Head", "N39_MaskVeil", lambda bm: B.bm_ellipsoid(bm, (0.20, 0.19, 0.145), 12, 8, (0.0, -0.01, -0.40)), "cloth_indigo", toon_mats, pm)
    B.attach_part(rig, "Head", "N39_TurbanBot", lambda bm: B.bm_torus_wrap(bm, 0.21, 0.072, 0.062), "cloth_indigo", toon_mats, pm, loc=(0, -0.01, -0.17), rot=(0.12, -0.18, 0))
    B.attach_part(rig, "Head", "N39_TurbanMid", lambda bm: B.bm_torus_wrap(bm, 0.21, 0.075, 0.065), "cloth_terra", toon_mats, pm, loc=(-0.02, 0, -0.09), rot=(-0.14, 0.20, 0))
    B.attach_part(rig, "Head", "N39_TurbanTop", lambda bm: B.bm_torus_wrap(bm, 0.16, 0.062, 0.050), "cloth_gold", toon_mats, pm, loc=(-0.03, 0.01, -0.02), rot=(0.12, -0.14, 0))
    B.attach_part(rig, "Head", "N39_CrownCap", lambda bm: B.bm_ellipsoid(bm, (0.20, 0.18, 0.095), 10, 6, (-0.02, 0, -0.02)), "cloth_terra", toon_mats, pm)
    B.attach_part(rig, "Head", "N39_EyeR", lambda bm: B.bm_box(bm, (0.055, 0.04, 0.05)), "em_eye_white", toon_mats, pm, loc=(0.18, -0.11, -0.25))
    B.attach_part(rig, "Head", "N39_CrystFace", lambda bm: B.bm_crystal_shard(bm, 0.060, 0.14), "em_sap", toon_mats, pm, loc=(0.04, -0.18, -0.27), rot=(0.35, 0.25, 0), flat_shade=True)
    B.attach_part(rig, "Head", "N39_ScarfAnchor", lambda bm: B.bm_ellipsoid(bm, (0.065, 0.065, 0.065), 6, 4, (-0.20, 0.02, -0.22)), "cloth_indigo", toon_mats, pm)

    # Separated Ira Legs: Baggier Indigo Thighs, Bandaged Shins & Pointed Desert Boots (with bent stance knees!)
    for side_n in ("L", "R"):
        B.attach_part(rig, f"Thigh{side_n}", f"N39_Thigh{side_n}", lambda bm: B.bm_cone(bm, 0.105, 0.140, 0.44, 10, (0, 0, 0.22)), "cloth_indigo", toon_mats, pm)
        B.attach_part(rig, f"Shin{side_n}", f"N39_Shin{side_n}", lambda bm: B.bm_cone(bm, 0.088, 0.105, 0.38, 10, (0, 0, 0.24)), "bone_ivory", toon_mats, pm)
        B.attach_part(rig, f"Shin{side_n}", f"N39_Boot{side_n}", lambda bm: B.bm_box(bm, (0.23, 0.14, 0.12), (0.04, 0, 0.05), bevel=True), "leather", toon_mats, pm)

    # Right Weapon Arm Lowered Along Hip (Exact Ira Dao Cong Stance!) + Beveled Curved Crystal-Vein Saber
    B.attach_part(rig, "ArmR_Up", "N39_ArmRUp", lambda bm: B.bm_cone(bm, 0.095, 0.11, 0.40, 8, (-0.06, 0.03, 0.18), rot=(0.12, -0.35, 0)), "cloth_terra", toon_mats, pm)
    B.attach_part(rig, "ArmR_Fore", "N39_ArmRFore", lambda bm: B.bm_cone(bm, 0.082, 0.094, 0.34, 8, (-0.12, 0.02, 0.10), rot=(0, 0.88, 0)), "bone_ivory", toon_mats, pm)
    B.attach_part(rig, "Blade", "N39_Guard", lambda bm: B.bm_box(bm, (0.09, 0.12, 0.26), bevel=True), "vael_brass", toon_mats, pm, loc=(-0.56, 0, 0.22), rot=(0, 0.55, 0))
    B.attach_part(rig, "Blade", "N39_Blade", lambda bm: B.bm_bevel_blade(bm, 0.88, 0.06, 0.16, 0.08, curve_z=0.14), "blade_steel", toon_mats, pm, loc=(-0.18, 0, 0.06), rot=(0, 0.42, 0), flat_shade=True)
    B.attach_part(rig, "Blade", "N39_SapVein", lambda bm: B.bm_box(bm, (0.58, 0.045, 0.05)), "em_sap", toon_mats, pm, loc=(-0.22, -0.02, 0.07), rot=(0, 0.42, 0))

    # UNMISTAKABLE TRANSFORMED CRYSTAL LEFT FOREARM (Mirroring Ira's Ch4 Crystal Arm extending proudly forward-chest!)
    B.attach_part(rig, "ArmL_Up", "N39_CrystUpper", lambda bm: B.bm_crystal_shard(bm, 0.13, 0.44), "crystal", toon_mats, pm, loc=(-0.14, 0.04, 0.08), rot=(0.15, 0.92, 0), flat_shade=True)
    B.attach_part(rig, "ArmL_Fore", "N39_CrystMain", lambda bm: B.bm_crystal_shard(bm, 0.16, 0.64), "crystal", toon_mats, pm, loc=(-0.44, 0.02, 0.06), rot=(0.05, 1.32, 0), flat_shade=True)
    B.attach_part(rig, "ArmL_Fore", "N39_CrystSpurTop", lambda bm: B.bm_crystal_shard(bm, 0.10, 0.44), "em_sap", toon_mats, pm, loc=(-0.26, -0.02, 0.12), rot=(0, 0.88, 0), flat_shade=True)
    B.attach_part(rig, "ArmL_Fore", "N39_CrystSpurBot", lambda bm: B.bm_crystal_shard(bm, 0.095, 0.38), "em_sap", toon_mats, pm, loc=(-0.22, -0.02, -0.04), rot=(0, 1.56, 0), flat_shade=True)
    B.attach_part(rig, "ArmL_Fore", "N39_CrystShoulder", lambda bm: B.bm_crystal_shard(bm, 0.11, 0.34), "crystal", toon_mats, pm, loc=(-0.56, 0.08, 0.22), rot=(-0.2, 0.45, 0), flat_shade=True)
    return rig, pm


def pose_no39(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        # Distinct chest breathing heave + subtle head nod + pleated cloak ripple + steady leg stance (4-18% diff, drift <= 2px!)
        B.move_xz(pb["Torso"], 0, p * 0.008)
        B.rot_xz(pb["Torso"], p * 0.005)
        B.rot_xz(pb["Head"], -q * 0.008)
        B.rot_xz(pb["ThighL"], -0.14)
        B.rot_xz(pb["ShinL"], 0.20)
        B.rot_xz(pb["ThighR"], 0.16)
        B.rot_xz(pb["ShinR"], 0.08)
        B.rot_xz(pb["ArmR_Up"], 0.16 + q * 0.010)
        B.rot_xz(pb["ArmR_Fore"], -0.04 + q * 0.008)
        B.rot_xz(pb["ArmL_Up"], p * 0.012)
        B.rot_xz(pb["Cloak1"], 0.06 + p * 0.008)
        B.rot_xz(pb["Cloak2"], -0.04 + q * 0.012)
        B.rot_xz(pb["Cloak3"], 0.05 - p * 0.015)
    elif anim == "attack1_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["Pelvis"], -0.15 * k, -0.08 * k)
        B.rot_xz(pb["Torso"], -0.32 * k)
        B.rot_xz(pb["ArmR_Up"], -1.45 * k)
        B.rot_xz(pb["ArmR_Fore"], -0.45 * k)
        B.rot_xz(pb["Blade"], -0.45 * k)
        B.rot_xz(pb["ThighL"], -0.25 * k)
        B.rot_xz(pb["ShinL"], 0.35 * k)
        B.rot_xz(pb["ThighR"], 0.30 * k)
        B.rot_xz(pb["Cloak1"], 0.25 * k)
        B.rot_xz(pb["Cloak2"], -0.22 * k)
    elif anim == "attack1":
        arc = B.ATK6[f_idx % 6]
        B.move_xz(pb["Pelvis"], 0.44 * arc, -0.08 * abs(arc))
        B.rot_xz(pb["Torso"], 0.48 * arc)
        B.rot_xz(pb["ArmR_Up"], 0.75 * arc)
        B.rot_xz(pb["ArmR_Fore"], -0.35 * arc)
        B.rot_xz(pb["Blade"], -0.85 * arc)
        B.rot_xz(pb["ThighL"], 0.42 * arc)
        B.rot_xz(pb["ShinL"], 0.15)
        B.rot_xz(pb["ThighR"], -0.45 * arc)
        B.rot_xz(pb["Cloak1"], 0.36 * arc)
        B.rot_xz(pb["Cloak2"], -0.28 * arc)
    elif anim == "attack2_windup":
        k = (f_idx + 1) / n_fr
        B.rot_xz(pb["Torso"], -0.18 * k)
        B.rot_xz(pb["ArmL_Up"], -0.52 * k)
        B.rot_xz(pb["ArmL_Fore"], -0.22 * k)
        B.rot_xz(pb["ThighL"], -0.20 * k)
        B.rot_xz(pb["ThighR"], 0.22 * k)
        B.rot_xz(pb["Cloak1"], 0.18 * k)
    elif anim == "attack2":
        s = B.ATK6[f_idx % 6]
        B.move_xz(pb["Pelvis"], 0.26 * s, -0.04 * abs(s))
        B.rot_xz(pb["Torso"], 0.36 * s)
        B.move_xz(pb["ArmL_Up"], 0.20 * s, 0.04 * s)
        B.rot_xz(pb["ArmL_Up"], 0.28 * s)
        B.rot_xz(pb["ArmL_Fore"], -0.18 * s)
        B.rot_xz(pb["ThighL"], 0.38 * s)
        B.rot_xz(pb["ThighR"], -0.38 * s)
        B.rot_xz(pb["Cloak1"], 0.42 * s)
        B.rot_xz(pb["Cloak2"], -0.25 * s)
    elif anim == "hurt":
        B.move_xz(pb["Pelvis"], -0.14 + f_idx * 0.04, -0.03)
        B.rot_xz(pb["Torso"], -0.36 + f_idx * 0.11)
        B.rot_xz(pb["Cloak1"], 0.28)
        B.rot_xz(pb["Cloak2"], -0.22)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Pelvis"], -0.06 * k, -0.46 * k)
        B.rot_xz(pb["Torso"], 0.72 * k)
        B.rot_xz(pb["ThighL"], 0.95 * k)
        B.rot_xz(pb["ShinL"], 0.35 * k)
        B.rot_xz(pb["ThighR"], -1.0 * k)
        B.rot_xz(pb["ShinR"], 0.40 * k)
        B.rot_xz(pb["Cloak1"], 0.18 * k)


# =====================================================================
# 5. BOSS CH5: LÕI RỄ THẦN / WATER-KEEPER CORE (256x256, Ancient Banyan-Coral & Dong Son Sanctuary)
# =====================================================================

def build_rootcore_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.6)),
        ("BaseRoots", "Root", (0, 0, 0.10), (0, 0, 1.40)),
        ("HeartTrunk", "BaseRoots", (0, 0, 1.40), (0, 0, 4.10)),
        ("TendrilL", "HeartTrunk", (-1.45, 0, 2.85), (-2.75, 0, 0.95)),
        ("TendrilR", "HeartTrunk", (1.45, 0, 2.85), (2.75, 0, 0.95)),
        ("LotusBase", "HeartTrunk", (0, 0, 4.20), (0, 0, 5.10)),
    ]
    for k in range(6):
        ang = k * (2.0 * math.pi / 6.0)
        bones.append((f"LPetal{k}", "LotusBase", (0, 0, 4.85), (0.65 * math.cos(ang), 0.65 * math.sin(ang), 5.85)))
    rig = B.make_armature("BossRootCore", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Interlaced Buttress Banyan Roots & Chipped Cham Stone Terrace Base
    def _roots(bm):
        for dx, rb, rt, bend in [
            (-1.95, 0.58, 0.22, -0.22),
            (-1.10, 0.68, 0.34, -0.14),
            (-0.35, 0.62, 0.44, 0.10),
            (0.35, 0.62, 0.44, -0.10),
            (1.10, 0.68, 0.34, 0.14),
            (1.95, 0.58, 0.22, 0.22),
        ]:
            B.bm_gnarled_root(bm, rb, rt, 1.65, 10, 6, bend, 0.35, (dx, 0, -0.55))
        B.bm_box(bm, (4.45, 1.60, 0.50), (0, 0, -1.15), bevel=True)
    B.attach_part(rig, "BaseRoots", "RC_Base", _roots, "coral_bark", toon_mats, pm, flat_shade=False)
    B.attach_part(rig, "BaseRoots", "RC_Cradle", lambda bm: B.bm_gnarled_root(bm, 1.38, 1.52, 1.65, 14, 6, 0.06, 0.25, (0, 0, 0.35)), "coral_bark", toon_mats, pm, flat_shade=False)
    B.attach_part(rig, "BaseRoots", "RC_AltarPlinth", lambda bm: B.bm_box(bm, (2.60, 1.35, 0.38), (0, -0.45, -0.92), bevel=True), "sand_mound", toon_mats, pm)

    # Braided Multi-Stem Woody Rib Cage Around Bioluminescent Water-Keeper Core + Verdigris Dong Son Halo
    for sx, bnd in ((-1.05, 0.20), (-0.65, -0.12), (0.65, 0.12), (1.05, -0.20)):
        B.attach_part(
            rig, "HeartTrunk", f"RC_Stem_{sx:.2f}",
            lambda bm, x=sx, b=bnd: B.bm_gnarled_root(bm, 0.52, 0.44, 3.25, 10, 6, b, 0.35, (x, 0, -1.25)),
            "coral_bark", toon_mats, pm, flat_shade=False,
        )
    # Sap veins running up main roots + stone cornice lintel + oxidized verdigris Dong Son Sanctuary Ring
    B.attach_part(rig, "HeartTrunk", "RC_StoneArch", lambda bm: B.bm_box(bm, (2.45, 0.72, 0.42), (0, -0.42, 0.12), bevel=True), "sand_mound", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "HeartTrunk", "RC_DongSonRing", lambda bm: B.bm_cone(bm, 1.15, 1.05, 0.24, 14), "dongson_verdigris", toon_mats, pm, loc=(0, -0.48, -1.25), rot=(1.57, 0, 0), flat_shade=True)
    B.attach_part(rig, "HeartTrunk", "RC_BrassSunRim", lambda bm: B.bm_cone(bm, 0.88, 0.88, 0.28, 14), "vael_brass", toon_mats, pm, loc=(0, -0.52, -1.25), rot=(1.57, 0, 0))
    B.attach_part(rig, "HeartTrunk", "RC_CoreCrystalCage", lambda bm: B.bm_crystal_shard(bm, 0.70, 2.05, (0, -0.46, -2.15)), "crystal", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "HeartTrunk", "RC_CoreHeart", lambda bm: B.bm_crystal_shard(bm, 0.48, 1.75, (0, -0.56, -2.02)), "em_sap", toon_mats, pm, flat_shade=True)

    # Fluted Root Arms with Coral Spurs & Crystal Spikes
    for tn, sign in (("TendrilL", -1), ("TendrilR", 1)):
        B.attach_part(
            rig, tn, f"RC_{tn}Arm",
            lambda bm, s=sign: B.bm_gnarled_root(bm, 0.44, 0.16, 2.38, 8, 5, 0.18 * s, 1.0),
            "coral_bark", toon_mats, pm, loc=(-0.65 * sign, 0, 0.95), rot=(0, -0.58 * sign, 0), flat_shade=True,
        )
        B.attach_part(
            rig, tn, f"RC_{tn}Vein",
            lambda bm: B.bm_crystal_shard(bm, 0.15, 0.95),
            "crystal", toon_mats, pm, loc=(-0.35 * sign, -0.18, 0.55), rot=(0, -0.58 * sign, 0), flat_shade=True,
        )
        B.attach_part(rig, tn, f"RC_{tn}Thorn", lambda bm: B.bm_crystal_shard(bm, 0.16, 0.56), "crystal", toon_mats, pm, loc=(0, 0, 0.25), rot=(0, 1.1 * sign, 0), flat_shade=True)

    # Gnarled Coral Lotus Calyx & 6 Multi-Faceted Crystal Crown Petals
    B.attach_part(rig, "LotusBase", "RC_CrownCup", lambda bm: B.bm_gnarled_root(bm, 0.92, 1.18, 0.72, 10, 4, 0.08, 1.0, (0, 0, -0.45)), "coral_thorn", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "LotusBase", "RC_CrownCore", lambda bm: B.bm_crystal_shard(bm, 0.45, 1.38, (0, 0, -0.35)), "em_sap", toon_mats, pm, flat_shade=True)
    for k in range(6):
        ang = k * (2.0 * math.pi / 6.0)
        B.attach_part(
            rig, f"LPetal{k}", f"RC_Petal{k}",
            lambda bm: B.bm_crystal_shard(bm, 0.36, 1.48),
            "em_sap" if k % 2 == 0 else "crystal", toon_mats, pm,
            loc=(0, 0, -0.75), rot=(0.35 * math.sin(ang), 0.35 * math.cos(ang), 0), flat_shade=True,
        )
    return rig, pm


def pose_rootcore(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        B.move_xz(pb["HeartTrunk"], 0, p * 0.022)
        B.rot_xz(pb["TendrilL"], q * 0.040)
        B.rot_xz(pb["TendrilR"], -q * 0.040)
        for k in range(6):
            B.rot_xz(pb[f"LPetal{k}"], p * 0.038 * (1 if k < 3 else -1))
    elif anim == "attack1_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["HeartTrunk"], 0, 0.38 * k)
        B.rot_xz(pb["HeartTrunk"], -0.14 * k)
        B.rot_xz(pb["TendrilL"], -0.95 * k)
        B.rot_xz(pb["TendrilR"], 0.95 * k)
        for p_i in range(6):
            B.rot_xz(pb[f"LPetal{p_i}"], 0.65 * k * (1 if p_i < 3 else -1))
    elif anim == "attack1":
        arc = B.ATK6[f_idx % 6]
        B.move_xz(pb["HeartTrunk"], 0, -0.36 * arc)
        B.rot_xz(pb["HeartTrunk"], 0.16 * arc)
        B.rot_xz(pb["TendrilL"], 0.92 * arc)
        B.rot_xz(pb["TendrilR"], -0.92 * arc)
    elif anim == "attack2_windup":
        k = (f_idx + 1) / n_fr
        B.move_xz(pb["HeartTrunk"], 0, -0.32 * k)
        B.rot_xz(pb["HeartTrunk"], -0.18 * k)
        B.rot_xz(pb["TendrilL"], -0.58 * k)
        B.rot_xz(pb["TendrilR"], 0.58 * k)
        B.rot_xz(pb["LotusBase"], 0.42 * k)
        for p_i in range(6):
            B.rot_xz(pb[f"LPetal{p_i}"], 0.80 * k * (1 if p_i < 3 else -1))
    elif anim == "attack2":
        s = B.ATK6[f_idx % 6]
        B.move_xz(pb["HeartTrunk"], 0, 0.34 * s)
        B.rot_xz(pb["HeartTrunk"], 0.22 * s)
        B.rot_xz(pb["TendrilL"], 0.72 * s)
        B.rot_xz(pb["TendrilR"], -0.72 * s)
        B.rot_xz(pb["LotusBase"], -0.25 * s)
        for p_i in range(6):
            B.rot_xz(pb[f"LPetal{p_i}"], 0.95 * (0.35 + 0.65 * s) * (1 if p_i < 3 else -1))
    elif anim == "hurt":
        B.move_xz(pb["HeartTrunk"], -0.18 + f_idx * 0.05, 0.06)
        B.rot_xz(pb["HeartTrunk"], -0.14 + f_idx * 0.04)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["HeartTrunk"], 0, -0.78 * k)
        B.rot_xz(pb["HeartTrunk"], 0.16 * k)
        B.rot_xz(pb["TendrilL"], 0.65 * k)
        B.rot_xz(pb["TendrilR"], -0.65 * k)
        for p_i in range(6):
            B.rot_xz(pb[f"LPetal{p_i}"], -0.62 * k * (1 if p_i < 3 else -1))


def render_all_bosses() -> None:
    B.write_lut_json()
    argv_tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(argv_tail)

    boss_configs = [
        ("zaru", 192, 144, 4.5, 0.05, 2.05, build_zaru_rig, pose_zaru),
        ("boss_ch2_ironjaw", 224, 192, 6.0, 0.0, 2.65, build_ironjaw_rig, pose_ironjaw),
        ("boss_ch3_kael", 128, 128, 4.0, 0.25, 1.80, build_kael_rig, pose_kael),
        ("boss_ch4_no39", 128, 128, 4.0, 0.15, 1.80, build_no39_rig, pose_no39),
        ("boss_ch5_rootcore", 256, 256, 8.4, 0.0, 3.55, build_rootcore_rig, pose_rootcore),
    ]
    for b_name, w, h, oh, cx, cz, build_fn, pose_fn in boss_configs:
        if only and b_name not in only:
            continue
        B.setup_scene(w, h, ortho_height=oh, cam_x=cx, cam_z=cz)
        tm, im = B.build_materials()
        rig, pm = build_fn(tm)
        B.render_batch(rig, pm, tm, im, pose_fn, [
            (f"{b_name}_idle", "idle", 6),
            (f"{b_name}_attack1_windup", "attack1_windup", 4),
            (f"{b_name}_attack1", "attack1", 6),
            (f"{b_name}_attack2_windup", "attack2_windup", 4),
            (f"{b_name}_attack2", "attack2", 6),
            (f"{b_name}_hurt", "hurt", 4),
            (f"{b_name}_death", "death", 6),
        ])

    print("Rendered upgraded Dot 2 Bosses cleanly.")


if __name__ == "__main__":
    render_all_bosses()
