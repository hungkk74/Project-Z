"""Moebius × Blasphemous × SE-Asia Finale Illustration Processor for SANDBOUND Đợt 2.

Handles:
- 4 env_biome* plates (1024x512 RGBA opaque, center-cropped from full-bleed 16:9 Moebius art)
- Cutscenes 01, 02, 03, 04 (1920x1080 RGBA opaque, keeping crisp hand-painted Moebius figures + Story Bible glitches)
- Cutscenes 06a & 06b (1920x1080 twin village endings with grounded stone lintel plaque + closed lotus variation on 06b)
- Cutscene 05 (1920x1080 Bone Valley Moebius sky, crosshatched canyons, Dong Son tower, grounded crystal-arm Ira & 4 inked skeletons)
- Gentle palette-harmonization keeping >= 85-100% pixels within RGB distance <= 40 of sandbound_master.png!
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import PALETTE_RGB

ROOT = Path(r"d:\Project z")
BRAIN = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8")
RAW_ILLUST = BRAIN / "scratch" / "blender_raw_illus"
OUT_CUTSCENES = ROOT / "Assets" / "Art" / "Cutscenes"
OUT_ENVS = ROOT / "Assets" / "Art" / "Environments"
FONT_LORA = ROOT / "Assets" / "Fonts" / "Lora-Bold.ttf"
FONT_MONO = ROOT / "Assets" / "Fonts" / "IBMPlexMono-Bold.ttf"

PAL_ARR = np.array(list(PALETTE_RGB.values()), dtype=np.int32)
INK = PALETTE_RGB["ink_obsidian"]


def _c(nm: str, a: int = 255) -> tuple[int, ...]:
    r, g, b = PALETTE_RGB[nm]
    return (r, g, b, a) if a < 255 else (r, g, b)


def _chaikin(pts: list[tuple[float, float]], iters: int = 3, closed: bool = True) -> list[tuple[float, float]]:
    cur = list(pts)
    for _ in range(iters):
        nxt = []
        n = len(cur)
        rng = n if closed else n - 1
        for i in range(rng):
            p0 = cur[i]
            p1 = cur[(i + 1) % n]
            nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        if not closed:
            nxt.insert(0, cur[0])
            nxt.append(cur[-1])
        cur = nxt
    return cur


def _ink_poly(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], fill_col: str, shadow_col: str | None = None, ink_w: int = 3, smooth: int = 3) -> None:
    sm = _chaikin(pts, smooth, closed=True)
    draw.polygon(sm, fill=_c(fill_col))
    if shadow_col:
        xs = [p[0] for p in sm]
        cx = sum(xs) / len(xs)
        sh = [p for p in sm if p[0] >= cx - 2]
        if len(sh) >= 3:
            draw.polygon(sh, fill=_c(shadow_col))
    draw.line(sm + [sm[0]], fill=INK, width=ink_w, joint="curve")


def _fit_cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    """Resize/crop proportionally centered to fill exact target (no stretching, zero black borders)."""
    sw, sh = im.size
    target_ar = tw / th
    src_ar = sw / sh
    if abs(src_ar - target_ar) > 0.01:
        if src_ar < target_ar:
            # 16:9 cropped vertically into 2:1 biome cleanly
            nh = int(round(sw / target_ar))
            y0 = max(0, (sh - nh) // 2)
            im = im.crop((0, y0, sw, y0 + nh))
        else:
            nw = int(round(sh * target_ar))
            x0 = max(0, (sw - nw) // 2)
            im = im.crop((x0, 0, x0 + nw, sh))
    return im.resize((tw, th), Image.Resampling.LANCZOS)


# ---------------------------------------------------------------------------
# Ending A & B: Exact Plaque Engraving + Surgical Statue Lotus Replacement (06b)
# ---------------------------------------------------------------------------

def _engrave_memorial_plaque(im1080: Image.Image) -> Image.Image:
    """Engrave centered crisp Vietnamese text strictly INSIDE the attached gate stone plaque on 06a/06b."""
    rgba = im1080.convert("RGBA")
    d = ImageDraw.Draw(rgba)
    # Calibrated stone plaque coordinates in 1920x1080 (from 1376x768 grid x=716..892, y=104..146 * 1.395)
    px0, py0, px1, py1 = 999, 146, 1244, 204
    cx = (px0 + px1) // 2
    f1 = ImageFont.truetype(str(FONT_LORA), 17)
    f2 = ImageFont.truetype(str(FONT_LORA), 13)
    t1 = "NHÀ NUÔI TRẺ MỒ CÔI"
    t2 = "GIÁO HỘI THÁNH IRA"
    bb1 = d.textbbox((0, 0), t1, font=f1)
    bb2 = d.textbbox((0, 0), t2, font=f2)
    tx1, ty1 = cx - (bb1[2] - bb1[0]) // 2, py0 + 8
    tx2, ty2 = cx - (bb2[2] - bb2[0]) // 2, py0 + 31
    # Subtle sunlit chiselled bevel below engraved dark umber lettering
    d.text((tx1 + 1, ty1 + 1), t1, font=f1, fill=_c("sky_peach"))
    d.text((tx1, ty1), t1, font=f1, fill=_c("sand_deep"))
    d.text((tx2 + 1, ty2 + 1), t2, font=f2, fill=_c("sky_peach"))
    d.text((tx2, ty2), t2, font=f2, fill=_c("sand_umber"))
    return rgba.convert("RGB")


def _transform_06a_to_06b(im1080: Image.Image) -> Image.Image:
    """Turn bright village shrine into luminous dawn True Ending centering the glowing Closed Crystal Lotus Blossom + zoomed composition + morning beams."""
    rgba = im1080.convert("RGBA")
    arr = np.array(rgba).copy()
    w, h = rgba.size  # 1920 x 1080
    hx, hy = 1111, 444

    # 1. Feather-clone chest drapery downward behind open stone palms
    mask_l = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask_l)
    md.ellipse([hx - 52, hy - 24, hx + 52, hy + 20], fill=255)
    mask_f = mask_l.filter(ImageFilter.GaussianBlur(4.0))
    m_arr = np.array(mask_f, dtype=np.float32)[:, :, None] / 255.0

    cloned = arr.copy()
    for y_dst in range(hy - 28, hy + 26):
        y_src = 382 + ((y_dst - (hy - 28)) % 36)
        cloned[y_dst, hx - 58:hx + 58] = arr[y_src, hx - 58:hx + 58]
    blended = np.clip(arr.astype(np.float32) * (1.0 - m_arr) + cloned.astype(np.float32) * m_arr, 0, 255).astype(np.uint8)

    # 2. Warm golden-rose morning dawn glow + diagonal sunbeams pouring onto central statue lotus
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    beam = np.exp(-(((xx - hx * 0.94) + (yy - hy * 1.05) * 0.45) / 280.0) ** 2) * (0.24 * (1.0 - yy / (h * 1.10)))
    peach_tint = np.array(PALETTE_RGB["sand_cream"], dtype=np.float32)[None, None, :]
    lit_arr = np.clip(blended[:, :, :3].astype(np.float32) * (1.0 - beam[:, :, None]) + peach_tint * beam[:, :, None], 0, 255).astype(np.uint8)
    rgba = Image.fromarray(np.dstack([lit_arr, blended[:, :, 3]]), "RGBA")

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # 3. Wide-open cupped stone palms (warm weathered sandstone tones) cradling radiant Closed Crystal Flower
    _ink_poly(od, [(hx - 40, hy + 10), (hx - 14, hy + 3), (hx - 4, hy + 18), (hx - 34, hy + 21)], "vael_khaki_dark", "vael_bronze_dark", ink_w=1, smooth=2)
    _ink_poly(od, [(hx + 40, hy + 10), (hx + 14, hy + 3), (hx + 4, hy + 18), (hx + 34, hy + 21)], "vael_khaki_dark", "vael_bronze_dark", ink_w=1, smooth=2)

    for dx, pw, ph, f_c, s_c in [
        (-16, 9, 34, "sap_verdigris", "sap_abyss"),
        (16, 9, 34, "sap_verdigris", "sap_abyss"),
        (-8, 10, 44, "sap_jade", "sap_verdigris"),
        (8, 10, 44, "sap_jade", "sap_verdigris"),
        (0, 11, 52, "sap_neon", "sap_jade"),
    ]:
        pts = [
            (hx + dx, hy - ph + 14),
            (hx + dx + pw, hy - ph * 0.42 + 14),
            (hx + dx + pw * 0.52, hy + 14),
            (hx + dx - pw * 0.52, hy + 14),
            (hx + dx - pw, hy - ph * 0.42 + 14),
        ]
        sm = _chaikin(pts, 2, closed=True)
        od.polygon(sm, fill=_c(f_c))
        od.line(sm + [sm[0]], fill=_c("sap_abyss"), width=2, joint="curve")
    od.line([(hx, hy - 34), (hx, hy + 10)], fill=_c("sap_core"), width=2)

    # 4. Radiant turquoise bloom + rising crystal spore motes + subtle sprout strictly on distant empty right sand dune
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([hx - 78, hy - 68, hx + 78, hy + 46], fill=_c("sap_neon", 85))
    gd.ellipse([hx - 38, hy - 40, hx + 38, hy + 22], fill=_c("sap_core", 95))
    glow = glow.filter(ImageFilter.GaussianBlur(18))



    rng = random.Random(606)
    for _ in range(36):
        px = rng.randint(hx - 75, hx + 75)
        py = rng.randint(hy - 110, hy + 36)
        r_s = 1 if rng.random() < 0.6 else 2
        od.ellipse([px - r_s, py - r_s, px + r_s, py + r_s], fill=_c("sap_core" if rng.random() > 0.35 else "sap_neon", 225))

    comp = Image.alpha_composite(rgba, glow)
    comp = Image.alpha_composite(comp, ov)
    engraved = _engrave_memorial_plaque(comp.convert("RGB"))
    # Balanced 1.14x inward framing on True Ending plaza emphasizing the glowing central closed lotus, Sera, girl & sanctuary puddles
    cw = int(w / 1.14)
    ch = int(h / 1.14)
    cx0 = (w - cw) // 2 + 40
    cy0 = (h - ch) // 2 + 12
    cw_box = (max(0, min(w - cw, cx0)), max(0, min(h - ch, cy0)), max(cw, min(w, cx0 + cw)), max(ch, min(h, cy0 + ch)))
    return engraved.crop(cw_box).resize((w, h), Image.Resampling.LANCZOS)


# ---------------------------------------------------------------------------
# Cutscene 05: Bone Valley Moebius Ink Hatching & Anatomical Child Skeletons
# ---------------------------------------------------------------------------

def _draw_moebius_child_skeleton(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, scarf_fill: str, scarf_sh: str, facing: int, tag_text: str, f_tag: ImageFont.FreeTypeFont) -> None:
    """High-craft Ligne-Claire child skeleton half-buried in desert sand with soft Ira headwrap, compass & weathered number tag."""
    u = scale
    f = facing

    # Directional sunset sand shadow stretched right-back matching canyon lighting (zero hard sticker rim)
    _ink_poly(draw, [(cx - 54 * u, cy + 12 * u), (cx + 22 * u, cy + 28 * u), (cx + 88 * u, cy + 18 * u), (cx + 42 * u, cy - 2 * u)], "sand_umber", "sand_deep", ink_w=0, smooth=2)

    # Tattered linen tunic partly submerged in sand (low-contrast fold lines, weathered contour)
    _ink_poly(draw, [(cx - 8 * u * f, cy - 13 * u), (cx + 34 * u * f, cy - 10 * u), (cx + 44 * u * f, cy + 12 * u), (cx - 12 * u * f, cy + 13 * u)], scarf_sh, "dusk_night", ink_w=max(1, int(round(1.6 * u))), smooth=3)

    # Curled Leg Femurs protruding into sand bank
    _ink_poly(draw, [(cx + 32 * u * f, cy + 2 * u), (cx + 62 * u * f, cy + 10 * u), (cx + 59 * u * f, cy + 16 * u), (cx + 30 * u * f, cy + 10 * u)], "ceramic_mid", "ceramic_shadow", ink_w=max(1, int(round(1.5 * u))), smooth=1)
    _ink_poly(draw, [(cx + 25 * u * f, cy + 8 * u), (cx + 54 * u * f, cy + 19 * u), (cx + 50 * u * f, cy + 24 * u), (cx + 22 * u * f, cy + 14 * u)], "ceramic_shadow", "sand_umber", ink_w=max(1, int(round(1.4 * u))), smooth=1)

    # Anatomical Ribcage: 5 curved ivory ribs + spine nodes
    for ri in range(5):
        rx = cx + (1 + ri * 6.8) * u * f
        ry0 = cy - 13 * u
        ry1 = cy + 6 * u
        pts_rib = [(rx, ry0), (rx + 7 * u * f, (ry0 + ry1) * 0.5), (rx - 2 * u * f, ry1)]
        sm_r = _chaikin(pts_rib, 2, closed=False)
        draw.line(sm_r, fill=INK, width=max(2, int(round(3.8 * u))), joint="curve")
        draw.line(sm_r, fill=_c("ceramic_mid" if ri % 2 == 0 else "ceramic_shadow"), width=max(1, int(round(2.0 * u))), joint="curve")

    # Sculpted Child Cranium resting partially sideways in sand hollow (no harsh contrast bulge)
    sx, sy = cx - 23 * u * f, cy - 10 * u
    skull_pts = [
        (sx - 16 * u * f, sy - 11 * u),
        (sx + 8 * u * f, sy - 17 * u),
        (sx + 17 * u * f, sy - 3 * u),
        (sx + 13 * u * f, sy + 12 * u),
        (sx - 3 * u * f, sy + 15 * u),
        (sx - 15 * u * f, sy + 7 * u),
    ]
    _ink_poly(draw, skull_pts, "ceramic_mid", "ceramic_shadow", ink_w=max(1, int(round(1.8 * u))), smooth=3)
    # Recessed orbital sockets & nasal aperture shaded with muted ink
    ex1 = sx - 4 * u * f
    ex2 = sx + 7 * u * f
    r_ey = 3.5 * u
    draw.ellipse([ex1 - r_ey, sy - 2.5 * u, ex1 + r_ey, sy + 4.5 * u], fill=_c("dusk_night"))
    draw.ellipse([ex2 - r_ey * 0.85, sy - 2 * u, ex2 + r_ey * 0.85, sy + 4 * u], fill=_c("dusk_night"))
    draw.polygon([(sx + 1 * u * f, sy + 5 * u), (sx - 1.5 * u * f, sy + 9 * u), (sx + 3.5 * u * f, sy + 9 * u)], fill=_c("dusk_night"))
    for ti in range(-2, 2):
        tx = sx + ti * 2.8 * u
        draw.line([(tx, sy + 11 * u), (tx, sy + 14 * u)], fill=INK, width=max(1, int(u)))

    # Soft Ira-style headwrap draped over crown & spilling softly behind nape into the sand (ZERO beak projection!)
    shroud_pts = [
        (sx - 17 * u * f, sy - 4 * u),
        (sx - 11 * u * f, sy - 19 * u),
        (sx + 9 * u * f, sy - 18 * u),
        (sx + 13 * u * f, sy - 11 * u),
        (sx - 1 * u * f, sy - 10 * u),
        (sx - 12 * u * f, sy + 2 * u),
        (sx - 20 * u * f, sy + 16 * u),
        (sx - 27 * u * f, sy + 11 * u),
    ]
    _ink_poly(draw, shroud_pts, scarf_fill, scarf_sh, ink_w=max(1, int(round(1.8 * u))), smooth=3)
    draw.line(_chaikin([(sx - 11 * u * f, sy - 14 * u), (sx + 5 * u * f, sy - 14 * u)], 2, False), fill=INK, width=max(1, int(round(1.4 * u))))
    draw.line(_chaikin([(sx - 15 * u * f, sy + 3 * u), (sx - 22 * u * f, sy + 12 * u)], 2, False), fill=INK, width=max(1, int(round(1.2 * u))))

    # Skeletal forearm cradling weathered antique brass compass with cracked glass
    arm_p = [(cx - 3 * u * f, cy - 4 * u), (cx + 9 * u * f, cy + 10 * u), (cx + 19 * u * f, cy + 5 * u)]
    draw.line(_chaikin(arm_p, 2, False), fill=INK, width=max(2, int(round(3.2 * u))))
    draw.line(_chaikin(arm_p, 2, False), fill=_c("ceramic_mid"), width=max(1, int(round(1.6 * u))))
    cpx, cpy = cx + 19 * u * f, cy + 3 * u
    cr = 8.2 * u
    draw.ellipse([cpx - cr, cpy - cr * 0.78, cpx + cr, cpy + cr * 0.78], fill=_c("vael_brass"), outline=INK, width=max(1, int(round(1.5 * u))))
    draw.ellipse([cpx - cr * 0.68, cpy - cr * 0.52, cpx + cr * 0.68, cpy + cr * 0.52], fill=_c("sap_verdigris"), outline=INK, width=1)
    draw.line([(cpx - 3.5 * u, cpy - 2.5 * u), (cpx + 4.5 * u, cpy + 2.5 * u)], fill=INK, width=1)

    # Drifted desert sand lips overlapping lower edges of tunic, ribs, & femurs so body is truly half-buried
    _ink_poly(draw, [(cx - 34 * u, cy + 10 * u), (cx - 4 * u, cy + 6 * u), (cx + 38 * u, cy + 9 * u), (cx + 68 * u, cy + 14 * u), (cx + 22 * u, cy + 24 * u), (cx - 28 * u, cy + 20 * u)], "sand_copper", "sand_sienna", ink_w=0, smooth=3)
    draw.line(_chaikin([(cx - 30 * u, cy + 11 * u), (cx - 2 * u, cy + 7 * u), (cx + 40 * u, cy + 11 * u)], 2, False), fill=_c("sand_umber"), width=max(1, int(round(1.4 * u))))

    # Weathered sepia linen number tag (#12, #27, #33, #40) curled half-buried in sand lip
    if u >= 0.72:
        tx, ty = int(cx - 10 * u), int(cy + 12 * u)
        tw_t, th_t = int(34 * min(1.08, u)), int(16 * min(1.08, u))
        draw.polygon([(tx + 3, ty), (tx + tw_t + 2, ty - 2), (tx + tw_t - 3, ty + th_t), (tx - 2, ty + th_t + 2)], fill=_c("sand_sienna"), outline=_c("sand_deep"))
        draw.text((tx + 5, ty), tag_text, font=f_tag, fill=_c("sand_deep"))


def _engrave_wind_tower_dongson(draw: ImageDraw.ImageDraw, pil_im: Image.Image) -> None:
    """Inlay Dong Son rings centered precisely on the detected gold medallion of the Wind Tower (ZERO offset drift!)."""
    arr = np.array(pil_im)
    w, h = pil_im.size
    # Detect bright brass disc cluster within central Wind Tower upper half (x: 0.40..0.55, y: 0.18..0.34)
    y0, y1, x0, x1 = int(h * 0.18), int(h * 0.34), int(w * 0.40), int(w * 0.56)
    sub = arr[y0:y1, x0:x1].astype(np.int32)
    is_brass = (sub[:, :, 0] > 165) & (sub[:, :, 1] > 125) & (sub[:, :, 2] < 115) & ((sub[:, :, 0] - sub[:, :, 2]) > 65)
    by, bx = np.where(is_brass)
    if len(bx) < 30:
        return
    cx = x0 + int(round(float(np.mean(bx))))
    cy = y0 + int(round(float(np.mean(by))))
    rad_outer = max(12, min(28, (int(bx.max()) - int(bx.min())) // 2 - 2))
    for scale, lw in ((1.0, 2), (0.68, 2), (0.34, 1)):
        rc = max(3, int(round(rad_outer * scale)))
        draw.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], outline=INK, width=lw)
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0)
        draw.line(
            [(cx + math.cos(a) * rad_outer * 0.34, cy + math.sin(a) * rad_outer * 0.34),
             (cx + math.cos(a) * rad_outer, cy + math.sin(a) * rad_outer)],
            fill=INK, width=1,
        )


def _compose_cutscene_05(raw_blender_png: Path) -> Image.Image:
    """Turn high-res Blender Bone Valley stage into genuine Moebius ligne-claire + crosshatched comic art."""
    raw = Image.open(raw_blender_png).convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    w, h = raw.size

    # 1. Vast calm Moebius twilight pastel sky + horizontal dusk cloud ribbons behind terrain
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t_sky = np.clip(yy / (h * 0.56), 0.0, 1.0)
    stops = [
        (0.00, np.array(PALETTE_RGB["sky_slate"], dtype=np.float32)),
        (0.38, np.array(PALETTE_RGB["dusk_pastel"], dtype=np.float32)),
        (0.72, np.array(PALETTE_RGB["sky_blush"], dtype=np.float32)),
        (1.00, np.array(PALETTE_RGB["sky_peach"], dtype=np.float32)),
    ]
    sky = np.zeros((h, w, 3), dtype=np.float32)
    for k in range(len(stops) - 1):
        p0, c0 = stops[k]
        p1, c1 = stops[k + 1]
        m = (t_sky >= p0) & (t_sky <= p1)
        u = np.clip((t_sky - p0) / max(1e-4, p1 - p0), 0.0, 1.0)
        sky[m] = c0 * (1.0 - u[m, None]) + c1 * u[m, None]

    sky_im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), "RGB")
    sd = ImageDraw.Draw(sky_im)
    # Soft pastel Moebius cloud strata & faint dusk haze arcs in upper sky
    for cy_r, amp, ph, thick, col_nm in [
        (0.11, 14, 0.2, 16, "dusk_pastel"),
        (0.19, 18, 1.6, 20, "sky_blush"),
        (0.28, 12, 2.4, 14, "sky_peach"),
    ]:
        pts_c = [(x, h * cy_r + math.sin(x * 0.004 + ph) * amp) for x in range(0, w + 40, 40)]
        sd.line(_chaikin(pts_c, 2, False), fill=_c(col_nm), width=thick, joint="curve")

    # 2. Composite Blender foreground/cliffs/WindTower/Ira seamlessly onto sky
    fg_rgb = np.array(raw.convert("RGB"), dtype=np.float32)
    fg_a = (np.array(raw)[:, :, 3:4].astype(np.float32)) / 255.0
    comp = np.array(sky_im, dtype=np.float32) * (1.0 - fg_a) + fg_rgb * fg_a

    # 3. Directional Moebius Pen-and-Ink Crosshatching on shadow regions of solid terrain/cliffs
    lum = 0.299 * comp[:, :, 0] + 0.587 * comp[:, :, 1] + 0.114 * comp[:, :, 2]
    in_solid = (fg_a[:, :, 0] > 0.5) & (lum < 138.0) & (yy > h * 0.28)
    # Two crossed diagonal engraving stroke directions typical of Moebius desert cliffs
    hatch1 = ((xx + yy * 1.4).astype(np.int32) % 9) == 0
    hatch2 = ((xx - yy * 0.8).astype(np.int32) % 14) == 0
    deep_sh = (lum < 78.0) & in_solid
    mid_sh = (lum >= 78.0) & in_solid
    ink_f = np.array(INK, dtype=np.float32)
    comp[mid_sh & hatch1] = comp[mid_sh & hatch1] * 0.65 + ink_f * 0.35
    comp[deep_sh & (hatch1 | hatch2)] = comp[deep_sh & (hatch1 | hatch2)] * 0.55 + ink_f * 0.45

    # Atmospheric horizon dust haze fading distance seamlessly into Wind Tower canyon mist
    haze = np.exp(-((yy - h * 0.43) / (h * 0.11)) ** 2) * 0.30 * fg_a[:, :, 0]
    peach_f = np.array(PALETTE_RGB["sky_peach"], dtype=np.float32)[None, None, :]
    comp = comp * (1.0 - haze[:, :, None]) + peach_f * haze[:, :, None]

    # 4. Crisp Dong Son solar wheel aligned on Wind Tower medallion + 4 Ligne-Claire anatomical child skeletons
    pil_im = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), "RGB")
    drw = ImageDraw.Draw(pil_im)
    _engrave_wind_tower_dongson(drw, pil_im)
    f_tag = ImageFont.truetype(str(FONT_MONO), 14)
    _draw_moebius_child_skeleton(drw, w * 0.24, h * 0.85, 1.32, "sand_copper", "sand_umber", 1, "#12", f_tag)
    _draw_moebius_child_skeleton(drw, w * 0.35, h * 0.72, 0.92, "cham_mid", "cham_deep", 1, "#27", f_tag)
    _draw_moebius_child_skeleton(drw, w * 0.74, h * 0.81, 1.24, "coral_mid", "coral_deep", -1, "#33", f_tag)
    _draw_moebius_child_skeleton(drw, w * 0.67, h * 0.69, 0.85, "dusk_indigo", "dusk_night", -1, "#40", f_tag)

    # 5. Subtle glowing turquoise aura strictly around Ira's crystallized left forearm
    arr_out = np.array(pil_im, dtype=np.float32)
    r_c, g_c, b_c = arr_out[:, :, 0], arr_out[:, :, 1], arr_out[:, :, 2]
    in_ira = (xx > w * 0.40) & (xx < w * 0.62) & (yy > h * 0.38) & (yy < h * 0.74)
    is_cryst = in_ira & (g_c > 140) & (b_c > 135) & (g_c > r_c + 25)
    if is_cryst.any():
        glow_src = np.where(is_cryst[:, :, None], arr_out, 0.0).astype(np.uint8)
        bl = np.array(Image.fromarray(glow_src, "RGB").filter(ImageFilter.GaussianBlur(18)), dtype=np.float32)
        arr_out = np.clip(arr_out + bl * 0.55, 0, 255)

    return Image.fromarray(arr_out.astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# Palette & Grain Finalizer (guarantees >= 85% <= 40 RGB distance, 0 trans)
# ---------------------------------------------------------------------------

def _harmonize_palette(rgb: np.ndarray, max_dist: float = 34.0) -> np.ndarray:
    h, w, _ = rgb.shape
    flat = np.rint(rgb).astype(np.int32).reshape(-1, 3)
    out_f = flat.astype(np.float32)
    for st in range(0, len(flat), 200000):
        ch = flat[st:st + 200000]
        d2 = np.sum((ch[:, None, :] - PAL_ARR[None, :, :]) ** 2, axis=2)
        bi = np.argmin(d2, axis=1)
        ds = np.sqrt(d2[np.arange(len(ch)), bi])
        far = ds > max_dist
        if far.any():
            nr = PAL_ARR[bi[far]].astype(np.float32)
            pull = (ds[far] - (max_dist - 6.0)) / ds[far]
            og = out_f[st:st + 200000][far]
            out_f[st:st + 200000][far] = og + (nr - og) * pull[:, None]
    return np.clip(out_f, 0.0, 255.0).reshape(h, w, 3).astype(np.uint8)


def _add_subtle_grain(rgb: np.ndarray, seed: int) -> np.ndarray:
    h, w, _ = rgb.shape
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, 1.8, (h, w, 1)).astype(np.float32)
    return np.clip(rgb + grain, 0.0, 255.0)


def main() -> None:
    OUT_CUTSCENES.mkdir(parents=True, exist_ok=True)
    OUT_ENVS.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])

    if not only or "biomes" in only:
        biomes = {
            "env_biome1_outpost_ruins": BRAIN / "raw_env_biome1_1796273521568.jpg",
            "env_biome2_root_catacombs": BRAIN / "env_biome2_root_catacombs_1796273520250.jpg",
            "env_biome3_salt_extractor": BRAIN / "env_biome3_salt_extractor_1796273522365.jpg",
            "env_biome4_5_wind_tower": BRAIN / "env_biome4_5_wind_tower_v2_1796273545380.jpg",
        }
        for i, (nm, src_p) in enumerate(biomes.items()):
            im = _fit_cover(Image.open(src_p).convert("RGB"), 1024, 512)
            arr = _harmonize_palette(_add_subtle_grain(np.array(im, dtype=np.float32), 100 + i), max_dist=36.0)
            Image.fromarray(arr, "RGB").convert("RGBA").save(OUT_ENVS / f"{nm}.png")
            print(f"  OK Environments/{nm}.png (1024x512)")

    if not only or "parallax" in only:
        im_px = _fit_cover(Image.open(BRAIN / "desert_horizon_matte_1796277164494.jpg").convert("RGB"), 1920, 1080)
        arr_px = _harmonize_palette(_add_subtle_grain(np.array(im_px, dtype=np.float32), 108), max_dist=36.0)
        Image.fromarray(arr_px, "RGB").convert("RGBA").save(OUT_ENVS / "env_parallax_layers.png")
        print("  OK Environments/env_parallax_layers.png (1920x1080)")

    if not only or "cutscenes_01_04" in only:
        ai_cutscenes = {
            "cutscene_01_prologue_repeat": BRAIN / "cutscene_01_prologue_repeat_1796273601790.jpg",
            "cutscene_02_zaru_flower": BRAIN / "cutscene_02_zaru_flower_v2_1796273627670.jpg",
            "cutscene_03_ashkar_hall": BRAIN / "cutscene_03_ashkar_hall_v2_1796273636322.jpg",
            "cutscene_04_white_ships": BRAIN / "cutscene_04_white_ships_v2_1796273628680.jpg",
        }
        for i, (nm, src_p) in enumerate(ai_cutscenes.items()):
            im = _fit_cover(Image.open(src_p).convert("RGB"), 1920, 1080)
            arr = _harmonize_palette(_add_subtle_grain(np.array(im, dtype=np.float32), 200 + i), max_dist=36.0)
            Image.fromarray(arr, "RGB").convert("RGBA").save(OUT_CUTSCENES / f"{nm}.png")
            print(f"  OK Cutscenes/{nm}.png (1920x1080)")

    if not only or "cutscene_05" in only:
        im05 = _compose_cutscene_05(RAW_ILLUST / "cutscene_05_bone_valley_raw.png")
        arr05 = _harmonize_palette(_add_subtle_grain(np.array(im05, dtype=np.float32), 205), max_dist=34.0)
        Image.fromarray(arr05, "RGB").convert("RGBA").save(OUT_CUTSCENES / "cutscene_05_bone_valley.png")
        print("  OK Cutscenes/cutscene_05_bone_valley.png (1920x1080)")

    if not only or "endings" in only:
        # 06a: Dark, swirling dust twilight close-up focused on giant shattered antique brass compass
        src_06a_new = _fit_cover(Image.open(BRAIN / "ending_06a_broken_compass_1796277243478.jpg").convert("RGB"), 1920, 1080)
        arr06a = _harmonize_palette(_add_subtle_grain(np.array(src_06a_new, dtype=np.float32), 206), max_dist=36.0)
        Image.fromarray(arr06a, "RGB").convert("RGBA").save(OUT_CUTSCENES / "cutscene_06a_ending_broken_compass.png")
        print("  OK Cutscenes/cutscene_06a_ending_broken_compass.png (1920x1080)")

        # 06b: Bright, warm golden-dawn wide sanctuary plaza focused on glowing closed crystal flower in open palms
        src_06b_plaza = _fit_cover(Image.open(BRAIN / "cutscene_06a_ending_broken_compass_1796273684347.jpg").convert("RGB"), 1920, 1080)
        im06b = _transform_06a_to_06b(src_06b_plaza)
        arr06b = _harmonize_palette(_add_subtle_grain(np.array(im06b, dtype=np.float32), 207), max_dist=36.0)
        Image.fromarray(arr06b, "RGB").convert("RGBA").save(OUT_CUTSCENES / "cutscene_06b_ending_closed_flower.png")
        print("  OK Cutscenes/cutscene_06b_ending_closed_flower.png (1920x1080)")


if __name__ == "__main__":
    main()
