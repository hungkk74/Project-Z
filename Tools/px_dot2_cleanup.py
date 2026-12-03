"""Zero-Boiling Per-Material LUT Decoder, Hand-Pixeled Craft Pass, VFX & Sel-Out for Đợt 2 Enemies & Bosses.

Fixed visual craft:
- Organic hash micro-clustering (eliminates diagonal zebra stripes on wood/cloth/crystal!)
- Hand-pixeled S-curved woven scarves & ragged tattered cloak hems for Kael & No39
- Clean continuous rotor motion blur & cohesive hovering drone silhouette (no loose dots, no ground stake)
- Crisp 4+ tone hue-shifted ramps, top-left sunlit highlights, selective outline, 41 master colors.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import ALLOWED_RGB_SET, PALETTE_RGB

ROOT = Path(r"d:\Project z")
RAW_ROOT = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw_dot2")

ENEMY_SPECS = [
    ("Enemies", "choidot_crawler_idle", "idle", 64, 64, 6, 8, [0.5, 0.0]),
    ("Enemies", "choidot_crawler_walk", "walk", 64, 64, 6, 10, [0.5, 0.0]),
    ("Enemies", "choidot_crawler_attack", "attack", 64, 64, 6, 12, [0.5, 0.0]),
    ("Enemies", "choidot_crawler_hurt", "hurt", 64, 64, 4, 10, [0.5, 0.0]),
    ("Enemies", "choidot_crawler_death", "death", 64, 64, 6, 10, [0.5, 0.0]),

    ("Enemies", "fire_beetle_idle", "idle", 64, 64, 6, 8, [0.5, 0.0]),
    ("Enemies", "fire_beetle_walk", "walk", 64, 64, 6, 12, [0.5, 0.0]),
    ("Enemies", "fire_beetle_attack", "attack", 64, 64, 6, 12, [0.5, 0.0]),
    ("Enemies", "fire_beetle_hurt", "hurt", 64, 64, 4, 10, [0.5, 0.0]),
    ("Enemies", "fire_beetle_death", "death", 64, 64, 6, 10, [0.5, 0.0]),

    ("Enemies", "raske_miniboss_idle", "idle", 96, 96, 6, 8, [0.5, 0.0]),
    ("Enemies", "raske_miniboss_walk", "walk", 96, 96, 6, 10, [0.5, 0.0]),
    ("Enemies", "raske_miniboss_attack", "attack", 96, 96, 6, 14, [0.5, 0.0]),
    ("Enemies", "raske_miniboss_hurt", "hurt", 96, 96, 4, 10, [0.5, 0.0]),
    ("Enemies", "raske_miniboss_death", "death", 96, 96, 6, 10, [0.5, 0.0]),

    ("Enemies", "vael_archer_idle", "idle", 64, 64, 6, 8, [0.5, 0.0]),
    ("Enemies", "vael_archer_walk", "walk", 64, 64, 6, 10, [0.5, 0.0]),
    ("Enemies", "vael_archer_hurt", "hurt", 64, 64, 4, 10, [0.5, 0.0]),
    ("Enemies", "vael_archer_attack", "attack", 96, 64, 6, 14, [0.5, 0.0]),
    ("Enemies", "vael_archer_death", "death", 96, 64, 6, 10, [0.5, 0.0]),

    ("Enemies", "vael_drone_idle", "idle", 64, 64, 6, 10, [0.5, 0.5]),
    ("Enemies", "vael_drone_move", "move", 64, 64, 6, 12, [0.5, 0.5]),
    ("Enemies", "vael_drone_attack", "attack", 64, 64, 6, 14, [0.5, 0.5]),
    ("Enemies", "vael_drone_hurt", "hurt", 64, 64, 4, 10, [0.5, 0.5]),
    ("Enemies", "vael_drone_death", "death", 64, 64, 6, 10, [0.5, 0.0]),
]

BOSS_SPECS = []
for b_nm, b_w, b_h in [
    ("zaru", 192, 144),
    ("boss_ch2_ironjaw", 224, 192),
    ("boss_ch3_kael", 128, 128),
    ("boss_ch4_no39", 128, 128),
    ("boss_ch5_rootcore", 256, 256),
]:
    for a_suf, a_nm, cnt, fps in [
        ("idle", "idle", 6, 8),
        ("attack1_windup", "windup", 4, 10),
        ("attack1", "attack1", 6, 14),
        ("attack2_windup", "windup", 4, 10),
        ("attack2", "attack2", 6, 14),
        ("hurt", "hurt", 4, 10),
        ("death", "death", 6, 10),
    ]:
        BOSS_SPECS.append(("Bosses", f"{b_nm}_{a_suf}", a_nm, b_w, b_h, cnt, fps, [0.5, 0.0]))

MAT_SELOUT_LIT: dict[str, str] = {
    "sand_mound": "sand_deep",
    "coral_bark": "sand_deep",
    "coral_thorn": "coral_deep",
    "dongson_verdigris": "sap_abyss",
    "chitin_dark": "ink_obsidian",
    "chitin_warm": "sand_deep",
    "ember_sac": "coral_deep",
    "crystal": "sap_abyss",
    "em_sap": "sap_verdigris",
    "em_fire": "fire_blood",
    "em_eye_white": "sand_umber",
    "vael_steel": "ink_obsidian",
    "vael_chrome": "cham_deep",
    "vael_khaki": "vael_bronze_dark",
    "vael_brass": "vael_bronze_dark",
    "vael_rust": "sand_deep",
    "vael_face_dark": "ink_obsidian",
    "blade_steel": "cham_deep",
    "cloth_indigo": "dusk_night",
    "cloth_terra": "sand_deep",
    "cloth_crimson": "coral_deep",
    "cloth_gold": "sand_sienna",
    "cloth_white": "dusk_indigo",
    "skin_warm": "sand_deep",
    "skin_pale": "dusk_indigo",
    "bone_ivory": "dusk_indigo",
    "leather": "ink_obsidian",
}


def _ihash(x: int, y: int) -> int:
    """Fast deterministic 2D coordinate hash in [0..255] with ZERO repetitive diagonal stripes."""
    xi, yi = int(x), int(y)
    n = ((xi * 374761393 + yi * 668265263) & 0xFFFFFFFF) ^ 0x5BF03635
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return (n ^ (n >> 16)) & 255


def decode_per_material(f_rgba: np.ndarray, id_rgba: np.ndarray, lut: dict) -> tuple[np.ndarray, np.ndarray]:
    h, w, _ = f_rgba.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    mm = np.full((h, w), -1, dtype=np.int16)
    mat_keys = list(lut["id_colors"].keys())
    id_pal = np.array([lut["id_colors"][k] for k in mat_keys], dtype=np.int32)
    ramps = [np.array(lut["ramps"][k], dtype=np.int32) for k in mat_keys]

    opaque = (f_rgba[:, :, 3] >= 128) & (id_rgba[:, :, 3] >= 128)
    if not opaque.any():
        return out, mm

    ys, xs = np.where(opaque)
    id_pts = id_rgba[ys, xs, :3].astype(np.int32)
    d_id = np.sum((id_pts[:, None, :] - id_pal[None, :, :]) ** 2, axis=2)
    m_idxs = np.argmin(d_id, axis=1)
    rgb_pts = f_rgba[ys, xs, :3].astype(np.int32)

    for k_i in np.unique(m_idxs):
        sel = m_idxs == k_i
        ramp_arr = ramps[k_i]
        pts_m = rgb_pts[sel]
        d_c = (
            (pts_m[:, None, 0] - ramp_arr[None, :, 0]) ** 2 * 3
            + (pts_m[:, None, 1] - ramp_arr[None, :, 1]) ** 2 * 4
            + (pts_m[:, None, 2] - ramp_arr[None, :, 2]) ** 2 * 2
        )
        c_idxs = np.argmin(d_c, axis=1)
        out[ys[sel], xs[sel], :3] = ramp_arr[c_idxs].astype(np.uint8)
        out[ys[sel], xs[sel], 3] = 255
        mm[ys[sel], xs[sel]] = int(k_i)
    return out, mm


def remove_small_specks(arr: np.ndarray, mm: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    h, w, _ = arr.shape
    alpha = arr[:, :, 3] == 255
    visited = np.zeros((h, w), dtype=bool)
    comps = []
    for y in range(h):
        for x in range(w):
            if alpha[y, x] and not visited[y, x]:
                stack = [(x, y)]
                visited[y, x] = True
                comp = []
                while stack:
                    cx, cy = stack.pop()
                    comp.append((cx, cy))
                    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nx, ny = cx + ox, cy + oy
                        if 0 <= nx < w and 0 <= ny < h and alpha[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            stack.append((nx, ny))
                comps.append(comp)
    if comps:
        biggest = max(len(c) for c in comps)
        out = arr.copy()
        nm = mm.copy()
        for comp in comps:
            if len(comp) <= 2 and biggest > 45:
                for x, y in comp:
                    out[y, x] = (0, 0, 0, 0)
                    nm[y, x] = -1
        return out, nm
    return arr, mm


def _detail_materials_and_clusters(
    arr: np.ndarray,
    mm: np.ndarray,
    mat_keys: list[str],
    lut: dict,
    sheet_name: str,
) -> np.ndarray:
    """Organic pixel-art cluster detailing & hue-shift relief locked to local material bounds (ZERO zebra stripes, ZERO boiling)."""
    out = arr.copy()
    h, w, _ = out.shape
    ramp_names: dict[str, list[str]] = lut["ramp_names"]
    opaque = out[:, :, 3] == 255
    if not opaque.any():
        return out

    idx_to_name = {i: k for i, k in enumerate(mat_keys)}
    color_idx_cache: dict[str, dict[tuple[int, int, int], int]] = {}
    for mk, r_list in ramp_names.items():
        color_idx_cache[mk] = {PALETTE_RGB[c]: idx for idx, c in enumerate(r_list)}

    def set_ramp(y: int, x: int, pal_k: str) -> None:
        out[y, x, :3] = PALETTE_RGB[pal_k]

    for m_idx in np.unique(mm):
        if m_idx < 0:
            continue
        mk = idx_to_name[int(m_idx)]
        if mk not in ramp_names:
            continue
        r_cols = ramp_names[mk]
        mys, mxs = np.where(mm == m_idx)
        if len(mxs) < 8:
            continue

        c_lut = color_idx_cache[mk]
        # Anchor material micro-details to active bottom edge so vertical alignment matches pixels rigidly
        op_ys = np.where(opaque)[0]
        base_x_m, base_y_m = w // 2, int(op_ys.max())
        cx_m, cy_m = float(mxs.mean()), float(mys.mean())

        if mk == "coral_bark":
            # Vertical gnarled wood grain clusters & short knot cracks (not long diagonal black bars!)
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                h_cell = _ihash(rx // 2, ry // 4)
                h_pix = _ihash(rx, ry // 2)
                if h_cell < 24 and step > 0 and (rx % 3 == 0):
                    # Subtle short vertical bark fissure (never thick solid diagonal stripes!)
                    set_ramp(y, x, r_cols[max(1, step - 1)] if step >= 2 else "coral_deep")
                elif h_cell > 228 and h_pix > 155 and step >= 2:
                    set_ramp(y, x, "coral_peach" if step == 3 else r_cols[min(3, step + 1)])

        elif mk in ("vael_steel", "vael_chrome"):
            # Panel boundaries on spaced horizontal/vertical blocks + brass rivets + micro-rust pits
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                bx, by = rx // 12, ry // 10
                in_x, in_y = rx % 12, ry % 10
                is_rivet = (in_x == 2 and in_y == 2) and ((_ihash(bx, by) & 3) != 0) and step >= 1
                is_rust = (_ihash(rx // 2, ry // 2) < 16) and step == 1
                is_panel_edge = (in_y == 0 and (in_x in (1, 2, 3, 4, 8, 9))) or (in_x == 0 and (in_y in (2, 3, 4, 6, 7)))
                if is_rivet:
                    set_ramp(y, x, "vael_brass" if mk == "vael_steel" else "sand_gold")
                elif is_rust:
                    set_ramp(y, x, "sand_ochre")
                elif is_panel_edge and step >= 1:
                    set_ramp(y, x, r_cols[max(0, step - 1)])

        elif mk == "vael_brass":
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                hv = _ihash(rx // 2, ry // 2)
                if hv < 20 and step <= 1:
                    set_ramp(y, x, "sap_verdigris")
                elif hv > 232 and step >= 2:
                    set_ramp(y, x, "sand_cream")

        elif mk == "vael_rust":
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                if _ihash(rx // 2, ry // 2) < 48:
                    set_ramp(y, x, "coral_deep" if step >= 2 else "vael_iron_dark")

        elif mk in ("vael_khaki", "cloth_indigo", "cloth_terra", "cloth_crimson", "cloth_gold"):
            # Delicate subtle cloth fold highlights & mid-shadow accents (no hard dark stripes over sculpted 3D pleats!)
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                pleat_x = rx + int(round(math.sin(ry * 0.22) * 1.2))
                hv = _ihash(pleat_x // 4, ry // 8)
                if pleat_x % 10 == 0 and hv < 105 and step >= 2:
                    set_ramp(y, x, r_cols[max(1, step - 1)])
                elif pleat_x % 10 == 3 and hv > 140 and step >= 2:
                    hi = "sand_gold" if mk == "vael_khaki" else ("sky_slate" if mk == "cloth_indigo" else r_cols[min(3, step + 1)])
                    set_ramp(y, x, hi)

        elif mk == "ember_sac":
            if "fire_beetle" in sheet_name:
                # Smooth concentric glowing ember belly bands (zero striped bars, zero random pixel noise)
                rad_m = max(3.5, max(float(mxs.max() - mxs.min()), float(mys.max() - mys.min())) * 0.52)
                for y, x in zip(mys, mxs):
                    dn = math.hypot(x - (cx_m - 1.0), y - (cy_m - 0.5)) / rad_m
                    if dn < 0.34:
                        set_ramp(y, x, "sand_cream")
                    elif dn < 0.62:
                        set_ramp(y, x, "fire_yellow")
                    elif dn < 0.88:
                        set_ramp(y, x, "fire_orange")
                    else:
                        set_ramp(y, x, "fire_blood")
            else:
                # Organic Voronoi-like magma cracks on ember abdomen
                for y, x in zip(mys, mxs):
                    rx, ry = x - base_x_m, base_y_m - y
                    hv = _ihash(rx // 3, ry // 3)
                    d2center = (x - cx_m) ** 2 + (y - cy_m) ** 2
                    if hv < 60:
                        set_ramp(y, x, "fire_blood")
                    elif hv < 120:
                        set_ramp(y, x, "fire_orange")
                    elif x < cx_m + 1 and y < cy_m + 1 and d2center < 28:
                        set_ramp(y, x, "sand_cream")
                    else:
                        set_ramp(y, x, "fire_yellow")

        elif mk == "sand_mound":
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                hv = _ihash(rx // 2, ry)
                if hv > 224 and step >= 2:
                    set_ramp(y, x, "sand_cream")
                elif hv < 28:
                    set_ramp(y, x, "sand_umber" if step >= 2 else "sand_deep")

        elif mk in ("crystal", "em_sap"):
            # Clean planar hexagonal crystal bevel clusters matching Dot 1 ira_crystal_arm_idle
            min_y_c, max_y_c = int(mys.min()), int(mys.max())
            max_x_c, min_x_c = int(mxs.max()), int(mxs.min())
            span_yc = max(1, max_y_c - min_y_c)
            for y, x in zip(mys, mxs):
                rel_y = (y - min_y_c) / span_yc
                is_tip = x >= max_x_c - 2 or y <= min_y_c + 1
                is_ridge = ((x + y) % 5 == 0) and rel_y < 0.65
                if is_tip or (rel_y < 0.24 and x >= int(cx_m)):
                    set_ramp(y, x, "sap_core")
                elif rel_y < 0.48 or is_ridge:
                    set_ramp(y, x, "sap_neon")
                elif rel_y < 0.74:
                    set_ramp(y, x, "sap_jade")
                else:
                    set_ramp(y, x, "sap_verdigris" if x > min_x_c + 1 else "sap_abyss")

        elif mk == "blade_steel":
            # Crisp 4-tone dual-slope beveled weapon blade (bright cutting edge + mid bevel + deep cold fuller/spine)
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                is_edge_u = y >= 2 and not opaque[y - 1, x]
                is_edge_d = y < h - 1 and not opaque[y + 1, x]
                is_edge_r = x < w - 2 and not opaque[y, x + 1]
                if is_edge_r or is_edge_u or (is_edge_d and x > cx_m):
                    set_ramp(y, x, "ceramic_lit")
                elif step >= 2 or ((rx + ry) % 6 == 0 and step >= 1):
                    set_ramp(y, x, "sky_slate" if step >= 2 else "vael_iron_lit")
                elif step == 1:
                    set_ramp(y, x, "vael_iron_mid")
                else:
                    set_ramp(y, x, "cham_deep")

        elif mk == "chitin_dark" and not sheet_name.startswith("fire_beetle_"):
            for y, x in zip(mys, mxs):
                rx, ry = x - base_x_m, base_y_m - y
                col_t = tuple(int(v) for v in out[y, x, :3])
                step = c_lut.get(col_t, 1)
                if _ihash(rx // 2, ry // 2) < 26 and step >= 2:
                    set_ramp(y, x, "ink_obsidian")

    # Directional Top-Left Rim Highlight inside silhouette bounds
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            if not opaque[y, x]:
                continue
            if not opaque[y - 1, x] or not opaque[y, x - 1]:
                m_i = int(mm[y, x])
                if 0 <= m_i < len(mat_keys):
                    mk = idx_to_name[m_i]
                    if mk in ramp_names:
                        top_c = ramp_names[mk][-1]
                        if mk == "vael_khaki":
                            top_c = "sand_gold"
                        elif mk == "coral_bark":
                            top_c = "coral_peach"
                        elif mk in ("vael_steel", "vael_chrome", "blade_steel"):
                            top_c = "sky_slate"
                        out[y, x, :3] = PALETTE_RGB[top_c]

    return out


def _draw_arc_smear(out: np.ndarray, mm: np.ndarray, cx: float, cy: float, r_outer: float, r_inner: float, a0: float, a1: float, c_hi: str, c_mid: str, c_tail: str, mat_id: int) -> None:
    h, w, _ = out.shape
    y0, y1 = max(2, int(cy - r_outer - 2)), min(h - 1, int(cy + r_outer + 3))
    x0, x1 = max(2, int(cx - r_outer - 2)), min(w - 3, int(cx + r_outer + 3))
    for y in range(y0, y1):
        for x in range(x0, x1):
            ang = math.atan2(y - cy, x - cx)
            if a0 <= ang <= a1:
                dist = math.hypot(x - cx, y - cy)
                t = (ang - a0) / max(0.01, a1 - a0)
                w_band = (r_outer - r_inner) * (0.35 + 0.65 * math.sin(t * math.pi))
                if r_outer - w_band <= dist <= r_outer:
                    c_nm = c_hi if t > 0.55 and dist >= r_outer - w_band * 0.45 else (c_mid if t > 0.25 else c_tail)
                    out[y, x] = (*PALETTE_RGB[c_nm], 255)
                    mm[y, x] = mat_id


def _draw_beam_line(out: np.ndarray, mm: np.ndarray, x0: int, y0: int, x1: int, y1: int, thick: int, c_core: str, c_edge: str, mat_id: int) -> None:
    h, w, _ = out.shape
    steps = max(4, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        bx = int(round(x0 + (x1 - x0) * t))
        by = int(round(y0 + (y1 - y0) * t))
        for oy in range(-thick, thick + 1):
            py = by + oy
            if 2 <= bx <= w - 3 and 2 <= py < h - 1:
                out[py, bx] = (*PALETTE_RGB[c_core if abs(oy) <= max(0, thick - 1) else c_edge], 255)
                mm[py, bx] = mat_id


def _refine_scarf_and_cloth(out: np.ndarray, mm: np.ndarray, mat_keys: list[str], sheet_name: str, f_idx: int) -> tuple[np.ndarray, np.ndarray]:
    """Paint Dot-1 grade flowing S-curve nape scarves (hanging down back in idle!) & irregular pleated cloak hems."""
    if not (sheet_name.startswith("boss_ch3_kael") or sheet_name.startswith("boss_ch4_no39")):
        return out, mm
    if "death" in sheet_name and f_idx >= 3:
        return out, mm

    h, w, _ = out.shape
    is_kael = sheet_name.startswith("boss_ch3_kael")
    is_idle = "idle" in sheet_name
    tail_mat = "cloth_crimson" if is_kael else "cloth_indigo"
    if tail_mat not in mat_keys:
        return out, mm
    t_id = mat_keys.index(tail_mat)

    # Locate nape anchor inside skull upper region [top_y + 4 .. top_y + 18]
    head_ys, head_xs = np.where((mm == t_id) & (np.arange(h)[:, None] < int(h * 0.44)))
    if len(head_xs) == 0:
        return out, mm
    top_y = int(head_ys.min())
    band_m = (head_ys >= top_y + 4) & (head_ys <= top_y + 18)
    nape_ys = head_ys[band_m]
    nape_xs = head_xs[band_m]
    if len(nape_xs) == 0:
        return out, mm
    anchor_x = int(np.percentile(nape_xs, 35)) + 3
    anchor_y = int(round(float(np.median(nape_ys)))) + 2

    # Crisp 2px gold stitch accent line along crown upper wrap crease on head (same discipline as Ira Dot 1)
    if "cloth_gold" in mat_keys and "vael_brass" in PALETTE_RGB:
        g_id = mat_keys.index("cloth_gold")
        gys, gxs = np.where((mm == g_id) & (np.arange(h)[:, None] < top_y + 12))
        if len(gxs) >= 5:
            y_seam = int(round(float(np.median(gys))))
            for xx in range(int(gxs.min()) + 1, int(gxs.max()), 2):
                if 3 <= xx <= w - 4 and mm[y_seam, xx] == g_id:
                    out[y_seam, xx] = (*PALETTE_RGB["vael_brass"], 255)

    # Flowing S-curved cloth ribbon: hangs gracefully down back shoulder in idle (Ira style!), trails behind on attacks
    ph = (f_idx / 6.0) * 2.0 * math.pi
    if is_idle:
        sw1 = math.sin(ph - 0.5) * 0.55
        sw2 = math.sin(ph - 1.5) * 0.70
        ctrl = [
            (0.0, 0.0),
            (-2.0 + sw1 * 0.3, 3.8),
            (-5.4 + sw1 * 0.6, 8.6),
            (-3.2 + sw2 * 0.7, 14.0),
            (-6.2 + sw2 * 0.9, 19.2),
            (-7.6 + sw2 * 1.0, 23.0),
        ]
    else:
        sw1 = math.sin(ph) * 2.0
        sw2 = math.sin(ph - 1.4) * 2.4
        ctrl = [
            (0.0, 0.0),
            (-7.0, -2.5 + sw1 * 0.5),
            (-16.0, 3.5 + sw2 * 0.8),
            (-24.0, -1.8 + sw1 * 0.7),
            (-29.0, 2.5 + sw2 * 0.5),
        ]

    c_out = "cham_mid"
    c_mid_in = "coral_lit" if not is_kael else "fire_blood"
    c_tip = "cham_deep" if not is_kael else "coral_deep"
    protected = {mat_keys.index(k) for k in ("skin_warm", "blade_steel", "em_sap", "crystal", "vael_brass", "em_eye_white", "em_fire") if k in mat_keys}

    steps = 56
    pts = []
    for si in range(steps + 1):
        u_all = (si / steps) * (len(ctrl) - 1)
        idx = min(len(ctrl) - 2, int(u_all))
        lt = u_all - idx
        p0, p1, p2, p3 = ctrl[max(0, idx - 1)], ctrl[idx], ctrl[idx + 1], ctrl[min(len(ctrl) - 1, idx + 2)]
        t2, t3 = lt * lt, lt * lt * lt
        cx = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * lt + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
        cy = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * lt + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
        pts.append((anchor_x + cx, anchor_y + cy))

    n_pts = max(1, len(pts) - 1)
    for si, (px_f, py_f) in enumerate(pts):
        t = si / n_pts
        p_prev = pts[max(0, si - 1)]
        p_next = pts[min(n_pts, si + 1)]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tl, tx / tl
        px_i, py_i = int(round(px_f)), int(round(py_f))
        thick = 2 if t < 0.25 else (1 if t < 0.80 else 0)
        for off in range(-thick, thick + 1):
            qx = int(round(px_f + nx * off))
            qy = int(round(py_f + ny * off))
            if 3 <= qx <= w - 4 and 3 <= qy <= h - 4:
                if mm[qy, qx] in protected and t > 0.20:
                    continue
                if t >= 0.84:
                    col_n = c_tip
                elif off > 0:
                    col_n = c_out
                elif off < 0:
                    col_n = c_mid_in
                else:
                    col_n = "cham_mid" if t < 0.45 else c_mid_in
                out[qy, qx] = (*PALETTE_RGB[col_n], 255)
                mm[qy, qx] = t_id

    # Soften tattered edge wisps along lower pleated cloak without uniform pixel periodicity
    hem_mat = "cloth_terra" if not is_kael else "cloth_crimson"
    if hem_mat in mat_keys:
        hm_id = mat_keys.index(hem_mat)
        hys, hxs = np.where(mm == hm_id)
        if len(hys) > 40:
            y_bot = int(hys.max())
            for x_i in range(int(hxs.min()), int(hxs.max()) + 1):
                mod5 = (x_i - int(hxs.min())) % 7
                cut_d = 3 if mod5 == 2 else (2 if mod5 in (3, 5) else (1 if mod5 == 6 else 0))
                for k_d in range(cut_d):
                    y_i = y_bot - k_d
                    if 2 <= y_i <= h - 2 and mm[y_i, x_i] == hm_id:
                        out[y_i, x_i] = (0, 0, 0, 0)
                        mm[y_i, x_i] = -1
    return out, mm


def _refine_dot2_features(arr: np.ndarray, mm: np.ndarray, mat_keys: list[str], sheet_name: str, f_idx: int) -> tuple[np.ndarray, np.ndarray]:
    out = arr.copy()
    nm = mm.copy()
    h, w, _ = out.shape
    sap_id = mat_keys.index("em_sap") if "em_sap" in mat_keys else 0
    fire_id = mat_keys.index("em_fire") if "em_fire" in mat_keys else 0
    blade_id = mat_keys.index("blade_steel") if "blade_steel" in mat_keys else 0

    ys_op, xs_op = np.where(out[:, :, 3] == 255)
    if len(xs_op) == 0:
        return out, nm
    rx_max, ry_min = int(xs_op.max()), int(ys_op.min())
    cx_m, cy_m = float(xs_op.mean()), float(ys_op.mean())

    # 1. Vael Archer crisp goggle divider (Dot 1 signature)
    if sheet_name.startswith("vael_archer_") and "em_sap" in mat_keys and "vael_face_dark" in mat_keys:
        g_id = mat_keys.index("em_sap")
        gys, gxs = np.where(nm == g_id)
        fg_pts = [(y, x) for y, x in zip(gys, gxs) if y < cy_m - 2]
        if fg_pts:
            f_ys, f_xs = zip(*fg_pts)
            mid_x = (min(f_xs) + max(f_xs)) // 2
            mid_y = int(round(sum(f_ys) / len(f_ys)))
            if max(f_xs) - min(f_xs) >= 3:
                for yy in range(max(2, mid_y - 1), min(h - 1, mid_y + 2)):
                    out[yy, mid_x] = (*PALETTE_RGB["ink_obsidian"], 255)
                    nm[yy, mid_x] = mat_keys.index("vael_face_dark")

    # 2. Vael Drone smooth continuous rotor motion arc (ZERO stray separated dots, ZERO body drift!)
    if sheet_name.startswith("vael_drone_") and "vael_brass" in mat_keys and sheet_name != "vael_drone_death":
        b_id = mat_keys.index("vael_brass")
        bys, bxs = np.where((nm == b_id) & (np.arange(h)[:, None] < int(cy_m)))
        if len(bys) > 0:
            ry_top = int(bys.min())
            is_idle_d = sheet_name == "vael_drone_idle"
            shift = (-1, 0, 1, 0, -1, 1)[f_idx % 6] if is_idle_d else (-2, 0, 2, -1, 1, 0)[f_idx % 6]
            span = 10 if is_idle_d else (11 + abs(shift))
            cx_r = int(round(float(np.median(bxs)))) if is_idle_d else int(cx_m)
            rows_r = (ry_top, ry_top + 1) if is_idle_d else (ry_top,)
            for ry_cur in rows_r:
                for ox in range(-span, span + 1):
                    px = cx_r + (0 if is_idle_d else shift) + ox
                    if 3 <= px <= w - 4 and 2 <= ry_cur <= h - 3:
                        hi_band = abs(ox - shift * 3) if is_idle_d else abs(ox)
                        if is_idle_d:
                            phase_r = (ox + f_idx * 4 + (3 if ry_cur > ry_top else 0)) % 9
                            col_b = "sand_cream" if phase_r < 3 else ("vael_khaki_lit" if phase_r < 6 else "vael_brass")
                        else:
                            col_b = "sand_cream" if hi_band <= 4 else ("vael_khaki_lit" if hi_band <= 8 else "vael_khaki_dark")
                        out[ry_cur, px] = (*PALETTE_RGB[col_b], 255)
                        nm[ry_cur, px] = b_id
            # Subtle scanner lens pulse on idle hover frames
            if is_idle_d and "em_sap" in mat_keys:
                s_id = mat_keys.index("em_sap")
                lens_c = ("sap_core", "sap_neon", "sap_jade", "sap_jade", "sap_neon", "sap_core")[f_idx % 6]
                out[nm == s_id, :3] = PALETTE_RGB[lens_c]

        # Guarantee ventral antenna + brass mount bridge seamlessly to lower bell hull with ZERO air gap!
        st_id = mat_keys.index("vael_steel") if "vael_steel" in mat_keys else -1
        if st_id >= 0:
            sy_p, sx_p = np.where(nm == st_id)
            by_p, bx_p = np.where((nm == b_id) & (np.arange(h)[:, None] > int(cy_m)))
            if len(sy_p) > 0 and len(by_p) > 0:
                ax = int(round(float(np.median(bx_p))))
                hull_col = np.where(out[:int(by_p.min()) + 2, ax, 3] == 255)[0]
                ant_col = np.where(out[int(cy_m):, ax, 3] == 255)[0]
                if len(hull_col) > 0 and len(ant_col) > 0:
                    y_top_gap = int(hull_col.max())
                    y_bot_gap = int(cy_m) + int(ant_col.min())
                    if 1 <= (y_bot_gap - y_top_gap) <= 5:
                        for yy in range(y_top_gap, y_bot_gap + 1):
                            for ox_g in (0, -1):
                                gx = ax + ox_g
                                if 2 <= gx <= w - 3:
                                    out[yy, gx] = (*PALETTE_RGB["vael_iron_dark" if ox_g < 0 else "vael_iron_mid"], 255)
                                    nm[yy, gx] = st_id

    # 3. Flowing S-curve head scarves & tattered cloaks for Kael & No39
    out, nm = _refine_scarf_and_cloth(out, nm, mat_keys, sheet_name, f_idx)

    # 4. Dynamic Pixel VFX Smears / Projectiles on active strike frames
    is_atk_active = ("attack" in sheet_name and "windup" not in sheet_name and f_idx in (2, 3))
    if not is_atk_active:
        return out, nm

    if sheet_name == "choidot_crawler_attack":
        _draw_arc_smear(out, nm, min(w - 14, cx_m + 10), cy_m - 2, 16, 11, -1.1, 0.75, "sap_core", "sap_neon", "sap_jade", sap_id)
    elif sheet_name == "fire_beetle_attack":
        for k in range(7):
            ang = -2.2 + k * 0.72 + (0.2 if f_idx == 3 else 0.0)
            rad = 18 if f_idx == 2 else 14
            ex = int(round(cx_m + math.cos(ang) * rad))
            ey = int(round(cy_m - 4 + math.sin(ang) * rad))
            _draw_beam_line(out, nm, int(cx_m), int(cy_m - 4), ex, ey, 1 if k % 2 == 0 else 0, "fire_yellow", "fire_orange", fire_id)
    elif sheet_name == "raske_miniboss_attack":
        _draw_arc_smear(out, nm, cx_m + 12, cy_m - 4, 30, 22, -1.25, 0.85, "ceramic_lit", "fire_orange", "fire_blood", blade_id)
    elif sheet_name == "vael_archer_attack":
        by = max(14, int(cy_m - 4))
        x_start = min(w - 22, rx_max + 2)
        _draw_beam_line(out, nm, x_start - 10, by, min(w - 4, x_start + 14), by, 1, "sap_core", "sap_neon", sap_id)
    elif sheet_name == "vael_drone_attack":
        by = max(14, int(cy_m))
        _draw_beam_line(out, nm, int(cx_m + 6), by, w - 4, by + (4 if f_idx == 3 else 0), 1, "sap_core", "sap_jade", sap_id)
    elif sheet_name == "zaru_attack1":
        _draw_arc_smear(out, nm, cx_m + 20, cy_m, 44, 32, -1.0, 0.9, "sap_core", "sap_neon", "sand_gold", sap_id)
    elif sheet_name == "zaru_attack2":
        sx, sy = int(cx_m + 12), int(ry_min + 26)
        for dy in (-18, 0, 18):
            _draw_beam_line(out, nm, sx, sy, min(w - 6, sx + 48), max(8, min(h - 6, sy + dy)), 2, "sap_core", "sap_neon", sap_id)
    elif sheet_name == "boss_ch2_ironjaw_attack1":
        _draw_arc_smear(out, nm, cx_m + 34, cy_m + 12, 50, 38, -0.9, 1.0, "fire_yellow", "fire_orange", "ceramic_lit", fire_id)
    elif sheet_name == "boss_ch2_ironjaw_attack2":
        sy = int(cy_m - 6)
        _draw_beam_line(out, nm, int(cx_m + 18), sy, w - 6, sy + (6 if f_idx == 3 else -4), 3, "sap_core", "sap_neon", sap_id)
    elif sheet_name == "boss_ch3_kael_attack1":
        _draw_arc_smear(out, nm, cx_m + 18, cy_m - 4, 42, 31, -1.35, 0.95, "sap_core", "ceramic_lit", "fire_blood", blade_id)
    elif sheet_name == "boss_ch3_kael_attack2":
        _draw_arc_smear(out, nm, cx_m + 16, cy_m + 4, 46, 35, -0.75, 1.25, "sap_core", "sap_neon", "fire_orange", sap_id)
    elif sheet_name == "boss_ch4_no39_attack1":
        _draw_arc_smear(out, nm, cx_m + 14, cy_m - 2, 38, 28, -1.3, 0.9, "sap_core", "sap_neon", "sky_slate", sap_id)
    elif sheet_name == "boss_ch4_no39_attack2":
        sy = int(cy_m - 8)
        for off in (-6, 6):
            _draw_beam_line(out, nm, int(cx_m + 10), sy + off, w - 5, sy + off, 1, "sap_core", "sap_neon", sap_id)
    elif sheet_name == "boss_ch5_rootcore_attack1":
        fy = h - 10
        _draw_beam_line(out, nm, max(6, int(cx_m - 82)), fy, int(cx_m - 20), fy - 12, 2, "sap_core", "sap_neon", sap_id)
        _draw_beam_line(out, nm, int(cx_m + 20), fy - 12, min(w - 6, int(cx_m + 82)), fy, 2, "sap_core", "sap_neon", sap_id)
    elif sheet_name == "boss_ch5_rootcore_attack2":
        sy = int(ry_min + 42)
        for dx, dy in ((-70, 20), (0, -24), (70, 20)):
            _draw_beam_line(out, nm, int(cx_m), sy, max(6, min(w - 6, int(cx_m + dx))), max(8, min(h - 10, sy + dy)), 2, "sap_core", "sap_neon", sap_id)

    return out, nm


def apply_selout(arr: np.ndarray, mm: np.ndarray, mat_keys: list[str]) -> np.ndarray:
    h, w, _ = arr.shape
    out = arr.copy()
    opaque = arr[:, :, 3] == 255
    for y in range(2, h - 1):
        for x in range(2, w - 2):
            if opaque[y, x]:
                continue
            nbr_m = -1
            is_top_left_lit = False
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if opaque[y + oy, x + ox]:
                    nbr_m = int(mm[y + oy, x + ox])
                    if ox > 0 or oy > 0:
                        is_top_left_lit = True
                    break
            if nbr_m >= 0 or any(opaque[y + oy, x + ox] for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                mat_nm = mat_keys[nbr_m] if 0 <= nbr_m < len(mat_keys) else "coral_bark"
                pal_c = MAT_SELOUT_LIT.get(mat_nm, "ink_obsidian")
                if not is_top_left_lit:
                    pal_c = "ink_obsidian"
                out[y, x] = (*PALETTE_RGB[pal_c], 255)
    return out


def enforce_margins_and_ground(frames: list[np.ndarray], stem: str, anim_name: str, fw: int, fh: int) -> list[np.ndarray]:
    res = []
    n = len(frames)
    is_aerial_drone = stem.startswith("vael_drone_") and anim_name != "death"

    for i, f in enumerate(frames):
        ys, xs = np.where(f[:, :, 3] > 0)
        if len(xs) == 0:
            res.append(f)
            continue

        dx = 0
        if xs.min() < 2:
            dx = 2 - int(xs.min())
        if xs.max() + dx > fw - 3:
            dx = (fw - 3) - int(xs.max())

        dy = 0
        ymax = int(ys.max())
        ymin = int(ys.min())
        if is_aerial_drone:
            dy = 0
            if ymax > fh - 8:
                dy = (fh - 8) - ymax
            elif ymin < 4:
                dy = 4 - ymin
        elif anim_name in ("idle", "windup", "attack", "attack1", "attack2", "hurt", "stagger", "shoot"):
            dy = (fh - 1) - ymax
        elif anim_name in ("walk", "run", "roll"):
            lift = (fh - 1) - ymax
            if lift > 4:
                dy = lift - 4
            elif lift < 0:
                dy = lift
        elif anim_name == "death" and i == n - 1:
            dy = (fh - 1) - ymax
        elif ymax > fh - 1:
            dy = (fh - 1) - ymax

        if ymin + dy < 2:
            dy = 2 - ymin

        nf = np.zeros_like(f)
        for y, x in zip(ys, xs):
            nx, ny = x + dx, y + dy
            if 2 <= nx <= fw - 3 and 2 <= ny <= fh - 1:
                nf[ny, nx] = f[y, x]
        res.append(nf)
    return res


def process_all(specs: list, clear_legacy_bosses: bool = False, only_prefixes: tuple[str, ...] = ()) -> None:
    lut = json.loads((RAW_ROOT / "material_lut.json").read_text(encoding="utf-8"))
    mat_keys = list(lut["id_colors"].keys())

    if clear_legacy_bosses and not only_prefixes:
        boss_dir = ROOT / "Assets" / "Art" / "Bosses"
        for old_nm in ("boss_ch2_ironjaw.png", "boss_ch3_kael.png", "boss_ch4_no39.png", "boss_ch5_rootcore.png", "zaru_idle_sheet.png", "zaru_idle_sheet.json", "zaru_attack_sheet.png", "zaru_attack_sheet.json"):
            op = boss_dir / old_nm
            if op.exists():
                op.unlink()

    for folder, stem, anim, fw, fh, cnt, fps, piv in specs:
        if only_prefixes and not stem.startswith(only_prefixes):
            continue
        sub = RAW_ROOT / stem
        if not sub.exists():
            print(f"MISSING RAW: {stem}, skipping.")
            continue
        frames: list[np.ndarray] = []
        for i in range(cnt):
            f_im = np.array(Image.open(sub / f"f{i:02d}.png").convert("RGBA"))
            id_im = np.array(Image.open(sub / f"id{i:02d}.png").convert("RGBA"))
            dec, mm = decode_per_material(f_im, id_im, lut)
            dec, mm = remove_small_specks(dec, mm)
            dec = _detail_materials_and_clusters(dec, mm, mat_keys, lut, stem)
            dec, mm = _refine_dot2_features(dec, mm, mat_keys, stem, i)
            sel = apply_selout(dec, mm, mat_keys)
            a_ch = sel[:, :, 3]
            sel[a_ch < 255] = (0, 0, 0, 0)
            frames.append(sel)

        frames = enforce_margins_and_ground(frames, stem, anim, fw, fh)
        sheet = np.concatenate(frames, axis=1)

        out_dir = ROOT / "Assets" / "Art" / folder
        out_dir.mkdir(parents=True, exist_ok=True)
        png_path = out_dir / f"{stem}.png"
        json_path = out_dir / f"{stem}.json"
        Image.fromarray(sheet, "RGBA").save(png_path)
        meta = {
            "sprite": stem,
            "animation": anim,
            "frameSize": [fw, fh],
            "frameCount": cnt,
            "fps": fps,
            "ppu": 32,
            "pivot": piv,
            "palette": "sandbound_master_41",
        }
        if stem.startswith("vael_drone_") and anim != "death":
            meta["flying"] = True
        json_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        if folder == "Enemies" and stem.endswith("_idle"):
            base_nm = stem[:-5]
            epng = out_dir / f"enemy_{base_nm}.png"
            ejson = out_dir / f"enemy_{base_nm}.json"
            shutil.copy2(png_path, epng)
            emeta = dict(meta)
            emeta["entity"] = f"enemy_{base_nm}"
            emeta["sprite"] = f"enemy_{base_nm}"
            ejson.write_text(json.dumps(emeta, indent=2, ensure_ascii=False), encoding="utf-8")

        a_s = sheet[:, :, 3]
        assert int(((a_s > 0) & (a_s < 255)).sum()) == 0, f"Semi-alpha in {stem}"
        off = {tuple(int(v) for v in c) for c in sheet[a_s == 255][:, :3]} - ALLOWED_RGB_SET
        assert len(off) == 0, f"Off-palette in {stem}: {off}"
        print(f"  OK {folder}/{stem}.png ({fw}x{fh} x{cnt})")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    prefixes = tuple(sys.argv[2:])
    if mode in ("enemies", "all"):
        process_all(ENEMY_SPECS, clear_legacy_bosses=False, only_prefixes=prefixes)
    if mode in ("bosses", "all"):
        process_all(BOSS_SPECS, clear_legacy_bosses=True, only_prefixes=prefixes)
