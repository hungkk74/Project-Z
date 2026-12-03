"""Zero-Boiling Material-Locked Post-Processor, Smears, Sel-Out, Margin/Ground Enforcer & LibreSprite Prep."""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import ALLOWED_RGB_SET, NAME_TO_IDX, PALETTE_ARRAY, PALETTE_ENTRIES, PALETTE_RGB

ROOT = Path(r"d:\Project z")
RAW_ROOT = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw")
JS_PATH = ROOT / "Tools" / "libresprite_polish.js"

# (folder, filename_stem, animation, frame_w, frame_h, frame_count, fps, pivot_type, pivot_norm, weapon_kind)
SHEET_SPECS = [
    ("Characters/Ira", "ira_idle", "idle", 64, 64, 6, 8, "bottom_center", [0.5, 0.0], "curved"),
    ("Characters/Ira", "ira_crystal_arm_idle", "idle", 64, 64, 6, 8, "bottom_center", [0.5, 0.0], "crystal_arm"),
    ("Characters/Ira", "ira_run", "run", 64, 64, 8, 12, "bottom_center", [0.5, 0.0], "curved"),
    ("Characters/Ira", "ira_jump", "jump", 64, 64, 4, 12, "air_center", [0.5, 0.5], "curved"),
    ("Characters/Ira", "ira_fall", "fall", 64, 64, 4, 10, "air_center", [0.5, 0.5], "curved"),
    ("Characters/Ira", "ira_wallslide", "wallslide", 64, 64, 4, 10, "air_center", [0.5, 0.5], "curved"),
    ("Characters/Ira", "ira_hurt", "hurt", 64, 64, 4, 12, "bottom_center", [0.5, 0.0], "curved"),
    # 96x64 extended sheets for full weapon sweeps, ground roll, crossbow bolt & death fall!
    ("Characters/Ira", "ira_roll", "roll", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "curved"),
    ("Characters/Ira", "ira_attack1", "attack1", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "curved"),
    ("Characters/Ira", "ira_attack2", "attack2", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "curved"),
    ("Characters/Ira", "ira_attack3", "attack3_aerial_slam", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "curved"),
    ("Characters/Ira", "ira_windblade_attack1", "attack1", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "windblade"),
    ("Characters/Ira", "ira_windblade_attack2", "attack2", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "windblade"),
    ("Characters/Ira", "ira_windblade_attack3", "attack3_aerial_slam", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "windblade"),
    ("Characters/Ira", "ira_shoot", "shoot", 96, 64, 5, 12, "bottom_center", [0.5, 0.0], "crossbow"),
    ("Characters/Ira", "ira_death", "death", 96, 64, 8, 10, "bottom_center", [0.5, 0.0], "curved"),
    # Vael Soldier (64x64 compact + 96x64 extended)
    ("Enemies", "vael_soldier_idle", "idle", 64, 64, 6, 6, "bottom_center", [0.5, 0.0], "halberd"),
    ("Enemies", "vael_soldier_walk", "walk", 64, 64, 8, 10, "bottom_center", [0.5, 0.0], "halberd"),
    ("Enemies", "vael_soldier_stagger", "stagger", 64, 64, 4, 10, "bottom_center", [0.5, 0.0], "halberd"),
    ("Enemies", "vael_soldier_windup", "windup", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "halberd"),
    ("Enemies", "vael_soldier_attack", "attack", 96, 64, 6, 14, "bottom_center", [0.5, 0.0], "halberd"),
    ("Enemies", "vael_soldier_death", "death", 96, 64, 8, 10, "bottom_center", [0.5, 0.0], "halberd"),
]

# Warm hue-shifted mid-dark sunlit sel-out keyed strictly by Material ID (ZERO flicker!)
MAT_SUNLIT_SELOUT: dict[str, str] = {
    "skin": "sand_deep",
    "turban_inner": "sand_umber",
    "turban_outer": "sand_deep",
    "turban_indigo": "dusk_night",
    "indigo": "dusk_night",
    "mask_veil": "ink_obsidian",
    "cloak": "sand_deep",
    "patch": "coral_deep",
    "scarf": "dusk_night",
    "dongson_trim": "vael_bronze_dark",
    "leather": "ink_obsidian",
    "bandage": "cham_deep",
    "brass": "vael_bronze_dark",
    "steel_blade": "cham_deep",
    "vael_steel": "ink_obsidian",
    "vael_khaki": "vael_bronze_dark",
    "vael_face_dark": "ink_obsidian",
    "crystal": "sap_abyss",
    "em_sap": "sap_verdigris",
    "em_eye_white": "sand_umber",
    "em_scar": "coral_deep",
    "em_goggle": "vael_iron_dark",
    "scarf_anchor": "dusk_night",
}


def decode_per_material(f_rgba: np.ndarray, id_rgba: np.ndarray, lut: dict) -> tuple[np.ndarray, np.ndarray]:
    """Decode each opaque pixel strictly inside its own 4-color Material Ramp (ZERO cross-material quantization!)."""
    h, w, _ = f_rgba.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    mat_idx_map = np.full((h, w), -1, dtype=np.int16)

    mat_keys = list(lut["id_colors"].keys())
    id_pal = np.array([lut["id_colors"][k] for k in mat_keys], dtype=np.int32)
    ramps = [np.array(lut["ramps"][k], dtype=np.int32) for k in mat_keys]

    # Mask: require both toon and mat_id renders to agree pixel is opaque
    opaque = (f_rgba[:, :, 3] >= 128) & (id_rgba[:, :, 3] >= 128)
    if not opaque.any():
        return out, mat_idx_map

    ys, xs = np.where(opaque)
    id_pts = id_rgba[ys, xs, :3].astype(np.int32)
    # Match Material ID RGB (zero shade noise on flat emission pass)
    d_id = np.sum((id_pts[:, None, :] - id_pal[None, :, :]) ** 2, axis=2)
    m_idxs = np.argmin(d_id, axis=1)

    rgb_pts = f_rgba[ys, xs, :3].astype(np.int32)
    for k_i in np.unique(m_idxs):
        sel = m_idxs == k_i
        ramp_arr = ramps[k_i]  # (4, 3) strict locked colors of THIS material only!
        pts_m = rgb_pts[sel]
        d_c = (
            (pts_m[:, None, 0] - ramp_arr[None, :, 0]) ** 2 * 3
            + (pts_m[:, None, 1] - ramp_arr[None, :, 1]) ** 2 * 4
            + (pts_m[:, None, 2] - ramp_arr[None, :, 2]) ** 2 * 2
        )
        c_idxs = np.argmin(d_c, axis=1)
        out[ys[sel], xs[sel], :3] = ramp_arr[c_idxs].astype(np.uint8)
        out[ys[sel], xs[sel], 3] = 255
        mat_idx_map[ys[sel], xs[sel]] = int(k_i)

    return out, mat_idx_map


def remove_isolated_islands(arr: np.ndarray, mat_map: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Remove only detached <=2px alpha specks without disturbing deterministic interior shading."""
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
        mm = mat_map.copy()
        for comp in comps:
            if len(comp) <= 2 and biggest > 40:
                for x, y in comp:
                    out[y, x] = (0, 0, 0, 0)
                    mm[y, x] = -1
        return out, mm
    return arr, mat_map


_HEAD_LEGEND: dict[str, tuple[str, str]] = {
    "G": ("sand_gold", "turban_inner"),    # Vòng 3 (đỉnh vàng cát dịu)
    "A": ("sand_amber", "turban_inner"),   # Vòng 3 (hổ phách ấm)
    "O": ("sand_ochre", "turban_inner"),   # Vòng 3 (bóng mép dưới vòng trên)
    "T": ("vael_brass", "dongson_trim"),   # Nét chỉ vàng mảnh dọc theo nếp trên (xa mắt)
    "K": ("ink_obsidian", "mask_veil"),    # Nếp tối liền mạch tách 3 vòng & con ngươi mắt
    "L": ("coral_lit", "turban_outer"),    # Vòng 2 (gờ sáng đất nung)
    "C": ("coral_mid", "turban_outer"),    # Vòng 2 (đất nung trầm liền dải - không dùng đỏ tươi)
    "D": ("coral_deep", "turban_outer"),   # Vòng 2 (bóng đất nung đậm)
    "U": ("sand_umber", "turban_outer"),   # Bóng gáy tối
    "B": ("cham_mid", "turban_indigo"),    # Vòng 1 (chàm xanh ngoài sáng)
    "I": ("cham_deep", "turban_indigo"),   # Vòng 1 (chàm đậm)
    "N": ("dusk_night", "mask_veil"),      # Bóng cổ & hốc mắt
    "M": ("dusk_indigo", "mask_veil"),     # Vạt khăn che nửa dưới mặt
    "E": ("sand_copper", "skin"),          # Da ấm (trung tính để highlight mắt W sáng nhất)
    "S": ("sand_sienna", "skin"),          # Da bóng mí dưới / gò má
    "W": ("sand_cream", "em_eye_white"),   # Highlight kem sáng nhất toàn vùng mặt
}

# 14x14 Soft Multi-Wrap Desert Turban (3 solid curved bands + clean dark creases + 1 thin gold seam away from eyes):
_IRA_HEAD_GRID = [
    "....GGAAAOO...",
    "...GGGAAAOOO..",
    "..UKKKKKKKKKU.",
    "..LLCCCCCCCDO.",
    ".LLCCCTTTTUDU.",
    ".IKKKKKKKKKUI.",
    ".IBBBBBBBBBII.",
    ".IIBBBBBBBBBI.",
    "..IIINWKEWKS..",
    "..IIISKESKSE..",
    "...IIBBBBBBI..",
    "...IIMMMMMMI..",
    "....IIMMMMI...",
    ".....NNNNN....",
]


def _paint_ira_head_and_scarf(
    out: np.ndarray,
    mm: np.ndarray,
    mat_keys: list[str],
    sheet_name: str,
    f_idx: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Paint crisp multi-wrap Ira turban head & organic S-curved nape scarf (0 straight rigid sticks >4px!)."""
    h, w, _ = out.shape
    head_mat_names = ("turban_indigo", "turban_outer", "turban_inner", "mask_veil", "skin", "em_eye_white", "scarf_anchor", "dongson_trim")
    head_ids = {mat_keys.index(n) for n in head_mat_names if n in mat_keys}
    anchor_id = mat_keys.index("scarf_anchor") if "scarf_anchor" in mat_keys else -1
    cloak_id = mat_keys.index("cloak") if "cloak" in mat_keys else -1

    # Find exact nape knot coordinate BEFORE clearing Blender head pixels
    knot_x, knot_y = None, None
    if anchor_id >= 0:
        ays, axs = np.where(mm == anchor_id)
        if len(axs) > 0:
            knot_x = int(round(float(axs.mean())))
            knot_y = int(round(float(ays.mean())))

    is_inverted_pose = (sheet_name == "ira_roll" and f_idx in (1, 2, 3)) or (sheet_name == "ira_death" and f_idx >= 3)

    if not is_inverted_pose and head_ids:
        eye_id = mat_keys.index("em_eye_white") if "em_eye_white" in mat_keys else -1
        veil_id = mat_keys.index("mask_veil") if "mask_veil" in mat_keys else -1
        anchor_mask = np.isin(mm, [i for i in (eye_id, veil_id) if i >= 0])
        if not anchor_mask.any():
            anchor_mask = np.isin(mm, list(head_ids))
        bys, bxs = np.where(anchor_mask)
        # Check torso/head junction to avoid clipping arms/weapons while replacing Blender head cleanly
        if len(bys) > 0:
            hys, hxs = np.where(np.isin(mm, list(head_ids)))
            top_clear = max(2, int(hys.min()) - 1)
            bot_clear = min(h - 1, int(bys.max()) + 1)
            lx_clear = max(2, int(hxs.min()) - 2)
            rx_clear = min(w - 3, int(hxs.max()) + 2)

            # Determine pixel-locked head placement from upright facial anchor
            hx0 = int(round(float(np.mean(bxs)))) - 7
            hy0 = int(bys.max()) - 12
            # Lock idle / crystal_arm_idle strictly across all 6 frames via neck/chest axis
            if sheet_name in ("ira_idle", "ira_crystal_arm_idle") and "cloak" in mat_keys:
                # Chest is rock solid in idle; use fixed mean frame anchor so 0% head boil!
                hx0 = 26
                hy0 = 17
            hx0 = max(3, min(w - 17, hx0))
            hy0 = max(3, min(h - 16, hy0))

            # Clear old Blender head geometry only within head region
            for yy in range(top_clear, bot_clear + 1):
                for xx in range(lx_clear, rx_clear + 1):
                    if mm[yy, xx] in head_ids:
                        out[yy, xx] = (0, 0, 0, 0)
                        mm[yy, xx] = -1

            # Stamp sharp hand-pixeled 14x14 multi-wrap turban
            for r, row_str in enumerate(_IRA_HEAD_GRID):
                for c, ch in enumerate(row_str):
                    if ch == ".":
                        continue
                    px_i, py_i = hx0 + c, hy0 + r
                    if 2 <= px_i <= w - 3 and 2 <= py_i < h:
                        pal_k, mat_k = _HEAD_LEGEND[ch]
                        out[py_i, px_i] = (*PALETTE_RGB[pal_k], 255)
                        mm[py_i, px_i] = mat_keys.index(mat_k) if mat_k in mat_keys else (mat_keys.index("turban_outer") if "turban_outer" in mat_keys else 0)

            knot_x = hx0 + 3
            knot_y = hy0 + 10

    # Paint continuous soft S-curved cloth nape scarf ribbon:
    # Thick 3px welded cleanly into nape, 2px flowing S-body, 1px tip; indigo outside + terracotta inside (ZERO bright red!)
    if knot_x is not None and knot_y is not None:
        n_fr = 8 if ("run" in sheet_name or "death" in sheet_name) else (5 if "shoot" in sheet_name else 6)
        ph = (f_idx / max(1, n_fr)) * 2.0 * math.pi
        pts_rc: list[tuple[float, float]] = []
        steps = 72

        def _eval_catmull(ctrl_pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
            res: list[tuple[float, float]] = []
            for si in range(steps + 1):
                u_all = (si / steps) * (len(ctrl_pts) - 1)
                idx = min(len(ctrl_pts) - 2, int(u_all))
                lt = u_all - idx
                p_prev = ctrl_pts[max(0, idx - 1)]
                p_a = ctrl_pts[idx]
                p_b = ctrl_pts[idx + 1]
                p_next = ctrl_pts[min(len(ctrl_pts) - 1, idx + 2)]
                t2, t3 = lt * lt, lt * lt * lt
                cx_p = 0.5 * (
                    (2 * p_a[0])
                    + (-p_prev[0] + p_b[0]) * lt
                    + (2 * p_prev[0] - 5 * p_a[0] + 4 * p_b[0] - p_next[0]) * t2
                    + (-p_prev[0] + 3 * p_a[0] - 3 * p_b[0] + p_next[0]) * t3
                )
                cy_p = 0.5 * (
                    (2 * p_a[1])
                    + (-p_prev[1] + p_b[1]) * lt
                    + (2 * p_prev[1] - 5 * p_a[1] + 4 * p_b[1] - p_next[1]) * t2
                    + (-p_prev[1] + 3 * p_a[1] - 3 * p_b[1] + p_next[1]) * t3
                )
                res.append((knot_x + cx_p, knot_y + cy_p))
            return res

        if is_inverted_pose:
            # Compact curved cloth fold during tucked roll F1-F3 (connected softly, no lightning spike)
            ctrl = [(0.0, 0.0), (-1.5, 1.5), (-3.0, 3.2), (-2.2, 5.2), (-3.6, 6.4)]
            pts_rc = _eval_catmull(ctrl)
        elif sheet_name in ("ira_idle", "ira_crystal_arm_idle"):
            # Hang downward hugging back shoulder & draping into one graceful vertical S-curve behind cloak
            sw1 = math.sin(ph - 0.4)
            sw2 = math.sin(ph - 1.2)
            sw3 = math.sin(ph - 2.0)
            ctrl = [
                (0.0, 0.0),
                (-1.6 + sw1 * 0.4, 3.0),
                (-4.2 + sw1 * 0.8, 6.2),
                (-2.2 + sw2 * 0.9, 9.6),
                (-4.6 + sw2 * 1.1, 12.8),
                (-6.0 + sw3 * 1.3, 15.2),
            ]
            pts_rc = _eval_catmull(ctrl)
        else:
            # Single clean sweeping S-ribbon (1 crest + 1 trough, ZERO zigzag kinks!)
            if sheet_name == "ira_roll" and f_idx == 0:
                base_dx, base_dy = -14.5, -6.8
            elif "run" in sheet_name or "attack" in sheet_name or sheet_name == "ira_roll":
                base_dx = -11.5
                base_dy = 1.8 if ("jump" in sheet_name or ("attack3" in sheet_name and f_idx in (1, 2))) else 4.8
            else:
                base_dx = -10.5
                base_dy = 1.8 if "jump" in sheet_name else 4.8
            sw1 = math.sin(ph) * 1.15
            sw2 = math.sin(ph - 1.55) * 1.25
            ctrl = [
                (0.0, 0.0),
                (base_dx * 0.25, base_dy * 0.16 - 1.6 + sw1 * 0.65),
                (base_dx * 0.58, base_dy * 0.48 + 1.4 + sw2 * 0.85),
                (base_dx * 0.86, base_dy * 0.80 - 0.6 + sw1 * 0.80),
                (base_dx,        base_dy + 0.5 + sw2 * 0.65),
            ]
            pts_rc = _eval_catmull(ctrl)

        protected = set(head_ids) | {
            mat_keys.index(k)
            for k in ("em_sap", "crystal", "steel_blade", "brass", "bandage", "em_scar", "leather")
            if k in mat_keys
        }
        scarf_mat = mat_keys.index("scarf") if "scarf" in mat_keys else (mat_keys.index("turban_indigo") if "turban_indigo" in mat_keys else 0)
        n_pts = max(1, len(pts_rc) - 1)

        def _put_scarf(px_s: int, py_s: int, t_val: float, pal_nm: str) -> None:
            if not (2 <= px_s <= w - 3 and 2 <= py_s < h - 1):
                return
            if mm[py_s, px_s] in protected and t_val > 0.18:
                return
            out[py_s, px_s] = (*PALETTE_RGB[pal_nm], 255)
            mm[py_s, px_s] = scarf_mat

        for si, (bx, by) in enumerate(pts_rc):
            t = si / n_pts
            p_prev = pts_rc[max(0, si - 1)]
            p_next = pts_rc[min(n_pts, si + 1)]
            tx = p_next[0] - p_prev[0]
            ty = p_next[1] - p_prev[1]
            tlen = math.hypot(tx, ty) or 1.0
            tx, ty = tx / tlen, ty / tlen
            # Normal pointing toward outer air side: (-ty, tx) = UP for leftward flow, LEFT for downward hang!
            nx, ny = -ty, tx
            cx, cy = int(round(bx)), int(round(by))

            if t < 0.24:
                # 3px thick nape root: cham_mid lit core + cham_deep back + coral_mid inner tuck
                _put_scarf(cx, cy, t, "cham_mid")
                _put_scarf(int(round(bx + nx)), int(round(by + ny)), t, "cham_mid")
                _put_scarf(int(round(bx - nx)), int(round(by - ny)), t, "cham_deep" if t < 0.12 else "coral_mid")
            elif t < 0.80:
                # Continuous 2px wide two-tone cloth: indigo outer wrap + terracotta inner lining (no gaps!)
                _put_scarf(cx, cy, t, "cham_mid" if (ny < 0 or nx < -0.5) else "cham_deep")
                _put_scarf(
                    int(round(bx - nx)),
                    int(round(by - ny)),
                    t,
                    "coral_lit" if t < 0.50 else ("coral_mid" if t < 0.68 else "coral_deep"),
                )
            else:
                # Smoothly tapering 1px tip in indigo/terracotta ramp (never neon red!)
                _put_scarf(cx, cy, t, "cham_deep" if t < 0.90 else "coral_deep")

    return out, mm


def _refine_ira_cloak(out: np.ndarray, mm: np.ndarray, mat_keys: list[str], sheet_name: str, f_idx: int) -> tuple[np.ndarray, np.ndarray]:
    """Ensure soft curved edges, 2-3 fabric folds, and uneven narrow tattered wisps on cloak tail."""
    if "cloak" not in mat_keys or (sheet_name == "ira_roll" and f_idx in (1, 2, 3)) or "death" in sheet_name:
        return out, mm
    h, w, _ = out.shape
    c_id = mat_keys.index("cloak")
    cys, cxs = np.where(mm == c_id)
    if len(cxs) < 12:
        return out, mm

    min_cx, min_cy, max_cy = int(cxs.min()), int(cys.min()), int(cys.max())

    # 1. Soften long straight vertical/diagonal runs (>4px) along exposed outer back edge of cloak
    straight_run = 0
    prev_lx = -999
    for y in range(min_cy + 3, max_cy - 3):
        row_xs = np.where(mm[y] == c_id)[0]
        if len(row_xs) == 0:
            straight_run = 0
            continue
        lx = int(row_xs[0])
        if abs(lx - prev_lx) <= 1 and lx <= min_cx + 8:
            straight_run += 1
        else:
            straight_run = 1
        if straight_run >= 4 and (y % 4 in (1, 2)):
            # Carve soft 1px fabric undulation notch so edge never stays rigid > 4px!
            if mm[y, lx] == c_id and (lx + 1 < w and mm[y, lx + 1] == c_id):
                out[y, lx] = (0, 0, 0, 0)
                mm[y, lx] = -1
            straight_run = 0
        prev_lx = lx

    # 2. Carve uneven forked tattered tail notches at lowest 4 rows + narrow wisps tapering to 1px!
    if max_cy - min_cy >= 10:
        for y in range(max(min_cy + 4, max_cy - 4), max_cy + 1):
            dist_bot = max_cy - y
            for x in range(max(2, min_cx), min(w - 3, min_cx + 14)):
                if mm[y, x] != c_id:
                    continue
                mod5 = (x - min_cx) % 5
                # Split tail into 2-3 jagged cloth points tapering toward bottom
                if (mod5 == 2 and dist_bot <= 3) or (mod5 == 3 and dist_bot <= 2) or (mod5 == 4 and dist_bot == 0):
                    out[y, x] = (0, 0, 0, 0)
                    mm[y, x] = -1

    # 3. Sharpen 2-3 vertical-slanted fabric pleat folds (alternating light ridge & deep shadow trough)
    cys2, cxs2 = np.where(mm == c_id)
    for y, x in zip(cys2, cxs2):
        if x < min_cx + 10 and y > min_cy + 3:
            phase = (x - min_cx + (y - min_cy) // 4) % 4
            if phase == 0:
                out[y, x] = (*PALETTE_RGB["sand_deep"], 255)
            elif phase == 2 and y < max_cy - 1:
                out[y, x] = (*PALETTE_RGB["sand_copper"], 255)

    return out, mm


def refine_features(arr: np.ndarray, mat_map: np.ndarray, mat_keys: list[str], sheet_name: str, f_idx: int) -> tuple[np.ndarray, np.ndarray]:
    """Pixel-art pass: Ira layered turban + S-scarf + soft tattered cloak + crystal arm facets + Vael goggle/rivet crispness."""
    out = arr.copy()
    mm = mat_map.copy()
    h, w, _ = out.shape

    if sheet_name.startswith("ira_"):
        out, mm = _paint_ira_head_and_scarf(out, mm, mat_keys, sheet_name, f_idx)
        out, mm = _refine_ira_cloak(out, mm, mat_keys, sheet_name, f_idx)

        # Crisp teal hexagonal crystal faceting for Ira Ch4 crystal_arm_idle!
        if sheet_name == "ira_crystal_arm_idle" and ("crystal" in mat_keys or "em_sap" in mat_keys):
            cr_ids = [mat_keys.index(k) for k in ("crystal", "em_sap") if k in mat_keys]
            cys, cxs = np.where(np.isin(mm, cr_ids))
            if len(cxs) > 0:
                min_y_c, max_y_c = int(cys.min()), int(cys.max())
                max_x_c = int(cxs.max())
                span_y = max(1, max_y_c - min_y_c)
                for y, x in zip(cys, cxs):
                    rel_y = (y - min_y_c) / span_y
                    is_tip = x >= max_x_c - 2 or y <= min_y_c + 1
                    is_ridge = (x + y) % 4 == 0 and rel_y < 0.65
                    if is_tip or (rel_y < 0.25 and x >= int(cxs.mean())):
                        out[y, x] = (*PALETTE_RGB["sap_core"], 255)
                    elif rel_y < 0.48 or is_ridge:
                        out[y, x] = (*PALETTE_RGB["sap_neon"], 255)
                    elif rel_y < 0.74:
                        out[y, x] = (*PALETTE_RGB["sap_jade"], 255)
                    else:
                        out[y, x] = (*PALETTE_RGB["sap_verdigris" if x > int(cxs.min()) else "sap_abyss"], 255)

    if sheet_name == "vael_soldier_windup" and f_idx >= 2 and "em_sap" in mat_keys:
        sap_id = mat_keys.index("em_sap")
        sys_p, sxs_p = np.where(mm == sap_id)
        if len(sxs_p) > 0:
            cy, cx = int(sys_p.mean()), int(sxs_p.mean())
            rad = 2 if f_idx < 4 else 3
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    px, py = cx + dx, cy + dy
                    if 2 <= px <= w - 3 and 2 <= py < h and dx * dx + dy * dy <= rad * rad:
                        out[py, px] = (*(PALETTE_RGB["sap_core"] if dx * dx + dy * dy <= 1 else PALETTE_RGB["sap_neon"]), 255)
                        mm[py, px] = sap_id

    if sheet_name.startswith("vael_soldier_") and "em_goggle" in mat_keys and "vael_steel" in mat_keys:
        g_id = mat_keys.index("em_goggle")
        gys, gxs = np.where(mm == g_id)
        if len(gxs) > 0:
            mid_x = (int(gxs.min()) + int(gxs.max())) // 2
            mid_y = int(round(gys.mean()))
            if int(gxs.max()) - int(gxs.min()) >= 3:
                for yy in range(max(2, mid_y - 1), min(h - 1, mid_y + 2)):
                    out[yy, mid_x] = (*PALETTE_RGB["ink_obsidian"], 255)
                    mm[yy, mid_x] = mat_keys.index("vael_face_dark")
        if "brass" in mat_keys and "vael_face_dark" in mat_keys:
            fys, fxs = np.where(mm == mat_keys.index("vael_face_dark"))
            bys, bxs = np.where(mm == mat_keys.index("brass"))
            if len(fxs) > 0 and len(bxs) > 0:
                snout_y0, snout_y1 = int(fys.min()) + 2, int(fys.max())
                cand = [(int(y), int(x)) for y, x in zip(bys, bxs) if snout_y0 <= y <= snout_y1 and x >= int(fxs.max()) - 2]
                if cand:
                    cy_s, cx_s = cand[len(cand) // 2]
                    out[cy_s, cx_s] = (*PALETTE_RGB["ink_obsidian"], 255)
                    if cx_s - 1 >= 2:
                        out[cy_s, cx_s - 1] = (*PALETTE_RGB["vael_bronze_dark"], 255)

    return out, mm


def paint_dead_cells_smears(arr: np.ndarray, sheet_name: str, f_idx: int) -> tuple[np.ndarray, np.ndarray]:
    """Paint sweeping Dead-Cells smears inside strict >= 2px margins on 96x64 attack/shoot sheets."""
    out = arr.copy()
    h, w, _ = out.shape
    luminous = np.zeros((h, w), dtype=bool)
    cx_base = w // 2  # 48 on 96x64!

    def set_lum(x: int, y: int, col_name: str) -> None:
        if 2 <= x <= w - 3 and 2 <= y <= h - 2:
            out[y, x] = (*PALETTE_RGB[col_name], 255)
            luminous[y, x] = True

    def draw_arc(cx: int, cy: int, r_outer: float, thickness: float, a_start_deg: float, a_end_deg: float, cols: tuple[str, str, str, str]) -> None:
        c_core, c_hot, c_mid, c_tail = cols
        a0, a1 = min(a_start_deg, a_end_deg), max(a_start_deg, a_end_deg)
        for y in range(max(2, cy - int(r_outer) - 2), min(h - 1, cy + int(r_outer) + 2)):
            for x in range(max(2, cx - int(r_outer) - 2), min(w - 2, cx + int(r_outer) + 2)):
                dx, dy = x - cx, y - cy
                rad = math.hypot(dx, dy)
                if not (r_outer - thickness <= rad <= r_outer):
                    continue
                ang = math.degrees(math.atan2(dy, dx))
                if not (a0 <= ang <= a1):
                    continue
                prog = (ang - a_start_deg) / max(1e-4, a_end_deg - a_start_deg)
                if a_end_deg < a_start_deg:
                    prog = (a_start_deg - ang) / max(1e-4, a_start_deg - a_end_deg)
                prog = max(0.0, min(1.0, prog))
                radial = (rad - (r_outer - thickness)) / max(1e-4, thickness)
                if prog < 0.25 and radial < (0.8 - prog * 3.0):
                    continue
                if radial > 0.72 and prog > 0.45:
                    set_lum(x, y, c_core)
                elif prog > 0.52:
                    set_lum(x, y, c_hot)
                elif prog > 0.22:
                    set_lum(x, y, c_mid)
                else:
                    set_lum(x, y, c_tail)

    is_wind = "windblade" in sheet_name
    fire_ramp = ("sand_cream", "fire_yellow", "fire_orange", "fire_blood")
    wind_ramp = ("sap_core", "sap_neon", "sap_jade", "sap_verdigris")
    ramp = wind_ramp if is_wind else fire_ramp

    if "attack1" in sheet_name:
        if f_idx == 2:
            draw_arc(cx_base + 2, 34, 25.0 if is_wind else 22.0, 5.5, -52.0, 40.0, ramp)
        elif f_idx == 3:
            draw_arc(cx_base + 4, 36, 22.0 if is_wind else 20.0, 3.0, -8.0, 52.0, (ramp[1], ramp[2], ramp[3], ramp[3]))
    elif "attack2" in sheet_name:
        if f_idx == 2:
            draw_arc(cx_base + 2, 35, 25.0 if is_wind else 22.0, 5.5, 48.0, -48.0, ramp)
        elif f_idx == 3:
            draw_arc(cx_base + 3, 33, 22.0 if is_wind else 20.0, 3.0, 5.0, -65.0, (ramp[1], ramp[2], ramp[3], ramp[3]))
    elif "attack3" in sheet_name:
        if f_idx == 2:
            draw_arc(cx_base, 34, 26.0 if is_wind else 23.0, 6.0, -108.0, 48.0, ramp)
        elif f_idx == 3:
            draw_arc(cx_base + 2, 36, 20.0, 3.0, -10.0, 55.0, (ramp[1], ramp[2], ramp[3], ramp[3]))
            for dx_d in range(-12, 16, 2):
                px = cx_base + 8 + dx_d
                py = 60 - int(3 * math.exp(-abs(dx_d) / 6.0))
                set_lum(px, py, "sap_neon" if is_wind else "sand_gold")
                set_lum(px, py + 1, "sap_jade" if is_wind else "sand_amber")
    elif sheet_name == "ira_shoot":
        if f_idx == 2:
            for bx in range(cx_base + 14, cx_base + 28):
                set_lum(bx, 39, "sap_neon" if bx < cx_base + 23 else "sap_core")
                set_lum(bx, 40, "sap_jade" if bx < cx_base + 23 else "sap_neon")
            for sx, sy in [(cx_base + 12, 36), (cx_base + 13, 42), (cx_base + 15, 37)]:
                set_lum(sx, sy, "fire_yellow")
        elif f_idx == 3:
            for bx in range(cx_base + 22, cx_base + 34):
                set_lum(bx, 37, "sap_core" if bx >= cx_base + 30 else "sap_jade")
    elif sheet_name == "vael_soldier_attack" and f_idx in (0, 1):
        neon_pts = np.argwhere(
            (out[:, :, 3] == 255)
            & (np.all(out[:, :, :3] == PALETTE_RGB["sap_neon"], axis=-1) | np.all(out[:, :, :3] == PALETTE_RGB["sap_core"], axis=-1))
            & (np.arange(w)[None, :] > cx_base)
        )
        if len(neon_pts) > 0:
            tip_idx = np.argmax(neon_pts[:, 1])
            y0, x0 = int(neon_pts[tip_idx, 0]), int(neon_pts[tip_idx, 1]) + 2
        else:
            x0, y0 = cx_base + 24, 34
        len_c = 10 if f_idx == 0 else 7
        for dx in range(0, len_c):
            spread = max(0, (len_c - dx) // 4)
            for dy in range(-spread, spread + 1):
                c_s = "sap_core" if dx > len_c - 4 else ("sap_neon" if abs(dy) <= 1 else "fire_yellow")
                set_lum(x0 + dx, y0 + dy, c_s)

    return out, luminous


def apply_material_selout(arr: np.ndarray, mat_map: np.ndarray, mat_keys: list[str], luminous_mask: np.ndarray) -> np.ndarray:
    """Apply crisp 1px directional sel-out inside safe bounds [2..w-3, 2..h-1] using exact Material IDs."""
    h, w, _ = arr.shape
    out = arr.copy()
    solid = (arr[:, :, 3] == 255) & (~luminous_mask)

    for y in range(2, h):
        for x in range(2, w - 2):
            if arr[y, x, 3] == 255:
                continue
            dirs = []
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + ox, y + oy
                if 0 <= nx < w and 0 <= ny < h and solid[ny, nx]:
                    dirs.append((ox, oy, int(mat_map[ny, nx])))
            if not dirs:
                continue
            is_lit_edge = any(ox > 0 or oy > 0 for ox, oy, _ in dirs) and not any(ox < 0 or oy < 0 for ox, oy, _ in dirs)
            if is_lit_edge:
                m_idx = dirs[0][2]
                m_key = mat_keys[m_idx] if 0 <= m_idx < len(mat_keys) else "cloak"
                out[y, x] = (*PALETTE_RGB[MAT_SUNLIT_SELOUT.get(m_key, "sand_deep")], 255)
            else:
                out[y, x] = (*PALETTE_RGB["ink_obsidian"], 255)
    return out


def enforce_ground_and_margins(frames: list[np.ndarray], sheet_name: str, anim: str, pivot_type: str) -> list[np.ndarray]:
    """Strictly guarantee: 2 <= x <= w-3, y >= 2, and exact per-frame foot placement at y=63 (or <=4px / <=6px air)."""
    h, w, _ = frames[0].shape
    out: list[np.ndarray] = []

    always_y63 = {
        "ira_idle", "ira_crystal_arm_idle", "ira_attack1", "ira_attack2",
        "ira_windblade_attack1", "ira_windblade_attack2",
        "ira_shoot", "ira_hurt", "ira_death",
        "vael_soldier_idle", "vael_soldier_windup", "vael_soldier_attack",
        "vael_soldier_stagger", "vael_soldier_death",
    }

    # For run/walk/roll/attack3 compute cycle-base shift from lowest floor contact frame
    f_max_ys = []
    for fr in frames:
        ys = np.where(fr[:, :, 3] == 255)[0]
        f_max_ys.append(int(ys.max()) if len(ys) else h - 1)

    for i, fr in enumerate(frames):
        ys, xs = np.where(fr[:, :, 3] == 255)
        if len(xs) == 0:
            out.append(fr)
            continue
        cur = fr.copy()
        cur_max_y = int(ys.max())
        cur_min_y = int(ys.min())

        # Determine exact target dy per sheet policy
        if sheet_name in always_y63:
            dy = (h - 1) - cur_max_y
        elif sheet_name in ("ira_run", "vael_soldier_walk", "ira_roll"):
            base_shift = (h - 1) - max(f_max_ys)
            projected_y = cur_max_y + base_shift
            # Clamp max height off ground to <= 4px (y >= 59) & force roll f0/f4/f5 onto y=63!
            if sheet_name == "ira_roll" and i in (0, 4, 5):
                dy = (h - 1) - cur_max_y
            elif projected_y < h - 5:
                dy = (h - 5) - cur_max_y
            else:
                dy = base_shift
        elif anim == "attack3_aerial_slam":
            if i in (0, 3, 4, 5):
                dy = (h - 1) - cur_max_y
            else:
                base_shift = (h - 1) - max(f_max_ys)
                dy = max(base_shift, (h - 7) - cur_max_y)  # <= 6px leap cap!
        else:
            # jump / fall / wallslide air states: keep >= 2px below top & above bottom
            dy = 0
            if cur_min_y < 3:
                dy = 3 - cur_min_y
            elif cur_max_y > h - 3:
                dy = (h - 3) - cur_max_y

        # Prevent upward overflow across top margin (< 2)
        if cur_min_y + dy < 2:
            dy = 2 - cur_min_y

        # Enforce horizontal >= 2px margins on left/right (minimal shift only if needed!)
        dx = 0
        min_x, max_x = int(xs.min()), int(xs.max())
        if min_x < 2:
            dx = 2 - min_x
        elif max_x > w - 3:
            dx = (w - 3) - max_x

        shifted = np.zeros_like(cur)
        for yy in range(h):
            ny = yy + dy
            if not (2 <= ny < h):
                continue
            for xx in range(w):
                if cur[yy, xx, 3] == 255:
                    nx = xx + dx
                    if 2 <= nx <= w - 3:
                        shifted[ny, nx] = cur[yy, xx]
        out.append(shifted)

    return out


def build_libresprite_batch_js(sheet_paths: list[Path]) -> None:
    """Emit palette-locking LibreSprite 1.3 script (strictly preserves per-material pixel accuracy, ZERO cross-quantize boiling!)."""
    pal_js = ", ".join(f"[{PALETTE_RGB[n][0]}, {PALETTE_RGB[n][1]}, {PALETTE_RGB[n][2]}]" for n, _, _ in PALETTE_ENTRIES)
    files_js = ",\n  ".join(json.dumps(str(p).replace("\\", "/")) for p in sheet_paths)
    gpl_js = json.dumps(r"d:/Project z/Assets/Art/Palette/sandbound_master.gpl")

    js = f"""// LibreSprite 1.3 Batch Export & Strict 41-Palette Verification Pass (Zero Boiling)
const PAL = [{pal_js}];
const TARGET_FILES = [
  {files_js}
];
const GPL_PATH = {gpl_js};

function isInPal(r, g, b) {{
  for (let i = 0; i < PAL.length; ++i) {{
    if (PAL[i][0] === r && PAL[i][1] === g && PAL[i][2] === b) return true;
  }}
  return false;
}}

for (let fi = 0; fi < TARGET_FILES.length; ++fi) {{
  const doc = app.open(TARGET_FILES[fi]);
  const spr = app.activeSprite;
  spr.loadPalette(GPL_PATH);
  const img = spr.layer(0).cel(0).image;
  const w = img.width;
  const h = img.height;
  const data = img.getImageData();
  const out = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; ++i) {{
    const o = i * 4;
    if (data[o + 3] < 128) {{
      out[o] = 0; out[o + 1] = 0; out[o + 2] = 0; out[o + 3] = 0;
    }} else {{
      out[o] = data[o]; out[o + 1] = data[o + 1]; out[o + 2] = data[o + 2]; out[o + 3] = 255;
      if (!isInPal(out[o], out[o + 1], out[o + 2])) {{
        throw new Error("Off-palette color leaked into " + TARGET_FILES[fi]);
      }}
    }}
  }}
  img.putImageData(out);
  spr.commit();
  spr.save();
  doc.close();
}}
"""
    JS_PATH.write_text(js, encoding="utf-8")


def main() -> None:
    lut = json.loads((RAW_ROOT / "material_lut.json").read_text(encoding="utf-8"))
    mat_keys = list(lut["id_colors"].keys())
    exported_paths: list[Path] = []

    for folder, name, anim, fw, fh, fc, fps, pivot_type, pivot_norm, wpn in SHEET_SPECS:
        raw_dir = RAW_ROOT / name
        if not raw_dir.exists():
            raise FileNotFoundError(f"Missing Blender raw frames: {raw_dir}")

        processed_frames: list[np.ndarray] = []
        for i in range(fc):
            f_rgb = np.array(Image.open(raw_dir / f"f{i:02d}.png").convert("RGBA"), dtype=np.uint8)
            id_rgb = np.array(Image.open(raw_dir / f"id{i:02d}.png").convert("RGBA"), dtype=np.uint8)

            dec, mat_map = decode_per_material(f_rgb, id_rgb, lut)
            clean, mat_map = remove_isolated_islands(dec, mat_map)
            feat, mat_map = refine_features(clean, mat_map, mat_keys, name, i)
            smeared, lum_mask = paint_dead_cells_smears(feat, name, i)
            outlined = apply_material_selout(smeared, mat_map, mat_keys, lum_mask)
            processed_frames.append(outlined)

        final_frames = enforce_ground_and_margins(processed_frames, name, anim, pivot_type)
        sheet = np.concatenate(final_frames, axis=1)
        out_dir = ROOT / "Assets" / "Art" / folder
        out_dir.mkdir(parents=True, exist_ok=True)
        out_png = out_dir / f"{name}.png"
        Image.fromarray(sheet, "RGBA").save(out_png)
        exported_paths.append(out_png)

        meta = {
            "sprite": name,
            "animation": anim,
            "weapon": wpn,
            "frameSize": [fw, fh],
            "frameCount": fc,
            "fps": fps,
            "ppu": 32,
            "pivot": pivot_type,
            "pivotNormalized": pivot_norm,
            "pipeline": "Blender 5.3 Flat-4-Band+MatID -> Per-Material Decode -> LibreSprite 1.3 Palette Lock",
        }
        if anim == "attack3_aerial_slam":
            meta["leap"] = True
        out_png.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Export updated enemy_vael_soldier.png directly from new vael_soldier_idle.png (Req C13!)
    vael_idle_src = ROOT / "Assets/Art/Enemies/vael_soldier_idle.png"
    enemy_vael_dst = ROOT / "Assets/Art/Enemies/enemy_vael_soldier.png"
    shutil.copy2(vael_idle_src, enemy_vael_dst)
    exported_paths.append(enemy_vael_dst)
    (enemy_vael_dst.with_suffix(".json")).write_text(
        json.dumps(
            {
                "entity": "vael_melee_soldier",
                "animation": "idle",
                "frameSize": [64, 64],
                "frameCount": 6,
                "fps": 7,
                "ppu": 32,
                "pivot": "bottom_center",
                "pivotNormalized": [0.5, 0.0],
                "source": "vael_soldier_idle.png (Blender 5.3 + LibreSprite 1.3)",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    build_libresprite_batch_js(exported_paths)
    print(f"Processed {len(exported_paths)} sheets (22 Dot 1 + enemy_vael_soldier) with per-material LUT & zero boiling.")


if __name__ == "__main__":
    main()
