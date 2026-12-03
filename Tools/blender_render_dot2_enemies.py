"""Blender 5.3 High-Detail Pixel-Crafted Rigs & Animations for the 5 SANDBOUND Đợt 2 Enemies.

Matched in density, hue-shifted materials, riveted Vael 1920s gear, gnarled coral-bark roots,
faceted crystals, and articulated multi-part silhouettes to the Dot 1 Vael Soldier & Ira benchmark.
Vael Drone hovers cleanly above empty air without artificial ground stakes!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_dot2_common as B


# =====================================================================
# 1. CHỒI ĐỐT CRAWLER (Ambush Sand Serpent-Sprout, 64x64)
# =====================================================================

def build_choidot_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.25)),
        ("Mound", "Root", (0, 0, 0), (0, 0, 0.16)),
        ("Seg1", "Root", (0.04, 0, 0.12), (0.04, 0, 0.42)),
        ("Seg2", "Seg1", (0.04, 0, 0.42), (-0.09, 0, 0.72)),
        ("Seg3", "Seg2", (-0.09, 0, 0.72), (0.02, 0, 1.00)),
        ("Head", "Seg3", (0.02, 0, 1.00), (0.28, 0, 1.24)),
        ("JawLower", "Head", (0.22, 0, 1.06), (0.45, 0, 1.02)),
    ]
    rig = B.make_armature("ChoidotCrawler", bones)
    pm: dict[bpy.types.Object, str] = {}

    def _mound(bm):
        B.bm_ellipsoid(bm, (0.56, 0.24, 0.13), 14, 8, (0, 0, -0.05))
        # Asymmetric rocky burrowing roots & sand ridges breaking silhouette
        B.bm_gnarled_root(bm, 0.12, 0.04, 0.22, 7, 3, 0.05, 0.8, (-0.36, -0.05, 0.0))
        B.bm_gnarled_root(bm, 0.10, 0.03, 0.18, 7, 3, -0.04, 0.6, (0.34, 0.04, -0.01))
        B.bm_box(bm, (0.22, 0.14, 0.10), (-0.42, 0, 0.0), rot=(0.2, -0.3, 0.1), bevel=True)
    B.attach_part(rig, "Mound", "C_Mound", _mound, "sand_mound", toon_mats, pm)

    # Fluted gnarled root segments + glowing sap veins inside joints + curved thorns
    for idx, (bn, rb, rt, bend, thorn_dir) in enumerate([
        ("Seg1", 0.22, 0.18, -0.06, 1),
        ("Seg2", 0.19, 0.16, 0.07, -1),
        ("Seg3", 0.17, 0.15, -0.05, 1),
    ]):
        B.attach_part(
            rig, bn, f"C_Seg{idx}",
            lambda bm, rb=rb, rt=rt, bnd=bend: B.bm_gnarled_root(bm, rb, rt, 0.34, 9, 4, bnd, 1.1, (0, 0, -0.14)),
            "coral_bark", toon_mats, pm, flat_shade=True,
        )
        # Exposed bioluminescent sap vein collar between root segments
        B.attach_part(
            rig, bn, f"C_JointVein{idx}",
            lambda bm, r=rt * 0.88: B.bm_cone(bm, r, r * 0.92, 0.06, 8, (0, 0, 0.02)),
            "crystal", toon_mats, pm,
        )
        # Paired organic crooked dorsal bark spines
        B.attach_part(
            rig, bn, f"C_SpA{idx}",
            lambda bm: B.bm_cone(bm, 0.065, 0.012, 0.24, 6),
            "coral_thorn", toon_mats, pm,
            loc=(rb * 0.72 * thorn_dir, -0.04, -0.10), rot=(0.2, 1.15 * thorn_dir, 0),
        )
        B.attach_part(
            rig, bn, f"C_SpB{idx}",
            lambda bm: B.bm_cone(bm, 0.05, 0.01, 0.18, 6),
            "coral_thorn", toon_mats, pm,
            loc=(-rb * 0.65 * thorn_dir, 0.06, -0.14), rot=(-0.2, -1.25 * thorn_dir, 0),
        )

    # Fluted coral hood + glowing predator eye + 5-shard faceted crystal flower crown
    B.attach_part(rig, "Head", "C_Hood", lambda bm: B.bm_gnarled_root(bm, 0.20, 0.14, 0.28, 9, 4, 0.04, 0.8, (-0.06, 0, -0.10)), "coral_bark", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Head", "C_InnerMaw", lambda bm: B.bm_ellipsoid(bm, (0.12, 0.10, 0.09), 8, 6, (0.04, 0, -0.12)), "ember_sac", toon_mats, pm)
    B.attach_part(rig, "Head", "C_PredEye", lambda bm: B.bm_box(bm, (0.05, 0.06, 0.045)), "em_fire", toon_mats, pm, loc=(0.06, -0.13, -0.06))
    for k, (ang, h_c, mk) in enumerate([
        (-0.62, 0.26, "crystal"),
        (-0.22, 0.36, "em_sap"),
        (0.14, 0.40, "crystal"),
        (0.46, 0.32, "em_sap"),
        (0.74, 0.22, "crystal"),
    ]):
        B.attach_part(
            rig, "Head", f"C_Petal{k}",
            lambda bm, hc=h_c: B.bm_crystal_shard(bm, 0.072, hc),
            mk, toon_mats, pm,
            loc=(-0.10 + k * 0.032, -0.03 if k % 2 else 0.02, 0.01), rot=(0, ang - 0.12, 0), flat_shade=True,
        )
    # Hinged serrated bone mandibles
    B.attach_part(rig, "Head", "C_JawUp", lambda bm: B.bm_cone(bm, 0.082, 0.014, 0.22, 5), "bone_ivory", toon_mats, pm, loc=(0.05, 0, -0.09), rot=(0, 1.48, 0))
    B.attach_part(rig, "JawLower", "C_JawLo", lambda bm: B.bm_cone(bm, 0.068, 0.012, 0.18, 5), "bone_ivory", toon_mats, pm, loc=(-0.05, 0, 0.0), rot=(0, 1.92, 0))
    return rig, pm


def pose_choidot(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        B.rot_xz(pb["Seg1"], p * 0.005)
        B.rot_xz(pb["Seg2"], q * 0.010)
        B.rot_xz(pb["Seg3"], -p * 0.008)
        B.rot_xz(pb["Head"], q * 0.016)
        B.rot_xz(pb["JawLower"], (1.0 - p) * 0.020 + q * 0.010)
    elif anim == "walk":
        B.move_xz(pb["Seg1"], p * 0.018, abs(q) * 0.015)
        B.rot_xz(pb["Seg1"], p * 0.075)
        B.rot_xz(pb["Seg2"], q * 0.10)
        B.rot_xz(pb["Seg3"], -p * 0.08)
        B.rot_xz(pb["Head"], q * 0.075)
    elif anim == "attack":
        if f_idx < 2:
            k = (f_idx + 1) / 2.0
            B.move_xz(pb["Seg1"], -0.10 * k, -0.04 * k)
            B.rot_xz(pb["Seg1"], -0.32 * k)
            B.rot_xz(pb["Seg2"], -0.40 * k)
            B.rot_xz(pb["Head"], -0.46 * k)
            B.rot_xz(pb["JawLower"], 0.44 * k)
        elif f_idx < 4:
            k = 1.0 if f_idx == 2 else 0.72
            B.move_xz(pb["Seg1"], 0.16 * k, 0.05)
            B.rot_xz(pb["Seg1"], 0.36 * k)
            B.rot_xz(pb["Seg2"], 0.30 * k)
            B.rot_xz(pb["Head"], 0.48 * k)
            B.rot_xz(pb["JawLower"], -0.22 if f_idx == 3 else 0.56)
        else:
            k = (n_fr - f_idx) / 2.0
            B.move_xz(pb["Seg1"], 0.06 * k, 0.0)
            B.rot_xz(pb["Seg2"], 0.20 * k)
            B.rot_xz(pb["Head"], 0.18 * k)
    elif anim == "hurt":
        B.move_xz(pb["Seg1"], -0.10 + f_idx * 0.03, 0.0)
        B.rot_xz(pb["Seg2"], -0.38 + f_idx * 0.11)
        B.rot_xz(pb["Head"], -0.45 + f_idx * 0.14)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Seg1"], -0.05 * k, -0.18 * k)
        B.rot_xz(pb["Seg1"], 0.95 * k)
        B.rot_xz(pb["Seg2"], 0.72 * k)
        B.rot_xz(pb["Head"], 0.60 * k)


# =====================================================================
# 2. FIRE BEETLE (Armored Ember Scarab with Wing-Plates & Jointed Legs, 64x64)
# =====================================================================

def build_fire_beetle_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.20)),
        ("Body", "Root", (0, 0, 0.32), (0.12, 0, 0.44)),
        ("Sac", "Body", (-0.18, 0, 0.44), (-0.42, 0, 0.50)),
        ("Head", "Body", (0.28, 0, 0.34), (0.48, 0, 0.36)),
        ("LegF_L", "Body", (0.20, -0.16, 0.30), (0.34, -0.24, 0.0)),
        ("LegM_L", "Body", (0.0, -0.20, 0.30), (0.04, -0.26, 0.0)),
        ("LegB_L", "Body", (-0.20, -0.16, 0.30), (-0.34, -0.24, 0.0)),
        ("LegF_R", "Body", (0.20, 0.16, 0.30), (0.32, 0.24, 0.0)),
        ("LegM_R", "Body", (0.0, 0.20, 0.30), (0.0, 0.26, 0.0)),
        ("LegB_R", "Body", (-0.20, 0.16, 0.30), (-0.36, 0.24, 0.0)),
    ]
    rig = B.make_armature("FireBeetle", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Segmented chitinous pronotum + split wing elytra over glowing core seam
    B.attach_part(rig, "Body", "FB_Underside", lambda bm: B.bm_ellipsoid(bm, (0.27, 0.21, 0.14), 12, 8, (-0.06, 0, -0.06)), "chitin_dark", toon_mats, pm)
    B.attach_part(rig, "Body", "FB_ElytraPlates", lambda bm: B.bm_box(bm, (0.36, 0.36, 0.15), (-0.04, 0, 0.04), rot=(0, -0.12, 0), bevel=True), "chitin_warm", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Body", "FB_WingSplit", lambda bm: B.bm_box(bm, (0.32, 0.05, 0.06), (-0.04, -0.06, 0.12)), "em_fire", toon_mats, pm)
    B.attach_part(rig, "Body", "FB_Pronotum", lambda bm: B.bm_cone(bm, 0.21, 0.16, 0.22, 8, (0.14, 0, -0.01), rot=(0, 1.4, 0)), "chitin_dark", toon_mats, pm, flat_shade=True)

    # Sleek ember abdomen sac with horizontal dorsal chitin hood (ZERO vertical zebra ribs!)
    B.attach_part(rig, "Sac", "FB_EmberSac", lambda bm: B.bm_ellipsoid(bm, (0.23, 0.18, 0.17), 14, 10, (0.04, 0, 0.02)), "ember_sac", toon_mats, pm, flat_shade=False)
    B.attach_part(rig, "Sac", "FB_SacCap", lambda bm: B.bm_ellipsoid(bm, (0.24, 0.19, 0.10), 12, 8, (0.04, 0, 0.13)), "chitin_dark", toon_mats, pm, flat_shade=False)

    # Clear armored horned head + glowing optic + ivory mandibles facing +X
    B.attach_part(rig, "Head", "FB_Head", lambda bm: B.bm_ellipsoid(bm, (0.145, 0.125, 0.105), 14, 10, (-0.02, 0, -0.02)), "chitin_warm", toon_mats, pm, flat_shade=False)
    B.attach_part(rig, "Head", "FB_Horn", lambda bm: B.bm_cone(bm, 0.052, 0.012, 0.24, 8), "chitin_warm", toon_mats, pm, loc=(0.08, -0.02, 0.03), rot=(0, 1.05, 0))
    B.attach_part(rig, "Head", "FB_MandibleL", lambda bm: B.bm_cone(bm, 0.038, 0.010, 0.15, 6), "bone_ivory", toon_mats, pm, loc=(0.11, -0.08, -0.05), rot=(0, 1.48, 0.20))
    B.attach_part(rig, "Head", "FB_EyeL", lambda bm: B.bm_ellipsoid(bm, (0.036, 0.036, 0.032), 8, 6), "em_fire", toon_mats, pm, loc=(0.04, -0.11, 0.01))

    # 6 articulated two-joint insectoid legs with outward knee bend
    leg_cfg = [
        ("LegF_L", 0.14, -0.10, "chitin_warm"),
        ("LegM_L", 0.04, -0.12, "chitin_dark"),
        ("LegB_L", -0.14, -0.10, "chitin_warm"),
        ("LegF_R", 0.12, 0.10, "chitin_dark"),
        ("LegM_R", 0.0, 0.12, "chitin_dark"),
        ("LegB_R", -0.14, 0.10, "chitin_dark"),
    ]
    for ln, rx, sy, mk in leg_cfg:
        B.attach_part(
            rig, ln, f"FB_{ln}",
            lambda bm, rx=rx, sy=sy: B.bm_segmented_leg(bm, rx, sy, 0.30, 0.046, 0.032),
            mk, toon_mats, pm, loc=(-rx * 0.4, -sy * 0.2, 0.30),
        )
    return rig, pm


def pose_fire_beetle(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        s = 1.0 + 0.07 * (p + 1.0) * 0.5
        pb["Sac"].scale = (s, s, s)
        B.rot_xz(pb["Sac"], p * 0.06)
        B.rot_xz(pb["Head"], q * 0.08)
    elif anim == "walk":
        B.move_xz(pb["Body"], p * 0.025, abs(q) * 0.028)
        B.rot_xz(pb["Body"], p * 0.05)
        for ln, v in [("LegF_L", p), ("LegM_L", -q), ("LegB_L", p), ("LegF_R", -p), ("LegM_R", q), ("LegB_R", -p)]:
            B.rot_xz(pb[ln], v * 0.35)
    elif anim == "attack":
        if f_idx < 3:
            k = (f_idx + 1) / 3.0
            B.move_xz(pb["Body"], -0.06 * k, -0.05 * k)
            B.rot_xz(pb["Body"], -0.22 * k)
            s = 1.0 + 0.45 * k
            pb["Sac"].scale = (s, s, s)
        else:
            k = 1.0 - (f_idx - 3) / 3.0
            B.move_xz(pb["Body"], 0.16 * k, 0.12 * k)
            B.rot_xz(pb["Body"], 0.32 * k)
            pb["Sac"].scale = (1.50, 1.50, 1.50) if f_idx == 3 else (1.18, 1.18, 1.18)
    elif anim == "hurt":
        B.move_xz(pb["Body"], -0.10 + f_idx * 0.03, 0.03)
        B.rot_xz(pb["Body"], -0.35 + f_idx * 0.10)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Body"], 0, 0.10 * math.sin(k * math.pi) - 0.12 * k)
        B.rot_xz(pb["Body"], 2.85 * k)
        pb["Sac"].scale = (0.7, 0.7, 0.7)


# =====================================================================
# 3. CAPTAIN RASKE MINI-BOSS (96x96, Vael Trench Officer at Dot 1 Fidelity)
# =====================================================================

def build_raske_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.4)),
        ("Pelvis", "Root", (0, 0, 0.90), (0, 0, 1.04)),
        ("Torso", "Pelvis", (0, 0, 1.04), (0, 0, 1.56)),
        ("Head", "Torso", (0.02, 0, 1.56), (0.04, 0, 2.00)),
        ("Cape", "Torso", (-0.16, 0, 1.48), (-0.36, 0, 0.65)),
        ("ArmR", "Torso", (0.14, -0.24, 1.44), (0.34, -0.26, 1.04)),
        ("Sword", "ArmR", (0.34, -0.26, 1.04), (1.02, -0.26, 1.24)),
        ("ArmL", "Torso", (-0.06, 0.24, 1.42), (-0.18, 0.26, 1.02)),
        ("LegL", "Pelvis", (-0.12, 0.12, 0.90), (-0.16, 0.12, 0.0)),
        ("LegR", "Pelvis", (0.12, -0.12, 0.90), (0.18, -0.12, 0.0)),
    ]
    rig = B.make_armature("RaskeMiniBoss", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Multi-layered 1920s Vael Officer Greatcoat + Terracotta Desert Scarf + Riveted Steel Cuirass
    B.attach_part(rig, "Torso", "RK_Coat", lambda bm: B.bm_ellipsoid(bm, (0.24, 0.22, 0.30), 12, 8, (0, 0, -0.24)), "vael_khaki", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "RK_Skirt", lambda bm: B.bm_cone(bm, 0.28, 0.24, 0.36, 10, (0, 0, -0.14)), "vael_khaki", toon_mats, pm)
    B.attach_part(rig, "Torso", "RK_ChestPlate", lambda bm: B.bm_box(bm, (0.32, 0.40, 0.28), (0.03, 0, -0.14), bevel=True), "vael_steel", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Torso", "RK_ChestStrap", lambda bm: B.bm_box(bm, (0.36, 0.42, 0.075), (0.01, -0.02, -0.22), rot=(0, -0.45, 0)), "leather", toon_mats, pm)
    B.attach_part(rig, "Torso", "RK_Belt", lambda bm: B.bm_box(bm, (0.38, 0.44, 0.09), (0, 0, -0.44)), "leather", toon_mats, pm)
    B.attach_part(rig, "Torso", "RK_Buckle", lambda bm: B.bm_box(bm, (0.09, 0.10, 0.10), (0.18, -0.16, -0.44)), "vael_brass", toon_mats, pm)
    # Officer Brass Rivets + Layered Pauldrons
    for loc_r in ((0.16, -0.20, -0.06), (-0.08, -0.21, -0.22), (0.16, -0.22, -0.32)):
        B.attach_part(rig, "Torso", f"RK_Rivet{loc_r[0]:.2f}_{loc_r[2]:.2f}", lambda bm: B.bm_ellipsoid(bm, (0.04, 0.04, 0.04), 6, 4), "vael_brass", toon_mats, pm, loc=loc_r)
    B.attach_part(rig, "Torso", "RK_PauldL", lambda bm: B.bm_cone(bm, 0.19, 0.14, 0.14, 8, (-0.12, 0.22, -0.04)), "vael_chrome", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Torso", "RK_PauldR", lambda bm: B.bm_cone(bm, 0.19, 0.14, 0.14, 8, (0.14, -0.22, -0.04)), "vael_chrome", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Torso", "RK_Scarf", lambda bm: B.bm_ellipsoid(bm, (0.24, 0.22, 0.10), 10, 6, (0.02, 0, 0.01)), "cloth_terra", toon_mats, pm)
    # Scabbard across back
    B.attach_part(rig, "Torso", "RK_Scabbard", lambda bm: B.bm_box(bm, (0.10, 0.08, 0.92), (-0.16, 0.12, -0.18), rot=(0, -0.32, 0)), "leather", toon_mats, pm)

    # Tattered Officer Half-Cape
    B.attach_part(rig, "Cape", "RK_CapeMesh", lambda bm: B.bm_box(bm, (0.24, 0.16, 0.88), (0.08, 0.10, 0.40), rot=(0, -0.22, 0), bevel=True), "cloth_terra", toon_mats, pm)

    # Detailed Head: Trench Officer Peaked Cap with Brass Crest + Dual Goggle/Monocle + Respirator Snout
    B.attach_part(rig, "Head", "RK_FaceHood", lambda bm: B.bm_ellipsoid(bm, (0.19, 0.18, 0.20), 12, 8, (0, 0, -0.20)), "vael_face_dark", toon_mats, pm)
    B.attach_part(rig, "Head", "RK_JawSkin", lambda bm: B.bm_ellipsoid(bm, (0.15, 0.14, 0.10), 10, 6, (0.06, 0, -0.28)), "skin_warm", toon_mats, pm)
    B.attach_part(rig, "Head", "RK_CapCrown", lambda bm: B.bm_cone(bm, 0.24, 0.28, 0.16, 12, (-0.02, 0, -0.02)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Head", "RK_CapBand", lambda bm: B.bm_cone(bm, 0.23, 0.23, 0.07, 12, (-0.01, 0, -0.09)), "vael_brass", toon_mats, pm)
    B.attach_part(rig, "Head", "RK_Visor", lambda bm: B.bm_box(bm, (0.22, 0.30, 0.045), (0.14, 0, -0.11)), "leather", toon_mats, pm)
    B.attach_part(rig, "Head", "RK_MonocleRim", lambda bm: B.bm_cone(bm, 0.085, 0.085, 0.06, 10), "vael_brass", toon_mats, pm, loc=(0.15, -0.11, -0.17), rot=(0, 1.57, 0))
    B.attach_part(rig, "Head", "RK_Monocle", lambda bm: B.bm_box(bm, (0.06, 0.06, 0.06)), "em_fire", toon_mats, pm, loc=(0.18, -0.11, -0.17))
    B.attach_part(rig, "Head", "RK_RespSnout", lambda bm: B.bm_cone(bm, 0.10, 0.08, 0.18, 8), "blade_steel", toon_mats, pm, loc=(0.16, -0.06, -0.28), rot=(0, 1.38, 0))
    B.attach_part(rig, "Head", "RK_RespDrum", lambda bm: B.bm_cone(bm, 0.088, 0.085, 0.08, 8), "vael_brass", toon_mats, pm, loc=(0.24, -0.06, -0.30), rot=(0, 1.38, 0))

    # Separated Legs with Puttee Wraps & Heavy Iron-Toed Trench Boots
    for ln in ("LegL", "LegR"):
        B.attach_part(rig, ln, f"RK_{ln}", lambda bm: B.bm_cone(bm, 0.11, 0.14, 0.62, 8, (0, 0, 0.58)), "vael_khaki", toon_mats, pm)
        B.attach_part(rig, ln, f"RK_Boot{ln}", lambda bm: B.bm_cone(bm, 0.12, 0.10, 0.34, 8, (0.02, 0, 0.17)), "vael_steel", toon_mats, pm)
        B.attach_part(rig, ln, f"RK_Toe{ln}", lambda bm: B.bm_box(bm, (0.20, 0.14, 0.10), (0.06, 0, 0.05)), "vael_steel", toon_mats, pm)

    B.attach_part(rig, "ArmR", "RK_ArmR", lambda bm: B.bm_cone(bm, 0.095, 0.12, 0.46, 8), "vael_khaki", toon_mats, pm, loc=(-0.08, 0, 0.18), rot=(0, -0.42, 0))
    B.attach_part(rig, "ArmL", "RK_ArmL", lambda bm: B.bm_cone(bm, 0.095, 0.12, 0.44, 8), "vael_khaki", toon_mats, pm, loc=(0.05, 0, 0.18), rot=(0, 0.25, 0))
    # Serrated Industrial Broad Machete + Brass Guard (beveled dual-slope blade for crisp light/shadow tones!)
    B.attach_part(rig, "Sword", "RK_Grip", lambda bm: B.bm_cone(bm, 0.045, 0.045, 0.20, 6), "leather", toon_mats, pm, loc=(-0.66, 0, -0.20), rot=(0, 1.25, 0))
    B.attach_part(rig, "Sword", "RK_Guard", lambda bm: B.bm_box(bm, (0.08, 0.14, 0.26)), "vael_brass", toon_mats, pm, loc=(-0.56, 0, -0.16), rot=(0, -0.30, 0))
    B.attach_part(rig, "Sword", "RK_Spine", lambda bm: B.bm_box(bm, (0.78, 0.085, 0.065)), "vael_steel", toon_mats, pm, loc=(-0.18, 0, -0.01), rot=(0, -0.30, 0))
    B.attach_part(rig, "Sword", "RK_Blade", lambda bm: B.bm_bevel_blade(bm, 0.84, 0.065, 0.16, 0.14, curve_z=0.04), "blade_steel", toon_mats, pm, loc=(-0.16, 0, -0.09), rot=(0, -0.30, 0))
    return rig, pm


def pose_raske(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        B.rot_xz(pb["Torso"], p * 0.010)
        B.rot_xz(pb["ArmR"], 0.10 + q * 0.018)
        B.rot_xz(pb["Sword"], 0.35 + p * 0.018)
        B.rot_xz(pb["Cape"], 0.08 + q * 0.028)
    elif anim == "walk":
        B.move_xz(pb["Pelvis"], 0, abs(q) * 0.022)
        B.rot_xz(pb["Torso"], 0.06 + q * 0.025)
        B.rot_xz(pb["LegL"], p * 0.25)
        B.rot_xz(pb["LegR"], -p * 0.25)
        B.rot_xz(pb["ArmR"], -p * 0.14)
        B.rot_xz(pb["ArmL"], p * 0.16)
        B.rot_xz(pb["Cape"], 0.14 + q * 0.06)
    elif anim == "attack":
        if f_idx < 2:
            k = (f_idx + 1) / 2.0
            B.move_xz(pb["Pelvis"], -0.12 * k, -0.04 * k)
            B.rot_xz(pb["Torso"], -0.35 * k)
            B.rot_xz(pb["ArmR"], -1.35 * k)
            B.rot_xz(pb["Sword"], -0.75 * k)
            B.rot_xz(pb["LegL"], -0.25 * k)
            B.rot_xz(pb["LegR"], 0.25 * k)
        elif f_idx < 4:
            k = 1.0 if f_idx == 2 else 0.85
            B.move_xz(pb["Pelvis"], 0.22 * k, -0.05)
            B.rot_xz(pb["Torso"], 0.38 * k)
            B.rot_xz(pb["ArmR"], 0.42 * k)
            B.rot_xz(pb["Sword"], 0.18 * k)
            B.rot_xz(pb["LegL"], 0.45)
            B.rot_xz(pb["LegR"], -0.45)
        else:
            k = (n_fr - f_idx) / 2.0
            B.rot_xz(pb["Torso"], 0.18 * k)
            B.rot_xz(pb["ArmR"], 0.28 * k)
            B.rot_xz(pb["Sword"], 0.15 * k)
    elif anim == "hurt":
        B.move_xz(pb["Pelvis"], -0.14 + f_idx * 0.04, 0)
        B.rot_xz(pb["Torso"], -0.40 + f_idx * 0.12)
        B.rot_xz(pb["ArmR"], -0.55 + f_idx * 0.16)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Pelvis"], -0.06 * k, -0.42 * k)
        B.rot_xz(pb["Torso"], 0.55 * k)
        B.rot_xz(pb["LegL"], 0.95 * k)
        B.rot_xz(pb["LegR"], -1.10 * k)
        B.rot_xz(pb["ArmR"], 0.85 * k)
        B.rot_xz(pb["Sword"], 1.15 * k)


# =====================================================================
# 4. VAEL ARCHER (Colonial Sniper Crossbowman matched to Vael Soldier Dot 1, 64x64 + 96x64)
# =====================================================================

def build_vael_archer_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.25)),
        ("Pelvis", "Root", (0, 0, 0.58), (0, 0, 0.68)),
        ("Torso", "Pelvis", (0, 0, 0.68), (0, 0, 1.08)),
        ("Head", "Torso", (0.02, 0, 1.08), (0.04, 0, 1.46)),
        ("ArmR", "Torso", (0.12, -0.16, 0.98), (0.36, -0.15, 0.90)),
        ("Crossbow", "ArmR", (0.36, -0.15, 0.90), (0.72, -0.15, 0.92)),
        ("LegL", "Pelvis", (-0.05, 0.08, 0.58), (-0.06, 0.08, 0.0)),
        ("LegR", "Pelvis", (0.05, -0.08, 0.58), (0.08, -0.08, 0.0)),
    ]
    rig = B.make_armature("VaelArcher", bones)
    pm: dict[bpy.types.Object, str] = {}

    # Matching Dot 1 Vael Soldier craft: layered khaki coat, leather sling, brass rivets, steel shoulder guard
    B.attach_part(rig, "Torso", "VA_Coat", lambda bm: B.bm_ellipsoid(bm, (0.19, 0.17, 0.23), 12, 8, (0, 0, -0.20)), "vael_khaki", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "VA_CoatSkirt", lambda bm: B.bm_ellipsoid(bm, (0.20, 0.17, 0.11), 12, 8, (0, 0, -0.05)), "vael_khaki", toon_mats, pm)
    B.attach_part(rig, "Torso", "VA_SlingStrap", lambda bm: B.bm_box(bm, (0.32, 0.28, 0.055), (0.02, -0.02, -0.16), rot=(0, -0.48, 0)), "leather", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "VA_Belt", lambda bm: B.bm_box(bm, (0.34, 0.28, 0.075), (0, 0, 0.0)), "leather", toon_mats, pm)
    B.attach_part(rig, "Pelvis", "VA_Buckle", lambda bm: B.bm_box(bm, (0.075, 0.06, 0.075), (0.14, -0.14, 0.0)), "vael_brass", toon_mats, pm)
    B.attach_part(rig, "Torso", "VA_PauldronR", lambda bm: B.bm_ellipsoid(bm, (0.14, 0.14, 0.10), 10, 6, (0.14, -0.10, -0.06)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Torso", "VA_Rivet", lambda bm: B.bm_ellipsoid(bm, (0.036, 0.036, 0.036), 6, 4), "vael_brass", toon_mats, pm, loc=(0.17, -0.15, -0.06))
    # Quiver pack with glowing crystal fletching
    B.attach_part(rig, "Torso", "VA_Quiver", lambda bm: B.bm_cone(bm, 0.08, 0.095, 0.36, 8), "leather", toon_mats, pm, loc=(-0.18, 0.08, -0.12), rot=(0, -0.35, 0))
    B.attach_part(rig, "Torso", "VA_QuivTips", lambda bm: B.bm_crystal_shard(bm, 0.05, 0.14), "em_sap", toon_mats, pm, loc=(-0.25, 0.08, 0.04), rot=(0, -0.35, 0))

    # Dot-1 Grade Vael Helmet + Dark Under-Hood + Brass-Rimmed Amber Goggles + Steel/Brass Respirator
    B.attach_part(rig, "Head", "VA_HelmetDome", lambda bm: B.bm_ellipsoid(bm, (0.185, 0.175, 0.15), 12, 8, (0, 0, -0.06)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Head", "VA_HelmetBrim", lambda bm: B.bm_cone(bm, 0.24, 0.22, 0.045, 12, (0.03, -0.02, -0.13)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Head", "VA_FaceHood", lambda bm: B.bm_ellipsoid(bm, (0.145, 0.145, 0.14), 10, 8, (0.01, -0.02, -0.22)), "vael_face_dark", toon_mats, pm)
    B.attach_part(rig, "Head", "VA_GoggleRimL", lambda bm: B.bm_cone(bm, 0.064, 0.064, 0.045, 10), "vael_brass", toon_mats, pm, loc=(0.04, -0.15, -0.17), rot=(1.57, 0, 0))
    B.attach_part(rig, "Head", "VA_GoggleLensL", lambda bm: B.bm_box(bm, (0.052, 0.035, 0.048)), "em_sap", toon_mats, pm, loc=(0.04, -0.18, -0.17))
    B.attach_part(rig, "Head", "VA_GoggleRimR", lambda bm: B.bm_cone(bm, 0.064, 0.064, 0.045, 10), "vael_brass", toon_mats, pm, loc=(0.145, -0.125, -0.17), rot=(1.57, 0, 0))
    B.attach_part(rig, "Head", "VA_GoggleLensR", lambda bm: B.bm_box(bm, (0.052, 0.035, 0.048)), "em_sap", toon_mats, pm, loc=(0.145, -0.155, -0.17))
    B.attach_part(rig, "Head", "VA_RespSnout", lambda bm: B.bm_cone(bm, 0.088, 0.070, 0.15, 8), "blade_steel", toon_mats, pm, loc=(0.14, -0.11, -0.28), rot=(0, 1.36, 0))
    B.attach_part(rig, "Head", "VA_RespFilter", lambda bm: B.bm_cone(bm, 0.078, 0.072, 0.075, 8), "vael_brass", toon_mats, pm, loc=(0.215, -0.11, -0.29), rot=(0, 1.36, 0))

    # Separated Legs with Khaki Thighs + Dark Steel Greaves & Boots
    for ln in ("LegL", "LegR"):
        B.attach_part(rig, ln, f"VA_Thigh{ln}", lambda bm: B.bm_cone(bm, 0.072, 0.088, 0.30, 8, (0, 0, 0.44)), "vael_khaki", toon_mats, pm)
        B.attach_part(rig, ln, f"VA_Shin{ln}", lambda bm: B.bm_cone(bm, 0.066, 0.074, 0.25, 8, (0, 0, 0.18)), "vael_steel", toon_mats, pm)
        B.attach_part(rig, ln, f"VA_Boot{ln}", lambda bm: B.bm_box(bm, (0.17, 0.11, 0.09), (0.03, 0, 0.045)), "vael_steel", toon_mats, pm)

    # Colonial Repeating Sand-Crossbow with brass prod limbs + loaded crystal bolt
    B.attach_part(rig, "ArmR", "VA_Arm", lambda bm: B.bm_cone(bm, 0.072, 0.088, 0.28, 6), "vael_khaki", toon_mats, pm, loc=(-0.12, 0, 0.04), rot=(0, 1.25, 0))
    B.attach_part(rig, "Crossbow", "VA_XBStock", lambda bm: B.bm_box(bm, (0.44, 0.09, 0.10), (-0.14, 0, -0.02)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Crossbow", "VA_XBProd", lambda bm: B.bm_box(bm, (0.06, 0.38, 0.07), (0.02, 0, 0.0)), "vael_brass", toon_mats, pm)
    B.attach_part(rig, "Crossbow", "VA_Bolt", lambda bm: B.bm_crystal_shard(bm, 0.036, 0.22), "em_sap", toon_mats, pm, loc=(0.06, 0, 0.0), rot=(0, 1.57, 0))
    return rig, pm


def pose_vael_archer(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    if anim == "idle":
        B.rot_xz(pb["Torso"], p * 0.009)
        B.rot_xz(pb["ArmR"], p * 0.016)
        B.rot_xz(pb["Head"], q * 0.012)
    elif anim == "walk":
        B.move_xz(pb["Pelvis"], 0, abs(q) * 0.025)
        B.rot_xz(pb["LegL"], p * 0.32)
        B.rot_xz(pb["LegR"], -p * 0.32)
        B.rot_xz(pb["Torso"], 0.08 + q * 0.03)
        B.rot_xz(pb["ArmR"], -p * 0.05)
    elif anim == "attack":
        if f_idx < 2:
            k = (f_idx + 1) / 2.0
            B.move_xz(pb["Pelvis"], -0.06 * k, -0.08 * k)
            B.rot_xz(pb["Torso"], 0.15 * k)
            B.rot_xz(pb["ArmR"], -0.18 * k)
        elif f_idx < 4:
            if f_idx == 2:
                B.move_xz(pb["Pelvis"], -0.18, -0.06)
                B.rot_xz(pb["Torso"], -0.22)
                B.rot_xz(pb["ArmR"], -0.46)
            else:
                B.move_xz(pb["Pelvis"], -0.04, -0.02)
                B.rot_xz(pb["Torso"], 0.10)
                B.rot_xz(pb["ArmR"], -0.08)
        else:
            k = (n_fr - f_idx) / 2.0
            B.move_xz(pb["Pelvis"], -0.06 * k, -0.03 * k)
            B.rot_xz(pb["Torso"], 0.18 * k)
            B.rot_xz(pb["ArmR"], 0.28 * k)
            B.rot_xz(pb["Crossbow"], -0.18 * k)
    elif anim == "hurt":
        B.move_xz(pb["Pelvis"], -0.10 + f_idx * 0.03, 0)
        B.rot_xz(pb["Torso"], -0.38 + f_idx * 0.12)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Root"], -0.12 * k, 0.05 * k)
        B.rot_xz(pb["Root"], 1.48 * k)


# =====================================================================
# 5. VAEL COMPASS-TRACKER DRONE (64x64, True Hovering Art-Deco 1920 Rotorcraft — NO Stake!)
# =====================================================================

def build_vael_drone_rig(toon_mats):
    bones = [
        ("Root", None, (0, 0, 0), (0, 0, 0.25)),
        ("Pod", "Root", (0, 0, 0.85), (0, 0, 1.34)),
        ("RotorL", "Pod", (-0.22, 0.16, 1.46), (-0.22, 0.40, 1.48)),
        ("RotorR", "Pod", (0.22, -0.16, 1.46), (0.22, -0.40, 1.48)),
        ("Eye", "Pod", (0.28, 0, 1.06), (0.38, 0, 1.06)),
        # Pivot seated inside belly bell (z=0.90) so antenna stays solidly joined to hull in ALL frames!
        ("Antenna", "Pod", (-0.06, 0, 0.90), (-0.06, 0, 0.54)),
    ]
    rig = B.make_armature("VaelDrone", bones)
    pm: dict[bpy.types.Object, str] = {}

    # 1920s Art-Deco Riveted Brass-Banded Hovering Gunmetal Bell Hull (ZERO fake ground stake!)
    B.attach_part(rig, "Pod", "VD_HullBody", lambda bm: B.bm_ellipsoid(bm, (0.32, 0.28, 0.28), 14, 10, (0, 0, -0.26)), "vael_steel", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Pod", "VD_BrassCollar", lambda bm: B.bm_cone(bm, 0.35, 0.33, 0.12, 12, (0, 0, -0.26)), "vael_brass", toon_mats, pm, flat_shade=True)
    B.attach_part(rig, "Pod", "VD_TopCowling", lambda bm: B.bm_cone(bm, 0.28, 0.18, 0.14, 10, (0, 0, -0.02)), "vael_chrome", toon_mats, pm)
    B.attach_part(rig, "Pod", "VD_Gearbox", lambda bm: B.bm_box(bm, (0.48, 0.10, 0.10), (0, 0, 0.08), bevel=True), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Pod", "VD_ExhaustL", lambda bm: B.bm_cone(bm, 0.075, 0.055, 0.18, 8), "vael_rust", toon_mats, pm, loc=(-0.28, 0.04, -0.34), rot=(0, -0.5, 0))
    B.attach_part(rig, "Pod", "VD_TailFin", lambda bm: B.bm_box(bm, (0.26, 0.06, 0.26), (-0.30, 0, -0.10), rot=(0, -0.3, 0), bevel=True), "vael_chrome", toon_mats, pm)

    # Hooded Brass Lens Aperture & Glowing Cyan Scanner Eye
    B.attach_part(rig, "Eye", "VD_LensBezel", lambda bm: B.bm_cone(bm, 0.13, 0.12, 0.10, 10), "vael_brass", toon_mats, pm, loc=(-0.06, 0, 0), rot=(0, 1.57, 0))
    B.attach_part(rig, "Eye", "VD_Lens", lambda bm: B.bm_ellipsoid(bm, (0.09, 0.10, 0.10), 10, 8, (-0.02, 0, 0)), "em_sap", toon_mats, pm)

    # Ventral brass tracker claw & steel mount socket embedded directly into lower bell hull (ZERO air gap!)
    B.attach_part(rig, "Antenna", "VD_MountSocket", lambda bm: B.bm_cone(bm, 0.13, 0.085, 0.16, 8, (0, 0, 0.29)), "vael_steel", toon_mats, pm)
    B.attach_part(rig, "Antenna", "VD_ClawCore", lambda bm: B.bm_cone(bm, 0.095, 0.032, 0.24, 6, (0, 0, 0.17)), "vael_brass", toon_mats, pm)
    B.attach_part(rig, "Antenna", "VD_Pin", lambda bm: B.bm_cone(bm, 0.032, 0.010, 0.18, 5, (0, 0, 0.02)), "blade_steel", toon_mats, pm)

    for rn in ("RotorL", "RotorR"):
        B.attach_part(rig, rn, f"VD_{rn}", lambda bm: B.bm_box(bm, (0.48, 0.08, 0.045), (0, 0, 0.02)), "vael_brass", toon_mats, pm)
        B.attach_part(rig, rn, f"VD_{rn}Hub", lambda bm: B.bm_cone(bm, 0.065, 0.045, 0.08, 6), "vael_steel", toon_mats, pm)
    return rig, pm


def pose_vael_drone(rig, anim: str, f_idx: int, n_fr: int) -> None:
    B.reset_rig(rig)
    pb = rig.pose.bones
    p = B.P6[f_idx % 6]
    q = B.Q6[f_idx % 6]
    ph = (f_idx / max(1, n_fr)) * 2.0 * math.pi
    if anim == "idle":
        # Exact integer-pixel hover bob (ortho_height=2.0 on 64px => 1px = 1/32 unit) eliminates sub-pixel sphere seam boil
        bob_px = (0, 1, 1, 0, -1, -1)[f_idx % 6]
        B.move_xz(pb["Pod"], 0, bob_px / 32.0)
        B.rot_xz(pb["Antenna"], (0.0, 0.015, 0.025, 0.0, -0.015, -0.025)[f_idx % 6])
    elif anim == "move":
        B.move_xz(pb["Pod"], p * 0.07, q * 0.06)
        B.rot_xz(pb["Pod"], 0.24 + q * 0.06)
        B.rot_xz(pb["Antenna"], -0.22 + p * 0.06)
        B.rot_xy(pb["RotorL"], ph * 3.5)
        B.rot_xy(pb["RotorR"], -ph * 3.5)
    elif anim == "attack":
        if f_idx < 2:
            k = (f_idx + 1) / 2.0
            B.move_xz(pb["Pod"], -0.10 * k, 0.06 * k)
            B.rot_xz(pb["Pod"], -0.22 * k)
            pb["Eye"].scale = (1.3, 1.3, 1.3)
        elif f_idx < 4:
            B.move_xz(pb["Pod"], 0.18 if f_idx == 2 else 0.08, -0.06)
            B.rot_xz(pb["Pod"], 0.30 if f_idx == 2 else 0.18)
            pb["Eye"].scale = (1.5, 1.5, 1.5)
        else:
            k = (n_fr - f_idx) / 2.0
            B.move_xz(pb["Pod"], -0.06 * (2.0 - k), 0.04 * (2.0 - k))
            B.rot_xz(pb["Pod"], 0.20 * k - 0.10)
    elif anim == "hurt":
        B.move_xz(pb["Pod"], -0.14 + f_idx * 0.04, 0.08)
        B.rot_xz(pb["Pod"], -0.45 + f_idx * 0.14)
    elif anim == "death":
        k = f_idx / max(1, n_fr - 1)
        B.move_xz(pb["Pod"], -0.05 * k, -0.82 * k)
        B.rot_xz(pb["Pod"], 1.35 * k)


def render_all_enemies() -> None:
    B.write_lut_json()
    argv_tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(argv_tail)

    if not only or "choidot" in only:
        B.setup_scene(64, 64, ortho_height=2.0, cam_x=0.05, cam_z=0.90)
        tm, im = B.build_materials()
        rig, pm = build_choidot_rig(tm)
        B.render_batch(rig, pm, tm, im, pose_choidot, [
            ("choidot_crawler_idle", "idle", 6),
            ("choidot_crawler_walk", "walk", 6),
            ("choidot_crawler_attack", "attack", 6),
            ("choidot_crawler_hurt", "hurt", 4),
            ("choidot_crawler_death", "death", 6),
        ])

    if not only or "fire_beetle" in only:
        B.setup_scene(64, 64, ortho_height=2.0, cam_x=0.0, cam_z=0.90)
        tm, im = B.build_materials()
        rig, pm = build_fire_beetle_rig(tm)
        B.render_batch(rig, pm, tm, im, pose_fire_beetle, [
            ("fire_beetle_idle", "idle", 6),
            ("fire_beetle_walk", "walk", 6),
            ("fire_beetle_attack", "attack", 6),
            ("fire_beetle_hurt", "hurt", 4),
            ("fire_beetle_death", "death", 6),
        ])

    if not only or "raske" in only:
        B.setup_scene(96, 96, ortho_height=3.0, cam_x=0.20, cam_z=1.35)
        tm, im = B.build_materials()
        rig, pm = build_raske_rig(tm)
        B.render_batch(rig, pm, tm, im, pose_raske, [
            ("raske_miniboss_idle", "idle", 6),
            ("raske_miniboss_walk", "walk", 6),
            ("raske_miniboss_attack", "attack", 6),
            ("raske_miniboss_hurt", "hurt", 4),
            ("raske_miniboss_death", "death", 6),
        ])

    if not only or "vael_archer" in only:
        B.setup_scene(64, 64, ortho_height=2.0, cam_x=0.14, cam_z=0.90)
        tm, im = B.build_materials()
        rig, pm = build_vael_archer_rig(tm)
        B.render_batch(rig, pm, tm, im, pose_vael_archer, [
            ("vael_archer_idle", "idle", 6),
            ("vael_archer_walk", "walk", 6),
            ("vael_archer_hurt", "hurt", 4),
        ])
        B.setup_scene(96, 64, ortho_height=2.0, cam_x=0.22, cam_z=0.90)
        tm, im = B.build_materials()
        rig, pm = build_vael_archer_rig(tm)
        B.render_batch(rig, pm, tm, im, pose_vael_archer, [
            ("vael_archer_attack", "attack", 6),
            ("vael_archer_death", "death", 6),
        ])

    if not only or "vael_drone" in only:
        B.setup_scene(64, 64, ortho_height=2.0, cam_x=0.05, cam_z=0.90)
        tm, im = B.build_materials()
        rig, pm = build_vael_drone_rig(tm)
        B.render_batch(rig, pm, tm, im, pose_vael_drone, [
            ("vael_drone_idle", "idle", 6),
            ("vael_drone_move", "move", 6),
            ("vael_drone_attack", "attack", 6),
            ("vael_drone_hurt", "hurt", 4),
            ("vael_drone_death", "death", 6),
        ])

    print("Rendered upgraded Dot 2 Enemy sets in Blender 5.3 cleanly.")


if __name__ == "__main__":
    render_all_enemies()
