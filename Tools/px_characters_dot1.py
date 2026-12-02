"""Đợt 1 Character & Enemy 3D-to-Pixel Generator: Ira (all 13+3 anims) & Vael Melee Soldier (all 6 state anims)."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_engine import (
    PixelScene3D,
    cleanup_orphans_and_validate,
    draw_pixel_crescent_smear,
    px_set,
    shift_to_bottom_center,
)
from px_palette import PALETTE_RGB


def save_sheet(frames: list[Image.Image], out_png: Path, meta: dict) -> None:
    fw, fh = frames[0].size
    sheet = Image.new("RGBA", (fw * len(frames), fh), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.paste(fr, (i * fw, 0), fr)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    out_png.with_suffix(".json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# IRA (#41) 64x64 VOLUMETRIC PIXEL RIG + PIXEL MATERIAL POLISH
# ---------------------------------------------------------------------------

def render_ira_frame(pose: str, f_idx: int, n_frames: int, weapon: str = "curved", crystal_arm: bool = False) -> Image.Image:
    sc = PixelScene3D(64, 64)
    phase = (f_idx / max(1, n_frames)) * 2.0 * math.pi
    lag_phase = ((f_idx - 1) / max(1, n_frames)) * 2.0 * math.pi

    cx = 31.5
    feet_y = 61.0
    lean_deg = 0.0
    bob_y = 0.0
    wind_dx = 0.0
    l_foot = (-3.8, 0.0)
    r_foot = (3.8, 0.0)
    grounded = True
    smear_spec = None
    weapon_pts = None
    hit_flash = False
    dust_pts: list[tuple[int, int, str]] = []
    crossbow_bolt = None

    if pose == "idle":
        # Subtle breathing cycle + flowing scarf phase lag + compass shimmer
        bob_y = -0.8 if (f_idx % 6) in (1, 2, 3) else 0.0
        wind_dx = -1.6 + math.sin(phase) * 1.4
        l_foot = (-3.6, 0.0)
        r_foot = (3.6, 0.0)
    elif pose == "run":
        bob_y = -abs(math.sin(phase * 2.0)) * 3.0
        lean_deg = 14.0
        cx = 32.5
        wind_dx = -6.5 + math.sin(lag_phase) * 1.6
        stride = math.sin(phase) * 8.5
        lift_l = max(0.0, math.cos(phase)) * 3.8
        lift_r = max(0.0, -math.cos(phase)) * 3.8
        l_foot = (-stride, -lift_l)
        r_foot = (stride, -lift_r)
        if f_idx in (0, 4):
            dust_pts = [(22, 62, "sand_amber"), (23, 62, "sand_gold"), (22, 61, "sand_gold"), (21, 62, "sand_copper")]
    elif pose == "jump":
        grounded = False
        if f_idx == 0:
            bob_y = 3.5
            lean_deg = 6.0
            wind_dx = -1.5
            l_foot, r_foot = (-3.2, -1.0), (4.2, -1.0)
            dust_pts = [(24, 62, "sand_gold"), (25, 62, "sand_amber"), (37, 62, "sand_gold"), (38, 62, "sand_amber")]
        else:
            bob_y = -6.0 - f_idx * 1.4
            lean_deg = -4.0 if f_idx < 3 else 2.0
            wind_dx = -2.2
            l_foot = (-4.5, -5.0 - f_idx)
            r_foot = (4.5, -8.5 - f_idx)
    elif pose == "fall":
        grounded = False
        bob_y = -4.0 + f_idx * 1.2
        lean_deg = -7.0
        wind_dx = -3.8 - math.sin(phase) * 1.2
        l_foot = (-5.0, -3.5)
        r_foot = (4.0, -6.5)
    elif pose == "wallslide":
        grounded = False
        cx = 34.5
        bob_y = -3.0 + (f_idx % 4) * 0.6
        lean_deg = -6.0
        wind_dx = -4.5
        l_foot = (3.0, -5.0)
        r_foot = (6.0, -1.0)
        py_w = 55 - f_idx * 3
        dust_pts = [(43, py_w, "sand_gold"), (44, py_w, "sand_amber"), (43, py_w - 1, "sand_gold")]
    elif pose == "hurt":
        lean_deg = -20.0 + f_idx * 4.5
        cx = 29.0 + f_idx * 0.7
        bob_y = -1.5 + f_idx * 0.5
        wind_dx = 4.5 - f_idx * 1.8
        hit_flash = f_idx in (0, 1)
        l_foot, r_foot = (-5.5, 0.0), (3.5, -1.5 if f_idx < 2 else 0.0)
    elif pose == "roll":
        if f_idx == 0:
            # Squash anticipation before ball roll
            bob_y = 7.5
            lean_deg = 24.0
            wind_dx = -4.5
            l_foot, r_foot = (-4.5, 0.0), (4.5, -1.0)
            dust_pts = [(24, 62, "sand_amber"), (22, 61, "sand_gold")]
        elif f_idx in (1, 2, 3, 4):
            # True tucked rolling sphere + spinning cloth swirl & compass crescent arc
            ang = (f_idx - 1) * 90.0
            rx_c, ry_c = 32.0 + (f_idx - 2) * 1.0, 49.5
            sc.add_ellipsoid((rx_c, ry_c, 8.0), (9.5, 8.8, 8.5), "desert_cloak", 1, rot_deg=ang, folds=1.6, fold_freq=4.0, fold_phase=ang * 0.05)
            sc.add_ellipsoid((rx_c + math.cos(math.radians(ang)) * 3.5, ry_c + math.sin(math.radians(ang)) * 3.5, 13.0), (5.5, 4.8, 4.5), "headwrap_sand", 2, rot_deg=ang)
            sc.add_ellipsoid((rx_c - math.cos(math.radians(ang)) * 4.0, ry_c - math.sin(math.radians(ang)) * 4.0, 14.0), (4.0, 3.2, 3.0), "cham_indigo", 3)
            img = cleanup_orphans_and_validate(sc.bake("sel_out"))
            arr = np.array(img, dtype=np.uint8)
            draw_pixel_crescent_smear(arr, rx_c, ry_c, 12.5, 11.5, ang - 75, ang + 110, 3.2, ["sand_amber", "sand_gold", "sand_cream"])
            # Trailing sap compass spark arc
            sx_c = int(round(rx_c + math.cos(math.radians(ang + 40)) * 8.0))
            sy_c = int(round(ry_c + math.sin(math.radians(ang + 40)) * 8.0))
            px_set(arr, sx_c, sy_c, "sap_core")
            px_set(arr, sx_c - 1, sy_c, "sap_neon")
            px_set(arr, 17 + f_idx, 62, "sand_gold")
            px_set(arr, 15 + f_idx, 61, "sand_amber")
            return shift_to_bottom_center(cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA")), 63)
        else:
            # Frame 5: quick landing spring uncoil
            bob_y = 3.0
            lean_deg = 10.0
            wind_dx = -5.5
            l_foot, r_foot = (-4.5, 0.0), (5.5, 0.0)
    elif pose == "death":
        if f_idx >= 5:
            # Progressive collapse -> scarf drape -> motionless sand mound + dimming compass
            drop = f_idx - 5
            cy_d = 54.0 + drop * 2.2
            tilt_h = 8.0 + drop * 10.0
            sc.add_ellipsoid((26.0 - drop * 1.0, cy_d + 1.0, 6.0), (10.5 + drop * 1.2, 5.8 - drop * 0.8, 6.0), "desert_cloak", 1, rot_deg=-10.0 + drop * 4.0, folds=1.4)
            sc.add_ellipsoid((36.0 + drop * 1.0, cy_d - 1.5 + drop * 2.2, 8.0), (6.5, 5.2 - drop * 0.4, 5.5), "headwrap_sand", 2, rot_deg=tilt_h)
            sc.add_ellipsoid((16.5 - drop, cy_d + 2.5, 7.0), (4.8 + drop * 0.5, 2.4, 3.0), "cham_indigo", 3)
            img = shift_to_bottom_center(cleanup_orphans_and_validate(sc.bake("sel_out")), 63)
            arr = np.array(img, dtype=np.uint8)
            # Compass slipping further & dimming from neon -> jade -> abyss
            cx_c = 44 + drop
            comp_c = "sap_neon" if f_idx == 5 else ("sap_jade" if f_idx == 6 else "sap_abyss")
            px_set(arr, cx_c, 61, "vael_brass")
            px_set(arr, cx_c + 1, 61, comp_c)
            px_set(arr, cx_c, 62, "sand_deep")
            px_set(arr, cx_c + 1, 62, "sand_deep")
            if f_idx in (5, 6):
                px_set(arr, 14, 62, "sand_amber")
                px_set(arr, 15, 62, "sand_gold")
            return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
        else:
            bob_y = f_idx * 4.5
            lean_deg = -14.0 + f_idx * 10.5
            wind_dx = -1.5 + f_idx * 1.4
            l_foot = (-4.5, 0.0)
            r_foot = (4.5, -1.0 if f_idx < 3 else 0.0)
    elif pose in ("attack1", "attack2", "attack3"):
        is_wb = weapon == "windblade"
        reach = 26.0 if is_wb else 22.0
        smear_pal = (
            ["sap_verdigris", "sap_jade", "sap_neon", "sap_core"]
            if is_wb
            else (
                ["fire_blood", "fire_orange", "fire_yellow", "sand_cream"]
                if pose == "attack3"
                else ["sand_ochre", "sand_amber", "sand_gold", "sand_cream"]
            )
        )
        if f_idx in (0, 1):
            # Anticipation recoil coil
            cx = 29.0 - f_idx * 1.2
            lean_deg = -16.0 - f_idx * 4.0
            bob_y = 2.0 + f_idx * 1.0 if pose != "attack3" else (-3.0 - f_idx * 1.5)
            wind_dx = 2.5
            l_foot, r_foot = (-5.0, 0.0), (3.5, 0.0)
            weapon_pts = [(cx - 5, 39 + bob_y, 3, 1.3), (cx - 14 - f_idx * 2, 28 + bob_y, 2, 1.0)]
        elif f_idx in (2, 3):
            # Active forward lunge + full Dead Cells smear arc!
            cx = 34.5 + (f_idx - 2) * 1.5
            lean_deg = 22.0
            bob_y = 1.5 if pose != "attack3" else 3.5
            wind_dx = -8.0
            l_foot, r_foot = (-7.5, 0.0), (8.0, 0.0)
            dust_pts = [(21, 62, "sand_amber"), (22, 62, "sand_gold"), (22, 61, "sand_gold"), (43, 62, "sand_gold"), (44, 62, "sand_amber")]
            if pose == "attack1":
                a0, a1 = (-52, 36) if f_idx == 2 else (-20, 48)
                smear_spec = (cx + 1, 41.0, min(21.0, reach), 15.0, a0, a1, 5.5 if f_idx == 2 else 3.2, smear_pal)
                weapon_pts = [(cx + 4, 41, 14, 1.3), (cx + min(22.0, reach), 41 + (f_idx - 2) * 3, 14, 0.8)]
            elif pose == "attack2":
                a0, a1 = (45, -62) if f_idx == 2 else (15, -75)
                smear_spec = (cx + 1, 39.0, min(21.0, reach), 17.5, a0, a1, 5.8 if f_idx == 2 else 3.2, smear_pal)
                weapon_pts = [(cx + 4, 38, 14, 1.3), (cx + min(20.0, reach - 2), 25, 14, 0.8)]
            else:
                a0, a1 = (-88, 38) if f_idx == 2 else (-40, 42)
                smear_spec = (cx + 1, 41.0, min(22.0, reach + 1.0), 19.5, a0, a1, 6.8 if f_idx == 2 else 3.6, smear_pal)
                weapon_pts = [(cx + 4, 44, 14, 1.5), (cx + min(23.0, reach + 1.0), 52, 14, 0.9)]
        else:
            # Follow-through recovery
            cx = 33.5 - (f_idx - 4) * 1.2
            lean_deg = 12.0 - (f_idx - 4) * 5.0
            bob_y = 1.0 - (f_idx - 4) * 0.5
            wind_dx = -4.5 + (f_idx - 4) * 1.5
            l_foot, r_foot = (-5.5, 0.0), (5.5, 0.0)
            weapon_pts = [(cx + 5, 44 + bob_y, 14, 1.2), (cx + 16, 48 + bob_y, 13, 0.8)]
    elif pose == "shoot":
        if f_idx in (0, 1):
            lean_deg = 6.0
            cx = 31.0
            wind_dx = -2.0
        elif f_idx in (2, 3):
            # Crossbow recoil!
            lean_deg = -10.0 if f_idx == 2 else -4.0
            cx = 29.5 if f_idx == 2 else 30.5
            wind_dx = 3.0 if f_idx == 2 else -2.0
            crossbow_bolt = (cx + 18, int(39 + bob_y), f_idx == 2)
        else:
            lean_deg = 2.0
            wind_dx = -3.0

    # --- Compute torso, hip, shoulder, and head 3D joint positions ---
    rad = math.radians(lean_deg)
    sin_l, cos_l = math.sin(rad), math.cos(rad)
    hip_y = feet_y - 17.5 + bob_y
    sh_x = cx + sin_l * 13.0
    sh_y = hip_y - cos_l * 13.0
    hd_x = sh_x + sin_l * 8.5
    hd_y = sh_y - cos_l * 9.0

    # 1. Flowing draped scarf ribbons (gracefully hanging down in idle, snapping behind during movement/wind)
    wave_s = math.sin(lag_phase) * 2.2
    hang_drop = 10.5 if abs(wind_dx) < 3.0 else 5.5
    sc.add_spline_capsule(
        [
            (sh_x - 3.0, sh_y + 1.5, 4.0, 2.3),
            (sh_x - 6.8 + wind_dx * 0.45, sh_y + hang_drop * 0.55 + wave_s * 0.4, 2.0, 1.8),
            (sh_x - 9.5 + wind_dx * 0.85, sh_y + hang_drop + wave_s * 0.7, 1.0, 1.1),
        ],
        "cham_indigo",
        part_id=10,
    )
    sc.add_spline_capsule(
        [
            (sh_x - 2.0, sh_y + 2.5, 4.8, 2.0),
            (sh_x - 5.2 + wind_dx * 0.4, sh_y + hang_drop * 0.75 - wave_s * 0.35, 3.0, 1.6),
            (sh_x - 7.8 + wind_dx * 0.75, sh_y + hang_drop + 2.5 - wave_s * 0.6, 2.0, 0.9),
        ],
        "patch_red",
        part_id=11,
    )

    # 2. Slung Sand Crossbow / Leather Waterskin at back hip
    if pose != "shoot":
        sc.add_ellipsoid((cx - 6.8 + sin_l * 4.0, hip_y - 1.5, 4.0), (2.8, 4.2, 2.8), "leather_pouch", part_id=12, rot_deg=lean_deg - 16.0)
        sc.add_spline_capsule(
            [(sh_x - 5.5, sh_y - 2.0, 1.5, 1.3), (cx - 8.0, sh_y + 7.0, 1.0, 1.1)],
            "vael_brass",
            part_id=13,
        )

    # 3. Articulated legs & wrapped desert boots
    for (fx_o, fy_o), pid, z_leg in [(l_foot, 14, 5.5), (r_foot, 15, 7.2)]:
        kx = cx + fx_o * 0.55
        ky = (hip_y + feet_y + fy_o) * 0.5
        sc.add_spline_capsule(
            [
                (cx + fx_o * 0.25, hip_y + 1.0, z_leg, 2.4),
                (kx, ky, z_leg + 0.5, 2.1),
                (cx + fx_o, feet_y + fy_o - 2.5, z_leg, 2.2),
            ],
            "cham_indigo",
            part_id=pid,
        )
        sc.add_ellipsoid((cx + fx_o + 0.8, feet_y + fy_o - 1.5, z_leg + 0.5), (2.9, 2.1, 2.2), "leather_pouch", part_id=pid + 20)

    # 4. Fluted 3D Patched Desert Cloak + Indigo Tunic Hem peaking underneath
    sc.add_draped_cloak(
        top_c=(cx, hip_y + 2.0, 7.5),
        bot_c=(cx - sin_l * 1.5, feet_y - 6.5, 7.5),
        rx_top=6.2,
        rx_bot=9.2,
        rz_scale=0.65,
        mat="cham_indigo",
        part_id=16,
        folds=1.1,
        fold_freq=3.5,
        fold_phase=phase * 0.6,
        hem_notches=(-0.55, 0.35),
        wind_dx=wind_dx * 0.55,
    )
    sc.add_draped_cloak(
        top_c=(sh_x, sh_y - 1.0, 9.2),
        bot_c=(cx + sin_l * 1.0, feet_y - 9.5, 9.5),
        rx_top=5.6,
        rx_bot=10.6,
        rz_scale=0.72,
        mat="desert_cloak",
        part_id=17,
        folds=1.9,
        fold_freq=4.5,
        fold_phase=lag_phase * 0.8,
        hem_notches=(-0.65, -0.1, 0.55),
        wind_dx=wind_dx * 0.72,
    )
    # Sewn patched red square on lower right hem of cloak
    sc.add_box((cx - 4.2 + wind_dx * 0.2, feet_y - 14.5, 16.5), (2.4, 2.3, 1.5), "patch_red", part_id=18, rot_deg=lean_deg - 10.0)

    # 5. Crossbody leather strap + 41-notch glowing Đông Sơn Brass Compass on chest
    sc.add_spline_capsule(
        [(sh_x - 3.5, sh_y + 1.0, 15.8, 1.0), (cx + 3.2, hip_y + 1.5, 17.5, 1.1)],
        "leather_pouch",
        part_id=19,
    )
    comp_x, comp_y = cx + 3.4, hip_y + 1.2
    sc.add_ellipsoid((comp_x, comp_y, 18.8), (3.1, 3.1, 2.0), "vael_brass", part_id=20)
    sc.add_ellipsoid((comp_x, comp_y, 20.6), (1.7, 1.7, 1.2), "crystal_sap", part_id=21, emissive=True, bias=(0.35 if f_idx % 3 == 0 else 0.1))

    # 6. Multi-layered Wrapped Desert Headscarf + Shaded Brow Void (chibi 2.5-head proportion)
    sc.add_ellipsoid((hd_x, hd_y + 1.0, 10.5), (7.6, 7.4, 7.6), "headwrap_sand", part_id=22, rot_deg=lean_deg)
    # Top layered turban wrap crown + indigo SE-Asian headband twist
    sc.add_ellipsoid((hd_x - 2.4, hd_y - 4.2, 11.2), (7.4, 4.4, 6.8), "headwrap_sand", part_id=23, rot_deg=lean_deg - 18.0, folds=1.0, fold_freq=3.0)
    sc.add_ellipsoid((hd_x + 0.5, hd_y - 1.2, 13.8), (6.8, 2.4, 5.8), "cham_indigo", part_id=24, rot_deg=lean_deg + 8.0)
    # Recessed lower neck cowl wrap + face shadow void facing right
    sc.add_ellipsoid((hd_x + 0.2, hd_y + 5.8, 14.5), (6.5, 3.0, 5.2), "desert_cloak", part_id=25, rot_deg=lean_deg)
    sc.add_ellipsoid((hd_x + 2.8, hd_y + 1.4, 17.0), (3.8, 3.5, 3.2), "skin_shadow", part_id=26, rim=False, bias=-0.35)

    # 7. Forward Left Arm: Shoulder sleeve gripping wrist bandage across hip/blade + crimson scar (or Ch4 Crystal Arm)
    arm_x, arm_y = sh_x + 2.2, sh_y + 4.8
    if crystal_arm:
        c_shift = 0.25 if (f_idx % 2 == 0) else 0.0
        sc.add_spline_capsule(
            [(sh_x + 0.5, sh_y + 2.0, 16.0, 2.1), (arm_x + 1.5, arm_y + 2.0, 17.5, 1.8)],
            "bandage",
            part_id=27,
        )
        sc.add_spline_capsule(
            [(arm_x + 1.5, arm_y + 1.5, 18.0, 2.1), (arm_x + 5.5, arm_y + 4.8, 18.8, 1.4)],
            "crystal_sap",
            part_id=28,
            emissive=True,
            bias=c_shift,
        )
        sc.add_box((arm_x + 5.6, arm_y + 3.0, 19.0), (1.3, 2.4, 1.3), "crystal_sap", part_id=29, rot_deg=28.0, emissive=True, bias=0.45)
    elif pose == "shoot":
        sc.add_box((cx + 9.0, sh_y + 4.5, 18.5), (4.8, 1.6, 1.6), "vael_brass", part_id=28)
        sc.add_box((cx + 12.8, sh_y + 4.5, 19.0), (1.6, 4.6, 1.6), "leather_pouch", part_id=29)
    else:
        elbow_x = arm_x + (-3.0 if pose in ("attack1", "attack2", "attack3") and f_idx < 2 else (4.0 if pose in ("attack1", "attack2", "attack3") and f_idx in (2, 3) else 1.5))
        elbow_y = arm_y + (-1.0 if pose in ("attack1", "attack2", "attack3") and f_idx < 2 else 3.0)
        sc.add_spline_capsule([(sh_x + 0.5, sh_y + 2.0, 15.8, 2.1), (elbow_x, elbow_y, 17.0, 1.9)], "desert_cloak", part_id=265)
        sc.add_spline_capsule([(elbow_x, elbow_y, 17.2, 1.7), (elbow_x + 2.2, elbow_y + 2.8, 17.8, 1.6)], "bandage", part_id=27)

    # 8. Active Melee Weapon Blade (during attack / windup)
    if weapon_pts is not None:
        wmat = "crystal_sap" if weapon == "windblade" else "blade_steel"
        sc.add_spline_capsule(weapon_pts, wmat, part_id=30, emissive=(weapon == "windblade"), bias=0.35)

    img = sc.bake("sel_out")
    img = cleanup_orphans_and_validate(img)
    arr = np.array(img, dtype=np.uint8)

    # --- HAND-CRAFTED PIXEL ART POLISH LAYER (64x64 native pixels) ---
    # A. Expressive Dead-Cells white/cream eyes inside dark shadow aperture
    ex_base = int(round(hd_x + 2.8))
    ey_base = int(round(hd_y + 1.0))
    if pose != "death" or f_idx < 3:
        eye_c = "fire_orange" if hit_flash else "sand_cream"
        px_set(arr, ex_base - 1, ey_base, eye_c)
        px_set(arr, ex_base, ey_base, eye_c)
        px_set(arr, ex_base + 2, ey_base, eye_c)
        px_set(arr, ex_base + 3, ey_base - 1 if pose in ("attack1", "attack2", "attack3") else ey_base, eye_c)

    # B. Wrist crimson stitch scar (2px signature pixel motif!)
    if not crystal_arm and pose not in ("roll", "shoot") and (pose != "death" or f_idx < 4):
        sx_r = int(round(arm_x + 2.2))
        sy_r = int(round(arm_y + 4.2))
        px_set(arr, sx_r, sy_r, "fire_blood")
        px_set(arr, sx_r + 1, sy_r + 1, "fire_blood")

    # C. Patch stitching accent pixels
    px_set(arr, int(round(cx - 5.5 + wind_dx * 0.2)), int(round(feet_y - 16.0)), "sand_gold")
    px_set(arr, int(round(cx - 3.0 + wind_dx * 0.2)), int(round(feet_y - 13.0)), "sand_gold")

    # D. Compass glimmer / hit-flash accents / crossbow bolt
    if hit_flash:
        for hx_s, hy_s in [(-3, -6), (5, -2), (-2, 5), (6, 4)]:
            px_set(arr, int(round(cx + hx_s)), int(round(sh_y + hy_s)), "sand_cream" if f_idx == 0 else "fire_yellow")
    if crossbow_bolt is not None:
        bx_t, by_t, flash = crossbow_bolt
        for bdx in range(0, 12):
            px_set(arr, int(bx_t + bdx), by_t, "sap_core" if bdx > 7 else "sap_neon")
        if flash:
            for fx_t, fy_t in [(0, -2), (1, -1), (0, 2), (1, 1)]:
                px_set(arr, int(bx_t - 2 + fx_t), by_t + fy_t, "fire_yellow")

    # E. Crescent Melee Smear Arc (drawn cleanly over canvas)
    if smear_spec is not None:
        draw_pixel_crescent_smear(arr, *smear_spec)

    # F. Subtle Dust Kick Motes (bright dust clusters)
    for dx_d, dy_d, dc_d in dust_pts:
        px_set(arr, dx_d, dy_d, dc_d)

    out_img = cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    if grounded:
        out_img = shift_to_bottom_center(out_img, target_foot_y=63)
    return out_img


# ---------------------------------------------------------------------------
# VAEL MELEE SOLDIER 64x64 VOLUMETRIC PIXEL RIG + ELECTRIC HALBERD-SPEAR
# ---------------------------------------------------------------------------

def render_vael_soldier_frame(pose: str, f_idx: int, n_frames: int) -> Image.Image:
    sc = PixelScene3D(64, 64)
    phase = (f_idx / max(1, n_frames)) * 2.0 * math.pi

    cx = 31.0
    feet_y = 61.0
    lean_deg = 0.0
    bob_y = 0.0
    l_foot = (-4.5, 0.0)
    r_foot = (4.5, 0.0)
    spear_angle_deg = -58.0
    spear_shift = (0.0, 0.0)
    charge_level = 0.25
    smear_thrust = False
    hit_sparks = False
    dust_pts: list[tuple[int, int, str]] = []

    if pose == "idle":
        bob_y = -0.8 if (f_idx % 6) in (1, 2, 3) else 0.0
        spear_angle_deg = -62.0 + math.sin(phase) * 3.0
        charge_level = 0.3 + 0.3 * math.sin(phase)
    elif pose == "walk":
        bob_y = -abs(math.sin(phase * 2.0)) * 2.2
        lean_deg = 7.0
        stride = math.sin(phase) * 7.5
        l_foot = (-stride, -max(0.0, math.cos(phase)) * 2.5)
        r_foot = (stride, -max(0.0, -math.cos(phase)) * 2.5)
        spear_angle_deg = -44.0 + math.sin(phase) * 6.0
        if f_idx in (0, 4):
            dust_pts = [(24, 62, "sand_amber"), (22, 61, "ceramic_shadow")]
    elif pose == "windup":
        # Heavy 0.42s telegraph: leans back, pulls electric halberd behind waist, crystal coil charges BRIGHT
        lean_deg = -14.0 - min(f_idx, 3) * 2.0
        cx = 28.5
        bob_y = 1.5
        l_foot, r_foot = (-5.5, 0.0), (5.5, 0.0)
        spear_angle_deg = -145.0
        spear_shift = (-5.0 - min(f_idx, 3), 1.5)
        charge_level = 0.45 + 0.55 * (f_idx / max(1, n_frames - 1))
    elif pose == "attack":
        if f_idx in (0, 1):
            # Fierce forward electric lance thrust keeping spear tip comfortably inside x < 62!
            cx = 31.5 + f_idx
            lean_deg = 16.0
            bob_y = 1.0
            l_foot, r_foot = (-7.5, 0.0), (7.5, 0.0)
            spear_angle_deg = -2.0
            spear_shift = (6.0 + f_idx, -1.0)
            charge_level = 1.0
            smear_thrust = True
            dust_pts = [(20, 62, "sand_gold"), (21, 62, "sand_amber"), (21, 61, "sand_gold")]
        elif f_idx in (2, 3):
            cx = 32.5 - (f_idx - 2) * 1.0
            lean_deg = 10.0 - (f_idx - 2) * 3.0
            spear_angle_deg = -12.0 - (f_idx - 2) * 8.0
            spear_shift = (4.0 - (f_idx - 2) * 1.5, 0.0)
            charge_level = 0.6
        else:
            cx = 31.0
            lean_deg = 3.0
            spear_angle_deg = -36.0 - (f_idx - 4) * 10.0
            charge_level = 0.35
    elif pose == "stagger":
        lean_deg = -20.0 + f_idx * 4.5
        cx = 28.0 + f_idx * 0.8
        bob_y = -1.0
        hit_sparks = f_idx in (0, 1)
        spear_angle_deg = -98.0 + f_idx * 12.0
        l_foot, r_foot = (-6.0, 0.0), (4.5, -1.5 if f_idx < 2 else 0.0)
    elif pose == "death":
        if f_idx >= 5:
            drop = f_idx - 5
            cy_d = 54.0 + drop * 2.0
            sc.add_box((29.0 - drop, cy_d + 1.0, 7.0), (9.5 + drop * 0.8, 4.4 - drop * 0.5, 5.5), "vael_khaki", part_id=1, rot_deg=-6.0 + drop * 8.0)
            sc.add_box((30.0, cy_d - 0.5 + drop * 0.8, 11.5), (6.2, 3.6, 5.5), "vael_brass", part_id=2, rot_deg=4.0 + drop * 5.0)
            sc.add_ellipsoid((40.5 + drop * 1.4, cy_d - 1.5 + drop * 1.8, 10.0), (5.5, 4.6 - drop * 0.3, 5.0), "vael_steel", part_id=3, rot_deg=16.0 + drop * 12.0)
            sc.add_spline_capsule([(14 - drop, 59.0 + drop, 14.0, 1.3), (45 + drop, 60.0 + drop * 0.5, 14.0, 1.3)], "vael_brass", part_id=4)
            img = shift_to_bottom_center(cleanup_orphans_and_validate(sc.bake("sel_out")), 63)
            arr = np.array(img, dtype=np.uint8)
            px_set(arr, 42 + drop, 56 + drop, "fire_yellow" if f_idx == 5 else ("fire_orange" if f_idx == 6 else "sand_umber"))
            px_set(arr, 47 + drop, 59 + drop // 2, "sap_neon" if f_idx == 5 else "vael_iron_lit")
            return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
        bob_y = f_idx * 4.2
        lean_deg = -10.0 + f_idx * 12.0
        hit_sparks = f_idx < 2
        spear_angle_deg = -75.0 + f_idx * 15.0

    rad = math.radians(lean_deg)
    sin_l, cos_l = math.sin(rad), math.cos(rad)
    hip_y = feet_y - 17.0 + bob_y
    sh_x = cx + sin_l * 13.0
    sh_y = hip_y - cos_l * 13.0
    hd_x = sh_x + sin_l * 8.5
    hd_y = sh_y - cos_l * 9.0

    # 1. Heavy steel-toed boots & armored shins (broad rectangular industrial silhouette)
    for (fx_o, fy_o), pid, z_leg in [(l_foot, 10, 6.0), (r_foot, 11, 7.5)]:
        sc.add_spline_capsule([(cx + fx_o * 0.3, hip_y, z_leg, 2.7), (cx + fx_o, feet_y + fy_o - 2.5, z_leg, 2.5)], "vael_khaki", part_id=pid)
        sc.add_box((cx + fx_o + 1.0, feet_y + fy_o - 1.5, z_leg + 1.0), (3.2, 1.8, 2.5), "vael_steel", part_id=pid + 10)

    # 2. Tailored 1920s Fluted Khaki Greatcoat Skirt + Riveted Brass Breastplate + Steel Pauldron + Belt
    sc.add_draped_cloak(
        top_c=(sh_x, sh_y + 5.0, 9.0),
        bot_c=(cx - sin_l * 1.0, feet_y - 11.0, 9.0),
        rx_top=6.6,
        rx_bot=8.2,
        rz_scale=0.68,
        mat="vael_khaki",
        part_id=12,
        folds=1.2,
        fold_freq=4.0,
        fold_phase=phase * 0.5,
        hem_notches=(-0.05,),
        wind_dx=-sin_l * 2.0,
    )
    sc.add_box((cx + sin_l * 2.0, hip_y - 0.5, 13.0), (7.0, 1.5, 4.5), "leather_pouch", part_id=125, rot_deg=lean_deg)
    sc.add_box((sh_x + sin_l * 2.0, sh_y + 5.0, 13.8), (7.0, 5.4, 5.0), "vael_brass", part_id=13, rot_deg=lean_deg)
    # Shoulder steel pauldron
    sc.add_ellipsoid((sh_x - 3.5, sh_y + 2.0, 15.8), (4.6, 3.8, 4.2), "vael_steel", part_id=14, rot_deg=lean_deg)

    # 3. Domed Steel Pith-Trench Helmet, Riveted Brim & Cylindrical Gas-Respirator Snout
    sc.add_ellipsoid((hd_x, hd_y, 12.0), (6.6, 6.2, 6.6), "vael_steel", part_id=15, rot_deg=lean_deg)
    sc.add_box((hd_x + 0.8, hd_y - 0.8, 13.8), (8.0, 1.4, 5.2), "vael_steel", part_id=16, rot_deg=lean_deg)
    # Brass dust respirator canister jutting from chin
    sc.add_box((hd_x + 4.4, hd_y + 3.8, 17.0), (3.0, 2.2, 2.5), "vael_brass", part_id=17, rot_deg=lean_deg)
    # Armored goggle lenses (tinted warm amber-gold glass)
    sc.add_ellipsoid((hd_x + 3.8, hd_y + 0.8, 18.2), (2.2, 1.8, 1.5), "ember_fire", part_id=18, emissive=True, bias=0.2)

    # 4. Sculpted Electric Halberd-Spear (thick oak/brass pole + glowing Lệ capacitor + beveled steel broad blade!)
    s_ang = math.radians(spear_angle_deg)
    sa_x, sa_y = math.cos(s_ang), math.sin(s_ang)
    p_base_x = cx + 1.0 + spear_shift[0] - sa_x * 12.0
    p_base_y = sh_y + 5.0 + spear_shift[1] - sa_y * 12.0
    p_tip_x = min(60.5, cx + 1.0 + spear_shift[0] + sa_x * 18.0)
    p_tip_y = sh_y + 5.0 + spear_shift[1] + sa_y * 18.0
    p_cap_x = p_tip_x - sa_x * 6.5
    p_cap_y = p_tip_y - sa_y * 6.5

    # Pole shaft & armored forward grip arm
    sc.add_spline_capsule([(p_base_x, p_base_y, 16.5, 1.3), (p_cap_x, p_cap_y, 16.5, 1.4)], "vael_brass", part_id=19)
    sc.add_spline_capsule([(sh_x + 3.0, sh_y + 4.0, 17.5, 2.0), (cx + spear_shift[0] + 2.0, sh_y + 5.5 + spear_shift[1], 18.0, 1.9)], "vael_khaki", part_id=20)
    # Crystal Lệ Capacitor Collar
    sc.add_ellipsoid((p_cap_x, p_cap_y, 18.0), (2.4, 2.4, 2.2), "crystal_sap", part_id=21, emissive=True, bias=charge_level)
    # Broad Beveled Steel Halberd Spearhead (solid 3D mass with upper bevel edge & lower shadow)
    sc.add_spline_capsule([(p_cap_x + sa_x * 1.5, p_cap_y + sa_y * 1.5, 18.2, 2.5), (p_tip_x, p_tip_y, 18.2, 0.9)], "blade_steel", part_id=22)

    img = cleanup_orphans_and_validate(sc.bake("sel_out"))
    arr = np.array(img, dtype=np.uint8)

    # Hand-pixelled Vael brass rivets, glowing goggles specular, electric arc & thrust smear
    px_set(arr, int(round(hd_x + 4.0)), int(round(hd_y + 0.5)), "fire_yellow")
    px_set(arr, int(round(sh_x - 1.5)), int(round(sh_y + 4.5)), "sand_gold")
    px_set(arr, int(round(sh_x + 2.5)), int(round(sh_y + 4.5)), "sand_gold")

    # Charging electric sparks around spear tip during windup
    if pose == "windup" and f_idx >= 1:
        tx, ty = int(round(p_tip_x)), int(round(p_tip_y))
        sp_col = "sap_core" if f_idx % 2 == 0 else "fire_yellow"
        for ox, oy in [(-3, -2), (3, 1), (0, -4), (-2, 3)]:
            if (ox + f_idx) % 2 == 0:
                px_set(arr, tx + ox, ty + oy, sp_col)

    # Electric lunge thrust smear (f0-f1)
    if smear_thrust:
        tx, ty = int(round(p_tip_x)), int(round(p_tip_y))
        for k in range(-18, 6):
            band_c = "sap_core" if k > 0 else ("sap_neon" if k > -8 else "sap_jade")
            px_set(arr, tx + k, ty, band_c)
            if abs(k) < 10:
                px_set(arr, tx + k, ty - 1, "sap_core" if f_idx == 0 else "sap_neon")
                px_set(arr, tx + k, ty + 1, "sap_jade")
        if f_idx == 0:
            for fx_s, fy_s in [(4, -3), (5, 2), (6, 0), (2, -4)]:
                px_set(arr, tx + fx_s, ty + fy_s, "fire_yellow")

    if hit_sparks:
        for sx_p, sy_p in [(-4, -3), (5, -2), (-2, 4), (4, 3)]:
            px_set(arr, int(round(sh_x + sx_p)), int(round(sh_y + 3 + sy_p)), "fire_yellow")

    for dx_d, dy_d, dc_d in dust_pts:
        px_set(arr, dx_d, dy_d, dc_d)

    out_img = shift_to_bottom_center(cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA")), target_foot_y=63)
    return out_img


def generate_dot1_characters_and_soldier() -> None:
    ira_dir = Path(r"d:\Project z\Assets\Art\Characters\Ira")
    ira_specs = [
        ("idle", 6, 8, "curved"),
        ("run", 8, 12, "curved"),
        ("jump", 4, 10, "curved"),
        ("fall", 4, 10, "curved"),
        ("wallslide", 4, 8, "curved"),
        ("roll", 6, 16, "curved"),
        ("attack1", 6, 15, "curved"),
        ("attack2", 6, 15, "curved"),
        ("attack3", 6, 14, "curved"),
        ("shoot", 5, 14, "crossbow"),
        ("hurt", 4, 12, "curved"),
        ("death", 8, 10, "curved"),
    ]
    for anim, count, fps, weap in ira_specs:
        frames = [render_ira_frame(anim, i, count, weapon=weap, crystal_arm=False) for i in range(count)]
        save_sheet(frames, ira_dir / f"ira_{anim}.png", {
            "entity": "ira_41", "animation": anim, "weapon": weap,
            "frameSize": [64, 64], "frameCount": count, "fps": fps,
            "ppu": 32, "pivot": "bottom_center",
        })

    # Wind Blade dedicated melee combo smears (per spec: moi vu khi co vet smear rieng!)
    for c_anim, c_fps in [("attack1", 13), ("attack2", 13), ("attack3", 12)]:
        frames = [render_ira_frame(c_anim, i, 6, weapon="windblade", crystal_arm=False) for i in range(6)]
        save_sheet(frames, ira_dir / f"ira_windblade_{c_anim}.png", {
            "entity": "ira_41", "animation": c_anim, "weapon": "windblade_sword",
            "frameSize": [64, 64], "frameCount": 6, "fps": c_fps,
            "ppu": 32, "pivot": "bottom_center",
        })

    # Chapter 4 Crystal-Arm Variant
    c_frames = [render_ira_frame("idle", i, 6, weapon="curved", crystal_arm=True) for i in range(6)]
    save_sheet(c_frames, ira_dir / "ira_crystal_arm_idle.png", {
        "entity": "ira_41_ch4_crystal", "animation": "idle",
        "frameSize": [64, 64], "frameCount": 6, "fps": 8,
        "ppu": 32, "pivot": "bottom_center",
    })

    # Vael Melee Soldier (6 separate animation sheets + legacy enemy_vael_soldier.png synced!)
    en_dir = Path(r"d:\Project z\Assets\Art\Enemies")
    soldier_specs = [
        ("idle", 6, 7),
        ("walk", 8, 10),
        ("windup", 6, 14),
        ("attack", 6, 14),
        ("stagger", 4, 12),
        ("death", 8, 10),
    ]
    for s_anim, s_cnt, s_fps in soldier_specs:
        s_frames = [render_vael_soldier_frame(s_anim, i, s_cnt) for i in range(s_cnt)]
        save_sheet(s_frames, en_dir / f"vael_soldier_{s_anim}.png", {
            "entity": "vael_melee_soldier", "animation": s_anim,
            "frameSize": [64, 64], "frameCount": s_cnt, "fps": s_fps,
            "ppu": 32, "pivot": "bottom_center",
        })
        if s_anim == "idle":
            save_sheet(s_frames, en_dir / "enemy_vael_soldier.png", {
                "entity": "vael_melee_soldier", "animation": "idle",
                "frameSize": [64, 64], "frameCount": s_cnt, "fps": s_fps,
                "ppu": 32, "pivot": "bottom_center",
            })

    print("Generated true pixel-art Ira (all sheets + WindBlade + Ch4 Crystal Arm) & Vael Melee Soldier (all 6 anims).")


if __name__ == "__main__":
    generate_dot1_characters_and_soldier()
