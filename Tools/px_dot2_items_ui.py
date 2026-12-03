"""Pixel Art Generator for SANDBOUND Đợt 2: 8 Items (32x32) & 7 UI Assets (640x360 native / exact 3x3 1080p)."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import ALLOWED_RGB_SET, PALETTE_RGB

ROOT = Path(r"d:\Project z")
ITEMS_DIR = ROOT / "Assets" / "Art" / "Items"
UI_DIR = ROOT / "Assets" / "Art" / "UI"


def _new_canvas(w: int, h: int) -> np.ndarray:
    return np.zeros((h, w, 4), dtype=np.uint8)


def _px(arr: np.ndarray, x: int, y: int, col: str | None) -> None:
    h, w, _ = arr.shape
    if 0 <= x < w and 0 <= y < h:
        if col is None:
            arr[y, x] = (0, 0, 0, 0)
        else:
            arr[y, x] = (*PALETTE_RGB[col], 255)


def _rect(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: str | None) -> None:
    h, w, _ = arr.shape
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return
    if col is None:
        arr[y0:y1, x0:x1] = (0, 0, 0, 0)
    else:
        arr[y0:y1, x0:x1] = (*PALETTE_RGB[col], 255)


def _line(arr: np.ndarray, x0: float, y0: float, x1: float, y1: float, col: str, thick: float = 0.0) -> None:
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 3) + 1)
    r2 = thick * thick
    for i in range(steps + 1):
        t = i / steps
        fx = x0 + (x1 - x0) * t
        fy = y0 + (y1 - y0) * t
        if thick <= 0.45:
            _px(arr, int(round(fx)), int(round(fy)), col)
        else:
            ir = int(math.ceil(thick))
            cx, cy = int(round(fx)), int(round(fy))
            for oy in range(-ir, ir + 1):
                for ox in range(-ir, ir + 1):
                    if ox * ox + oy * oy <= r2 + 0.15:
                        _px(arr, cx + ox, cy + oy, col)


def _apply_selective_outline(arr: np.ndarray, mat_hint: np.ndarray | None = None, dark_fallback: str = "ink_obsidian") -> np.ndarray:
    """Hue-shifted 1px selective outline (top-left lit warm sel-out, bottom-right deep cool/ink)."""
    h, w, _ = arr.shape
    out = arr.copy()
    opaque = arr[:, :, 3] == 255
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if opaque[y, x]:
                continue
            nbrs = []
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if opaque[y + oy, x + ox]:
                    nbrs.append((x + ox, y + oy, ox, oy))
            if not nbrs:
                continue
            nx, ny, ox, oy = nbrs[0]
            r, g, b, _ = arr[ny, nx]
            luma = 0.299 * r + 0.587 * g + 0.114 * b
            is_top_left_rim = any(dx > 0 or dy > 0 for _, _, dx, dy in nbrs)
            if mat_hint is not None and mat_hint[ny, nx] == 1:  # crystal / sap glow
                c_nm = "sap_verdigris" if (is_top_left_rim and luma > 130) else "sap_abyss"
            elif mat_hint is not None and mat_hint[ny, nx] == 2:  # brass / warm metal
                c_nm = "sand_sienna" if (is_top_left_rim and luma > 140) else "vael_bronze_dark"
            elif mat_hint is not None and mat_hint[ny, nx] == 3:  # terracotta / leather / bark
                c_nm = "coral_deep" if (is_top_left_rim and luma > 110) else "sand_deep"
            elif mat_hint is not None and mat_hint[ny, nx] == 4:  # indigo cloth / steel
                c_nm = "cham_deep" if (is_top_left_rim and luma > 105) else "dusk_night"
            else:
                c_nm = "sand_deep" if (is_top_left_rim and luma > 145) else dark_fallback
            out[y, x] = (*PALETTE_RGB[c_nm], 255)
    return out


# =====================================================================
# 1. EIGHT 32x32 PIXEL ITEM / WEAPON ICONS (Strict 41 colors, 0 semi)
# =====================================================================

def _save_item(name: str, arr: np.ndarray, desc: str) -> None:
    Image.fromarray(arr, "RGBA").save(ITEMS_DIR / f"{name}.png")
    meta = {
        "icon": name,
        "size": [int(arr.shape[1]), int(arr.shape[0])],
        "ppu": 32,
        "pixelArt": True,
        "palette": "sandbound_master_41",
        "description": desc,
    }
    (ITEMS_DIR / f"{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def build_item_crystal_sap() -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # 1. Chồi root bark base stone/shard (left-top light -> bottom-right shade, 4 tones!)
    bark_pts = [(6, 22), (10, 19), (16, 18), (22, 20), (26, 24), (24, 28), (15, 29), (7, 27)]
    for y in range(18, 30):
        for x in range(6, 27):
            dx = (x - 16) / 10.0
            dy = (y - 23.5) / 5.5
            if dx * dx + dy * dy <= 1.05 + 0.14 * math.sin(x * 0.9):
                m[y, x] = 3
                if y < 21 or (x < 11 and y < 24):
                    c = "coral_lit"
                elif y < 24:
                    c = "coral_mid"
                elif y < 27:
                    c = "coral_deep"
                else:
                    c = "sand_deep"
                if (x - y) % 5 == 0 and y < 26:
                    c = "sand_umber"
                _px(a, x, y, c)

    # 2. Four faceted Lệ Thủy Tinh crystal prisms bursting upward
    crystals = [
        # (bx, by, tx, ty, half_w)
        (15.0, 21.0, 16.5, 4.0, 3.6),   # main towering crystal
        (11.0, 22.0, 7.2, 10.0, 2.5),   # left angled shard
        (20.5, 22.0, 24.8, 9.0, 2.5),   # right angled shard
        (18.0, 23.5, 21.0, 14.5, 2.0),  # front small spur
    ]
    for bx, by, tx, ty, hw in crystals:
        ax = tx - bx
        ay = ty - by
        ln = math.hypot(ax, ay) or 1.0
        ux, uy = ax / ln, ay / ln
        nx, ny = -uy, ux
        for y in range(3, 25):
            for x in range(5, 28):
                vx, vy = x - bx, y - by
                along = (vx * ux + vy * uy) / ln
                across = vx * nx + vy * ny
                if 0.0 <= along <= 1.0:
                    w_at = hw * (1.0 - max(0.0, (along - 0.58) / 0.42))
                    if abs(across) <= w_at:
                        m[y, x] = 1
                        # Left half sunlit ridge vs right half cool shade + bright apex highlight
                        if along > 0.85 or (abs(across) <= 0.75 and along > 0.35 and across <= 0.35):
                            c = "sap_core"
                        elif across < 0.0:
                            c = "sap_neon" if along > 0.35 else "sap_jade"
                        elif across < w_at * 0.55:
                            c = "sap_jade"
                        else:
                            c = "sap_verdigris" if along > 0.25 else "sap_abyss"
                        _px(a, x, y, c)
    # Floating tiny crystal motes
    _px(a, 11, 5, "sap_core")
    _px(a, 22, 6, "sap_neon")
    return _apply_selective_outline(a, m)


def _draw_compass_base(broken: bool) -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # Top bale ring (broken gap on broken version)
    for ang_deg in range(0, 360, 12):
        if broken and 15 <= ang_deg <= 135:
            continue
        ang = math.radians(ang_deg)
        rx = int(round(16 + math.cos(ang) * 2.5))
        ry = int(round(4.5 + math.sin(ang) * 2.0))
        c = "sand_gold" if math.sin(ang) < 0 else "vael_bronze_dark"
        _px(a, rx, ry, c)
        m[ry, rx] = 2
    _rect(a, 14, 6, 19, 8, "vael_brass")
    m[6:8, 14:19] = 2

    # Main brass circular housing (cy=18, cx=16, r=10.5)
    cx, cy = 16.0, 18.0
    for y in range(7, 30):
        for x in range(5, 28):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            # Jagged missing bite top-right on broken compass
            if broken and dx > 2 and dy < -1 and (dx - dy > 8.5 or (d > 6.5 and dx > 4 and dy < -2)):
                continue
            if 8.2 <= d <= 10.6:
                m[y, x] = 2
                lit = (-dx - dy)
                if lit > 6:
                    c = "sand_cream" if d > 9.3 else "sand_gold"
                elif lit > 0:
                    c = "vael_brass"
                elif lit > -6:
                    c = "vael_khaki_dark"
                else:
                    c = "vael_bronze_dark"
                # Hint 41 notch ticks along inner ring
                ang = math.atan2(dy, dx)
                if d < 9.2 and (int((ang + math.pi) * 12 / (2 * math.pi)) % 2 == 0 and int((ang + math.pi) * 24 / (2 * math.pi)) % 2 == 1):
                    c = "ink_obsidian"
                _px(a, x, y, c)
            elif d < 8.2:
                m[y, x] = 4
                # Recessed dial shadow
                if broken and abs((x - 16) + (y - 18) * 0.4) <= 0.7 and y >= 13:
                    c = "ink_obsidian"
                elif d <= 3.6:
                    m[y, x] = 1
                    if broken:
                        c = "sap_verdigris" if (dx + dy < 0 and d < 2.2) else "sap_abyss"
                    else:
                        c = "sap_core" if (dx <= 0 and dy <= 0 and d < 1.8) else ("sap_neon" if d < 2.5 else "sap_jade")
                elif d < 4.5:
                    c = "vael_brass" if dx + dy < 0 else "vael_bronze_dark"
                else:
                    c = "dusk_night" if (dx + dy > 2) else "cham_deep"
                _px(a, x, y, c)
    # 12 compass tick markers
    for k in range(12):
        ang = k * (math.pi / 6.0)
        tx = int(round(cx + math.cos(ang) * 7.0))
        ty = int(round(cy + math.sin(ang) * 7.0))
        if a[ty, tx, 3] == 255:
            _px(a, tx, ty, "sand_gold" if k % 3 == 0 else "vael_khaki_dark")
    # Compass needle
    if not broken:
        _line(a, 12, 22, 21, 13, "ceramic_lit", 0.4)
        _px(a, 21, 13, "sap_core")
        _px(a, 20, 14, "sap_neon")
        _px(a, 13, 21, "fire_blood")
    else:
        _line(a, 13, 21, 16, 18, "ceramic_shadow", 0.35)
        _line(a, 17, 19, 20, 22, "vael_iron_mid", 0.35)
        _px(a, 19, 24, "sap_verdigris")
        _px(a, 20, 26, "sap_jade")
    return _apply_selective_outline(a, m)


def build_item_waterskin() -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # Gourd leather waterskin silhouette tilted top-right neck -> plump lower pouch
    for y in range(6, 29):
        for x in range(6, 26):
            # Tilted bean/gourd distance field
            nx = (x - 15.0) * 0.85 - (y - 18.0) * 0.35
            ny = (x - 15.0) * 0.35 + (y - 18.0) * 0.85
            if y <= 11 and 18 <= x <= 23:
                # Neck & brass nozzle
                m[y, x] = 2 if y <= 8 else 3
                c = "sand_gold" if (y == 6 or x <= 19) else ("vael_brass" if y <= 8 else "sand_umber")
                _px(a, x, y, c)
                continue
            r = math.hypot(nx / 7.8, ny / 8.5)
            if r <= 1.0:
                m[y, x] = 3
                # Seam stitching along center
                if abs(nx - 0.5) < 0.7 and (y % 3 != 0):
                    c = "vael_brass"
                elif -nx - ny > 3.5:
                    c = "sand_amber" if r < 0.65 else "sand_copper"
                elif -nx - ny > -1.5:
                    c = "sand_copper" if nx < 2 else "sand_ochre"
                elif -nx - ny > -6.0:
                    c = "sand_sienna"
                else:
                    c = "sand_umber" if r < 0.85 else "sand_deep"
                _px(a, x, y, c)
    # Indigo binding cord wrapped around neck & diagonal shoulder strap
    for t_i in range(25):
        t = t_i / 24.0
        sx = int(round(10 + 11 * t))
        sy = int(round(15 + 7 * t))
        for oy in (0, 1):
            if a[sy + oy, sx, 3] == 255:
                m[sy + oy, sx] = 4
                _px(a, sx, sy + oy, "cham_mid" if oy == 0 else "cham_deep")
    _rect(a, 16, 10, 22, 12, "cham_mid")
    _px(a, 17, 11, "cham_deep")
    _px(a, 20, 11, "cham_deep")
    # Small brass cap glint & indigo plug shadow
    _rect(a, 19, 4, 22, 6, "vael_bronze_dark")
    _px(a, 20, 4, "vael_brass")
    return _apply_selective_outline(a, m)


def build_relic_child_bones() -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # 1. Small bleached cranial crown + curved ribs/clavicle diagonally resting in cloth
    # Bone shaft diagonal (bottom-left to top-right)
    for si in range(42):
        t = si / 41.0
        bx = 7 + 17 * t
        by = 23 - 15 * t + math.sin(t * math.pi) * 1.6
        rad = 2.4 if (t < 0.16 or t > 0.84) else 1.5
        for oy in range(-3, 4):
            for ox in range(-3, 4):
                if ox * ox + oy * oy <= rad * rad:
                    px, py = int(round(bx + ox)), int(round(by + oy))
                    if 3 <= px < 29 and 3 <= py < 29:
                        m[py, px] = 4
                        c = "ceramic_lit" if (ox + oy < -0.5) else ("ceramic_mid" if ox + oy < 1.2 else ("ceramic_shadow" if ox + oy < 2.2 else "dusk_indigo"))
                        _px(a, px, py, c)
    # Small partial skull bowl cradled left-center (cx=12, cy=14)
    for y in range(7, 21):
        for x in range(6, 19):
            dx, dy = (x - 12.0) / 5.5, (y - 13.5) / 5.5
            if dx * dx + dy * dy <= 1.0:
                m[y, x] = 4
                # Dark hollow orbit
                if ((x - 10) ** 2 + (y - 14) ** 2 <= 1.8) or ((x - 15) ** 2 + (y - 14) ** 2 <= 1.4):
                    c = "dusk_night"
                elif dx + dy < -0.35:
                    c = "ceramic_lit"
                elif dx + dy < 0.25:
                    c = "ceramic_mid"
                elif dx + dy < 0.7:
                    c = "ceramic_shadow"
                else:
                    c = "dusk_indigo"
                _px(a, x, y, c)
    # 2. Wrapped frayed indigo & terracotta child scarf knotted around base & trailing tail
    for y in range(17, 27):
        for x in range(8, 25):
            dx, dy = (x - 16.5) / 7.5, (y - 21.5) / 3.8
            if dx * dx + dy * dy <= 1.0:
                m[y, x] = 4 if x < 17 else 3
                if x < 17:
                    c = "cham_mid" if y < 21 else "cham_deep"
                else:
                    c = "coral_lit" if y < 20 else ("coral_mid" if y < 23 else "coral_deep")
                _px(a, x, y, c)
    # Trailing cloth ribbon tip + tiny brass tally tag ("#")
    _line(a, 18, 24, 24, 27, "cham_mid", 0.85)
    _line(a, 20, 25, 25, 28, "coral_mid", 0.55)
    _rect(a, 15, 20, 18, 23, "vael_brass")
    _px(a, 15, 20, "sand_gold")
    return _apply_selective_outline(a, m)


def build_weapon_curved_blade() -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # Sweeping crescent Dao Cong from bottom-left grip (7,24) curving up to razor tip (25,5)
    for si in range(60):
        t = si / 59.0
        if t < 0.25:
            continue
        # Parabolic crescent curve
        u = (t - 0.25) / 0.75
        bx = 10.5 + 14.5 * u + math.sin(u * math.pi) * 3.8
        by = 21.5 - 16.5 * u + math.sin(u * math.pi) * 2.2
        half_w = 2.6 * math.sin(u * math.pi * 0.85) + 0.45
        for oy in range(-4, 5):
            for ox in range(-4, 5):
                if ox * ox + oy * oy <= half_w * half_w:
                    px, py = int(round(bx + ox)), int(round(by + oy))
                    if 2 <= px < 30 and 2 <= py < 30:
                        m[py, px] = 4
                        # Cutting outer right-top convex bevel light vs left concave spine
                        if ox - oy >= half_w * 0.45:
                            c = "ceramic_lit" if u > 0.35 else "sky_slate"
                        elif ox - oy >= -0.3:
                            c = "sky_slate" if u > 0.45 else "vael_iron_lit"
                        elif ox - oy >= -half_w * 0.55:
                            c = "vael_iron_mid"
                        else:
                            c = "cham_deep"
                        _px(a, px, py, c)
    # Fuller groove accent & brass crossguard
    _line(a, 9, 19, 13, 24, "vael_brass", 1.1)
    _px(a, 9, 19, "sand_gold")
    _px(a, 10, 20, "sand_cream")
    # Leather grip & pommel tassel
    _line(a, 6, 25, 10, 21, "sand_umber", 1.2)
    _px(a, 7, 24, "sand_copper")
    _px(a, 5, 26, "vael_brass")
    _line(a, 5, 27, 4, 29, "coral_mid", 0.3)
    return _apply_selective_outline(a, m)


def build_weapon_sand_crossbow() -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # Crossbow main stock/rail diagonal (bottom-left (6,25) to front nose (24,7))
    _line(a, 6, 25, 23, 8, "coral_mid", 1.35)
    _line(a, 6, 24, 22, 8, "coral_lit", 0.55)
    _line(a, 12, 19, 24, 7, "vael_iron_mid", 1.0)
    _line(a, 12, 18, 23, 7, "vael_iron_lit", 0.45)
    for y in range(6, 27):
        for x in range(4, 26):
            if a[y, x, 3] == 255:
                m[y, x] = 3 if (y - x > 6) else 4
    # Brass curved prods arcing top-left to bottom-right around (19,12)
    for si in range(36):
        t = si / 35.0
        ang = (t - 0.5) * 1.9
        px = int(round(19 - math.sin(ang) * 7.5 - math.cos(ang) * 2.5))
        py = int(round(12 + math.sin(ang) * 7.5 - math.cos(ang) * 2.5))
        for ox, oy in ((0, 0), (1, 0), (0, 1)):
            qx, qy = px + ox, py + oy
            if 2 <= qx < 30 and 2 <= qy < 30:
                m[qy, qx] = 2
                c = "sand_gold" if (ox == 0 and oy == 0 and qx + qy < 31) else ("vael_brass" if qx + qy < 34 else "vael_bronze_dark")
                _px(a, qx, qy, c)
    # Taut bowstring pulling back to trigger catch
    _line(a, 11, 8, 12, 19, "ceramic_mid", 0.25)
    _line(a, 24, 21, 12, 19, "ceramic_shadow", 0.25)
    # Loaded glowing teal crystal-tipped bolt at nose
    _line(a, 19, 12, 26, 5, "sap_jade", 0.55)
    _px(a, 26, 5, "sap_core")
    _px(a, 25, 6, "sap_neon")
    return _apply_selective_outline(a, m)


def build_weapon_wind_blade() -> np.ndarray:
    a = _new_canvas(32, 32)
    m = np.zeros((32, 32), dtype=np.uint8)
    # Broad asymmetrical spirit-wind relic blade forged of glowing crystal spine & Cham bronze
    for si in range(56):
        t = si / 55.0
        if t < 0.24:
            continue
        u = (t - 0.24) / 0.76
        bx = 10.0 + 16.0 * u - math.sin(u * math.pi) * 1.5
        by = 22.0 - 17.5 * u + math.sin(u * math.pi) * 1.2
        half_w = 3.1 * (1.0 - 0.55 * u) if u > 0.2 else 2.2
        for oy in range(-4, 5):
            for ox in range(-4, 5):
                if ox * ox + oy * oy <= half_w * half_w:
                    px, py = int(round(bx + ox)), int(round(by + oy))
                    if 2 <= px < 30 and 2 <= py < 30:
                        m[py, px] = 1
                        if ox - oy >= half_w * 0.35 or u > 0.88:
                            c = "sap_core"
                        elif ox - oy >= -0.4:
                            c = "sap_neon"
                        elif ox - oy >= -1.6:
                            c = "sap_jade"
                        else:
                            c = "sap_verdigris"
                        _px(a, px, py, c)
    # Oxidized bronze & brass sun-disc Cham crossguard + wrapped indigo grip
    _line(a, 8, 19, 14, 24, "vael_brass", 1.25)
    _px(a, 9, 20, "sand_gold")
    _px(a, 11, 22, "sap_jade")
    _line(a, 5, 26, 10, 21, "cham_deep", 1.2)
    _px(a, 7, 24, "cham_mid")
    _px(a, 5, 26, "vael_brass")
    return _apply_selective_outline(a, m)


# =====================================================================
# 2. SEVEN PIXEL-ART UI ASSETS (640x360 native / exact 3x3 on 1080p)
# =====================================================================

def _chamfer_rect_fill(arr: np.ndarray, x0: int, y0: int, x1: int, y1: int, cut: int, fill_fn) -> None:
    for y in range(y0, y1):
        for x in range(x0, x1):
            d_tl = (x - x0) + (y - y0)
            d_tr = (x1 - 1 - x) + (y - y0)
            d_bl = (x - x0) + (y1 - 1 - y)
            d_br = (x1 - 1 - x) + (y1 - 1 - y)
            if min(d_tl, d_tr, d_bl, d_br) < cut:
                continue
            col = fill_fn(x, y, x0, y0, x1, y1, cut, min(d_tl, d_tr, d_bl, d_br))
            if col is not None:
                _px(arr, x, y, col)


def _save_ui(name: str, arr: np.ndarray, meta_extra: dict) -> None:
    Image.fromarray(arr, "RGBA").save(UI_DIR / f"{name}.png")
    meta = {
        "uiElement": name,
        "pixelArt": True,
        "palette": "sandbound_master_41",
        **meta_extra,
    }
    (UI_DIR / f"{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def build_ui_slot_frame() -> np.ndarray:
    a = _new_canvas(48, 48)
    def fill(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border == 0:
            return "ink_obsidian" if (x + y > 47) else "sand_deep"
        if border == 1:
            return "sand_gold" if (x + y < 44) else ("vael_brass" if x + y < 58 else "vael_bronze_dark")
        if border == 2:
            return "vael_bronze_dark" if (x + y < 48) else "coral_deep"
        if border == 3:
            return "ink_obsidian"
        # Textured interior stone/bark cavity (zero plain solid color!)
        if ((x - 24) ** 2 + (y - 24) ** 2) <= 220 and (x + y) % 7 == 0:
            return "dusk_indigo"
        return "dusk_night" if (x * 3 + y * 5) % 9 != 0 else "cham_deep"
    _chamfer_rect_fill(a, 1, 1, 47, 47, 5, fill)
    # 4 corner brass rivets + center tiny compass notch
    for rx, ry in ((5, 5), (41, 5), (5, 41), (41, 41)):
        _px(a, rx, ry, "sand_gold" if rx + ry < 48 else "vael_brass")
    _px(a, 24, 3, "sap_jade")
    _px(a, 24, 44, "sap_verdigris")
    return a


def build_ui_slot_cooldown() -> np.ndarray:
    a = _new_canvas(48, 48)
    # Strictly binary alpha (0 or 255): Bayer ordered dark indigo/cyan cooldown mask
    bayer4 = [
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ]
    def fill(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border <= 1:
            return "sap_jade" if (x + y) % 3 == 0 else "sap_abyss"
        th = bayer4[y % 4][x % 4]
        # Denser near edges/diagonals, clean breathable center
        dist_edge = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y)
        cutoff = 11 if dist_edge < 8 else (8 if (x + y) % 5 == 0 else 6)
        if th < cutoff:
            return "ink_obsidian" if (x + y) % 4 == 0 else "dusk_night"
        return None
    _chamfer_rect_fill(a, 2, 2, 46, 46, 4, fill)
    return a


def build_ui_compass_widget() -> np.ndarray:
    a = _new_canvas(48, 48)
    cx, cy = 24.0, 24.0
    m = np.zeros((48, 48), dtype=np.uint8)
    for y in range(2, 46):
        for x in range(2, 46):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            # 4 cardinal brass brackets extending to outer rim
            is_card = (abs(dx) <= 2.2 or abs(dy) <= 2.2) and 17.5 <= d <= 21.5
            if is_card or 15.0 <= d <= 19.5:
                m[y, x] = 2
                lit = -dx - dy
                if d >= 18.7:
                    c = "sand_deep" if lit < 0 else "vael_bronze_dark"
                elif lit > 8:
                    c = "sand_cream" if d > 16.5 else "sand_gold"
                elif lit > -2:
                    c = "vael_brass"
                elif lit > -12:
                    c = "vael_khaki_dark"
                else:
                    c = "vael_bronze_dark"
                _px(a, x, y, c)
            elif d < 15.0:
                m[y, x] = 4
                if d <= 5.5:
                    m[y, x] = 1
                    c = "sap_core" if (dx <= 0 and dy <= 0 and d < 2.2) else ("sap_neon" if d < 3.6 else "sap_jade")
                elif d <= 7.0:
                    c = "vael_brass" if dx + dy < 0 else "vael_bronze_dark"
                else:
                    # Concentric survey dial ticks
                    ang = math.atan2(dy, dx)
                    tick = abs((ang * 16 / math.pi) - round(ang * 16 / math.pi)) < 0.14 and d > 11.5
                    c = "vael_brass" if tick else ("cham_deep" if dx + dy < 0 else "dusk_night")
                _px(a, x, y, c)
    # Sharp pointing compass hand NE + counter weight SW
    _line(a, 17, 31, 33, 15, "ceramic_lit", 0.7)
    _px(a, 33, 15, "sap_core")
    _px(a, 32, 16, "sap_neon")
    _line(a, 17, 31, 22, 26, "fire_blood", 0.5)
    return _apply_selective_outline(a, m)


def build_ui_vitals_frame() -> np.ndarray:
    w, h = 192, 48
    a = _new_canvas(w, h)
    def fill(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border == 0:
            return "ink_obsidian"
        if border == 1:
            return "sand_gold" if (x + y < 90) else ("vael_brass" if y < 28 else "vael_bronze_dark")
        if border == 2:
            return "coral_mid" if y < 20 else "coral_deep"
        if border == 3:
            return "sand_deep"
        # Two carved recessed bar troughs + left Lệ crystal socket
        if 38 <= x <= 182 and 8 <= y <= 20:
            if y in (8, 20) or x in (38, 182):
                return "sand_umber"
            return "ink_obsidian" if (x + y) % 6 != 0 else "coral_deep"
        if 38 <= x <= 156 and 26 <= y <= 36:
            if y in (26, 36) or x in (38, 156):
                return "cham_deep"
            return "ink_obsidian" if (x + y) % 5 != 0 else "dusk_night"
        if 8 <= x <= 32 and 10 <= y <= 37:
            d = math.hypot(x - 20, y - 23.5)
            if 9.5 <= d <= 11.5:
                return "vael_brass"
            if d < 9.5:
                return "sap_abyss" if d > 6 else ("sap_verdigris" if x + y > 40 else "sap_jade")
        return "dusk_night" if (x * 2 + y) % 11 != 0 else "dusk_indigo"
    _chamfer_rect_fill(a, 2, 2, w - 2, h - 2, 6, fill)
    # Decorative brass divider notches along HP trough & left crystal glint
    for tx in (74, 110, 146):
        _line(a, tx, 9, tx, 19, "vael_bronze_dark", 0.0)
        _px(a, tx, 8, "vael_brass")
    for rx, ry in ((7, 6), (w - 8, 6), (7, h - 7), (w - 8, h - 7)):
        _px(a, rx, ry, "sand_gold")
    return a


def build_ui_boss_health_bar() -> np.ndarray:
    w, h = 320, 32
    a = _new_canvas(w, h)
    def fill(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border == 0:
            return "ink_obsidian"
        if border == 1:
            return "vael_brass" if y < 14 else "vael_bronze_dark"
        if border == 2:
            return "coral_deep"
        if border == 3:
            return "ink_obsidian"
        if 18 <= x <= w - 19 and 7 <= y <= 24:
            if y in (7, 24) or x in (18, w - 19):
                return "sand_umber"
            return "dusk_night" if (x + y) % 8 != 0 else "ink_obsidian"
        return "coral_deep" if x % 3 == 0 else "sand_deep"
    _chamfer_rect_fill(a, 3, 3, w - 3, h - 3, 5, fill)
    # Boss phase markers at 30% and 65% + Chăm thorny corner caps
    for px_m in (int(18 + (w - 36) * 0.30), int(18 + (w - 36) * 0.65)):
        _rect(a, px_m - 1, 4, px_m + 2, 28, "vael_brass")
        _px(a, px_m, 3, "sand_gold")
        _px(a, px_m, 28, "sand_gold")
    for sx in (6, w - 7):
        _px(a, sx, 15, "sap_jade")
        _px(a, sx, 16, "sap_neon")
    return a


def build_ui_dialogue_panel() -> np.ndarray:
    w, h = 480, 96
    a = _new_canvas(w, h)
    def fill(x, y, x0, y0, x1, y1, cut, cd):
        border = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y, cd - cut)
        if border == 0:
            return "ink_obsidian"
        if border == 1:
            return "sand_gold" if y < 32 else ("vael_brass" if y < 74 else "vael_bronze_dark")
        if border == 2:
            return "coral_mid" if y < 24 else "coral_deep"
        if border == 3:
            return "sand_deep"
        # Portrait alcove bezel (left 8..88)
        if 10 <= x <= 86 and 10 <= y <= 86:
            p_b = min(x - 10, 86 - x, y - 10, 86 - y)
            if p_b == 0:
                return "vael_brass"
            if p_b == 1:
                return "ink_obsidian"
        # Subtle stone texture across dialogue plate
        if (y == 28 or y == 74) and 96 <= x <= w - 16 and (x % 4 != 0):
            return "dusk_indigo"
        return "ink_obsidian" if (x * 7 + y * 13) % 23 == 0 else "dusk_night"
    _chamfer_rect_fill(a, 2, 2, w - 2, h - 2, 7, fill)
    # Đông Sơn brass notches along top & bottom edges
    for nx in range(28, w - 28, 32):
        _rect(a, nx, 3, nx + 4, 5, "sand_gold")
        _rect(a, nx, h - 5, nx + 4, h - 3, "vael_bronze_dark")
    # Small cyan sap stud by speaker title divider
    _rect(a, 96, 26, 99, 29, "sap_jade")
    _px(a, 97, 27, "sap_neon")
    return a


def build_ui_sandstorm_vignette_1080p() -> np.ndarray:
    """Build crisp 640x360 Bayer-dithered sandstorm frame, scale strictly 3x nearest to 1920x1080 (exact 3x3 blocks!)."""
    w0, h0 = 640, 360
    xs = np.linspace(-1.0, 1.0, w0, dtype=np.float32)[None, :]
    ys = np.linspace(-1.0, 1.0, h0, dtype=np.float32)[:, None]
    # Elliptical distance + diagonal sweeping desert gust streaks
    ell = np.sqrt((xs * 0.88) ** 2 + (ys * 1.05) ** 2)
    gust = 0.14 * np.sin(xs * 9.0 + ys * 5.0) + 0.08 * np.cos(ys * 14.0 - xs * 4.0)
    density = np.clip((ell + gust - 0.56) / 0.72, 0.0, 1.0)

    bayer4 = np.array([
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ], dtype=np.float32) / 16.0
    bmap = np.tile(bayer4, (h0 // 4 + 1, w0 // 4 + 1))[:h0, :w0]

    show = density > (bmap * 0.85 + 0.08)
    small = np.zeros((h0, w0, 4), dtype=np.uint8)
    # Layer 4 hue-shifted desert storm palette tones from core shadow out to lit sand rim
    c_deep = np.array([*PALETTE_RGB["sand_deep"], 255], dtype=np.uint8)
    c_ochre = np.array([*PALETTE_RGB["sand_ochre"], 255], dtype=np.uint8)
    c_copper = np.array([*PALETTE_RGB["sand_copper"], 255], dtype=np.uint8)
    c_amber = np.array([*PALETTE_RGB["sand_amber"], 255], dtype=np.uint8)
    c_gold = np.array([*PALETTE_RGB["sand_gold"], 255], dtype=np.uint8)

    band_val = density + 0.12 * np.sin(xs * 18.0 + ys * 9.0)
    small[show & (band_val >= 0.72)] = c_deep
    small[show & (band_val >= 0.52) & (band_val < 0.72)] = c_ochre
    small[show & (band_val >= 0.34) & (band_val < 0.52)] = c_copper
    small[show & (band_val >= 0.18) & (band_val < 0.34)] = c_amber
    small[show & (band_val < 0.18)] = c_gold

    # Exact 3x3 pixel block repeat (ZERO interpolation!) -> 1920x1080
    full = np.repeat(np.repeat(small, 3, axis=0), 3, axis=1)
    return full


def main() -> None:
    ITEMS_DIR.mkdir(parents=True, exist_ok=True)
    UI_DIR.mkdir(parents=True, exist_ok=True)

    items = [
        ("item_crystal_sap", build_item_crystal_sap(), "Lệ Thủy Tinh mọc trên mảnh vỏ Chồi san hô."),
        ("item_le_compass", _draw_compass_base(False), "La bàn đồng thau 41 khấc phát sáng lõi Lệ Thủy Tinh."),
        ("item_le_compass_broken", _draw_compass_base(True), "La bàn bị đập vỡ nứt rỉ nhựa Lệ."),
        ("item_waterskin", build_item_waterskin(), "Bình nước da thuộc bọc dây chàm khâu chỉ đồng."),
        ("relic_child_bones", build_relic_child_bones(), "Di vật xương trẻ em quấn khăn chàm đất nung."),
        ("weapon_curved_blade", build_weapon_curved_blade(), "Dao Cong thép sa mạc chuôi đồng bọc da."),
        ("weapon_sand_crossbow", build_weapon_sand_crossbow(), "Nỏ Cát Hãng Vael lắp tên tinh thể."),
        ("weapon_wind_blade", build_weapon_wind_blade(), "Kiếm Lưỡi Gió khảm tinh thể xanh và chắn đồng Chăm."),
    ]
    for name, arr, desc in items:
        _save_item(name, arr, desc)

    _save_ui("hud_slot_frame", build_ui_slot_frame(), {"referenceResolution": [640, 360], "scaleFactor": 1, "canvasSize": [48, 48]})
    _save_ui("hud_slot_cooldown", build_ui_slot_cooldown(), {"referenceResolution": [640, 360], "scaleFactor": 1, "canvasSize": [48, 48]})
    _save_ui("hud_compass_widget", build_ui_compass_widget(), {"referenceResolution": [640, 360], "scaleFactor": 1, "canvasSize": [48, 48]})
    _save_ui("hud_vitals_frame", build_ui_vitals_frame(), {"referenceResolution": [640, 360], "scaleFactor": 1, "canvasSize": [192, 48]})
    _save_ui("boss_health_bar_frame", build_ui_boss_health_bar(), {"referenceResolution": [640, 360], "scaleFactor": 1, "canvasSize": [320, 32]})
    _save_ui("dialogue_panel_frame", build_ui_dialogue_panel(), {"referenceResolution": [640, 360], "scaleFactor": 1, "canvasSize": [480, 96]})
    _save_ui("sandstorm_vignette_overlay", build_ui_sandstorm_vignette_1080p(), {"referenceResolution": [640, 360], "scaleFactor": 3, "pixelBlockSize": [3, 3], "canvasSize": [1920, 1080]})

    # Strict self-check: 41 colors, 0 semi-alpha, exact 3x3 blocks on 1080p vignette
    for p in sorted(list(ITEMS_DIR.glob("*.png")) + list(UI_DIR.glob("*.png"))):
        im = np.array(Image.open(p).convert("RGBA"))
        a_ch = im[:, :, 3]
        semi = int(((a_ch > 0) & (a_ch < 255)).sum())
        off = {tuple(int(v) for v in c) for c in im[a_ch == 255][:, :3]} - ALLOWED_RGB_SET
        assert semi == 0, f"{p.name} semi={semi}"
        assert len(off) == 0, f"{p.name} off={len(off)}"
    vig = np.array(Image.open(UI_DIR / "sandstorm_vignette_overlay.png").convert("RGBA"))
    blocks = vig.reshape(360, 3, 640, 3, 4)
    assert np.all(blocks == blocks[:, :1, :, :1, :]), "Vignette not exact 3x3 blocks!"
    print("Built and verified 8 pixel items (32x32) + 7 pixel UI assets (0 semi-alpha, 41 colors, exact 3x3 1080p vignette).")


if __name__ == "__main__":
    main()
