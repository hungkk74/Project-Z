"""Đợt 1 Tileset & Moebius Parallax Generator for 'Tiền Đồn Cháy' (32x32 PPU 32 + 640x360 sky/layers)."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_engine import PixelScene3D, apply_selective_outline, cleanup_orphans_and_validate, px_set
from px_palette import PALETTE_RGB

# Neighbor bits: N=1, NE=2, E=4, SE=8, S=16, SW=32, W=64, NW=128
N, NE, E, SE, S, SW, W, NW = 1, 2, 4, 8, 16, 32, 64, 128

_BAYER_4X4 = np.array(
    [
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ],
    dtype=np.float32,
) / 16.0


def canonical_blob47_masks() -> list[int]:
    """Return all exact 47 canonical 8-neighbor auto-tile masks."""
    seen: list[int] = []
    seen_set: set[int] = set()
    for raw in range(256):
        m = raw
        if not ((m & N) and (m & W)):
            m &= ~NW
        if not ((m & N) and (m & E)):
            m &= ~NE
        if not ((m & S) and (m & E)):
            m &= ~SE
        if not ((m & S) and (m & W)):
            m &= ~SW
        if m not in seen_set:
            seen_set.add(m)
            seen.append(m)
    assert len(seen) == 47, f"Expected 47 canonical masks, got {len(seen)}"
    return seen


def _fill_rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: str, a: int = 255) -> None:
    h, w, _ = arr.shape
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(w, x1), min(h, y1)
    if cx0 < cx1 and cy0 < cy1:
        arr[cy0:cy1, cx0:cx1] = (*PALETTE_RGB[col], a)


def _draw_cham_brick_tile(mask: int, variant_seed: int = 0) -> Image.Image:
    """Render one 32x32 Tiền Đồn Cháy terracotta/Chăm stonework Rule Tile with 5 hue-shifted tones."""
    arr = np.zeros((32, 32, 4), dtype=np.uint8)
    rng = random.Random(mask * 37 + variant_seed * 131)

    has_n = bool(mask & N)
    has_e = bool(mask & E)
    has_s = bool(mask & S)
    has_w = bool(mask & W)

    # 1. Interior Chăm terracotta masonry & irregular soot mortar courses with varied brick widths
    _fill_rect(arr, 0, 0, 32, 32, "coral_mid")
    row_widths = [16, 12, 18, 14]
    row_offsets = [4, 11, 2, 8]
    for row_i, ry in enumerate((0, 8, 16, 24)):
        _fill_rect(arr, 0, ry, 32, ry + 1, "sand_deep")
        step_w = row_widths[(row_i + variant_seed) % len(row_widths)]
        brick_offset = row_offsets[(row_i + variant_seed) % len(row_offsets)]
        joints = list(range(brick_offset - step_w, 32, step_w))
        for jx in joints:
            if 0 <= jx < 32:
                _fill_rect(arr, jx, ry + 1, jx + 1, min(32, ry + 8), "sand_deep")
        for idx_j, bx_start in enumerate(joints):
            bx0 = max(0, bx_start + 1)
            bx1 = min(32, bx_start + step_w)
            if bx1 <= bx0:
                continue
            tone_choice = rng.random()
            face_col = "coral_mid" if tone_choice < 0.56 else ("sand_ochre" if tone_choice < 0.82 else "coral_deep")
            _fill_rect(arr, bx0, ry + 2, bx1, min(32, ry + 7), face_col)
            _fill_rect(arr, bx0, ry + 1, max(bx0, bx1 - 1), ry + 2, "coral_lit")
            if ry + 7 < 32:
                _fill_rect(arr, bx0 + 1, ry + 7, bx1, ry + 8, "coral_deep")
            # Organic brick chip / weathered crack
            if rng.random() < 0.50 and (bx1 - bx0) > 4:
                cx_p = bx0 + rng.randint(1, max(1, bx1 - bx0 - 3))
                px_set(arr, cx_p, ry + 3, "sand_umber")
                px_set(arr, cx_p + 1, ry + 4, "sand_deep")

    # 2. Exposed Top Edge (Sunlit sandstone sand drift & Chăm zigzag cornice)
    if not has_n:
        _fill_rect(arr, 0, 0, 32, 6, "sand_copper")
        _fill_rect(arr, 0, 0, 32, 2, "sand_gold")
        _fill_rect(arr, 0, 0, 16, 1, "sand_cream")
        _fill_rect(arr, 0, 5, 32, 7, "sand_sienna")
        # Irregular drifted sand hanging lips & East Asian cornice sawtooth notches
        for x in range(0, 32, 4):
            dip = rng.choice((1, 2, 3))
            _fill_rect(arr, x, 2, x + 2, 2 + dip, "sand_amber")
            if (x // 4) % 2 == 0:
                px_set(arr, x + 1, 7, "sand_umber")

    # 3. Exposed Bottom Soffit (Charred timber/soot + uneven stone drip)
    if not has_s:
        _fill_rect(arr, 0, 27, 32, 32, "sand_deep")
        _fill_rect(arr, 0, 30, 32, 32, "ink_obsidian")
        _fill_rect(arr, 0, 26, 32, 27, "coral_deep")
        for x in range(2, 30, 6):
            px_set(arr, x, 31, "sand_deep")
            px_set(arr, x + 1, 30, "coral_deep")

    # 4. Exposed Left Edge (Sunlit Cham brick edge highlight - NO uniform black outline!)
    if not has_w:
        _fill_rect(arr, 0, 0, 3, 32, "coral_lit")
        _fill_rect(arr, 0, 0 if not has_n else 2, 1, 30 if not has_s else 32, "sand_amber" if not has_n else "coral_peach")
        _fill_rect(arr, 3, 0, 4, 32, "sand_ochre")

    # 5. Exposed Right Edge (Deep umber/obsidian shadow sel-out + cool violet bounce)
    if not has_e:
        _fill_rect(arr, 29, 0, 32, 32, "coral_deep")
        _fill_rect(arr, 30, 0, 32, 32, "sand_deep")
        _fill_rect(arr, 31, 0, 32, 32, "ink_obsidian")
        for ry in (4, 12, 20, 28):
            px_set(arr, 30, ry, "dusk_indigo")

    # 6. Outer Corner Sel-Out Polish
    if not has_n and not has_w:
        _fill_rect(arr, 0, 0, 2, 2, "sand_cream")
        px_set(arr, 0, 0, "sand_gold")
    if not has_n and not has_e:
        _fill_rect(arr, 30, 0, 32, 2, "sand_ochre")
        px_set(arr, 31, 0, "sand_umber")
    if not has_s and not has_w:
        _fill_rect(arr, 0, 30, 2, 32, "sand_umber")
    if not has_s and not has_e:
        _fill_rect(arr, 30, 30, 32, 32, "ink_obsidian")

    # 7. Interior Diagonal Concave Corners (N & W & not NW, etc.)
    if has_n and has_w and not (mask & NW):
        _fill_rect(arr, 0, 0, 5, 5, "ink_obsidian")
        _fill_rect(arr, 1, 1, 5, 5, "sand_umber")
        _fill_rect(arr, 0, 5, 6, 6, "sand_gold")
        _fill_rect(arr, 5, 0, 6, 6, "coral_peach")
    if has_n and has_e and not (mask & NE):
        _fill_rect(arr, 28, 0, 32, 5, "sand_copper")
        _fill_rect(arr, 28, 0, 32, 2, "sand_gold")
        _fill_rect(arr, 27, 0, 28, 6, "ink_obsidian")
        _fill_rect(arr, 27, 5, 32, 6, "sand_sienna")
    if has_s and has_w and not (mask & SW):
        _fill_rect(arr, 0, 27, 5, 32, "ink_obsidian")
        _fill_rect(arr, 0, 26, 6, 27, "sand_deep")
        _fill_rect(arr, 5, 26, 6, 32, "coral_lit")
    if has_s and has_e and not (mask & SE):
        _fill_rect(arr, 27, 27, 32, 32, "ink_obsidian")
        _fill_rect(arr, 26, 26, 32, 27, "sand_deep")
        _fill_rect(arr, 26, 26, 27, 32, "sand_deep")

    return Image.fromarray(arr, "RGBA")


def generate_ground_variants() -> Image.Image:
    """5 distinct 32x32 exposed surface variants for Tiền Đồn Cháy (packed 160x32)."""
    base_mask = E | S | W | SE | SW  # Standard flat ground top tile
    names = ["sand_drift", "dongson_frieze", "scorched_hearth", "vael_iron_grate", "sap_fissure"]
    sheet = Image.new("RGBA", (32 * len(names), 32), (0, 0, 0, 0))
    for i, nm in enumerate(names):
        im = _draw_cham_brick_tile(base_mask, variant_seed=i + 10)
        arr = np.array(im, dtype=np.uint8)
        if nm == "sand_drift":
            # Thick drifted wind sand dune over brick lip
            for x in range(32):
                h_d = 4 + int(round(math.sin(x * 0.25) * 2.0))
                _fill_rect(arr, x, 0, x + 1, h_d, "sand_amber")
                _fill_rect(arr, x, 0, x + 1, max(1, h_d - 2), "sand_gold")
                px_set(arr, x, 0, "sand_cream" if x % 5 < 3 else "sand_gold")
        elif nm == "dongson_frieze":
            # Recessed verdigris Đông Sơn sun-tooth relief carved under top parapet
            _fill_rect(arr, 0, 7, 32, 15, "sand_deep")
            _fill_rect(arr, 0, 8, 32, 14, "sap_abyss")
            for x in range(1, 31, 6):
                px_set(arr, x + 1, 9, "sap_verdigris")
                px_set(arr, x + 2, 10, "vael_brass")
                px_set(arr, x + 1, 11, "vael_brass")
                px_set(arr, x, 10, "sap_verdigris")
                px_set(arr, x + 3, 12, "sap_verdigris")
        elif nm == "scorched_hearth":
            # Burnt ash & glowing red-amber coals in brickwork
            _fill_rect(arr, 6, 0, 24, 5, "sand_deep")
            _fill_rect(arr, 8, 1, 22, 4, "ink_obsidian")
            for ex, ey, ec in [(10, 2, "fire_blood"), (12, 3, "fire_orange"), (15, 2, "fire_yellow"), (18, 3, "fire_blood"), (14, 1, "fire_orange")]:
                px_set(arr, ex, ey, ec)
        elif nm == "vael_iron_grate":
            # 1920s Vael riveted steel trench-plate bolted over brick top
            _fill_rect(arr, 2, 0, 30, 6, "vael_iron_mid")
            _fill_rect(arr, 2, 0, 24, 2, "vael_iron_lit")
            _fill_rect(arr, 2, 5, 30, 7, "vael_iron_dark")
            for vx in (4, 15, 27):
                px_set(arr, vx, 2, "vael_brass")
                px_set(arr, vx + 1, 2, "sand_gold")
            for gx in range(7, 25, 4):
                _fill_rect(arr, gx, 2, gx + 2, 5, "ink_obsidian")
        elif nm == "sap_fissure":
            # Fractured mortar oozing bioluminescent crystal sap
            for fx, fy, fc in [(14, 6, "sap_verdigris"), (15, 8, "sap_jade"), (16, 11, "sap_neon"), (15, 14, "sap_core"), (17, 17, "sap_jade"), (16, 21, "sap_verdigris")]:
                px_set(arr, fx, fy, fc)
                px_set(arr, fx - 1, fy + 1, "sap_abyss")

        sheet.paste(Image.fromarray(arr, "RGBA"), (i * 32, 0))
    return sheet


def generate_bg_walls() -> Image.Image:
    """4 recessed 32x32 background tiles strictly 2 luminance steps darker + cool indigo shadow shift."""
    sheet = Image.new("RGBA", (128, 32), (0, 0, 0, 0))
    variants = ["cham_recess_brick", "burnt_timber_frame", "vael_corrugated_iron", "banyan_arch_shadow"]
    for i, nm in enumerate(variants):
        arr = np.zeros((32, 32, 4), dtype=np.uint8)
        _fill_rect(arr, 0, 0, 32, 32, "ink_obsidian")
        if nm == "cham_recess_brick":
            _fill_rect(arr, 0, 0, 32, 32, "dusk_night")
            for r_i, ry in enumerate((0, 8, 16, 24)):
                _fill_rect(arr, 0, ry + 1, 32, ry + 7, "sand_deep")
                off = 4 if r_i % 2 == 0 else 12
                for jx in range(off, 32, 16):
                    _fill_rect(arr, jx, ry, jx + 1, ry + 8, "ink_obsidian")
                _fill_rect(arr, 0, ry + 1, 32, ry + 2, "coral_deep")
        elif nm == "burnt_timber_frame":
            _fill_rect(arr, 0, 0, 32, 32, "sand_deep")
            for px in (2, 18):
                _fill_rect(arr, px, 0, px + 6, 32, "sand_umber")
                _fill_rect(arr, px, 0, px + 2, 32, "coral_deep")
            _fill_rect(arr, 0, 13, 32, 19, "sand_umber")
            _fill_rect(arr, 0, 17, 32, 19, "ink_obsidian")
        elif nm == "vael_corrugated_iron":
            for x in range(0, 32, 4):
                _fill_rect(arr, x, 0, x + 2, 32, "cham_deep")
                _fill_rect(arr, x + 2, 0, x + 4, 32, "vael_iron_dark")
            _fill_rect(arr, 0, 7, 32, 9, "dusk_night")
            _fill_rect(arr, 0, 23, 32, 25, "dusk_night")
        elif nm == "banyan_arch_shadow":
            _fill_rect(arr, 0, 0, 32, 32, "dusk_night")
            for x in range(4, 29, 6):
                _fill_rect(arr, x, 0, x + 2, 32, "coral_deep")
                px_set(arr, x + 1, (x * 3) % 30, "dusk_indigo")
        sheet.paste(Image.fromarray(arr, "RGBA"), (i * 32, 0))
    return sheet


def _make_prop(kind: str) -> Image.Image:
    """Hand-craft + 3D-bake 18 organic sculpted 32x32 Tiền Đồn Cháy props with >=4 tones & sel-out."""
    arr = np.zeros((32, 32, 4), dtype=np.uint8)

    def _finish(use_sel: bool = True) -> Image.Image:
        img = Image.fromarray(arr, "RGBA")
        if use_sel:
            a_arr = np.array(img, dtype=np.uint8)
            occ = a_arr[:, :, 3] > 0
            a_arr = apply_selective_outline(a_arr, occ)
            img = Image.fromarray(a_arr, "RGBA")
        return cleanup_orphans_and_validate(img)

    if kind == "cham_broken_pillar":
        sc = PixelScene3D(32, 32)
        sc.add_box((16, 29, 8), (8.5, 2.2, 7.0), "cham_brick", 1)
        sc.add_spline_capsule([(16, 28, 8, 6.2), (16, 12, 8, 5.4)], "cham_brick", 2)
        sc.add_ellipsoid((16, 21, 13.5), (6.0, 1.4, 2.0), "verdigris", 3)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        # Diagonal chipped stone top fracture & carved brass sun studs with sel-out edge
        _fill_rect(arr, 15, 6, 24, 12, "ink_obsidian", a=0)
        _fill_rect(arr, 11, 9, 15, 12, "sand_amber")
        _fill_rect(arr, 15, 11, 21, 13, "coral_lit")
        px_set(arr, 16, 12, "sand_deep")
        px_set(arr, 16, 21, "vael_brass")
        px_set(arr, 12, 21, "sap_jade")
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "banyan_hanging_roots":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(9, 0, 9, 2.4), (7, 10, 9, 1.7), (10, 21, 8, 1.1), (8, 29, 8, 0.7)], "coral_mid" if False else "cham_brick", 1)
        sc.add_spline_capsule([(10, 9, 9, 1.4), (14, 18, 9, 1.0), (13, 25, 9, 0.7)], "cham_brick", 2)
        sc.add_spline_capsule([(22, 0, 8, 2.0), (24, 12, 8, 1.4), (21, 24, 8, 0.8)], "cham_brick", 3)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "charred_timber_post":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(15.5, 30, 8, 4.2), (15.0, 9, 8, 3.6)], "leather_pouch", 1)
        sc.add_spline_capsule([(12.5, 9, 8, 1.8), (11.5, 4, 8, 0.8)], "leather_pouch", 2)
        sc.add_spline_capsule([(17.0, 12, 8, 1.5), (19.0, 7, 8, 0.8)], "leather_pouch", 3)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        for ex, ey, ec in [(14, 28, "fire_blood"), (16, 27, "fire_orange"), (15, 29, "fire_yellow")]:
            px_set(arr, ex, ey, ec)
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "dongson_sun_relief":
        for y in range(6, 30):
            for x in range(4, 28):
                d = math.hypot(x - 16, y - 18)
                if d <= 11.5:
                    if d > 9.5:
                        col = "sap_verdigris" if x < 16 else "sap_abyss"
                    elif d > 6.5:
                        col = "vael_brass" if ((int(math.degrees(math.atan2(y - 18, x - 16))) // 25) % 2 == 0) else "sap_jade"
                    elif d > 3.2:
                        col = "sand_gold" if x < 16 else "vael_khaki_dark"
                    else:
                        col = "sand_cream" if x < 16 else "vael_brass"
                    px_set(arr, x, y, col)
        _fill_rect(arr, 6, 29, 26, 31, "sand_umber")
    elif kind == "vael_oil_lantern":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(16, 0, 6, 1.1), (16, 7, 6, 1.1)], "vael_steel", 1)
        sc.add_ellipsoid((16, 9, 8), (5.0, 2.2, 4.0), "vael_brass", 2)
        sc.add_box((16, 16, 9), (4.6, 5.2, 4.0), "vael_steel", 3)
        sc.add_ellipsoid((16, 16, 13.5), (3.0, 3.6, 2.5), "ember_fire", 4, emissive=True, bias=0.35)
        sc.add_box((16, 25, 8), (6.5, 3.0, 6.0), "cham_brick", 5)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "brass_fuel_barrel":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(16, 28, 8, 8.2), (16, 10, 8, 8.2)], "vael_brass", 1)
        sc.add_ellipsoid((16, 16, 16), (8.6, 1.2, 3.0), "vael_steel", 2)
        sc.add_ellipsoid((16, 23, 16), (8.6, 1.2, 3.0), "vael_steel", 3)
        sc.add_box((16, 19.5, 16.5), (6.5, 1.3, 1.5), "patch_red", 4)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "sandbag_barricade":
        sc = PixelScene3D(32, 32)
        for bx, by, bz in [(9, 27, 6), (22, 27, 6), (12, 21, 9), (21, 22, 8), (16, 16, 11)]:
            sc.add_ellipsoid((bx, by, bz), (6.8, 3.3, 4.2), "vael_khaki", part_id=int(bx + by))
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "outpost_wooden_sign":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(15, 30, 6, 2.0), (16, 12, 6, 1.8)], "leather_pouch", 1)
        sc.add_box((16, 11, 10), (10.5, 4.2, 2.5), "headwrap_sand", 2, rot_deg=-5.0)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        _fill_rect(arr, 9, 10, 22, 12, "sand_deep")
        px_set(arr, 24, 9, "vael_brass")
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "buried_child_skull":
        sc = PixelScene3D(32, 32)
        sc.add_ellipsoid((16, 21, 8), (7.5, 6.2, 6.5), "bandage", 1)
        sc.add_ellipsoid((16, 17, 10.5), (8.2, 2.4, 6.0), "patch_red", 2, rot_deg=-5.0)
        sc.add_spline_capsule([(9, 17, 7, 1.6), (6, 24, 7, 1.0)], "patch_red", 3)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        _fill_rect(arr, 11, 20, 14, 23, "ink_obsidian")
        _fill_rect(arr, 18, 20, 21, 23, "ink_obsidian")
        px_set(arr, 15, 25, "ink_obsidian")
        px_set(arr, 17, 25, "ink_obsidian")
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "cham_clay_amphora":
        sc = PixelScene3D(32, 32)
        sc.add_ellipsoid((12, 22, 8), (5.8, 7.8, 5.8), "cham_brick", 1)
        sc.add_spline_capsule([(12, 15, 8, 2.4), (12, 11, 8, 2.8)], "headwrap_sand", 2)
        sc.add_ellipsoid((22, 25, 11), (4.8, 4.2, 4.5), "cham_brick", 3, rot_deg=32.0)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "crystal_ore_outcrop":
        sc = PixelScene3D(32, 32)
        sc.add_ellipsoid((16, 27, 6), (9.5, 4.0, 5.0), "cham_brick", 1)
        for sx, sy, w_c, h_c, ang in [(10, 20, 2.5, 6.5, -18), (16, 15, 3.0, 9.0, 4), (22, 21, 2.3, 5.8, 22)]:
            sc.add_box((sx, sy, 10), (w_c, h_c, 3.0), "crystal_sap", int(sx), rot_deg=ang, emissive=True, bias=0.25 if sx == 16 else 0.05)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "tattered_crimson_banner":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(7, 30, 6, 1.5), (7, 3, 6, 1.5)], "vael_steel", 1)
        sc.add_spline_capsule([(7, 5, 8, 1.2), (24, 6, 8, 1.1)], "vael_brass", 2)
        sc.add_draped_cloak((15.5, 6.0, 9.0), (17.5, 25.0, 9.0), 6.2, 6.8, 0.5, "patch_red", 3, folds=1.6, fold_freq=4.0, hem_notches=(-0.3, 0.35), wind_dx=3.5)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        px_set(arr, 15, 13, "sand_gold")
        px_set(arr, 16, 12, "sand_cream")
        px_set(arr, 16, 14, "sand_cream")
        px_set(arr, 17, 13, "sand_gold")
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "vael_steam_valve":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(16, 30, 8, 3.6), (16, 16, 8, 3.4)], "vael_steel", 1)
        sc.add_box((16, 15, 12), (8.0, 2.0, 3.0), "vael_brass", 2)
        sc.add_ellipsoid((16, 10, 11), (5.5, 5.5, 3.0), "vael_brass", 3)
        sc.add_ellipsoid((16, 10, 14.5), (3.6, 3.6, 1.5), "bandage", 4)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        px_set(arr, 16, 10, "fire_blood")
        px_set(arr, 17, 9, "fire_blood")
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "rubble_keystone":
        sc = PixelScene3D(32, 32)
        sc.add_ellipsoid((14, 26, 7), (9.5, 4.2, 5.0), "cham_brick", 1, rot_deg=-6.0)
        sc.add_box((13, 21, 10), (6.5, 4.2, 4.0), "headwrap_sand", 2, rot_deg=12.0)
        sc.add_ellipsoid((22, 28, 9), (4.5, 2.8, 3.0), "cham_brick", 3)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "desert_scrub_charred":
        sc = PixelScene3D(32, 32)
        sc.add_spline_capsule([(16, 29, 8, 2.5), (15, 21, 8, 1.8), (11, 13, 8, 0.9)], "leather_pouch", 1)
        sc.add_spline_capsule([(15, 21, 8, 1.6), (20, 14, 8, 0.9), (24, 10, 8, 0.6)], "leather_pouch", 2)
        sc.add_spline_capsule([(14, 18, 8, 1.2), (17, 11, 8, 0.7)], "leather_pouch", 3)
        sc.add_spline_capsule([(16, 25, 9, 1.4), (23, 21, 9, 0.8)], "cham_brick", 4)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    elif kind == "iron_chains_hanging":
        for lx in (10, 21):
            for ly in range(0, 25, 4):
                _fill_rect(arr, lx, ly, lx + 3, ly + 3, "vael_iron_mid")
                px_set(arr, lx, ly, "vael_iron_lit")
                px_set(arr, lx + 1, ly + 1, "ink_obsidian")
                if ly + 3 < 26:
                    px_set(arr, lx + 1, ly + 3, "vael_iron_dark")
        _fill_rect(arr, 9, 25, 13, 29, "vael_brass")
        px_set(arr, 10, 26, "sand_gold")
        return _finish(use_sel=True)
    elif kind == "vael_supply_crate":
        sc = PixelScene3D(32, 32)
        sc.add_box((16, 21, 8), (10.5, 9.5, 6.0), "headwrap_sand", 1)
        sc.add_box((16, 21, 14.5), (10.5, 1.2, 2.0), "vael_brass", 2, rot_deg=35.0)
        sc.add_box((16, 21, 15.0), (4.0, 2.8, 1.5), "verdigris", 3)
        im = sc.bake("sel_out")
        arr = np.array(im, dtype=np.uint8)
        px_set(arr, 15, 21, "sap_neon")
        px_set(arr, 16, 21, "sap_core")
        return cleanup_orphans_and_validate(Image.fromarray(arr, "RGBA"))
    elif kind == "smoldering_campfire":
        sc = PixelScene3D(32, 32)
        for rx, ry, rz in [(9, 28, 7), (16, 29, 9), (23, 28, 7)]:
            sc.add_ellipsoid((rx, ry, rz), (3.5, 2.4, 3.0), "cham_brick", rx)
        sc.add_spline_capsule([(11, 27, 10, 1.6), (21, 23, 10, 1.4)], "leather_pouch", 20)
        sc.add_spline_capsule([(21, 27, 10, 1.6), (11, 23, 10, 1.4)], "leather_pouch", 21)
        sc.add_spline_capsule([(16, 25, 13, 3.6), (15, 18, 13, 2.0), (17, 13, 13, 0.9)], "ember_fire", 30, emissive=True, bias=0.35)
        return cleanup_orphans_and_validate(sc.bake("sel_out"))
    return _finish(use_sel=True)


def generate_moebius_parallax(out_dir: Path) -> None:
    """Generate 4 horizontal-seamless 640x360 Moebius desert parallax layers for Tiền Đồn Cháy."""
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = 640, 360

    # Layer 0: Vast Moebius Pastel Sky (#9fb7c8 -> #e9b8a0 -> #f3d9b1 -> #fff1cf) with ordered Bayer dither
    sky = np.zeros((h, w, 4), dtype=np.uint8)
    stops = [
        (0.00, "sky_slate"),
        (0.32, "dusk_pastel"),
        (0.56, "sky_blush"),
        (0.80, "sky_peach"),
        (1.00, "sand_cream"),
    ]
    for y in range(h):
        t = y / (h - 1)
        s_idx = 0
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                s_idx = i
                break
        t0, c0 = stops[s_idx]
        t1, c1 = stops[s_idx + 1]
        frac = (t - t0) / max(1e-5, t1 - t0)
        for x in range(w):
            thresh = _BAYER_4X4[y % 4, x % 4]
            col_nm = c1 if frac > thresh else c0
            sky[y, x] = (*PALETTE_RGB[col_nm], 255)
    # Pale bleached desert solar disc + crisp clean Moebius horizon mist lines
    for y in range(62, 128):
        for x in range(470, 536):
            d = math.hypot(x - 504, y - 94)
            if d <= 26.0:
                sky[y, x] = (*PALETTE_RGB["sand_cream" if d < 22.0 else "sky_peach"], 255)
    Image.fromarray(sky, "RGBA").save(out_dir / "outpost_parallax_sky.png")

    # Layer 1: Cyclopean Moebius Far Aqueduct & Shattered Chăm Spires (seamless horizontal!)
    far = np.zeros((h, w, 4), dtype=np.uint8)
    # Pale distant mega-arches spanning horizon y=155..255
    for ax in range(20, 620, 96):
        _fill_rect(far, ax, 165, ax + 18, 270, "dusk_lavender")
        _fill_rect(far, ax, 165, ax + 6, 270, "dusk_pastel")
    _fill_rect(far, 0, 158, 640, 172, "dusk_lavender")
    _fill_rect(far, 0, 158, 640, 162, "dusk_pastel")
    # Towering distant Chăm step-tower spire firmly seated down into the aqueduct deck (no floating!)
    for tier, ty, th, tw in [(0, 122, 42, 30), (1, 98, 26, 22), (2, 78, 22, 16), (3, 62, 18, 10)]:
        _fill_rect(far, 165 - tw, ty, 165 + tw, ty + th, "dusk_plum")
        _fill_rect(far, 165 - tw, ty, 165 - tw // 3, ty + th, "dusk_lavender")
    for sy in range(18, 86):
        sx_wob = int(170 + math.sin(sy * 0.14) * 5.0)
        _fill_rect(far, sx_wob, sy, sx_wob + 4, sy + 1, "dusk_pastel" if sy % 3 else "sky_blush")
    # Far clean Moebius desert dune belt
    for x in range(w):
        dune_y = int(248 + math.sin(x * math.pi * 2.0 / w) * 10 + math.cos(x * math.pi * 4.0 / w) * 4)
        _fill_rect(far, x, dune_y, x + 1, h, "dusk_lavender")
        _fill_rect(far, x, dune_y, x + 1, dune_y + 2, "dusk_pastel")
    Image.fromarray(far, "RGBA").save(out_dir / "outpost_parallax_far.png")

    # Layer 2: Mid-ground Scorched Ruins, Vael 1920s Derrick Crane (placed in open sky valley for crisp combat separation)
    mid = np.zeros((h, w, 4), dtype=np.uint8)
    for x in range(w):
        hy = int(282 + math.sin((x + 80) * math.pi * 2.0 / w) * 14 + math.cos(x * math.pi * 6.0 / w) * 5)
        _fill_rect(mid, x, hy, x + 1, h, "dusk_plum")
        _fill_rect(mid, x, hy, x + 1, hy + 2, "sand_sienna")
    # Ruined Colonial Derrick Crane Silhouette (x=310..375 open sky!)
    _fill_rect(mid, 326, 178, 333, 286, "dusk_indigo")
    _fill_rect(mid, 356, 188, 362, 286, "dusk_indigo")
    _fill_rect(mid, 316, 172, 382, 180, "dusk_indigo")
    _fill_rect(mid, 326, 172, 356, 175, "coral_mid")
    # Crumbling Outpost Burnt Bastion Left (x=68..126)
    _fill_rect(mid, 68, 214, 122, 290, "sand_umber")
    _fill_rect(mid, 68, 214, 82, 290, "coral_mid")
    _fill_rect(mid, 64, 210, 126, 216, "coral_mid")
    Image.fromarray(mid, "RGBA").save(out_dir / "outpost_parallax_mid.png")

    # Layer 3: Foreground Sand Ridge Silhouettes
    near = np.zeros((h, w, 4), dtype=np.uint8)
    for x in range(w):
        ny = int(318 + math.sin((x + 210) * math.pi * 4.0 / w) * 8)
        _fill_rect(near, x, ny, x + 1, h, "sand_deep")
        _fill_rect(near, x, ny, x + 1, ny + 2, "sand_umber")
    Image.fromarray(near, "RGBA").save(out_dir / "outpost_parallax_near.png")


def main() -> None:
    tile_dir = Path(r"d:\Project z\Assets\Art\Tiles\Outpost")
    tile_dir.mkdir(parents=True, exist_ok=True)

    # 1. Full 47-case Blob Rule Tile sheet (8x6 grid of 32x32 tiles = 256x192)
    masks = canonical_blob47_masks()
    rule_sheet = Image.new("RGBA", (8 * 32, 6 * 32), (0, 0, 0, 0))
    rule_meta = {"tileset": "Tiền Đồn Cháy", "tileSize": [32, 32], "ppu": 32, "ruleCount": 47, "masks": {}}
    for idx, mask in enumerate(masks):
        gx, gy = idx % 8, idx // 8
        tile_im = _draw_cham_brick_tile(mask, variant_seed=idx)
        rule_sheet.paste(tile_im, (gx * 32, gy * 32))
        rule_meta["masks"][str(idx)] = mask
    rule_sheet.save(tile_dir / "outpost_ruletile_47.png")
    (tile_dir / "outpost_ruletile_47.json").write_text(json.dumps(rule_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Ground Surface Variants (>=3 required -> 5 provided)
    gv = generate_ground_variants()
    gv.save(tile_dir / "outpost_ground_variants.png")
    (tile_dir / "outpost_ground_variants.json").write_text(
        json.dumps({"tileSize": [32, 32], "ppu": 32, "variants": ["sand_drift", "dongson_frieze", "scorched_hearth", "vael_iron_grate", "sap_fissure"]}, indent=2),
        encoding="utf-8",
    )

    # 3. Recessed 2-Tone Darker Background Walls (4x 32x32)
    bgw = generate_bg_walls()
    bgw.save(tile_dir / "outpost_bg_walls_32x32.png")

    # 4. 18 Handcrafted Southeast Asian / Colonial Outpost Props (6x3 grid of 32x32 = 192x96)
    prop_names = [
        "cham_broken_pillar", "banyan_hanging_roots", "charred_timber_post",
        "dongson_sun_relief", "vael_oil_lantern", "brass_fuel_barrel",
        "sandbag_barricade", "outpost_wooden_sign", "buried_child_skull",
        "cham_clay_amphora", "crystal_ore_outcrop", "tattered_crimson_banner",
        "vael_steam_valve", "rubble_keystone", "desert_scrub_charred",
        "iron_chains_hanging", "vael_supply_crate", "smoldering_campfire",
    ]
    prop_sheet = Image.new("RGBA", (6 * 32, 3 * 32), (0, 0, 0, 0))
    for i, nm in enumerate(prop_names):
        px_i, py_i = i % 6, i // 6
        prop_sheet.paste(_make_prop(nm), (px_i * 32, py_i * 32))
    prop_sheet.save(tile_dir / "outpost_props_decor.png")
    (tile_dir / "outpost_props_decor.json").write_text(
        json.dumps({"tileSize": [32, 32], "ppu": 32, "propCount": len(prop_names), "props": prop_names}, indent=2),
        encoding="utf-8",
    )

    # 5. Moebius Tiền Đồn Cháy 640x360 Seamless Parallax Layers
    generate_moebius_parallax(Path(r"d:\Project z\Assets\Art\Backgrounds\Outpost"))

    print("Generated Outpost 47-case Rule Tile (32x32), 5 surface variants, 4 darker BG walls, 18 props, and 4 Moebius 640x360 parallax layers.")


if __name__ == "__main__":
    main()
