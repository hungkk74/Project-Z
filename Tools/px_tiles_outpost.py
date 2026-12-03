"""Đợt 1 Tileset & 5-Layer Moebius Parallax Generator for 'Tiền Đồn Cháy' (Zero plain rectangles; 32x32 + 640x360)."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
    assert len(seen) == 47
    return seen


def _px(arr: np.ndarray, x: int, y: int, col: str, a: int = 255) -> None:
    h, w, _ = arr.shape
    if 0 <= x < w and 0 <= y < h:
        arr[y, x] = (*PALETTE_RGB[col], a)


def _rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: str, a: int = 255) -> None:
    h, w, _ = arr.shape
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(w, x1), min(h, y1)
    if cx0 < cx1 and cy0 < cy1:
        arr[cy0:cy1, cx0:cx1] = (*PALETTE_RGB[col], a)


def _poly(arr: np.ndarray, pts: list[tuple[float, float]], col: str, a: int = 255) -> None:
    im = Image.new("RGBA", (arr.shape[1], arr.shape[0]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(round(x), round(y)) for x, y in pts], fill=(*PALETTE_RGB[col], a))
    p_arr = np.array(im, dtype=np.uint8)
    m = p_arr[:, :, 3] > 0
    arr[m] = p_arr[m]


def _draw_cham_brick_tile(mask: int, variant_seed: int = 0, interior_mode: str = "standard") -> Image.Image:
    """Sculpt non-uniform 32x32 Chăm/Đông Sơn/Vael weathered tiles with deep 4-9px drifted sand, curved inner sand drifts, broken jutting stone edges, cracks, soot & roots."""
    arr = np.zeros((32, 32, 4), dtype=np.uint8)
    rng = random.Random(mask * 41 + variant_seed * 97 + hash(interior_mode) % 997)

    has_n, has_e, has_s, has_w = bool(mask & N), bool(mask & E), bool(mask & S), bool(mask & W)
    style = variant_seed % 5 if interior_mode == "standard" else -1

    # 1. Varied base masonry pattern (mixes thin Chăm courses, heavy cyclopean ashlar blocks, & weathered plaster!)
    _rect(arr, 0, 0, 32, 32, "sand_deep")
    if style == 1:
        # Irregular cyclopean sandstone blocks + cold dusk mortar instead of repeating 8px bricks!
        row_specs = [(0, 11, [17, 15]), (11, 13, [11, 21]), (24, 8, [14, 18])]
    elif style == 3:
        # Slim double Chăm temple terracotta courses
        row_specs = [(0, 6, [12, 20]), (6, 10, [18, 14]), (16, 6, [15, 17]), (22, 10, [13, 19])]
    else:
        row_specs = [(0, 8, [14, 18]), (8, 8, [19, 13]), (16, 8, [12, 20]), (24, 8, [16, 16])]

    for r_i, (y_cur, rh, widths) in enumerate(row_specs):
        x_cur = -((variant_seed * 5 + r_i * 7) % 9)
        b_i = 0
        while x_cur < 32:
            bw = widths[(b_i + variant_seed + r_i) % len(widths)]
            bx0 = max(0, x_cur + 1)
            bx1 = min(32, x_cur + bw)
            by0 = y_cur + 1
            by1 = min(32, y_cur + rh)
            x_cur += bw
            b_i += 1
            if bx1 <= bx0 + 1 or by1 <= by0 + 1:
                continue

            roll = rng.random()
            if interior_mode == "charred_rubble" or (style == 1 and roll < 0.45):
                body_c, lit_c, sh_c = "sand_umber", "coral_deep", "dusk_plum"
            elif style == 4 and roll < 0.40:
                body_c, lit_c, sh_c = "vael_bronze_dark", "vael_khaki_dark", "dusk_night"
            elif roll < 0.30:
                body_c, lit_c, sh_c = "coral_deep", "coral_mid", "dusk_plum"
            elif roll < 0.68:
                body_c, lit_c, sh_c = "coral_mid", "coral_lit", "sand_deep"
            else:
                body_c, lit_c, sh_c = "sand_ochre", "sand_copper", "sand_umber"

            _rect(arr, bx0, by0, bx1, by1, body_c)
            _rect(arr, bx0, by0, max(bx0, bx1 - 1), by0 + 1, lit_c)
            _rect(arr, bx0, by0, bx0 + 1, by1, lit_c)
            if by1 > by0 + 2:
                _rect(arr, bx0 + 1, by1 - 1, bx1, by1, sh_c)
                _rect(arr, bx1 - 1, by0 + 1, bx1, by1, sh_c)

            if rng.random() < 0.55 and (bx1 - bx0) > 6 and (by1 - by0) > 4:
                px_c = bx0 + rng.randint(2, max(2, bx1 - bx0 - 4))
                _px(arr, px_c, by0 + 2, "ink_obsidian")
                _px(arr, px_c + 1, by0 + 3, "sand_deep")

    # 1b. Varied Rare Weathering Motifs across 47 RuleTiles (skip repeating 1-tile beams/pillars/flat walls so 20x8 never tiles identical spots in a row!)
    has_top_and_bot = has_n and has_s
    is_1tile_span = (not has_n and not has_s) or (not has_w and not has_e)
    is_flat_face = (
        (has_n and has_e and has_w and not has_s)
        or (has_s and has_e and has_w and not has_n)
        or (has_n and has_s and has_e and not has_w)
        or (has_n and has_s and has_w and not has_e)
    )
    allow_focal_motif = (interior_mode is not None) or (not is_1tile_span and not is_flat_face)
    if allow_focal_motif and (interior_mode == "cham_carved_relief" or variant_seed in (10, 22, 34, 42)):
        # Engraved Đông Sơn bronze-patina stone border or medallion fragment (varied Y & X!)
        bar_y = 10 + (variant_seed % 9)
        bx_s = 2 if variant_seed % 2 == 0 else 8
        bx_e = 26 if variant_seed % 2 == 0 else 30
        _rect(arr, bx_s, bar_y, bx_e, bar_y + 5, "sap_abyss")
        _rect(arr, bx_s + 1, bar_y + 1, bx_e - 1, bar_y + 4, "sand_deep")
        for mx in range(bx_s + 2, bx_e - 3, 5):
            _px(arr, mx + 1, bar_y + 2, "vael_brass" if variant_seed % 4 else "sand_gold")
            _px(arr, mx + 2, bar_y + 2, "sap_verdigris")
    elif allow_focal_motif and (interior_mode == "deep_fissure_crack" or variant_seed in (4, 17, 29, 39)):
        # Asymmetric diagonal structural crack + small varied lime plaster patch (different shapes/corners!)
        if variant_seed in (4, 29):
            px0, py0, pw, ph = (15, 11, 10, 9) if variant_seed == 4 else (5, 18, 12, 8)
            for py in range(py0, py0 + ph):
                p_start = px0 + ((py * 3 + variant_seed) % 3)
                p_end = px0 + pw - (py - py0) // 2 + int(math.cos(py * 0.7) * 2)
                for px_i in range(p_start, max(p_start + 1, p_end)):
                    _px(arr, px_i, py, "sand_gold" if px_i == p_end - 1 else "vael_khaki_dark")
        cx = 9 + (variant_seed * 3) % 14
        for cy in range(3, 29):
            cx += -1 if (cy + variant_seed) % 4 == 0 else (1 if (cy + variant_seed) % 7 == 0 else 0)
            _px(arr, cx, cy, "ink_obsidian")
            _px(arr, min(30, cx + 1), cy, "coral_peach")
    elif allow_focal_motif and (interior_mode == "burnt_ash_patch" or variant_seed in (8, 19, 31, 44)):
        # Weathered brick-course soot streaks hugging mortar seams (varied shape, zero repeating dark circle!)
        sx0 = 5 + (variant_seed * 5) % 14
        sy0 = 10 + (variant_seed * 3) % 12
        for y in range(max(4, sy0 - 4), min(28, sy0 + 5)):
            row_w = 5 if (y % 4 != 0) else 8
            shift = ((y - sy0) + variant_seed) % 3 - 1
            for x in range(max(2, sx0 + shift - row_w // 2), min(30, sx0 + shift + row_w)):
                if (x + y + variant_seed) % 3 != 0:
                    _px(arr, x, y, "dusk_plum" if abs(y - sy0) > 2 else "dusk_night")
        if has_top_and_bot and variant_seed in (8, 31):
            _px(arr, sx0 + 1, sy0, "sand_deep")
    elif allow_focal_motif and variant_seed in (3, 14, 25, 37):
        # Winding banyan root tendril with varied branching (only 4 varied instances!)
        rx_b = 7 + (variant_seed * 7) % 16
        dir_s = 1 if variant_seed % 2 == 0 else -1
        for ry in range(4, 30):
            rx = rx_b + int(round(math.sin(ry * 0.30 + variant_seed) * 2.5 * dir_s))
            _px(arr, rx, ry, "coral_mid")
            _px(arr, max(1, min(30, rx + 1)), ry, "ink_obsidian")
            if ry == 16 and 4 < rx < 27:
                for br in range(1, 5):
                    _px(arr, rx + br * dir_s, ry + br, "coral_deep")

    # 2. Exposed Top Surface (!N): BOLD uneven 4-9px wind-drifted sand cap + sand trickling into vertical mortar cracks + dry grass tufts!
    if not has_n:
        for x in range(32):
            trickle = 3 if (x + variant_seed * 3) % 13 == 0 else 0
            sand_h = 5 + int(round(math.sin(x * 0.30 + variant_seed) * 2.2 + math.cos(x * 0.62) * 1.3))
            sand_h = max(4, min(9, sand_h))
            for y in range(0, sand_h + trickle):
                if y < sand_h:
                    if y == 0:
                        _px(arr, x, y, "sand_cream" if x % 4 < 3 else "sand_gold")
                    elif y <= 2:
                        _px(arr, x, y, "sand_gold" if (x + y) % 4 != 0 else "sand_amber")
                    elif y < sand_h - 1:
                        _px(arr, x, y, "sand_amber" if x % 3 else "sand_copper")
                    else:
                        _px(arr, x, y, "sand_ochre")
                else:
                    _px(arr, x, y, "sand_ochre" if y < sand_h + 2 else "sand_umber")
            _px(arr, x, sand_h + trickle, "sand_deep")
            if x % 5 == 1 and sand_h + trickle + 1 < 32:
                _px(arr, x, sand_h + trickle + 1, "dusk_plum")
        # Occasional crisp 1px wind-cut indentation at top sand crest + dry desert scrub pixel
        for x_g in (6 + variant_seed % 5, 21 - variant_seed % 4):
            _px(arr, x_g, 0, "sand_cream", 0)
            if has_w and has_e:
                _px(arr, x_g + 2, 1, "sand_cream")
                _px(arr, x_g + 2, 0, "sand_gold")

    # 3. Exposed Bottom Soffit (!S): Deeply crumbled masonry teeth (1..5px) + hanging gnarled banyan root tendrils!
    if not has_s:
        for x in range(32):
            cut = rng.choice((1, 1, 2, 3, 4))
            for y in range(32 - cut, 32):
                arr[y, x] = (0, 0, 0, 0)
            y_bot = 31 - cut
            _px(arr, x, y_bot, "ink_obsidian")
            if y_bot - 1 >= 0:
                _px(arr, x, y_bot - 1, "sand_deep")
            if y_bot - 2 >= 0:
                _px(arr, x, y_bot - 2, "coral_deep")
        # Short hanging stone/root stalactite teeth on wide spans
        for rx_t in (8 + (variant_seed % 4), 22 - (variant_seed % 5)):
            for ky in range(28, 32):
                if arr[ky, rx_t, 3] == 0:
                    _px(arr, rx_t, ky, "ink_obsidian" if ky == 31 else "coral_deep")

    # 4. Exposed Left Edge (!W): Heavy jutting broken masonry blocks (keep r0 aligned at top corner so outer chamfer has 0 detached pixels!)
    if not has_w:
        for r_idx in range(4):
            y0_r, y1_r = r_idx * 8, r_idx * 8 + 8
            indent = [0, 4, 1, 5][(r_idx + variant_seed) % 4]
            if not has_n and r_idx == 0:
                indent = 0
            for y in range(y0_r, y1_r):
                row_ind = indent + (1 if (y % 4 == 3 and indent > 0) else 0)
                if arr[y, min(31, row_ind), 3] == 0:
                    continue
                for ix in range(row_ind):
                    arr[y, ix] = (0, 0, 0, 0)
                _px(arr, row_ind, y, "sand_gold" if not has_n and y < 7 else "coral_peach")
                if row_ind + 1 < 32 and arr[y, row_ind + 1, 3] > 0:
                    _px(arr, row_ind + 1, y, "sand_amber" if not has_n and y < 7 else "coral_lit")

    # 5. Exposed Right Edge (!E): Heavy broken dark masonry teeth (keep r0 aligned when !N so chamfer never detaches!)
    if not has_e:
        for r_idx in range(4):
            y0_r, y1_r = r_idx * 8, r_idx * 8 + 8
            indent = [1, 5, 0, 4][(r_idx * 3 + variant_seed + 1) % 4]
            if not has_n and r_idx == 0:
                indent = 0
            for y in range(y0_r, y1_r):
                row_ind = indent + (1 if (y % 5 == 2 and indent > 0) else 0)
                rx = 31 - row_ind
                if rx < 0 or arr[y, rx, 3] == 0:
                    continue
                for ix in range(rx + 1, 32):
                    arr[y, ix] = (0, 0, 0, 0)
                _px(arr, rx, y, "ink_obsidian")
                if rx - 1 >= 0:
                    _px(arr, rx - 1, y, "sand_deep")

    # 6. Outer Corners: Eroded Chamfered Sand/Brick Corner
    if not has_n and not has_w:
        _rect(arr, 0, 0, 4, 2, "ink_obsidian", 0)
        _rect(arr, 0, 0, 2, 4, "ink_obsidian", 0)
        _px(arr, 4, 0, "sand_cream")
        _px(arr, 3, 1, "sand_cream")
        _px(arr, 2, 2, "sand_gold")
        _px(arr, 1, 3, "sand_gold")
        _px(arr, 0, 4, "sand_amber")
    if not has_n and not has_e:
        _rect(arr, 28, 0, 32, 2, "ink_obsidian", 0)
        _rect(arr, 30, 0, 32, 4, "ink_obsidian", 0)
        _px(arr, 27, 0, "sand_gold")
        _px(arr, 28, 1, "sand_amber")
        _px(arr, 29, 2, "sand_ochre")
        _px(arr, 30, 3, "sand_deep")
        _px(arr, 31, 4, "ink_obsidian")

    # 7. Inner Concave Corners (!NW / !NE): Natural sweeping S-curve sand drift mound (up to 14x7px — NO stiff triangles!)
    if has_n and has_w and not (mask & NW):
        for x in range(14):
            curve_h = int(round(6.2 * math.exp(-(x * x) / 38.0)))
            if curve_h > 0:
                for yy in range(0, min(8, curve_h)):
                    _px(arr, x, yy, "sand_cream" if yy == 0 and x < 7 else ("sand_gold" if yy <= 2 else "sand_amber"))
                _px(arr, x, min(8, curve_h), "sand_deep")
        _px(arr, 3, 2, "sand_umber")
    if has_n and has_e and not (mask & NE):
        for k in range(14):
            x = 31 - k
            curve_h = int(round(6.2 * math.exp(-(k * k) / 38.0)))
            if curve_h > 0:
                for yy in range(0, min(8, curve_h)):
                    _px(arr, x, yy, "sand_cream" if yy == 0 and k < 7 else ("sand_gold" if yy <= 2 else "sand_amber"))
                _px(arr, x, min(8, curve_h), "sand_deep")
        _px(arr, 28, 2, "sand_umber")
    if has_s and has_w and not (mask & SW):
        _rect(arr, 0, 26, 5, 32, "dusk_plum")
        _rect(arr, 0, 28, 3, 32, "ink_obsidian")
        _px(arr, 4, 27, "coral_mid")
    if has_s and has_e and not (mask & SE):
        _rect(arr, 27, 26, 32, 32, "dusk_plum")
        _rect(arr, 29, 28, 32, 32, "ink_obsidian")
        _px(arr, 27, 27, "coral_mid")

    return Image.fromarray(arr, "RGBA")


def _draw_2x2_cham_relief(tile_dir: Path) -> list[Image.Image]:
    """Generate a large 2x2 (64x64) carved Chăm/Đông Sơn sandstone sun-bird medallion block split into 4 interior 32x32 tiles."""
    arr = np.zeros((64, 64, 4), dtype=np.uint8)
    _rect(arr, 0, 0, 64, 64, "sand_deep")
    # Carved stone slab frame with recessed relief medallion
    _rect(arr, 2, 2, 62, 62, "sand_umber")
    _rect(arr, 4, 4, 60, 60, "coral_deep")
    _rect(arr, 6, 6, 58, 58, "sand_ochre")
    _rect(arr, 6, 6, 58, 8, "sand_amber")
    _rect(arr, 6, 6, 8, 58, "sand_copper")
    _rect(arr, 56, 8, 58, 58, "sand_deep")
    _rect(arr, 8, 56, 58, 58, "sand_deep")
    # Engraved concentric Đông Sơn sun-star & radiating rays across the 2x2 center (32, 32)!
    cx, cy = 32, 32
    for y in range(10, 54):
        for x in range(10, 54):
            d = math.hypot(x - cx, y - cy)
            ang = math.atan2(y - cy, x - cx)
            if 18 <= d <= 21:
                _px(arr, x, y, "sand_deep" if (x + y) % 2 else "vael_brass")
            elif 11 <= d <= 16:
                ray = math.sin(ang * 12.0)
                if ray > 0.35:
                    _px(arr, x, y, "sand_gold" if x < cx else "vael_brass")
                else:
                    _px(arr, x, y, "coral_deep")
            elif 5 <= d < 11:
                _px(arr, x, y, "sap_verdigris" if d > 8 else "sand_amber")
            elif d < 5:
                _px(arr, x, y, "sand_gold" if x < cx and y < cy else "vael_brass")
    # Corner lotus corner rosettes & ancient diagonal structural fracture
    for rx, ry in [(12, 12), (51, 12), (12, 51), (51, 51)]:
        _rect(arr, rx - 3, ry - 3, rx + 4, ry + 4, "sap_abyss")
        _px(arr, rx, ry, "vael_brass")
        for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            _px(arr, rx + ox, ry + oy, "sap_verdigris")
    for k in range(14, 52):
        fx = k + int(math.sin(k * 0.28) * 2)
        fy = int(48 - k * 0.65)
        if 8 <= fx < 56 and 8 <= fy < 56:
            _px(arr, fx, fy, "ink_obsidian")
            _px(arr, fx, fy + 1, "sand_cream")
    im64 = Image.fromarray(arr, "RGBA")
    im64.save(tile_dir / "outpost_interior_2x2_cham.png")
    return [
        im64.crop((0, 0, 32, 32)),
        im64.crop((32, 0, 64, 32)),
        im64.crop((0, 32, 32, 64)),
        im64.crop((32, 32, 64, 64)),
    ]


def generate_interior_variants(tile_dir: Path) -> tuple[list[Image.Image], list[Image.Image]]:
    """Build 5 radically distinct non-repeating interior tiles (ZERO copy-paste brick grids!) + 2x2 Chăm/Đông Sơn relief."""
    tiles: list[Image.Image] = []

    # Variant 0: Irregular Cyclopean Sandstone Ashlar + Diagonal Fracture (no regular brick rows!)
    a0 = np.zeros((32, 32, 4), dtype=np.uint8)
    _rect(a0, 0, 0, 32, 32, "sand_deep")
    blocks = [
        (1, 1, 13, 10, "sand_umber", "sand_sienna"),
        (14, 1, 31, 14, "coral_deep", "coral_mid"),
        (1, 11, 9, 25, "coral_mid", "coral_lit"),
        (10, 15, 23, 31, "sand_ochre", "sand_copper"),
        (24, 15, 31, 26, "sand_umber", "sand_sienna"),
        (1, 26, 9, 31, "coral_deep", "sand_sienna"),
        (24, 27, 31, 31, "coral_deep", "coral_mid"),
    ]
    for bx0, by0, bx1, by1, body, lit in blocks:
        _rect(a0, bx0, by0, bx1, by1, body)
        _rect(a0, bx0, by0, bx1, by0 + 1, lit)
        _rect(a0, bx0, by0, bx0 + 1, by1, lit)
        _rect(a0, bx0, by1 - 1, bx1, by1, "dusk_plum")
    for k in range(3, 29):
        fx = k + int(math.sin(k * 0.45) * 2)
        fy = 30 - k
        _px(a0, fx, fy, "ink_obsidian")
        _px(a0, fx - 1, fy, "sand_gold")
    tiles.append(Image.fromarray(a0, "RGBA"))

    # Variant 1: Charred Vael Blast Wall & Riveted Brass Steam Conduit
    a1 = np.zeros((32, 32, 4), dtype=np.uint8)
    _rect(a1, 0, 0, 32, 32, "dusk_night")
    for y in range(32):
        for x in range(32):
            if (x * 7 + y * 13) % 11 == 0:
                _px(a1, x, y, "ink_obsidian")
            elif (x ^ y) % 9 == 0:
                _px(a1, x, y, "dusk_plum")
    # Glowing ember fissure cracks
    for ex, ey in [(4, 6), (5, 7), (6, 8), (7, 9), (8, 9), (6, 20), (7, 21), (8, 22), (9, 21)]:
        _px(a1, ex, ey, "fire_blood")
        _px(a1, ex + 1, ey, "fire_orange")
    # Vertical Vael riveted brass steam pipe & collar clamps
    _rect(a1, 18, 0, 24, 32, "vael_bronze_dark")
    _rect(a1, 19, 0, 22, 32, "vael_brass")
    _px(a1, 20, 0, "sand_gold")
    _rect(a1, 20, 0, 21, 32, "sand_gold")
    for cy_c in (6, 16, 26):
        _rect(a1, 16, cy_c, 26, cy_c + 3, "vael_iron_mid")
        _rect(a1, 16, cy_c, 26, cy_c + 1, "vael_iron_lit")
        _px(a1, 17, cy_c + 1, "sand_gold")
        _px(a1, 24, cy_c + 1, "vael_bronze_dark")
    tiles.append(Image.fromarray(a1, "RGBA"))

    # Variant 2: Đông Sơn Patinated Bronze-Drum Sun-Star & Lạc Bird Relief Tile
    a2 = np.zeros((32, 32, 4), dtype=np.uint8)
    _rect(a2, 0, 0, 32, 32, "sand_deep")
    _rect(a2, 2, 2, 30, 30, "sap_abyss")
    _rect(a2, 3, 3, 29, 29, "sap_verdigris")
    _rect(a2, 4, 4, 28, 28, "sap_abyss")
    # Outer sawtooth comb teeth ring + 8-ray Đông Sơn sun star + concentric bronze circles
    cx_d, cy_d = 16, 16
    for y in range(4, 28):
        for x in range(4, 28):
            d = math.hypot(x - cx_d, y - cy_d)
            ang = math.atan2(y - cy_d, x - cx_d)
            if 10.2 <= d <= 11.8:
                _px(a2, x, y, "vael_brass" if int((ang + math.pi) * 6) % 2 == 0 else "sap_verdigris")
            elif 6.0 <= d < 10.2:
                ray = math.cos(ang * 8.0)
                if ray > 0.38:
                    _px(a2, x, y, "sand_gold" if x <= cx_d else "vael_brass")
                elif 7.5 <= d <= 9.0:
                    _px(a2, x, y, "dusk_night")
            elif 3.5 <= d < 6.0:
                _px(a2, x, y, "vael_brass")
            elif d < 3.5:
                _px(a2, x, y, "sand_gold" if y < cy_d else "sand_amber")
    # Stylized corner Lạc-bird beak & tail chevrons
    for bx, by, dx_s, dy_s in [(6, 6, 1, 1), (25, 6, -1, 1), (6, 25, 1, -1), (25, 25, -1, -1)]:
        _px(a2, bx, by, "sand_gold")
        _px(a2, bx + dx_s, by, "vael_brass")
        _px(a2, bx, by + dy_s, "sap_jade")
    tiles.append(Image.fromarray(a2, "RGBA"))

    # Variant 3: Stratified Subsoil & Gnarled Banyan Roots with Bioluminescent Resin Bead
    a3 = np.zeros((32, 32, 4), dtype=np.uint8)
    _rect(a3, 0, 0, 32, 32, "sand_umber")
    # Undulating geological soil layers
    for x in range(32):
        y1 = 8 + int(math.sin(x * 0.25) * 2)
        y2 = 20 + int(math.cos(x * 0.22) * 2)
        _rect(a3, x, 0, x + 1, y1, "dusk_plum")
        _rect(a3, x, y1, x + 1, y1 + 2, "sand_sienna")
        _rect(a3, x, y2, x + 1, 32, "sand_deep")
    for px_s, py_s in [(6, 14), (24, 12), (9, 26), (25, 25)]:
        _rect(a3, px_s, py_s, px_s + 3, py_s + 2, "coral_deep")
        _px(a3, px_s, py_s, "sand_ochre")
    # Thick twisting diagonal banyan roots + emerald resin bead
    for ry in range(32):
        rx1 = int(12 + math.sin(ry * 0.28) * 4)
        rx2 = int(21 + math.cos(ry * 0.22) * 3)
        _rect(a3, rx1 - 1, ry, rx1 + 2, ry + 1, "ink_obsidian")
        _px(a3, rx1, ry, "coral_mid")
        _px(a3, rx1 - 1, ry, "coral_lit")
        _rect(a3, rx2 - 1, ry, rx2 + 1, ry + 1, "sand_deep")
        _px(a3, rx2, ry, "sand_copper")
    _px(a3, 13, 16, "sap_neon")
    _px(a3, 13, 17, "sap_jade")
    tiles.append(Image.fromarray(a3, "RGBA"))

    # Variant 4: 1920s Vael Riveted Iron Bulkhead Panel & Louvre Slats
    a4 = np.zeros((32, 32, 4), dtype=np.uint8)
    _rect(a4, 0, 0, 32, 32, "vael_iron_dark")
    _rect(a4, 2, 2, 30, 30, "vael_iron_mid")
    _rect(a4, 2, 2, 29, 4, "vael_iron_lit")
    _rect(a4, 2, 2, 4, 29, "vael_iron_lit")
    _rect(a4, 4, 28, 30, 30, "ink_obsidian")
    _rect(a4, 28, 4, 30, 30, "ink_obsidian")
    # Recessed ventilation louvre slats
    for sy in (8, 12, 16, 20, 24):
        _rect(a4, 7, sy, 25, sy + 2, "ink_obsidian")
        _rect(a4, 7, sy, 24, sy + 1, "dusk_indigo")
    # Corner & side brass mounting rivets
    for vx, vy in [(5, 5), (26, 5), (5, 26), (26, 26), (16, 5), (16, 26)]:
        _px(a4, vx, vy, "sand_gold")
        _px(a4, vx + 1, vy + 1, "vael_bronze_dark")
    tiles.append(Image.fromarray(a4, "RGBA"))

    sheet = Image.new("RGBA", (32 * len(tiles), 32), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * 32, 0))
    sheet.save(tile_dir / "outpost_interior_variants.png")
    cham_2x2 = _draw_2x2_cham_relief(tile_dir)
    return tiles, cham_2x2


def generate_ground_variants(tile_dir: Path) -> list[Image.Image]:
    """5 distinct 32x32 top surface variants."""
    top_mask = E | S | W | SE | SW
    names = ["sand_drift", "dongson_frieze", "scorched_hearth", "vael_iron_grate", "sap_fissure"]
    tiles: list[Image.Image] = []
    sheet = Image.new("RGBA", (32 * len(names), 32), (0, 0, 0, 0))
    for i, nm in enumerate(names):
        im = _draw_cham_brick_tile(top_mask, variant_seed=i + 15)
        arr = np.array(im, dtype=np.uint8)
        if nm == "dongson_frieze":
            _rect(arr, 2, 8, 30, 15, "sand_deep")
            _rect(arr, 3, 9, 29, 14, "sap_abyss")
            for x in range(4, 28, 6):
                _px(arr, x + 1, 10, "sap_verdigris")
                _px(arr, x + 2, 11, "vael_brass")
                _px(arr, x + 1, 12, "vael_brass")
                _px(arr, x + 3, 12, "sap_verdigris")
        elif nm == "scorched_hearth":
            _rect(arr, 7, 1, 24, 6, "sand_deep")
            _rect(arr, 9, 2, 22, 5, "ink_obsidian")
            for ex, ey, ec in [(11, 3, "fire_blood"), (14, 2, "fire_orange"), (17, 3, "fire_yellow"), (19, 4, "fire_blood")]:
                _px(arr, ex, ey, ec)
        elif nm == "vael_iron_grate":
            _rect(arr, 3, 1, 29, 7, "vael_iron_mid")
            _rect(arr, 3, 1, 24, 3, "vael_iron_lit")
            _rect(arr, 3, 6, 29, 8, "vael_iron_dark")
            for vx in (5, 16, 26):
                _px(arr, vx, 3, "vael_brass")
            for gx in range(8, 25, 4):
                _rect(arr, gx, 3, gx + 2, 6, "ink_obsidian")
        elif nm == "sap_fissure":
            for fx, fy, fc in [(15, 7, "sap_verdigris"), (16, 10, "sap_jade"), (17, 13, "sap_neon"), (16, 16, "sap_core"), (18, 20, "sap_jade")]:
                _px(arr, fx, fy, fc)
                _px(arr, fx - 1, fy + 1, "sap_abyss")
        t_im = Image.fromarray(arr, "RGBA")
        tiles.append(t_im)
        sheet.paste(t_im, (i * 32, 0))
    sheet.save(tile_dir / "outpost_ground_variants.png")
    return tiles


def generate_bg_walls(tile_dir: Path) -> list[Image.Image]:
    """4 cohesive dark recessed 32x32 architectural back-wall tiles strictly >= 2 tones darker than solid foreground."""
    tiles = []
    sheet = Image.new("RGBA", (128, 32), (0, 0, 0, 0))
    modes = ["recess_brick_a", "recess_brick_cracked", "recess_pilaster", "recess_timber_brace"]
    for i, nm in enumerate(modes):
        arr = np.zeros((32, 32, 4), dtype=np.uint8)
        _rect(arr, 0, 0, 32, 32, "dusk_night")
        for r_i, ry in enumerate((0, 8, 16, 24)):
            _rect(arr, 0, ry + 1, 32, ry + 7, "sand_deep")
            _rect(arr, 0, ry + 1, 32, ry + 2, "sand_umber")
            off = 4 if r_i % 2 == 0 else 12
            for jx in range(off, 32, 16):
                _rect(arr, jx, ry, jx + 1, ry + 8, "ink_obsidian")
        if nm == "recess_brick_cracked":
            for cy in range(3, 28):
                cx = 14 + int(math.sin(cy * 0.45) * 3)
                _px(arr, cx, cy, "ink_obsidian")
                _px(arr, cx + 1, cy, "sand_umber")
        elif nm == "recess_pilaster":
            _rect(arr, 10, 0, 22, 32, "sand_umber")
            _rect(arr, 10, 0, 12, 32, "coral_deep")
            _rect(arr, 20, 0, 22, 32, "ink_obsidian")
            for ry in (6, 16, 26):
                _rect(arr, 9, ry, 23, ry + 2, "dusk_plum")
        elif nm == "recess_timber_brace":
            _rect(arr, 0, 11, 32, 17, "sand_umber")
            _rect(arr, 0, 11, 32, 12, "coral_deep")
            _rect(arr, 0, 16, 32, 17, "ink_obsidian")
            for vx in (7, 23):
                _px(arr, vx, 14, "dusk_indigo")
        im = Image.fromarray(arr, "RGBA")
        tiles.append(im)
        sheet.paste(im, (i * 32, 0))
    sheet.save(tile_dir / "outpost_bg_walls_32x32.png")
    return tiles


def generate_moebius_5layer_parallax(out_dir: Path) -> list[Image.Image]:
    """5 true illustrated Moebius + Southeast Asian + 1920s Vael 640x360 parallax layers (NO flat blocks!)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = 640, 360

    # --- LAYER 0: Bầu trời Moebius, mặt trời hoàng hôn & dải mây điêu khắc ---
    sky = np.zeros((h, w, 4), dtype=np.uint8)
    stops = [(0.00, "sky_slate"), (0.34, "dusk_pastel"), (0.60, "sky_blush"), (0.84, "sky_peach"), (1.00, "sand_cream")]
    for y in range(h):
        t = y / (h - 1)
        si = next((i for i in range(len(stops) - 1) if stops[i][0] <= t <= stops[i + 1][0]), len(stops) - 2)
        t0, c0 = stops[si]
        t1, c1 = stops[si + 1]
        frac = (t - t0) / max(1e-5, t1 - t0)
        for x in range(w):
            col_nm = c1 if frac > _BAYER_4X4[y % 4, x % 4] else c0
            sky[y, x] = (*PALETTE_RGB[col_nm], 255)

    # Diagonal golden setting dusk shafts beaming from top-left (-35 deg)
    for ray_x0, rw in [(45, 36), (160, 58)]:
        for y in range(0, 290):
            x_center = ray_x0 + int(y * 0.52)
            for dx in range(-rw // 2, rw // 2):
                px = x_center + dx
                if 0 <= px < w and (px + y) % 2 == 0 and y < 240:
                    sky[y, px] = (*PALETTE_RGB["sand_cream"], 255) if abs(dx) < rw // 4 else (*PALETTE_RGB["sky_peach"], 255)

    # Setting desert solar halo (upper-left warm source matching directional lighting!)
    for y in range(28, 114):
        for x in range(62, 148):
            d = math.hypot(x - 105, y - 70)
            if d < 22:
                sky[y, x] = (*PALETTE_RGB["sand_cream"], 255)
            elif d < 28:
                sky[y, x] = (*PALETTE_RGB["sand_gold"], 255)
            elif d < 35 and (x + y) % 2 == 0:
                sky[y, x] = (*PALETTE_RGB["sky_peach"], 255)

    # Volumetric Cumulus Clouds with Rounded Billowing Crown Lobes, Sunlit Rim, & Soft Violet Shadow Belly!
    cloud_groups = [
        [(235, 76, 26, 14), (262, 66, 32, 20), (294, 72, 24, 15), (318, 78, 18, 10)],
        [(430, 96, 28, 15), (464, 84, 36, 22), (500, 90, 28, 16), (528, 98, 22, 11)],
        [(564, 58, 22, 13), (588, 50, 26, 17), (612, 58, 18, 11)],
    ]
    for group in cloud_groups:
        cl_mask = np.zeros((h, w), dtype=bool)
        base_y = max(cy + 4 for _, cy, _, _ in group)
        for cx_l, cy_l, rx_l, ry_l in group:
            for py in range(max(0, cy_l - ry_l), min(h, base_y + 1)):
                for px in range(cx_l - rx_l, cx_l + rx_l + 1):
                    if ((px - cx_l) / rx_l) ** 2 + ((py - cy_l) / ry_l) ** 2 <= 1.0:
                        cl_mask[py, px % w] = True
        for py in range(15, base_y + 2):
            for px in range(w):
                if not cl_mask[py, px]:
                    continue
                up_air = py > 0 and not cl_mask[py - 1, px]
                left_air = not cl_mask[py, (px - 1) % w]
                down_air = py < h - 1 and not cl_mask[py + 1, px]
                if up_air or left_air:
                    _px(sky, px, py, "sand_cream")
                elif py > base_y - 4 or down_air:
                    _px(sky, px, py, "dusk_lavender")
                elif py > base_y - 8:
                    _px(sky, px, py, "dusk_pastel")
                elif px > 0 and cl_mask[py, (px - 1) % w] and (not cl_mask[max(0, py - 2), (px - 2) % w]):
                    _px(sky, px, py, "sand_gold")
                else:
                    _px(sky, px, py, "sky_peach")
    l0 = Image.fromarray(sky, "RGBA")
    l0.save(out_dir / "outpost_parallax_layer0_sky.png")

    # --- LAYER 1 (XA): Hẻm núi đá trầm tích nhiều tầng (Moebius), Cầu cạn gãy & Tháp Chăm nhiều tầng mái/phù điêu ---
    l1_arr = np.zeros((h, w, 4), dtype=np.uint8)
    # Eroded flat-topped Moebius mesas & canyon cliffs (stepped plateaus, gullies, sunlit left cliff faces!)
    mesa_prof = [
        (0, 232), (24, 212), (46, 208), (52, 184), (96, 184), (104, 198), (128, 202), (144, 224),
        (184, 224), (192, 174), (242, 172), (254, 190), (288, 218), (344, 218), (364, 192),
        (398, 190), (416, 210), (526, 208), (542, 176), (598, 174), (612, 196), (640, 226),
    ]
    _poly(l1_arr, mesa_prof + [(640, h), (0, h)], "dusk_lavender")
    # Faceted sunlit left canyon escarpments + geological sedimentary strata lines
    for x0, y0, x1, y1 in [(52, 184, 96, 238), (192, 174, 236, 238), (364, 192, 396, 238), (542, 176, 586, 238)]:
        _poly(l1_arr, [(x0, y0), (x1, y0 + 2), (x1 - 12, y1), (x0 - 8, y1)], "dusk_pastel")
    for sy in (188, 198, 210, 222, 234):
        for x in range(0, w, 2):
            if l1_arr[sy, x, 3] > 0 and (x // 16 + sy) % 3 != 0:
                _px(l1_arr, x, sy, "dusk_plum")
                if sy == 198:
                    _px(l1_arr, x, sy - 1, "sky_peach")

    # Colossal Viaduct Bridge (x=180..540) with broken collapsed span & tall semicircular arches!
    for seg_x0, seg_x1 in [(184, 344), (382, 540)]:  # Gap at 344..382 shows shattered span!
        _rect(l1_arr, seg_x0, 156, seg_x1, 246, "dusk_lavender")
        _rect(l1_arr, seg_x0, 154, seg_x1, 159, "sky_peach")
        _rect(l1_arr, seg_x0, 161, seg_x1, 163, "dusk_plum")
    # Jagged stone fracture ends at broken aqueduct span (344 & 382)
    for dy, indent in enumerate([0, 2, 1, 4, 2, 6, 3, 5]):
        _rect(l1_arr, 344, 156 + dy * 4, 344 + indent, 160 + dy * 4, "dusk_lavender")
        _rect(l1_arr, 382 - indent, 156 + dy * 4, 382, 160 + dy * 4, "dusk_pastel")
    # Open Arches + recessed bevel piers
    for ax in [214, 266, 318, 412]:
        for y in range(174, 248):
            for x in range(ax - 17, ax + 18):
                if (y >= 191) or ((x - ax) ** 2 + (y - 191) ** 2 <= 289):
                    l1_arr[y, x] = (0, 0, 0, 0)
        _rect(l1_arr, ax - 19, 191, ax - 17, 246, "dusk_plum")

    # Detailed Cham Sanctuary Kalan Tower on Right Plateau (x=470..568)
    tx = 514
    # Two-tier molded sandstone plinth (bệ)
    _poly(l1_arr, [(tx - 48, 224), (tx + 48, 224), (tx + 54, 248), (tx - 54, 248)], "dusk_plum")
    _rect(l1_arr, tx - 48, 222, tx + 48, 225, "dusk_pastel")
    _rect(l1_arr, tx - 38, 214, tx + 38, 224, "dusk_lavender")
    # Sanctuary core + recessed sandstone pilasters + horizontal Dong Son / Cham relief moldings
    _rect(l1_arr, tx - 30, 152, tx + 30, 214, "dusk_plum")
    _rect(l1_arr, tx - 30, 152, tx - 10, 214, "dusk_lavender")
    for px_c in (tx - 24, tx - 14, tx + 12, tx + 22):
        _rect(l1_arr, px_c, 156, px_c + 4, 214, "dusk_pastel" if px_c < tx else "dusk_indigo")
    for fy in (162, 184, 206):
        _rect(l1_arr, tx - 32, fy, tx + 32, fy + 3, "dusk_pastel")
    _poly(l1_arr, [(tx - 10, 214), (tx - 10, 180), (tx, 166), (tx + 10, 180), (tx + 10, 214)], "dusk_indigo")
    # 3 Stepped Pagoda Eaves (tầng mái thu nhỏ) + Upturned Leaf Antefixes + Lotus Spire!
    for ty, tw, th in [(134, 26, 18), (116, 19, 18), (98, 12, 18), (78, 5, 20)]:
        _poly(l1_arr, [(tx - tw - 4, ty + th), (tx - tw + 2, ty), (tx + tw - 2, ty), (tx + tw + 4, ty + th)], "dusk_plum")
        _poly(l1_arr, [(tx - tw - 4, ty + th), (tx - tw + 2, ty), (tx - 1, ty), (tx - 1, ty + th)], "dusk_lavender")
        _rect(l1_arr, tx - tw - 3, ty + th - 2, tx + 1, ty + th, "sky_peach")
        _poly(l1_arr, [(tx - tw - 7, ty + th - 1), (tx - tw - 2, ty + th - 8), (tx - tw + 1, ty + th)], "dusk_pastel")
        _poly(l1_arr, [(tx + tw + 7, ty + th - 1), (tx + tw + 2, ty + th - 8), (tx + tw - 1, ty + th)], "dusk_plum")
    _rect(l1_arr, tx - 1, 68, tx + 2, 79, "sky_peach")
    l1 = Image.fromarray(l1_arr, "RGBA")
    l1.save(out_dir / "outpost_parallax_layer1_far.png")

    # --- LAYER 2 (GIỮA-XA): Khu khoan Hãng Vael 1920s (giàn thép + lò hơi + ống đồng) & Lò gạch cháy tỏa cụm khói dither ---
    l2_arr = np.zeros((h, w, 4), dtype=np.uint8)
    for x in range(w):
        ry = int(258 + math.sin(x * 0.015) * 14 + math.cos(x * 0.04) * 5)
        _rect(l2_arr, x, ry, x + 1, h, "dusk_indigo")
        _rect(l2_arr, x, ry, x + 1, ry + 2, "sand_sienna")

    # 1920s Vael Colonial Steel Lattice Derrick + Steam Boiler Shed + Smokestack + Brass Piping
    dx_c = 152
    im_l2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im_l2)
    # Corrugated Steam Boiler House left of derrick (x=88..126, y=224..256)
    dd.rectangle([88, 224, 126, 256], fill=(*PALETTE_RGB["vael_iron_dark"], 255))
    dd.polygon([(84, 224), (107, 212), (130, 224)], fill=(*PALETTE_RGB["vael_iron_mid"], 255))
    dd.rectangle([94, 182, 102, 216], fill=(*PALETTE_RGB["vael_iron_mid"], 255))  # Smokestack
    dd.rectangle([93, 188, 103, 191], fill=(*PALETTE_RGB["vael_brass"], 255))
    dd.line([(102, 232), (136, 232)], fill=(*PALETTE_RGB["vael_brass"], 255), width=3)  # Steam pipe
    # Steel Lattice Derrick + Boom + Guy Cables
    dd.line([(dx_c - 28, 260), (dx_c - 10, 126)], fill=(*PALETTE_RGB["vael_iron_mid"], 255), width=3)
    dd.line([(dx_c + 28, 260), (dx_c + 10, 126)], fill=(*PALETTE_RGB["vael_iron_dark"], 255), width=3)
    dd.line([(dx_c - 30, 260), (dx_c - 10, 126)], fill=(*PALETTE_RGB["vael_khaki_dark"], 255), width=1)
    for ly_b, hw_b in [(230, 23), (200, 18), (170, 14), (140, 11)]:
        ny_b, nhw = ly_b - 30, hw_b - 4
        dd.line([(dx_c - hw_b, ly_b), (dx_c + hw_b, ly_b)], fill=(*PALETTE_RGB["vael_iron_dark"], 255), width=2)
        dd.line([(dx_c - hw_b, ly_b), (dx_c + nhw, ny_b)], fill=(*PALETTE_RGB["vael_iron_mid"], 255), width=1)
        dd.line([(dx_c + hw_b, ly_b), (dx_c - nhw, ny_b)], fill=(*PALETTE_RGB["vael_iron_dark"], 255), width=1)
    dd.rectangle([dx_c - 14, 120, dx_c + 14, 127], fill=(*PALETTE_RGB["vael_iron_dark"], 255))
    dd.ellipse([dx_c - 7, 110, dx_c + 7, 124], outline=(*PALETTE_RGB["vael_brass"], 255), width=2)
    dd.line([(dx_c + 6, 122), (dx_c + 46, 102)], fill=(*PALETTE_RGB["vael_iron_mid"], 255), width=2)
    dd.line([(dx_c - 10, 126), (dx_c - 64, 255)], fill=(*PALETTE_RGB["vael_iron_dark"], 255), width=1)
    l2_arr = np.maximum(l2_arr, np.array(im_l2, dtype=np.uint8))

    # Visible Burning Ruin Furnace Hearth at (260, 258) emitting Organic Wavy Wind-Torn Smoke (global rim + dithered wisps, zero circle balls!)
    _poly(l2_arr, [(244, 268), (248, 246), (274, 246), (278, 268)], "sand_deep")
    _rect(l2_arr, 254, 252, 268, 260, "fire_blood")
    _rect(l2_arr, 256, 254, 264, 259, "fire_orange")
    puff_clusters = [
        (260, 244, 12, 1.1), (255, 232, 14, 2.3), (266, 222, 13, 0.7),
        (262, 208, 16, 3.1), (274, 196, 16, 1.9), (269, 180, 18, 4.2),
        (283, 165, 17, 0.4), (295, 148, 18, 2.8), (285, 132, 15, 5.1),
        (305, 118, 17, 1.3), (320, 100, 15, 3.7), (312, 84, 12, 0.9),
        (335, 74, 13, 2.6), (348, 56, 10, 4.4),
    ]
    smoke_mask = np.zeros((h, w), dtype=bool)
    smoke_spine = np.zeros(h, dtype=np.float32)
    for y in range(40, 252):
        p_h = (252 - y) / 212.0
        smoke_spine[y] = 260.0 + p_h * 84.0 + math.sin(y * 0.045) * 9.0
    for cx_p, cy_p, rad_p, seed_p in puff_clusters:
        r_box = int(rad_p * 1.4) + 2
        for py in range(max(0, cy_p - r_box), min(h, cy_p + r_box + 1)):
            for px in range(max(0, cx_p - r_box), min(w, cx_p + r_box + 1)):
                dx, dy = px - cx_p, py - cy_p
                theta = math.atan2(dy, dx)
                turb = 0.80 + 0.22 * math.sin(3 * theta + seed_p) + 0.14 * math.cos(5 * theta - seed_p * 1.7)
                eff_r = rad_p * turb
                if dx * dx + dy * dy <= eff_r * eff_r:
                    smoke_mask[py, px] = True
    # Fill unified smoke volume with global top-left dusk/fire light & Bayer dithered edge fade!
    for py in range(40, 255):
        xs = np.where(smoke_mask[py])[0]
        if len(xs) == 0:
            continue
        x_left, x_right = int(xs[0]), int(xs[-1])
        width_row = max(1, x_right - x_left)
        for px in xs:
            u = (px - x_left) / width_row
            edge_dist = min(px - x_left, x_right - px)
            if (py < 100 or edge_dist <= 1) and _BAYER_4X4[py % 4, px % 4] > (0.45 if py < 100 else 0.72):
                continue
            if py > 224:
                c_sm = "fire_orange" if u < 0.42 else ("fire_blood" if u < 0.75 else "dusk_plum")
            elif u < 0.20 or (edge_dist <= 3 and u < 0.35):
                c_sm = "fire_orange" if py > 180 else "sand_amber"
            elif u < 0.56:
                c_sm = "dusk_plum" if py > 110 else "dusk_lavender"
            else:
                c_sm = "dusk_indigo" if py > 115 else "dusk_plum"
            _px(l2_arr, px, py, c_sm)
    # Floating rising orange embers above hearth
    for ex, ey in [(252, 222), (268, 204), (275, 178), (286, 158)]:
        _px(l2_arr, ex, ey, "fire_yellow")
    l2 = Image.fromarray(l2_arr, "RGBA")
    l2.save(out_dir / "outpost_parallax_layer2_mid_far.png")

    # --- LAYER 3 (GIỮA-GẦN): Tàn tích cổng gạch Chăm tỉ lệ nhỏ trung cảnh + Dải đất đá sỏi cỏ khô ---
    l3_arr = np.zeros((h, w, 4), dtype=np.uint8)
    for x in range(w):
        gy = int(288 + math.sin(x * 0.025 + 1.2) * 8 + math.cos(x * 0.08) * 3)
        _rect(l3_arr, x, gy, x + 1, h, "sand_umber")
        _rect(l3_arr, x, gy, x + 1, gy + 3, "coral_mid")
        _rect(l3_arr, x, gy, x + 1, gy + 1, "sand_amber")
        # Horizontal sandstone wind ripples across Layer 3 floor strip
        for ry_d in (gy + 10, gy + 24, gy + 40):
            if ry_d < h and (x // 8 + ry_d) % 3 != 0:
                _px(l3_arr, x, ry_d + int(math.sin(x * 0.09) * 2), "sand_deep" if (x % 4) else "sand_sienna")

    # Scatter gravel stones & dry scrub tufts across Layer 3 foreground slope
    rng_l3 = random.Random(303)
    for _ in range(55):
        sx = rng_l3.randint(6, w - 10)
        sy = rng_l3.randint(296, h - 8)
        sw_st = rng_l3.randint(3, 7)
        sh_st = rng_l3.randint(2, 4)
        _rect(l3_arr, sx, sy, sx + sw_st, sy + sh_st, "sand_deep")
        _rect(l3_arr, sx, sy, sx + sw_st - 1, sy + 1, "coral_mid" if sx % 2 else "sand_ochre")
    for tx_g in range(18, w - 20, 46):
        gy_g = int(288 + math.sin(tx_g * 0.025 + 1.2) * 8) + rng_l3.randint(3, 18)
        for blade in (-2, 0, 2):
            bh = rng_l3.randint(5, 9)
            for k in range(bh):
                _px(l3_arr, tx_g + blade + k // 2, gy_g - k, "sand_gold" if k > bh - 3 else "sand_ochre")

    # Scaled-Down Midground Shattered Outpost Arch (smaller 5x4 bricks matching midground scale!)
    for bx_p in range(374, 514, 6):
        # Crumbled arch silhouette roofline
        roof_y = int(206 + math.sin((bx_p - 374) * 0.065) * 14 + ((bx_p * 7) % 11) - 5)
        if 420 <= bx_p <= 468:
            roof_y = max(roof_y, 214)
        _rect(l3_arr, bx_p, roof_y, bx_p + 6, 293, "sand_deep")
        for r_y in range(roof_y, 290, 4):
            row_n = r_y // 4
            off = 0 if row_n % 2 == 0 else 3
            col_b = "coral_mid" if bx_p < 405 else ("coral_deep" if (bx_p + row_n) % 3 else "sand_umber")
            _rect(l3_arr, bx_p + (1 if off == 0 else 0), r_y + 1, bx_p + 5, min(292, r_y + 3), col_b)
            _px(l3_arr, bx_p + 1, r_y + 1, "coral_lit" if bx_p < 402 else "coral_mid")
    # Open jagged archway cutout with visible deep stone soffit ring
    for y in range(228, 295):
        for x in range(422, 466):
            dist = (x - 444) ** 2 + (y - 246) ** 2
            if y >= 246 or dist <= 484:
                l3_arr[y, x] = (0, 0, 0, 0)
            elif dist <= 576 and y < 246:
                _px(l3_arr, x, y, "ink_obsidian")
    _rect(l3_arr, 370, 282, 424, 293, "sand_umber")
    _rect(l3_arr, 464, 282, 518, 293, "sand_umber")
    for dx_m, mw, mh in [(384, 26, 10), (506, 28, 11)]:
        for x in range(dx_m - mw, dx_m + mw + 1):
            u = (x - dx_m) / mw
            dh = int(mh * (1.0 - u * u) ** 1.4)
            for y in range(293 - dh, 293):
                _px(l3_arr, x, y, "sand_gold" if y < 293 - dh + 2 else ("sand_amber" if x < dx_m + 3 else "sand_ochre"))
    l3 = Image.fromarray(l3_arr, "RGBA")
    l3.save(out_dir / "outpost_parallax_layer3_mid_near.png")

    # --- LAYER 4 (GẦN): Mỏm đá vòm lớp gần để rễ đa bám + Dải đất tiền cảnh gồ ghề đầy đá, sỏi, cỏ khô ---
    im_l4 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d4 = ImageDraw.Draw(im_l4)

    # Solid Near-Layer Overhead Stone Bridge / Cliffs at Top-Left & Top-Right so Banyan Roots ANCHOR to physical rock!
    l4_base = np.zeros((h, w, 4), dtype=np.uint8)
    # Vary scorched & peeling tiles cleanly so even distant occurrences have rotated/mirrored cracks (zero copy-paste!)
    # Texture the Top-Left & Top-Right Near-Layer Overhanging Rock Cliffs (Layer 4) so they aren't flat dark shapes!
    _poly(l4_base, [(0, 0), (112, 0), (96, 24), (72, 34), (48, 42), (18, 48), (0, 64)], "ink_obsidian")
    _poly(l4_base, [(0, 0), (104, 0), (88, 20), (64, 30), (38, 38), (10, 44), (0, 56)], "sand_deep")
    _poly(l4_base, [(0, 0), (64, 0), (48, 16), (22, 24), (0, 32)], "coral_deep")
    for rx, ry, rw, rh in [(8, 8, 26, 8), (44, 4, 22, 7), (14, 24, 20, 6), (62, 14, 18, 5)]:
        _rect(l4_base, rx, ry, rx + rw, ry + rh, "sand_umber")
        _rect(l4_base, rx, ry, rx + rw - 3, ry + 2, "coral_mid")
    _poly(l4_base, [(w - 118, 0), (w, 0), (w, 68), (w - 22, 48), (w - 58, 42), (w - 86, 30), (w - 104, 18)], "ink_obsidian")
    _poly(l4_base, [(w - 108, 0), (w, 0), (w, 60), (w - 20, 42), (w - 54, 34), (w - 82, 22), (w - 98, 12)], "sand_deep")
    _poly(l4_base, [(w - 94, 0), (w - 40, 0), (w - 58, 18), (w - 84, 16)], "coral_mid")
    for rx, ry, rw, rh in [(w - 86, 6, 22, 7), (w - 50, 12, 26, 8), (w - 72, 22, 18, 6)]:
        _rect(l4_base, rx, ry, rx + rw, ry + rh, "sand_umber")
        _rect(l4_base, rx, ry, rx + rw - 4, ry + 2, "coral_lit")

    # Uneven Textured Foreground Ground Shelf along bottom (y=328..360) with rocks, pebbles, cracks, dry grass!
    for x in range(w):
        fy = int(332 + math.sin(x * 0.04) * 5 + math.cos(x * 0.13) * 2)
        _rect(l4_base, x, fy, x + 1, h, "sand_deep")
        _rect(l4_base, x, fy, x + 1, fy + 2, "sand_ochre")
        _rect(l4_base, x, fy + 2, x + 1, fy + 5, "sand_umber")
    rng_l4 = random.Random(404)
    # Angular foreground rocks & gravel scatter across foreground shelf
    for _ in range(48):
        rx = rng_l4.randint(4, w - 12)
        ry = rng_l4.randint(330, h - 6)
        rw, rh = rng_l4.randint(4, 12), rng_l4.randint(3, 6)
        _rect(l4_base, rx, ry, rx + rw, ry + rh, "ink_obsidian")
        _rect(l4_base, rx + 1, ry + 1, rx + rw - 1, ry + rh - 1, "coral_deep" if rx % 2 else "sand_umber")
        _rect(l4_base, rx + 1, ry + 1, rx + max(2, rw - 2), ry + 2, "coral_lit" if rx % 3 == 0 else "sand_copper")
    # Sunlit/windblown dry desert grass tufts along foreground embankment
    for gx_b in range(14, w - 14, 38):
        gy_b = int(332 + math.sin(gx_b * 0.04) * 5) + rng_l4.randint(1, 10)
        for bi in (-3, -1, 1, 3):
            bh = rng_l4.randint(6, 12)
            for k in range(bh):
                _px(l4_base, gx_b + bi + k // 2, gy_b - k, "sand_gold" if k >= bh - 2 else ("sand_amber" if k >= bh // 2 else "sand_umber"))

    im_l4 = Image.fromarray(l4_base, "RGBA")
    d4 = ImageDraw.Draw(im_l4)

    # Multi-strand gnarled banyan roots sprouting DIRECTLY from those top cliff/bridge ruins!
    def _draw_banyan_root(x0: int, y_start: int, y_end: int, base_w: int, amp: float, phase: float) -> None:
        pts_c = []
        for yr in range(y_start, y_end, 4):
            prog = (yr - y_start) / max(1, y_end - y_start)
            xc = x0 + int(math.sin(yr * 0.055 + phase) * amp + math.cos(yr * 0.14) * (amp * 0.35))
            w_cur = max(1, int(base_w * (1.0 - prog * 0.65)))
            pts_c.append((xc, yr, w_cur))
        for i in range(len(pts_c) - 1):
            x_a, y_a, w_a = pts_c[i]
            x_b, y_b, _ = pts_c[i + 1]
            d4.line([(x_a, y_a), (x_b, y_b)], fill=(*PALETTE_RGB["ink_obsidian"], 255), width=w_a + 2)
            d4.line([(x_a, y_a), (x_b, y_b)], fill=(*PALETTE_RGB["sand_deep"], 255), width=w_a)
            d4.line([(x_a - max(1, w_a // 2), y_a), (x_b - max(1, w_a // 2), y_b)], fill=(*PALETTE_RGB["coral_mid"], 255), width=max(1, w_a // 3))
        if len(pts_c) > 4:
            mid_x, mid_y, mid_w = pts_c[len(pts_c) // 2]
            d4.line([(mid_x, mid_y), (mid_x + int(amp * 1.3), mid_y + 34), (mid_x + int(amp * 1.0), mid_y + 62)], fill=(*PALETTE_RGB["sand_deep"], 255), width=max(1, mid_w // 2))

    # Roots cleanly anchored into top-left rock overhang (y=24..36) & top-right cliff (y=28..38)
    _draw_banyan_root(30, 32, 178, 10, 11.0, 0.2)
    _draw_banyan_root(62, 24, 134, 6, 8.0, 1.5)
    _draw_banyan_root(586, 32, 192, 11, 12.0, 2.4)
    _draw_banyan_root(616, 40, 146, 7, 8.0, 0.7)

    # Foreground sandbags, charred wood stakes & tattered wind-whipped banner anchored in foreground rocky earth!
    for bx_s, by_s in [(24, 332), (44, 330), (62, 336), (34, 318), (52, 320)]:
        d4.rounded_rectangle([bx_s, by_s, bx_s + 26, by_s + 14], radius=4, fill=(*PALETTE_RGB["sand_umber"], 255), outline=(*PALETTE_RGB["ink_obsidian"], 255))
        d4.line([(bx_s + 3, by_s + 2), (bx_s + 20, by_s + 2)], fill=(*PALETTE_RGB["sand_ochre"], 255), width=1)
    for x0, y0, x1, y1, sw in [(36, 355, 56, 286, 6), (66, 355, 86, 304, 5), (22, 355, 10, 314, 5)]:
        d4.line([(x0, y0), (x1, y1)], fill=(*PALETTE_RGB["ink_obsidian"], 255), width=sw + 2)
        d4.line([(x0, y0), (x1, y1)], fill=(*PALETTE_RGB["sand_deep"], 255), width=sw)
        d4.line([(x0 - 2, y0), (x1 - 2, y1)], fill=(*PALETTE_RGB["sand_copper"], 255), width=1)

    d4.line([(548, 356), (548, 264)], fill=(*PALETTE_RGB["ink_obsidian"], 255), width=4)
    d4.line([(547, 356), (547, 264)], fill=(*PALETTE_RGB["sand_ochre"], 255), width=1)
    d4.ellipse([545, 259, 551, 265], fill=(*PALETTE_RGB["vael_brass"], 255))
    d4.polygon([(549, 269), (604, 274), (586, 284), (602, 294), (572, 292), (582, 306), (549, 299)], fill=(*PALETTE_RGB["coral_deep"], 255))
    d4.polygon([(549, 269), (596, 274), (582, 282), (566, 282), (549, 288)], fill=(*PALETTE_RGB["fire_blood"], 255))
    d4.line([(549, 269), (600, 274)], fill=(*PALETTE_RGB["coral_peach"], 255), width=1)

    l4_arr = np.array(im_l4, dtype=np.uint8)
    for sx, sy, slen in [(105, 206, 26), (235, 148, 34), (376, 236, 28), (506, 172, 24)]:
        for k in range(slen):
            _px(l4_arr, sx + k, sy + int(math.sin(k * 0.25)), "sky_peach" if k % 2 == 0 else "sand_gold")
    for px_e, py_e in [(142, 272), (218, 248), (312, 296), (488, 252)]:
        _px(l4_arr, px_e, py_e, "fire_orange")
        _px(l4_arr, px_e + 1, py_e, "sand_gold")

    l4 = Image.fromarray(l4_arr, "RGBA")
    l4.save(out_dir / "outpost_parallax_layer4_near.png")
    return [l0, l1, l2, l3, l4]


def generate_props_and_terrain_20x8(tile_dir: Path, review_dir: Path) -> None:
    """Export all 47 Rule Tiles + interiors/variants and 20x8 Terrain Showcase (1x & 2x)."""
    masks = canonical_blob47_masks()
    rule_sheet = Image.new("RGBA", (8 * 32, 6 * 32), (0, 0, 0, 0))
    mask_to_tile: dict[int, Image.Image] = {}
    rule_meta = {"tileset": "Tiền Đồn Cháy", "tileSize": [32, 32], "ppu": 32, "ruleCount": 47, "masks": {}}
    for idx, mask in enumerate(masks):
        gx, gy = idx % 8, idx // 8
        t_im = _draw_cham_brick_tile(mask, variant_seed=idx)
        mask_to_tile[mask] = t_im
        rule_sheet.paste(t_im, (gx * 32, gy * 32))
        rule_meta["masks"][str(idx)] = mask
    rule_sheet.save(tile_dir / "outpost_ruletile_47.png")
    (tile_dir / "outpost_ruletile_47.json").write_text(json.dumps(rule_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    interiors, cham_2x2 = generate_interior_variants(tile_dir)
    gv_tiles = generate_ground_variants(tile_dir)
    bg_tiles = generate_bg_walls(tile_dir)
    (tile_dir / "outpost_ground_variants.json").write_text(
        json.dumps({"tileSize": [32, 32], "ppu": 32, "variants": ["sand_drift", "dongson_frieze", "scorched_hearth", "vael_iron_grate", "sap_fissure"], "interiorVariants": 5, "has2x2ChamRelief": True}, indent=2),
        encoding="utf-8",
    )

    # --- Assemble 20x8 Tile Terrain Showcase (640x256): Stairs (bậc), Pit (hố), Pillar (cột), Overhang (mép treo) + Non-repeating interiors! ---
    w_t, h_t = 20, 8
    grid = [[False] * w_t for _ in range(h_t)]
    # Make left bastion plateau broad across cols 2..5 at r=4 so (5..6, 3..4) are 100% solid interior for intact 2x2 Cham relief!
    for c in range(0, 6):
        top_r = max(3, 6 - (c // 2))
        for r in range(top_r, 8):
            grid[r][c] = True
    for c in range(2, 6):
        grid[3][c] = True
        grid[4][c] = True
    # 2. Pit / Chasm (cols 6..9, bottom charred slab at row 7)
    for c in range(6, 10):
        grid[7][c] = True
    # 3. Structural Cham Stone Column & Arch Roof (cols 10..12)
    for r in range(2, 8):
        grid[r][11] = True
        if r in (2, 7):
            grid[r][10] = True
            grid[r][12] = True
    # 4. Platform ground right (cols 13..19 floor at row 5..7 so interior row r=6..7 has deep earth & 2x2 relief!) + Cantilevered Overhang at row 2!
    for c in range(13, 20):
        for r in range(5, 8):
            grid[r][c] = True
    for c in range(14, 19):
        grid[2][c] = True
        if c == 18:
            grid[3][c] = True
            grid[4][c] = True

    def get_mask(r: int, c: int) -> int:
        def occ(rr: int, cc: int) -> bool:
            if cc < 0 or cc >= w_t or rr >= h_t:
                return True
            if rr < 0:
                return False
            return grid[rr][cc]
        m = 0
        fn, fe, fs, fw = occ(r - 1, c), occ(r, c + 1), occ(r + 1, c), occ(r, c - 1)
        if fn:
            m |= N
        if fe:
            m |= E
        if fs:
            m |= S
        if fw:
            m |= W
        if fn and fw and occ(r - 1, c - 1):
            m |= NW
        if fn and fe and occ(r - 1, c + 1):
            m |= NE
        if fs and fe and occ(r + 1, c + 1):
            m |= SE
        if fs and fw and occ(r + 1, c - 1):
            m |= SW
        return m

    # Re-load directly from saved outpost_ruletile_47.png & outpost_ruletile_47.json so 20x8 proves true sliced tilemap assembly!
    loaded_sheet = Image.open(tile_dir / "outpost_ruletile_47.png").convert("RGBA")
    loaded_meta = json.loads((tile_dir / "outpost_ruletile_47.json").read_text(encoding="utf-8"))
    sliced_mask_to_tile: dict[int, Image.Image] = {}
    for idx_s, m_val in loaded_meta["masks"].items():
        idx_i = int(idx_s)
        gx, gy = idx_i % 8, idx_i // 8
        sliced_mask_to_tile[int(m_val)] = loaded_sheet.crop((gx * 32, gy * 32, (gx + 1) * 32, (gy + 1) * 32))

    terrain_img = Image.new("RGBA", (w_t * 32, h_t * 32), (*PALETTE_RGB["dusk_pastel"], 255))
    d_bg = ImageDraw.Draw(terrain_img)
    d_bg.rectangle([0, 0, w_t * 32, 256], fill=(*PALETTE_RGB["sky_peach"], 255))
    for r in range(3, 7):
        for c in (10, 11, 12, 13, 14, 15, 16, 17):
            terrain_img.alpha_composite(bg_tiles[(r * 3 + c * 5) % 4], (c * 32, r * 32))

    # Place non-repeating interior & surface variants + tiles sliced directly from outpost_ruletile_47.png!
    cham_2x2_slots = {(5, 3): cham_2x2[0], (5, 4): cham_2x2[1], (6, 3): cham_2x2[2], (6, 4): cham_2x2[3]}
    cham_2x2_right = {(6, 15): cham_2x2[0], (6, 16): cham_2x2[1], (7, 15): cham_2x2[2], (7, 16): cham_2x2[3]}
    full_m = N | NE | E | SE | S | SW | W | NW
    placed_idx: dict[tuple[int, int], int] = {}
    for r in range(h_t):
        for c in range(w_t):
            if not grid[r][c]:
                continue
            m = get_mask(r, c)
            if (r, c) in cham_2x2_slots and m == full_m:
                tile = cham_2x2_slots[(r, c)]
            elif (r, c) in cham_2x2_right and m == full_m:
                tile = cham_2x2_right[(r, c)]
            elif m == full_m:
                # Guarantee distinct interior tile from both left & top neighbors!
                forbidden = {placed_idx.get((r, c - 1)), placed_idx.get((r - 1, c))}
                base_idx = (r * 3 + c * 2) % len(interiors)
                while base_idx in forbidden:
                    base_idx = (base_idx + 1) % len(interiors)
                placed_idx[(r, c)] = base_idx
                tile = interiors[base_idx]
                if ((r + c) % 4) == 1:
                    tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            elif r == 5 and c in (14, 15, 16, 17):
                tile = gv_tiles[(c - 14 + 1) % len(gv_tiles)]
            elif r == 7 and c in (6, 7, 8, 9):
                tile = gv_tiles[(c - 6) % len(gv_tiles)]
            else:
                tile = sliced_mask_to_tile[m]
            terrain_img.alpha_composite(tile, (c * 32, r * 32))

    review_dir.mkdir(parents=True, exist_ok=True)
    terrain_img.save(review_dir / "terrain_test_20x8_1x.png")
    terrain_2x = terrain_img.resize((w_t * 32 * 2, h_t * 32 * 2), Image.Resampling.NEAREST)
    terrain_2x.save(review_dir / "terrain_test_20x8_2x.png")
    showcase_dir = Path(r"d:\Project z\Assets\Art\Showcase")
    showcase_dir.mkdir(parents=True, exist_ok=True)
    terrain_2x.save(showcase_dir / "outpost_terrain_20x8_2x.png")


def main() -> None:
    tile_dir = Path(r"d:\Project z\Assets\Art\Tiles\Outpost")
    tile_dir.mkdir(parents=True, exist_ok=True)
    bg_dir = Path(r"d:\Project z\Assets\Art\Backgrounds\Outpost")
    review_dir = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\Dot1_Review")

    generate_props_and_terrain_20x8(tile_dir, review_dir)
    layers = generate_moebius_5layer_parallax(bg_dir)
    comp = layers[0].copy()
    for lyr in layers[1:]:
        comp.alpha_composite(lyr)
    comp.save(review_dir / "parallax_5layer_preview_1x.png")
    comp.resize((640 * 2, 360 * 2), Image.Resampling.NEAREST).save(review_dir / "parallax_5layer_preview_2x.png")
    print("Generated upgraded RuleTile47 (4-8px sand, broken edges, 4 interior variants), 20x8 Terrain Test, and 5-Layer Moebius Parallax.")


if __name__ == "__main__":
    main()
