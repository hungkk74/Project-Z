"""Post-processor, Stage 2-3 Progression Builder, Crystal VFX & HUD Bars for Ira Crystal Mechanics.

Outputs (strictly locked to 41-color sandbound_master palette, 0 semi-transparent pixels):
  Assets/Art/Characters/Ira/:
    - ira_parry.png + .json (96x64 x6)
    - ira_crystal_attack.png + .json (96x64 x7)
    - ira_crystal_arm_idle_stage2.png + .json (64x64 x6)
    - ira_crystal_arm_idle_stage3.png + .json (64x64 x6)
    - ira_vfx_absorb.png + .json (64x64 x6, with anchor synced to ira_parry f3 hand)
    - ira_vfx_release.png + .json (96x64 x6, with anchor synced to ira_crystal_attack f3 impact)
  Assets/Art/UI/:
    - hud_resonance_bar.png + .json (192x48)
    - hud_corruption_bar.png + .json (192x48)

Zero edits or overwrites to any existing approved Dot 1 or Dot 2 asset.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import px_blender_cleanup as P1
from px_palette import ALLOWED_RGB_SET, PALETTE_RGB

ROOT = Path(r"d:\Project z")
IRA_DIR = ROOT / "Assets" / "Art" / "Characters" / "Ira"
UI_DIR = ROOT / "Assets" / "Art" / "UI"
RAW_ROOT = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\blender_raw_ira_crystal")
REVIEW_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\Dot1_New_Review")

# Handcrafted faceted pixel crystal overlay masks for Stage 2 & Stage 3 on top of exact ira_crystal_arm_idle frames.
# Codes: 'a'=sap_abyss, 'v'=sap_verdigris, 'j'=sap_jade, '+'=sap_neon, '*'=sap_core
STAGE2_PATCH: dict[tuple[int, int], str] = {
    # Left shoulder erupting crystal crown (top-left lit tips * / +, shadowed base v / a)
    (29, 31): "*", (30, 31): "v",
    (28, 32): "*", (29, 32): "+", (30, 32): "j", (31, 32): "a",
    (27, 33): "+", (28, 33): "*", (29, 33): "+", (30, 33): "j", (31, 33): "v",
    (27, 34): "j", (28, 34): "+", (29, 34): "j", (30, 34): "j", (31, 34): "v", (32, 34): "a",
    (27, 35): "v", (28, 35): "+", (29, 35): "j", (30, 35): "j", (31, 35): "v",
    (28, 36): "j", (29, 36): "j", (30, 36): "v", (31, 36): "v",
    # Partial chest crystal growth below left forearm (creeping onto upper chest & compass harness)
    (29, 41): "v", (30, 41): "j", (31, 41): "+",
    (29, 42): "a", (30, 42): "v", (31, 42): "+", (32, 42): "j", (33, 42): "j", (34, 42): "v",
    (30, 43): "a", (31, 43): "j", (32, 43): "+", (33, 43): "j", (34, 43): "+", (35, 43): "j", (36, 43): "v",
    (31, 44): "v", (32, 44): "j", (33, 44): "*", (34, 44): "+", (35, 44): "j", (36, 44): "v", (37, 44): "a",
    (32, 45): "a", (33, 45): "j", (34, 45): "+", (35, 45): "j", (36, 45): "v",
    (33, 46): "a", (34, 46): "v", (35, 46): "j", (36, 46): "a",
}

# Stage 3 vastly expands infection for clear 1x contrast vs Stage 2:
# - Broad faceted crystal encrustation up left neck & left cheek/veil (without sap_core glare on cheek)
# - 3 distinct protruding crystal spikes on turban (left temple, mid terracotta horn, crown spire)
# - Bright glowing cyan left eye (brightest point on entire face) + denser chest cluster
STAGE3_EXTRA: dict[tuple[int, int], str] = {
    # Additional chest crystal ridge over Stage 2
    (36, 42): "v", (37, 42): "a",
    (37, 43): "j", (38, 43): "a",
    (38, 44): "v", (36, 45): "j", (37, 45): "a",
    (32, 46): "v", (36, 46): "v", (33, 47): "a", (34, 47): "v", (35, 47): "a",
    # Broad continuous crystal neck armor climbing cleanly from left shoulder
    (27, 32): "+", (28, 32): "+", (29, 32): "+", (30, 32): "j", (31, 32): "j", (32, 32): "v", (33, 32): "a",
    (28, 33): "*", (29, 33): "+", (30, 33): "j", (31, 33): "j", (32, 33): "v", (33, 33): "v", (34, 33): "a",
    (29, 34): "+", (30, 34): "j", (31, 34): "j", (32, 34): "v", (33, 34): "a",
    # Prominent beveled left cheek & mask-side crystal plate (sap_neon/sap_jade/sap_verdigris -> keeps eye brightest!)
    (27, 31): "j", (28, 31): "+", (29, 31): "+", (30, 31): "j", (31, 31): "j", (32, 31): "v", (33, 31): "a",
    (27, 30): "+", (28, 30): "+", (29, 30): "j", (30, 30): "j", (31, 30): "v", (32, 30): "a",
    (28, 29): "+", (29, 29): "j", (30, 29): "j", (31, 29): "v", (32, 29): "v", (33, 29): "a",
    # Glowing cyan LEFT EYE (3px bright sap_core/sap_neon beacon + crisp orbital frame — brightest facial point!)
    (31, 28): "v", (32, 28): "*", (33, 28): "*", (32, 27): "+",
    # Spike 1: Protruding crystal horn from left indigo temple band (jutting left into air at x=23..28)
    (23, 25): "*", (24, 25): "*", (25, 25): "+", (26, 25): "j", (27, 25): "v",
    (24, 26): "+", (25, 26): "j", (26, 26): "j", (27, 26): "v", (28, 26): "a",
    (26, 27): "v", (27, 27): "a",
    # Spike 2: Protruding crystal horn from middle terracotta turban fold (x=24..29, y=21..24)
    (24, 21): "*", (25, 21): "+",
    (25, 22): "*", (26, 22): "+", (27, 22): "j",
    (26, 23): "+", (27, 23): "j", (28, 23): "v",
    (27, 24): "j", (28, 24): "v", (29, 24): "a",
    # Spike 3: Rising crystal spire above upper-left gold turban crown (x=29..32, y=16..20)
    (30, 16): "*", (31, 16): "+",
    (30, 17): "*", (31, 17): "+", (32, 17): "v",
    (29, 18): "+", (30, 18): "j", (31, 18): "j", (32, 18): "v",
    (29, 19): "+", (30, 19): "j", (31, 19): "v", (32, 19): "a",
    (30, 20): "v", (31, 20): "a",
}

CRYSTAL_CODE = {
    "a": "sap_abyss",
    "v": "sap_verdigris",
    "j": "sap_jade",
    "+": "sap_neon",
    "*": "sap_core",
}


def _assert_clean_palette(arr: np.ndarray, label: str) -> None:
    a = arr[:, :, 3]
    semi = int(((a > 0) & (a < 255)).sum())
    if semi:
        raise AssertionError(f"{label}: found {semi} semi-transparent pixels")
    off = {tuple(int(v) for v in c) for c in arr[a == 255][:, :3]} - ALLOWED_RGB_SET
    if off:
        raise AssertionError(f"{label}: found {len(off)} off-palette colors: {list(off)[:5]}")


def _facet_crystals(arr: np.ndarray, mm: np.ndarray, mat_keys: list[str], boost_flash: bool = False) -> np.ndarray:
    """Apply crisp top-left beveled crystalline facets strictly to crystal / em_sap pixels."""
    out = arr.copy()
    cr_ids = [mat_keys.index(k) for k in ("crystal", "em_sap") if k in mat_keys]
    if not cr_ids:
        return out
    h, w, _ = out.shape
    mask = np.isin(mm, cr_ids)
    # Exclude tiny isolated waist compass dot when below waist & tiny
    cys, cxs = np.where(mask)
    if len(cxs) < 4:
        return out

    # Cluster crystal pixels; only facet prominent clusters (>= 8px) or keep compass glow clean
    visited = np.zeros((h, w), dtype=bool)
    for sy, sx in zip(cys, cxs):
        if visited[sy, sx]:
            continue
        stack = [(int(sy), int(sx))]
        visited[sy, sx] = True
        comp = []
        while stack:
            cy_i, cx_i = stack.pop()
            comp.append((cy_i, cx_i))
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    ny, nx = cy_i + oy, cx_i + ox
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) < 8:
            continue
        ys_c = [p[0] for p in comp]
        xs_c = [p[1] for p in comp]
        min_y_c, max_y_c = min(ys_c), max(ys_c)
        min_x_c, max_x_c = min(xs_c), max(xs_c)
        span_y = max(1, max_y_c - min_y_c)
        span_x = max(1, max_x_c - min_x_c)
        for y, x in comp:
            rel_y = (y - min_y_c) / span_y
            rel_x = (x - min_x_c) / span_x
            is_tip = (x >= max_x_c - 1) or (y <= min_y_c + 1)
            is_ridge = ((x + y) % 4 == 0) and rel_y < 0.68
            if boost_flash:
                if is_tip or rel_y < 0.42 or is_ridge:
                    c = "sap_core"
                elif rel_y < 0.72:
                    c = "sap_neon"
                else:
                    c = "sap_jade"
            else:
                if is_tip or (rel_y < 0.24 and rel_x > 0.35):
                    c = "sap_core"
                elif rel_y < 0.48 or is_ridge:
                    c = "sap_neon"
                elif rel_y < 0.76:
                    c = "sap_jade"
                else:
                    c = "sap_verdigris" if x > min_x_c + 1 else "sap_abyss"
            out[y, x] = (*PALETTE_RGB[c], 255)
    return out


def _draw_parry_deflect_sparks(arr: np.ndarray, hx: int, hy: int) -> tuple[np.ndarray, np.ndarray]:
    """Paint crisp deflection crystal shock-rim & spark cross ahead of parry shield in f3."""
    out = arr.copy()
    h, w, _ = out.shape
    lum = np.zeros((h, w), dtype=bool)

    def put_l(px: int, py: int, cn: str) -> None:
        if 3 <= px <= w - 4 and 3 <= py <= h - 3:
            out[py, px] = (*PALETTE_RGB[cn], 255)
            lum[py, px] = True

    # Curved vertical turquoise shield shock crescent just ahead of crystal forearm
    for ang_deg in range(-62, 63, 4):
        rad = math.radians(ang_deg)
        for dr, cn in ((7.0, "sap_jade"), (8.0, "sap_neon"), (9.0, "sap_core")):
            if abs(ang_deg) > 42 and cn == "sap_core":
                continue
            px = int(round(hx + math.cos(rad) * dr))
            py = int(round(hy + math.sin(rad) * (dr * 1.15)))
            put_l(px, py, cn)
    # Tight star-diamond deflection flare at block contact point
    cx_hit, cy_hit = min(w - 6, hx + 8), hy
    for d in range(-4, 5):
        cn = "sap_core" if abs(d) <= 2 else "sap_neon"
        put_l(cx_hit + d, cy_hit, cn)
        put_l(cx_hit, cy_hit + d, cn)
    for sx, sy in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        put_l(cx_hit + sx, cy_hit + sy, "sap_jade")
    return out, lum


def _draw_crystal_attack_fx(arr: np.ndarray, sheet_name: str, f_idx: int, hand_x: int, hand_y: int) -> tuple[np.ndarray, np.ndarray]:
    """Paint distinctive turquoise-emerald crystal lance smears & flying crystal splinters (zero orange sword hues!)."""
    out = arr.copy()
    h, w, _ = out.shape
    lum = np.zeros((h, w), dtype=bool)

    def put_l(px: int, py: int, cn: str) -> None:
        if 2 <= px <= w - 5 and 2 <= py <= h - 2:
            out[py, px] = (*PALETTE_RGB[cn], 255)
            lum[py, px] = True

    def draw_crystal_arc(cx: int, cy: int, r_out: float, thick: float, a0_d: float, a1_d: float, cols: tuple[str, str, str, str]) -> None:
        c_core, c_hot, c_mid, c_tail = cols
        a0, a1 = min(a0_d, a1_d), max(a0_d, a1_d)
        for y in range(max(2, cy - int(r_out) - 2), min(h - 2, cy + int(r_out) + 2)):
            for x in range(max(2, cx - int(r_out) - 2), min(w - 5, cx + int(r_out) + 2)):
                dx, dy = x - cx, y - cy
                rad = math.hypot(dx, dy)
                if not (r_out - thick <= rad <= r_out):
                    continue
                ang = math.degrees(math.atan2(dy, dx))
                if not (a0 <= ang <= a1):
                    continue
                radial = (rad - (r_out - thick)) / max(1e-4, thick)
                prog = (ang - a0) / max(1e-4, a1 - a0)
                if (prog < 0.18 or prog > 0.82) and radial < 0.45:
                    continue
                if radial > 0.72 and 0.22 <= prog <= 0.78:
                    put_l(x, y, c_core)
                elif radial > 0.45:
                    put_l(x, y, c_hot)
                elif radial > 0.20:
                    put_l(x, y, c_mid)
                else:
                    put_l(x, y, c_tail)

    def draw_tapered_blade(cx: float, cy: float, ang_deg: float, length: float, half_w: float) -> None:
        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        nx_v, ny_v = -sa, ca
        steps = max(4, int(length * 2))
        for s in range(steps + 1):
            t = s / steps
            hw = max(0.35, half_w * (1.0 - t))
            for k in range(-int(math.ceil(hw)) - 1, int(math.ceil(hw)) + 2):
                px = int(round(cx + ca * length * t + nx_v * k))
                py = int(round(cy + sa * length * t + ny_v * k))
                if abs(k) <= hw:
                    cn = "sap_core" if (t > 0.65 or k <= 0 and t > 0.25) else ("sap_neon" if k <= 0 else "sap_jade")
                    put_l(px, py, cn)

    if f_idx == 1:
        for dx, dy, cn in ((-2, 0, "sap_neon"), (2, 0, "sap_neon"), (0, -2, "sap_core"), (0, 2, "sap_jade"), (0, 0, "sap_core")):
            put_l(hand_x + dx, hand_y + dy, cn)
    elif f_idx == 2:
        arc_cx = min(68, hand_x - 3)
        draw_crystal_arc(arc_cx, hand_y, 22.0, 5.0, -52.0, 52.0, ("sap_core", "sap_neon", "sap_jade", "sap_verdigris"))
        for deg, ln, hw in ((-18, 20, 1.8), (0, 24, 2.2), (18, 19, 1.8)):
            draw_tapered_blade(arc_cx + 3, hand_y, deg, ln, hw)
    elif f_idx == 3:
        arc_cx = min(66, hand_x - 2)
        draw_crystal_arc(arc_cx, hand_y, 24.5, 5.5, -56.0, 56.0, ("sap_core", "sap_neon", "sap_jade", "sap_verdigris"))
        for deg, ln, hw in ((-28, 19, 1.8), (-11, 23, 2.4), (0, 26, 2.8), (12, 22, 2.3), (27, 18, 1.7)):
            draw_tapered_blade(arc_cx + 3, hand_y, deg, ln, hw)
    elif f_idx == 4:
        arc_cx = min(68, hand_x)
        draw_crystal_arc(arc_cx, hand_y, 23.0, 3.0, -48.0, 48.0, ("sap_neon", "sap_jade", "sap_verdigris", "sap_abyss"))
        for sx, sy, cn in ((arc_cx + 16, hand_y - 10, "sap_core"), (arc_cx + 21, hand_y - 2, "sap_neon"), (arc_cx + 17, hand_y + 9, "sap_jade")):
            put_l(sx, sy, cn)
            put_l(sx + 1, sy, "sap_verdigris")
    return out, lum


def build_parry_only() -> tuple[int, int]:
    """Decode & finish ira_parry (96x64 x6), return updated f3 hand anchor & sync ira_vfx_absorb.json if shifted."""
    lut = json.loads((RAW_ROOT / "material_lut.json").read_text(encoding="utf-8"))
    mat_keys = list(lut["id_colors"].keys())

    parry_hand_anchor = (52, 34)
    raw_dir = RAW_ROOT / "ira_parry"
    parry_frames: list[np.ndarray] = []
    parry_hand_per_frame: list[tuple[int, int]] = []
    for i in range(6):
        f_rgb = np.array(Image.open(raw_dir / f"f{i:02d}.png").convert("RGBA"), dtype=np.uint8)
        id_rgb = np.array(Image.open(raw_dir / f"id{i:02d}.png").convert("RGBA"), dtype=np.uint8)
        dec, mm = P1.decode_per_material(f_rgb, id_rgb, lut)
        clean, mm = P1.remove_isolated_islands(dec, mm)
        feat, mm = P1.refine_features(clean, mm, mat_keys, "ira_parry", i)
        feat = _facet_crystals(feat, mm, mat_keys, boost_flash=(i == 3))

        cr_ids = [mat_keys.index(k) for k in ("crystal", "em_sap") if k in mat_keys]
        cys, cxs = np.where(np.isin(mm, cr_ids) & (np.arange(64)[:, None] < 48))
        if len(cxs) > 0:
            hx_i = int(round(float(np.percentile(cxs, 80))))
            hy_i = int(round(float(np.mean(cys))))
        else:
            hx_i, hy_i = 52, 34
        parry_hand_per_frame.append((hx_i, hy_i))

        if i == 3:
            smeared, lum_mask = _draw_parry_deflect_sparks(feat, hx_i, hy_i)
        else:
            smeared, lum_mask = feat, np.zeros((64, 96), dtype=bool)
        outlined = P1.apply_material_selout(smeared, mm, mat_keys, lum_mask)
        parry_frames.append(outlined)

    final_parry: list[np.ndarray] = []
    head_ys: list[int] = []
    for i, fr in enumerate(parry_frames):
        ys, xs = np.where(fr[:, :, 3] == 255)
        dy = 63 - int(ys.max())
        if int(ys.min()) + dy < 2:
            dy = 2 - int(ys.min())
        dx = 0
        if int(xs.min()) < 2:
            dx = 2 - int(xs.min())
        elif int(xs.max()) > 93:
            dx = 93 - int(xs.max())
        sh = np.zeros_like(fr)
        for yy in range(64):
            ny = yy + dy
            if not (2 <= ny < 64):
                continue
            for xx in range(96):
                if fr[yy, xx, 3] == 255:
                    nx = xx + dx
                    if 2 <= nx <= 93:
                        sh[ny, nx] = fr[yy, xx]
        final_parry.append(sh)
        head_ys.append(int(np.where(sh[:, :, 3] == 255)[0].min()))
        if i == 3:
            hx_raw, hy_raw = parry_hand_per_frame[i]
            parry_hand_anchor = (int(hx_raw + dx), int(hy_raw + dy))

    sheet_parry = np.concatenate(final_parry, axis=1)
    _assert_clean_palette(sheet_parry, "ira_parry")
    Image.fromarray(sheet_parry, "RGBA").save(IRA_DIR / "ira_parry.png")
    (IRA_DIR / "ira_parry.json").write_text(json.dumps({
        "sprite": "ira_parry",
        "animation": "parry",
        "weapon": "crystal_arm",
        "frameSize": [96, 64],
        "frameCount": 6,
        "fps": 12,
        "ppu": 32,
        "pivot": "bottom_center",
        "pivotNormalized": [0.5, 0.0],
        "palette": "sandbound_master_41",
        "handAnchorF3": list(parry_hand_anchor),
        "headTopYPerFrame": head_ys,
        "pipeline": "Blender 5.3 Flat-4-Band+MatID -> Per-Material Decode -> Palette Lock",
    }, indent=2), encoding="utf-8")

    # Sync ira_vfx_absorb.json anchor cleanly without rewriting approved ira_vfx_absorb.png pixels
    vfx_abs_json = IRA_DIR / "ira_vfx_absorb.json"
    if vfx_abs_json.exists():
        meta_abs = json.loads(vfx_abs_json.read_text(encoding="utf-8"))
        meta_abs["anchor"] = [max(20, min(44, parry_hand_anchor[0] - 16)), max(18, min(46, parry_hand_anchor[1]))]
        meta_abs["targetParryF3Hand"] = list(parry_hand_anchor)
        vfx_abs_json.write_text(json.dumps(meta_abs, indent=2), encoding="utf-8")

    print(f"  OK Characters/Ira/ira_parry.png (96x64 x6) f3_hand_anchor={parry_hand_anchor} head_top_y={head_ys}")
    return parry_hand_anchor


def build_parry_and_crystal_attack() -> tuple[tuple[int, int], tuple[int, int]]:
    """Decode & finish ira_parry (96x64 x6) and ira_crystal_attack (96x64 x7). Returns hand & impact anchors."""
    lut = json.loads((RAW_ROOT / "material_lut.json").read_text(encoding="utf-8"))
    mat_keys = list(lut["id_colors"].keys())
    parry_hand_anchor = build_parry_only()
    atk_impact_anchor = (82, 41)
    raw_dir_atk = RAW_ROOT / "ira_crystal_attack"
    atk_frames: list[np.ndarray] = []
    atk_anchor_raw = (68, 34)
    for i in range(7):
        f_rgb = np.array(Image.open(raw_dir_atk / f"f{i:02d}.png").convert("RGBA"), dtype=np.uint8)
        id_rgb = np.array(Image.open(raw_dir_atk / f"id{i:02d}.png").convert("RGBA"), dtype=np.uint8)
        dec, mm = P1.decode_per_material(f_rgb, id_rgb, lut)
        clean, mm = P1.remove_isolated_islands(dec, mm)
        feat, mm = P1.refine_features(clean, mm, mat_keys, "ira_crystal_attack", i)
        feat = _facet_crystals(feat, mm, mat_keys, boost_flash=(i in (2, 3)))

        cr_ids = [mat_keys.index(k) for k in ("crystal", "em_sap") if k in mat_keys]
        cys, cxs = np.where(np.isin(mm, cr_ids) & (np.arange(64)[:, None] < 48))
        if len(cxs) > 0:
            hx_i = int(round(float(np.percentile(cxs, 72))))
            hy_i = int(round(float(np.mean(cys))))
        else:
            hx_i, hy_i = 58, 34
        smeared, lum_mask = _draw_crystal_attack_fx(feat, "ira_crystal_attack", i, hx_i, hy_i)
        outlined = P1.apply_material_selout(smeared, mm, mat_keys, lum_mask)
        atk_frames.append(outlined)
        if i == 3:
            atk_anchor_raw = (min(88, hx_i + 14), hy_i)

    final_atk: list[np.ndarray] = []
    for i, fr in enumerate(atk_frames):
        ys, xs = np.where(fr[:, :, 3] == 255)
        dy = 63 - int(ys.max())
        if int(ys.min()) + dy < 2:
            dy = 2 - int(ys.min())
        dx = 0
        if int(xs.min()) < 2:
            dx = 2 - int(xs.min())
        elif int(xs.max()) > 93:
            dx = 93 - int(xs.max())
        sh = np.zeros_like(fr)
        for yy in range(64):
            ny = yy + dy
            if not (2 <= ny < 64):
                continue
            for xx in range(96):
                if fr[yy, xx, 3] == 255:
                    nx = xx + dx
                    if 2 <= nx <= 93:
                        sh[ny, nx] = fr[yy, xx]
        final_atk.append(sh)
        if i == 3:
            atk_impact_anchor = (int(atk_anchor_raw[0] + dx), int(atk_anchor_raw[1] + dy))

    sheet_atk = np.concatenate(final_atk, axis=1)
    _assert_clean_palette(sheet_atk, "ira_crystal_attack")
    Image.fromarray(sheet_atk, "RGBA").save(IRA_DIR / "ira_crystal_attack.png")
    (IRA_DIR / "ira_crystal_attack.json").write_text(json.dumps({
        "sprite": "ira_crystal_attack",
        "animation": "crystal_attack",
        "weapon": "crystal_arm",
        "frameSize": [96, 64],
        "frameCount": 7,
        "fps": 14,
        "ppu": 32,
        "pivot": "bottom_center",
        "pivotNormalized": [0.5, 0.0],
        "palette": "sandbound_master_41",
        "impactAnchorF3": list(atk_impact_anchor),
        "pipeline": "Blender 5.3 Flat-4-Band+MatID -> Per-Material Decode -> Palette Lock",
    }, indent=2), encoding="utf-8")
    print(f"  OK Characters/Ira/ira_crystal_attack.png (96x64 x7) f3_impact_anchor={atk_impact_anchor}")

    return parry_hand_anchor, atk_impact_anchor


def build_crystal_stages_2_and_3(only_stages: tuple[int, ...] = (2, 3)) -> None:
    """Build Stage 2 & Stage 3 progression directly on top of exact approved ira_crystal_arm_idle.png pixels!"""
    base_sheet = np.array(Image.open(IRA_DIR / "ira_crystal_arm_idle.png").convert("RGBA"), dtype=np.uint8)
    base_frames = [base_sheet[:, i * 64:(i + 1) * 64].copy() for i in range(6)]

    for stage_num, out_name in ((2, "ira_crystal_arm_idle_stage2"), (3, "ira_crystal_arm_idle_stage3")):
        if stage_num not in only_stages:
            continue
        frames_out: list[np.ndarray] = []
        for f_idx, bf in enumerate(base_frames):
            fr = bf.copy()
            # Apply Stage 2 shoulder + partial chest crystal growth
            for (px, py), code in STAGE2_PATCH.items():
                col = CRYSTAL_CODE[code]
                # Subtle living shimmer across breath peak f2/f3 on tip ridges (keeps idle diff strictly inside 4-20%)
                if f_idx in (2, 3) and code == "+" and (px + py) % 2 == 0:
                    col = "sap_core"
                fr[py, px] = (*PALETTE_RGB[col], 255)
            # Apply Stage 3 neck + left cheek + turban crystal flecks + left eye glow
            if stage_num == 3:
                for (px, py), code in STAGE3_EXTRA.items():
                    col = CRYSTAL_CODE[code]
                    if f_idx in (2, 3) and code == "+" and (px == 33 and py == 28):
                        col = "sap_core"
                    fr[py, px] = (*PALETTE_RGB[col], 255)
            frames_out.append(fr)

        sheet = np.concatenate(frames_out, axis=1)
        _assert_clean_palette(sheet, out_name)
        Image.fromarray(sheet, "RGBA").save(IRA_DIR / f"{out_name}.png")
        (IRA_DIR / f"{out_name}.json").write_text(json.dumps({
            "sprite": out_name,
            "animation": "idle",
            "weapon": "crystal_arm",
            "infectionStage": stage_num,
            "frameSize": [64, 64],
            "frameCount": 6,
            "fps": 8,
            "ppu": 32,
            "pivot": "bottom_center",
            "pivotNormalized": [0.5, 0.0],
            "palette": "sandbound_master_41",
            "baseSource": "ira_crystal_arm_idle.png",
        }, indent=2), encoding="utf-8")
        print(f"  OK Characters/Ira/{out_name}.png (64x64 x6)")


def _draw_pixel_line_vfx(arr: np.ndarray, x0: float, y0: float, x1: float, y1: float, col: str, fw: int, fh: int) -> None:
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2.5) + 1)
    for s in range(steps + 1):
        t = s / steps
        px = int(round(x0 + (x1 - x0) * t))
        py = int(round(y0 + (y1 - y0) * t))
        if 3 <= px <= fw - 4 and 3 <= py <= fh - 4:
            arr[py, px] = (*PALETTE_RGB[col], 255)


def build_vfx_sheets(parry_hand_anchor: tuple[int, int], atk_impact_anchor: tuple[int, int]) -> None:
    """Build pixel-art ira_vfx_absorb (64x64 x6) & ira_vfx_release (96x64 x6) aligned to f3 anchors."""
    # Map ira_parry (96x64) f3 hand anchor into bottom_center-aligned 64x64 frame: ax = hx - 16
    abs_ax = max(20, min(44, parry_hand_anchor[0] - 16))
    abs_ay = max(18, min(46, parry_hand_anchor[1]))

    # 1. ira_vfx_absorb (64x64 x6): incoming rays & constricting crystal ring collapsing onto left crystal hand
    absorb_frames: list[np.ndarray] = []
    ring_radii = [21.0, 16.5, 11.5, 6.5, 3.8, 1.8]
    ray_spans = [(23, 13), (20, 9), (16, 6), (12, 3), (8, 1), (4, 0)]
    for i in range(6):
        fr = np.zeros((64, 64, 4), dtype=np.uint8)
        rr = ring_radii[i]
        r_hi, r_lo = ray_spans[i]

        # Solid unbroken contraction octagon/hex crystal energy ring with top-left light slant (1-deg step -> zero dots!)
        for deg in range(0, 360, 1):
            rad = math.radians(deg + i * 14)
            hex_mod = 0.88 + 0.14 * math.cos(rad * 6.0)
            r_cur = rr * hex_mod
            thick = 2 if i in (0, 1, 2, 3) else 1
            for dr in range(thick):
                px = int(round(abs_ax + math.cos(rad) * max(1.0, r_cur - dr)))
                py = int(round(abs_ay + math.sin(rad) * max(1.0, r_cur - dr)))
                if 3 <= px <= 60 and 3 <= py <= 60:
                    top_left = (math.cos(rad) + math.sin(rad)) < 0.0
                    if i in (3, 4) or (top_left and dr == 0):
                        cn = "sap_core" if i >= 2 else "sap_neon"
                    elif dr == 0:
                        cn = "sap_neon" if top_left else "sap_jade"
                    else:
                        cn = "sap_verdigris"
                    fr[py, px] = (*PALETTE_RGB[cn], 255)

        # Converging incoming projectile / absorb beams along 5 spiral inflow vectors
        for k in range(5):
            ang = math.radians(-140 + k * 70 + i * 18)
            x_outer = abs_ax + math.cos(ang) * r_hi
            y_outer = abs_ay + math.sin(ang) * r_hi
            x_inner = abs_ax + math.cos(ang + 0.15) * r_lo
            y_inner = abs_ay + math.sin(ang + 0.15) * r_lo
            _draw_pixel_line_vfx(fr, x_outer, y_outer, x_inner, y_inner, "sap_verdigris" if i < 2 else "sap_jade", 64, 64)
            _draw_pixel_line_vfx(fr, (x_outer + x_inner) * 0.5, (y_outer + y_inner) * 0.5, x_inner, y_inner, "sap_neon", 64, 64)
            px_tip, py_tip = int(round(x_inner)), int(round(y_inner))
            if 3 <= px_tip <= 60 and 3 <= py_tip <= 60:
                fr[py_tip, px_tip] = (*PALETTE_RGB["sap_core"], 255)

        # Bright center absorption core in f2..f5
        if i >= 2:
            c_rad = 4 if i == 3 else (3 if i in (2, 4) else 2)
            for oy in range(-c_rad, c_rad + 1):
                for ox in range(-c_rad, c_rad + 1):
                    d = abs(ox) + abs(oy)
                    if d <= c_rad and 3 <= abs_ax + ox <= 60 and 3 <= abs_ay + oy <= 60:
                        cn = "sap_core" if d <= 1 else ("sap_neon" if d <= 2 else "sap_jade")
                        fr[abs_ay + oy, abs_ax + ox] = (*PALETTE_RGB[cn], 255)

        # Crisp dark abyss outline around outer border of solid core when i in (2, 3, 4) for clear pop on bright desert sand
        if i in (2, 3, 4):
            op = fr[:, :, 3] == 255
            for y in range(3, 61):
                for x in range(3, 61):
                    if op[y, x]:
                        continue
                    if any(op[y + dy, x + dx] for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                        if abs(x - abs_ax) + abs(y - abs_ay) <= 10:
                            fr[y, x] = (*PALETTE_RGB["sap_abyss"], 255)
        absorb_frames.append(fr)

    sheet_abs = np.concatenate(absorb_frames, axis=1)
    _assert_clean_palette(sheet_abs, "ira_vfx_absorb")
    Image.fromarray(sheet_abs, "RGBA").save(IRA_DIR / "ira_vfx_absorb.png")
    (IRA_DIR / "ira_vfx_absorb.json").write_text(json.dumps({
        "sprite": "ira_vfx_absorb",
        "animation": "vfx_absorb",
        "frameSize": [64, 64],
        "frameCount": 6,
        "fps": 14,
        "ppu": 32,
        "pivot": "bottom_center",
        "pivotNormalized": [0.5, 0.0],
        "anchor": [int(abs_ax), int(abs_ay)],
        "targetParryF3Hand": list(parry_hand_anchor),
        "palette": "sandbound_master_41",
    }, indent=2), encoding="utf-8")
    print(f"  OK Characters/Ira/ira_vfx_absorb.png (64x64 x6) anchor={[int(abs_ax), int(abs_ay)]}")

    # 2. ira_vfx_release (96x64 x6): solid radial crystal eruption centered safely around [64, 34] matching attack peak
    rel_ax = max(24, min(64, atk_impact_anchor[0] - 8))
    rel_ay = max(22, min(42, atk_impact_anchor[1]))
    release_frames: list[np.ndarray] = []

    def paint_shard(arr: np.ndarray, cx: float, cy: float, ang: float, length: float, half_w: float, bright: bool) -> None:
        steps = max(4, int(length * 2))
        ca, sa = math.cos(ang), math.sin(ang)
        nx_v, ny_v = -sa, ca
        for s in range(steps + 1):
            t = s / steps
            hw = max(0.45, half_w * (1.0 - t) * (1.0 if t > 0.12 else 0.75))
            for k in range(-int(math.ceil(hw)) - 1, int(math.ceil(hw)) + 2):
                px = int(round(cx + ca * length * t + nx_v * k))
                py = int(round(cy + sa * length * t + ny_v * k))
                if not (3 <= px <= 92 and 3 <= py <= 60):
                    continue
                if abs(k) <= hw:
                    if t > 0.72 or (bright and k <= 0 and t > 0.35):
                        cn = "sap_core"
                    elif k <= 0:
                        cn = "sap_neon"
                    elif abs(k) <= hw * 0.65:
                        cn = "sap_jade"
                    else:
                        cn = "sap_verdigris"
                    arr[py, px] = (*PALETTE_RGB[cn], 255)

    for i in range(6):
        fr = np.zeros((64, 96, 4), dtype=np.uint8)
        if i == 0:
            for k in range(8):
                paint_shard(fr, rel_ax, rel_ay, k * math.pi / 4.0, 9.5, 1.7, True)
        elif i == 1:
            for deg, ln, hw in ((-150, 11, 2.0), (-110, 14, 2.2), (-65, 17, 2.4), (-30, 21, 2.8), (0, 24, 3.2), (28, 21, 2.7), (62, 17, 2.4), (112, 13, 2.1), (150, 11, 2.0)):
                paint_shard(fr, rel_ax, rel_ay, math.radians(deg), ln, hw, True)
        elif i == 2:
            # Peak crystalline detonation: continuous crescent shockwave + 360-deg crystal star cluster
            for deg in range(-140, 141, 1):
                rad = math.radians(deg)
                for dr in range(2):
                    px = int(round(rel_ax + math.cos(rad) * (22.5 - dr)))
                    py = int(round(rel_ay + math.sin(rad) * (19.5 - dr)))
                    if 3 <= px <= 92 and 3 <= py <= 60:
                        fr[py, px] = (*PALETTE_RGB["sap_core" if math.cos(rad) + math.sin(rad) < 0 else "sap_neon"], 255)
            for deg, ln, hw in ((-165, 14, 2.2), (-125, 16, 2.4), (-82, 19, 2.8), (-42, 23, 3.3), (-14, 25, 3.5), (14, 25, 3.4), (44, 22, 3.1), (82, 18, 2.6), (125, 16, 2.3), (165, 14, 2.1)):
                paint_shard(fr, rel_ax, rel_ay, math.radians(deg), ln, hw, True)
        elif i == 3:
            # Solid tapering crescent wave arcs + bursting crystal core petals (no sparse dots)
            for deg in range(-78, 79, 1):
                rad = math.radians(deg)
                for dr in range(2):
                    px = int(round(rel_ax + 3 + math.cos(rad) * (23.0 - dr)))
                    py = int(round(rel_ay + math.sin(rad) * (19.5 - dr)))
                    if 3 <= px <= 92 and 3 <= py <= 60:
                        fr[py, px] = (*PALETTE_RGB["sap_neon" if abs(deg) < 42 else "sap_jade"], 255)
            for deg, ln, hw in ((-70, 15, 2.0), (-36, 18, 2.3), (0, 20, 2.6), (36, 18, 2.2), (70, 15, 1.9), (180, 10, 1.6)):
                paint_shard(fr, rel_ax + 2, rel_ay, math.radians(deg), ln, hw, False)
        elif i == 4:
            for deg in range(-90, 91, 30):
                rad = math.radians(deg)
                sx = rel_ax + math.cos(rad) * 14.0
                sy = rel_ay + math.sin(rad) * 12.0
                paint_shard(fr, sx, sy, rad, 8.0, 1.7, False)
            paint_shard(fr, rel_ax - 5, rel_ay, math.radians(175), 6.0, 1.4, False)
        else:
            for ox, oy, cn in ((16, -9, "sap_neon"), (21, -1, "sap_core"), (17, 9, "sap_jade"), (9, -12, "sap_verdigris"), (10, 12, "sap_verdigris")):
                px, py = rel_ax + ox, rel_ay + oy
                if 4 <= px <= 91 and 4 <= py <= 59:
                    fr[py, px] = (*PALETTE_RGB[cn], 255)
                    fr[py - 1, px] = (*PALETTE_RGB["sap_jade"], 255)
                    fr[py, px + 1] = (*PALETTE_RGB["sap_verdigris"], 255)

        # Crisp dark crystal selout on main explosion frames 0..3 so crystal shards pop over sunlit sand
        if i <= 3:
            op = fr[:, :, 3] == 255
            for y in range(3, 61):
                for x in range(3, 93):
                    if op[y, x]:
                        continue
                    if any(op[y + dy, x + dx] for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                        fr[y, x] = (*PALETTE_RGB["sap_abyss"], 255)
        release_frames.append(fr)

    sheet_rel = np.concatenate(release_frames, axis=1)
    _assert_clean_palette(sheet_rel, "ira_vfx_release")
    Image.fromarray(sheet_rel, "RGBA").save(IRA_DIR / "ira_vfx_release.png")
    (IRA_DIR / "ira_vfx_release.json").write_text(json.dumps({
        "sprite": "ira_vfx_release",
        "animation": "vfx_release",
        "frameSize": [96, 64],
        "frameCount": 6,
        "fps": 14,
        "ppu": 32,
        "pivot": "bottom_center",
        "pivotNormalized": [0.5, 0.0],
        "anchor": [int(rel_ax), int(rel_ay)],
        "palette": "sandbound_master_41",
    }, indent=2), encoding="utf-8")
    print(f"  OK Characters/Ira/ira_vfx_release.png (96x64 x6) anchor={[int(rel_ax), int(rel_ay)]}")


def _chamfer_rect_fill(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, cut: int, fill_fn) -> None:
    for y in range(y0, y1):
        for x in range(x0, x1):
            d_tl = (x - x0) + (y - y0)
            d_tr = (x1 - 1 - x) + (y - y0)
            d_bl = (x - x0) + (y1 - 1 - y)
            d_br = (x1 - 1 - x) + (y1 - 1 - y)
            cd = min(d_tl, d_tr, d_bl, d_br)
            if cd < cut:
                continue
            col = fill_fn(x, y, x0, y0, x1, y1, cut, cd)
            if col is not None:
                arr[y, x] = (*PALETTE_RGB[col], 255)


def build_crystal_hud_bars() -> None:
    """Build 192x48 pixel-art hud_resonance_bar & hud_corruption_bar matching hud_vitals_frame.png style."""
    w, h = 192, 48

    # 1. hud_resonance_bar.png (Crystal turquoise chambered Resonance Bar)
    res = np.zeros((h, w, 4), dtype=np.uint8)

    def fill_res(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border == 0:
            return "ink_obsidian"
        if border == 1:
            return "sand_gold" if (x + y < 95) else ("vael_brass" if y < 28 else "vael_bronze_dark")
        if border == 2:
            return "sap_verdigris" if (x + y < 140) else "sap_abyss"
        if border == 3:
            return "sand_deep"
        # Left beveled octagon/circle Resonance Crystal Diamond Socket
        if 8 <= x <= 33 and 10 <= y <= 37:
            dx, dy = x - 20.5, y - 23.5
            d = math.hypot(dx, dy)
            dm = abs(dx) + abs(dy)
            if 9.5 <= d <= 11.5:
                return "sand_gold" if dx + dy < -2 else ("vael_brass" if dx + dy < 5 else "vael_bronze_dark")
            if d < 9.5:
                if dm <= 6.5:
                    if dx + dy < -1:
                        return "sap_core"
                    return "sap_neon" if dx <= 1 else "sap_jade"
                return "sap_verdigris" if dy <= 1 else "sap_abyss"
        # Right Crystal Resonance Gauge trough (39..182, 13..34) with 4 crystal facets & brass dividers
        if 38 <= x <= 183 and 12 <= y <= 35:
            if y in (12, 35) or x in (38, 183):
                return "vael_brass" if y == 12 or x == 38 else "vael_bronze_dark"
            if y in (13, 34) or x in (39, 182):
                return "sap_abyss"
            # Brass resonance chamber ribs at x=75, 111, 147
            if x in (75, 111, 147):
                return "sand_gold" if y < 19 else "vael_brass"
            if x in (74, 76, 110, 112, 146, 148):
                return "sap_abyss"
            # Multi-tone faceted crystal bar fill (top-left light sheen -> neon -> jade -> verdigris depth)
            if y <= 16:
                return "sap_core" if (x % 9 in (1, 2, 3)) else "sap_neon"
            if y <= 21:
                return "sap_neon" if ((x + y) % 12 < 5) else "sap_jade"
            if y <= 28:
                return "sap_jade"
            return "sap_verdigris"
        return "dusk_night" if (x * 2 + y) % 11 != 0 else "dusk_indigo"

    _chamfer_rect_fill(res, 2, 2, w - 2, h - 2, 6, fill_res)
    for rx, ry in ((9, 7), (182, 7), (9, 40), (182, 40)):
        res[ry, rx] = (*PALETTE_RGB["sand_gold" if rx < 90 else "vael_brass"], 255)
    _assert_clean_palette(res, "hud_resonance_bar")
    Image.fromarray(res, "RGBA").save(UI_DIR / "hud_resonance_bar.png")
    (UI_DIR / "hud_resonance_bar.json").write_text(json.dumps({
        "uiElement": "hud_resonance_bar",
        "pixelArt": True,
        "palette": "sandbound_master_41",
        "referenceResolution": [640, 360],
        "scaleFactor": 1,
        "canvasSize": [192, 48],
        "segments": 4,
    }, indent=2), encoding="utf-8")
    print("  OK UI/hud_resonance_bar.png (192x48)")

    # 2. hud_corruption_bar.png (3-Stage Progressive Cooling Infection Gauge: Stage 1 warm-coral -> Stage 2 deep teal -> Stage 3 icy crystal frost)
    cor = np.zeros((h, w, 4), dtype=np.uint8)

    def fill_cor(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border == 0:
            return "ink_obsidian"
        if border == 1:
            return "sand_gold" if (x + y < 95) else ("vael_brass" if y < 28 else "vael_bronze_dark")
        if border == 2:
            if x < 86:
                return "coral_mid"
            if x < 134:
                return "sap_verdigris"
            return "sky_slate"
        if border == 3:
            return "sand_deep" if x < 90 else "dusk_night"
        # Left Infection Emblem Socket (warm half transitioning into frost cyan shards on upper-right)
        if 8 <= x <= 33 and 10 <= y <= 37:
            dx, dy = x - 20.5, y - 23.5
            d = math.hypot(dx, dy)
            if 9.5 <= d <= 11.5:
                return "sand_gold" if dx + dy < -2 else "vael_bronze_dark"
            if d < 9.5:
                if dx - dy > 1.5:
                    return "sap_core" if d < 4.5 else ("sap_neon" if dx > 3 else "sap_jade")
                return "coral_mid" if dy < 1 else "coral_deep"
        # Top stage index notch pips right above bar dividers (x=86, x=134)
        if 7 <= y <= 10 and (abs(x - 86) <= 1 or abs(x - 134) <= 1):
            return "sand_cream" if y == 8 and (x in (86, 134)) else "vael_brass"
        # Main 3-stage infection gauge box (x=38..183, y=12..35)
        if 38 <= x <= 183 and 12 <= y <= 35:
            if y in (12, 35) or x in (38, 183):
                return "vael_brass" if y == 12 else "vael_bronze_dark"
            if y in (13, 34) or x in (39, 182):
                return "ink_obsidian"
            # Distinct raised Stage 1 / Stage 2 / Stage 3 divider bars at x=86 and x=134
            if x in (86, 87, 134, 135):
                return "sand_cream" if y <= 18 else ("sand_gold" if y <= 26 else "vael_brass")
            if x in (85, 88, 133, 136):
                return "ink_obsidian"
            # Stage 1 (x=40..84): Warmer organic resistance creeping into cool border
            if x <= 84:
                if y <= 16:
                    return "sand_amber"
                if y <= 23:
                    return "coral_lit" if x < 72 else "sap_jade"
                if y <= 30:
                    return "coral_mid" if x < 76 else "sap_verdigris"
                return "coral_deep"
            # Stage 2 (x=89..132): Cooler teal-emerald saturation spreading across upper torso
            if x <= 132:
                if y <= 16:
                    return "sap_neon"
                if y <= 23:
                    return "sap_jade"
                if y <= 30:
                    return "sap_verdigris" if ((x + y) % 5 != 0) else "cham_mid"
                return "cham_deep"
            # Stage 3 (x=137..181): Freezing icy crystal frost (smooth diagonal bevel facets matching Stage 1 & 2!)
            if y <= 16:
                return "sap_core" if ((x + y) % 10 < 7) else "sap_neon"
            if y <= 22:
                return "sap_neon" if ((x - y) % 12 < 5) else "sky_slate"
            if y <= 29:
                return "sky_slate" if (y <= 25) else "dusk_plum"
            return "cham_deep"
        return "dusk_night" if (x * 2 + y) % 11 != 0 else "dusk_indigo"

    _chamfer_rect_fill(cor, 2, 2, w - 2, h - 2, 6, fill_cor)
    # Crisp pixel Roman tick indicators: I (1 line), II (2 lines), III (3 lines) along top bezel frame
    cor[5:9, 61] = (*PALETTE_RGB["sand_gold"], 255)
    for off in (108, 112):
        cor[5:9, off] = (*PALETTE_RGB["sap_neon"], 255)
    for off in (154, 158, 162):
        cor[5:9, off] = (*PALETTE_RGB["sap_core"], 255)

    _assert_clean_palette(cor, "hud_corruption_bar")
    Image.fromarray(cor, "RGBA").save(UI_DIR / "hud_corruption_bar.png")
    (UI_DIR / "hud_corruption_bar.json").write_text(json.dumps({
        "uiElement": "hud_corruption_bar",
        "pixelArt": True,
        "palette": "sandbound_master_41",
        "referenceResolution": [640, 360],
        "scaleFactor": 1,
        "canvasSize": [192, 48],
        "stages": 3,
        "stageThresholdsX": [86, 134],
    }, indent=2), encoding="utf-8")
    print("  OK UI/hud_corruption_bar.png (192x48)")


def build_review_sheets_4x() -> None:
    """Create zoomed 4x nearest-neighbor strips for strict visual inspection of every new asset."""
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    bg = (48, 40, 56, 255)

    def make_4x(png_path: Path, out_name: str, scale: int = 4) -> None:
        im = Image.open(png_path).convert("RGBA")
        w, h = im.size
        sw, sh = w * scale, h * scale
        canvas = Image.new("RGBA", (sw + 16, sh + 28), bg)
        draw = ImageDraw.Draw(canvas)
        draw.text((8, 4), f"{png_path.name} ({w}x{h}) @{scale}x", fill=(242, 207, 138, 255))
        up = im.resize((sw, sh), Image.Resampling.NEAREST)
        canvas.alpha_composite(up, (8, 22))
        canvas.save(REVIEW_DIR / out_name)

    for nm in (
        "ira_parry.png",
        "ira_crystal_attack.png",
        "ira_crystal_arm_idle_stage2.png",
        "ira_crystal_arm_idle_stage3.png",
        "ira_vfx_absorb.png",
        "ira_vfx_release.png",
    ):
        make_4x(IRA_DIR / nm, f"{Path(nm).stem}_4x.png", scale=4)

    # Combined Stages 1 vs 2 vs 3 comparison @4x
    s1 = Image.open(IRA_DIR / "ira_crystal_arm_idle.png").convert("RGBA")
    s2 = Image.open(IRA_DIR / "ira_crystal_arm_idle_stage2.png").convert("RGBA")
    s3 = Image.open(IRA_DIR / "ira_crystal_arm_idle_stage3.png").convert("RGBA")
    cmp_im = Image.new("RGBA", (384 * 4 + 24, 64 * 4 * 3 + 72), bg)
    cd = ImageDraw.Draw(cmp_im)
    for row_i, (lbl, src) in enumerate([("Stage 1 (Base Approved)", s1), ("Stage 2 (+Shoulder & Chest)", s2), ("Stage 3 (+Neck, Cheek, Turban, Eye)", s3)]):
        y_off = 8 + row_i * (64 * 4 + 22)
        cd.text((8, y_off), lbl, fill=(111, 242, 200, 255))
        cmp_im.alpha_composite(src.resize((384 * 4, 64 * 4), Image.Resampling.NEAREST), (8, y_off + 16))
    cmp_im.save(REVIEW_DIR / "ira_crystal_stages_123_4x.png")

    # UI comparison: vitals vs resonance vs corruption @3x
    uv = Image.open(UI_DIR / "hud_vitals_frame.png").convert("RGBA")
    ur = Image.open(UI_DIR / "hud_resonance_bar.png").convert("RGBA")
    uc = Image.open(UI_DIR / "hud_corruption_bar.png").convert("RGBA")
    ui_cmp = Image.new("RGBA", (192 * 3 + 24, (48 * 3 + 24) * 3 + 12), bg)
    ud = ImageDraw.Draw(ui_cmp)
    for row_i, (lbl, src) in enumerate([("hud_vitals_frame (Approved Reference)", uv), ("hud_resonance_bar (New)", ur), ("hud_corruption_bar (New 3-Stage)", uc)]):
        y_off = 8 + row_i * (48 * 3 + 22)
        ud.text((8, y_off), lbl, fill=(242, 207, 138, 255))
        ui_cmp.alpha_composite(src.resize((192 * 3, 48 * 3), Image.Resampling.NEAREST), (8, y_off + 16))
    ui_cmp.save(REVIEW_DIR / "hud_crystal_bars_3x.png")
    print(f"Generated 4x/3x visual strips in {REVIEW_DIR}")


def main() -> None:
    only = set(sys.argv[1:])
    if "parry_stage3" in only:
        build_parry_only()
        build_crystal_stages_2_and_3(only_stages=(3,))
        build_review_sheets_4x()
        return
    parry_hand_anchor, atk_impact_anchor = build_parry_and_crystal_attack()
    build_crystal_stages_2_and_3()
    build_vfx_sheets(parry_hand_anchor, atk_impact_anchor)
    build_crystal_hud_bars()
    build_review_sheets_4x()


if __name__ == "__main__":
    main()
