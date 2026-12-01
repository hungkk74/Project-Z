import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

OUTLINE_RGB = (27, 17, 36)  # #1B1124 fixed outline


def load_gpl_palette(gpl_path: Path) -> list[tuple[int, int, int]]:
    colors: list[tuple[int, int, int]] = []
    for raw_line in gpl_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("GIMP") or line.startswith("Name:") or line.startswith("Columns:"):
            continue
        parts = line.split()
        if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
            colors.append((int(parts[0]), int(parts[1]), int(parts[2])))
    return colors


def export_palette_png(colors: list[tuple[int, int, int]], out_png: Path, swatch_size: int = 16, cols: int = 7) -> None:
    rows = math.ceil(len(colors) / cols)
    img = Image.new("RGBA", (cols * swatch_size, rows * swatch_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for idx, rgb in enumerate(colors):
        x = (idx % cols) * swatch_size
        y = (idx // cols) * swatch_size
        draw.rectangle([x, y, x + swatch_size - 1, y + swatch_size - 1], fill=(*rgb, 255))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)


def nearest_palette_color(rgb: tuple[int, int, int], palette: list[tuple[int, int, int]]) -> tuple[int, int, int]:
    r, g, b = rgb
    best = palette[0]
    best_dist = 1e18
    for pr, pg, pb in palette:
        # Weighted perceptual distance for crisp pixel art color matching
        dr, dg, db = r - pr, g - pg, b - pb
        dist = 0.30 * dr * dr + 0.59 * dg * dg + 0.11 * db * db
        if dist < best_dist:
            best_dist = dist
            best = (pr, pg, pb)
    return best


def remap_to_palette(img: Image.Image, palette: list[tuple[int, int, int]], alpha_threshold: int = 128) -> Image.Image:
    src = img.convert("RGBA")
    w, h = src.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px_in = src.load()
    px_out = out.load()
    cache: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    for y in range(h):
        for x in range(w):
            r, g, b, a = px_in[x, y]
            if a < alpha_threshold:
                continue
            key = (r, g, b)
            if key not in cache:
                cache[key] = nearest_palette_color(key, palette)
            px_out[x, y] = (*cache[key], 255)
    return out


def add_unified_outline(img: Image.Image, outline_rgb: tuple[int, int, int] = OUTLINE_RGB) -> Image.Image:
    src = img.convert("RGBA")
    w, h = src.size
    out = src.copy()
    px_in = src.load()
    px_out = out.load()
    for y in range(h):
        for x in range(w):
            if px_in[x, y][3] != 0:
                continue
            has_opaque_neighbor = False
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and px_in[nx, ny][3] > 0:
                    has_opaque_neighbor = True
                    break
            if has_opaque_neighbor:
                px_out[x, y] = (*outline_rgb, 255)
    return out


def trim_and_place_in_frame(frame: Image.Image, frame_w: int, frame_h: int, anchor: str = "bottom_center") -> Image.Image:
    rgba = frame.convert("RGBA")
    bbox = rgba.getbbox()
    canvas = Image.new("RGBA", (frame_w, frame_h), (0, 0, 0, 0))
    if bbox is None:
        return canvas
    cropped = rgba.crop(bbox)
    cw, ch = cropped.size
    if cw > frame_w or ch > frame_h:
        scale = min(frame_w / cw, frame_h / ch)
        nw = max(1, int(cw * scale))
        nh = max(1, int(ch * scale))
        cropped = cropped.resize((nw, nh), resample=Image.NEAREST)
        cw, ch = cropped.size
    x = (frame_w - cw) // 2
    y = (frame_h - ch) if anchor == "bottom_center" else (frame_h - ch) // 2
    canvas.paste(cropped, (x, y), cropped)
    return canvas


def _remap_with_contrast_ramp(cell: Image.Image, ramp: list[tuple[int, int, int]]) -> Image.Image:
    # Preserve local pixel relief/texture of Surt CC0 blocks by normalizing luminance onto a 4-stop Biome 1 ramp
    src = cell.convert("RGBA")
    w, h = src.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px_in = src.load()
    px_out = out.load()
    lums: list[float] = []
    for y in range(h):
        for x in range(w):
            r, g, b, a = px_in[x, y]
            if a >= 128:
                lums.append(0.30 * r + 0.59 * g + 0.11 * b)
    if not lums:
        return out
    lo, hi = min(lums), max(lums)
    span = max(1.0, hi - lo)
    n = len(ramp) - 1
    for y in range(h):
        for x in range(w):
            r, g, b, a = px_in[x, y]
            if a < 128:
                continue
            t = ((0.30 * r + 0.59 * g + 0.11 * b) - lo) / span
            idx = min(n, max(0, int(round(t * n))))
            px_out[x, y] = (*ramp[idx], 255)
    return out


def _extract_distinct_surt_desert_tiles(raw: Image.Image, _unused: list[tuple[int, int, int]], count: int = 16) -> list[Image.Image]:
    sw, sh = raw.size
    tile_size = 16
    candidates: list[tuple[int, Image.Image]] = []
    seen_hashes: set[bytes] = set()

    # Alternate warm sandstone ramp and charred terracotta brick ramp for visual variety
    ramps = [
        [(89, 51, 37), (138, 86, 51), (184, 122, 70), (223, 163, 91)],
        [(59, 45, 56), (110, 35, 38), (168, 55, 50), (214, 87, 59)],
    ]

    for ty in range(16, sh - tile_size + 1, tile_size):
        for tx in range(0, sw - tile_size + 1, tile_size):
            cell = raw.crop((tx, ty, tx + tile_size, ty + tile_size))
            px = cell.load()
            opaque = 0
            green_or_blue = 0
            unique_colors: set[tuple[int, int, int]] = set()
            for y in range(tile_size):
                for x in range(tile_size):
                    r, g, b, a = px[x, y]
                    if a < 128:
                        continue
                    opaque += 1
                    unique_colors.add((r, g, b))
                    if (g > r + 15 and g > b + 15) or (b > r + 25 and b > g + 15):
                        green_or_blue += 1
            if opaque < 192 or green_or_blue > 0 or len(unique_colors) < 3:
                continue
            ramp = ramps[len(candidates) % len(ramps)]
            remapped = _remap_with_contrast_ramp(cell, ramp)
            sig = remapped.tobytes()
            if sig in seen_hashes:
                continue
            seen_hashes.add(sig)
            # Favor textured tiles with moderate-to-high unique color spread
            candidates.append((len(unique_colors), remapped))

    candidates.sort(key=lambda item: item[0], reverse=True)
    return [tile for _, tile in candidates[:count]]


def build_desert_outpost_tileset(src_tiles_path: Path, out_tiles_path: Path, palette: list[tuple[int, int, int]]) -> dict:
    # Build a crisp 16x16 Biome 1 (Tien Don Chay) tileset sheet (8x4 = 32 tiles, 128x64)
    # Row 0-1: 16 distinct moss-free CC0 Surt blocks remapped to Biome 1 warm terracotta/ash/sand
    # Row 2-3: 16 guaranteed structural/functional outpost, scaffold, quicksand, hazard, & crystal tiles
    raw = Image.open(src_tiles_path).convert("RGBA")
    biome1_palette = [
        (27, 17, 36),    # Outline
        (59, 45, 56),    # Charred Ash Dark
        (89, 70, 78),    # Charred Ash Mid
        (130, 108, 112), # Stone Warm
        (110, 35, 38),   # Brick Shadow
        (168, 55, 50),   # Terracotta Red
        (214, 87, 59),   # Ember Orange-Red
        (242, 136, 75),  # Warm Highlight
        (138, 86, 51),   # Sand Shadow
        (184, 122, 70),  # Sand Ochre
        (223, 163, 91),  # Sand Gold
        (245, 207, 135), # Sand Sunlit
    ]

    cols, rows = 8, 4
    tile_size = 16
    sheet = Image.new("RGBA", (cols * tile_size, rows * tile_size), (0, 0, 0, 0))

    sampled_tiles = _extract_distinct_surt_desert_tiles(raw, biome1_palette, count=16)
    for idx, tile in enumerate(sampled_tiles[:16]):
        sheet.paste(tile, ((idx % cols) * tile_size, (idx // cols) * tile_size))

    def make_tile(fn) -> Image.Image:
        t = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(t)
        fn(d, t)
        return remap_to_palette(t, palette)

    def tile_surface_sandbrick(d, _):
        d.rectangle([0, 0, 15, 15], fill=(168, 55, 50, 255))
        d.rectangle([0, 0, 15, 3], fill=(223, 163, 91, 255))
        d.rectangle([0, 0, 15, 0], fill=(245, 207, 135, 255))
        d.rectangle([0, 4, 15, 4], fill=(110, 35, 38, 255))
        for bx in (0, 8):
            d.line([bx, 5, bx, 10], fill=(110, 35, 38, 255))
        d.line([0, 10, 15, 10], fill=(110, 35, 38, 255))
        for bx in (4, 12):
            d.line([bx, 11, bx, 15], fill=(110, 35, 38, 255))

    def tile_deep_brick(d, _):
        d.rectangle([0, 0, 15, 15], fill=(110, 35, 38, 255))
        d.rectangle([1, 1, 6, 6], fill=(168, 55, 50, 255))
        d.rectangle([8, 1, 14, 6], fill=(89, 70, 78, 255))
        d.rectangle([0, 8, 3, 14], fill=(89, 70, 78, 255))
        d.rectangle([5, 8, 12, 14], fill=(168, 55, 50, 255))
        d.rectangle([14, 8, 15, 14], fill=(59, 45, 56, 255))

    def tile_cracked_ruin(d, _):
        tile_deep_brick(d, None)
        d.line([3, 2, 7, 7], fill=(27, 17, 36, 255))
        d.line([7, 7, 11, 13], fill=(27, 17, 36, 255))
        d.line([7, 7, 12, 6], fill=(59, 45, 56, 255))

    def tile_outpost_pillar(d, _):
        d.rectangle([2, 0, 13, 15], fill=(89, 70, 78, 255))
        d.rectangle([2, 0, 3, 15], fill=(27, 17, 36, 255))
        d.rectangle([12, 0, 13, 15], fill=(27, 17, 36, 255))
        d.rectangle([5, 0, 6, 15], fill=(130, 108, 112, 255))
        d.rectangle([9, 0, 10, 15], fill=(59, 45, 56, 255))

    def tile_platform_left(d, _):
        d.rectangle([2, 0, 15, 5], fill=(89, 70, 78, 255))
        d.rectangle([2, 0, 15, 1], fill=(214, 87, 59, 255))
        d.rectangle([1, 0, 1, 6], fill=(27, 17, 36, 255))
        d.rectangle([2, 5, 15, 6], fill=(27, 17, 36, 255))
        d.rectangle([4, 6, 6, 11], fill=(59, 45, 56, 255))

    def tile_platform_mid(d, _):
        d.rectangle([0, 0, 15, 5], fill=(89, 70, 78, 255))
        d.rectangle([0, 0, 15, 1], fill=(214, 87, 59, 255))
        d.rectangle([0, 5, 15, 6], fill=(27, 17, 36, 255))
        d.rectangle([2, 2, 4, 4], fill=(59, 45, 56, 255))
        d.rectangle([10, 2, 13, 4], fill=(59, 45, 56, 255))

    def tile_platform_right(d, _):
        d.rectangle([0, 0, 13, 5], fill=(89, 70, 78, 255))
        d.rectangle([0, 0, 13, 1], fill=(214, 87, 59, 255))
        d.rectangle([14, 0, 14, 6], fill=(27, 17, 36, 255))
        d.rectangle([0, 5, 13, 6], fill=(27, 17, 36, 255))
        d.rectangle([9, 6, 11, 11], fill=(59, 45, 56, 255))

    def tile_ember_rock(d, _):
        d.rectangle([0, 0, 15, 15], fill=(59, 45, 56, 255))
        d.rectangle([2, 2, 6, 7], fill=(168, 55, 50, 255))
        d.rectangle([9, 4, 14, 10], fill=(110, 35, 38, 255))
        d.rectangle([3, 10, 8, 14], fill=(214, 87, 59, 255))
        d.point((5, 12), fill=(242, 136, 75, 255))

    def tile_sand_corner_l(d, _):
        tile_surface_sandbrick(d, None)
        d.rectangle([0, 0, 1, 15], fill=(138, 86, 51, 255))
        d.line([0, 0, 0, 15], fill=(27, 17, 36, 255))

    def tile_sand_corner_r(d, _):
        tile_surface_sandbrick(d, None)
        d.rectangle([14, 0, 15, 15], fill=(138, 86, 51, 255))
        d.line([15, 0, 15, 15], fill=(27, 17, 36, 255))

    def tile_quicksand_top(d, _):
        d.rectangle([0, 2, 15, 15], fill=(184, 122, 70, 255))
        d.rectangle([0, 2, 15, 5], fill=(223, 163, 91, 255))
        for x in (1, 5, 9, 13):
            d.line([x, 1, x + 1, 1], fill=(245, 207, 135, 255))
        for x in (2, 7, 12):
            d.line([x, 9, x + 2, 9], fill=(138, 86, 51, 255))

    def tile_quicksand_deep(d, _):
        d.rectangle([0, 0, 15, 15], fill=(138, 86, 51, 255))
        for y in (3, 8, 13):
            d.line([1, y, 5, y], fill=(184, 122, 70, 255))
            d.line([9, y + 1, 14, y + 1], fill=(184, 122, 70, 255))

    def tile_outpost_spikes(d, _):
        d.rectangle([0, 13, 15, 15], fill=(59, 45, 56, 255))
        for sx in (1, 6, 11):
            d.polygon([(sx, 13), (sx + 2, 4), (sx + 4, 13)], fill=(130, 108, 112, 255))
            d.line([sx + 2, 5, sx + 2, 12], fill=(250, 240, 220, 255))
            d.point((sx + 2, 4), fill=(230, 72, 107, 255))

    def tile_burnt_alcove(d, _):
        d.rectangle([0, 0, 15, 15], fill=(45, 27, 59, 255))
        d.rectangle([0, 0, 15, 2], fill=(89, 70, 78, 255))
        d.rectangle([0, 0, 1, 15], fill=(59, 45, 56, 255))
        d.rectangle([14, 0, 15, 15], fill=(59, 45, 56, 255))

    def tile_sand_flagstone(d, _):
        d.rectangle([0, 0, 15, 15], fill=(184, 122, 70, 255))
        d.rectangle([0, 0, 15, 2], fill=(245, 207, 135, 255))
        d.rectangle([0, 3, 15, 4], fill=(138, 86, 51, 255))
        d.line([7, 5, 7, 15], fill=(138, 86, 51, 255))

    def tile_crystal_ore(d, _):
        tile_deep_brick(d, None)
        d.polygon([(5, 12), (8, 3), (11, 12)], fill=(41, 242, 184, 255))
        d.line([8, 4, 8, 11], fill=(184, 255, 235, 255))
        d.point((4, 10), fill=(22, 158, 142, 255))
        d.point((12, 9), fill=(22, 158, 142, 255))

    custom_tiles = [
        tile_surface_sandbrick,
        tile_deep_brick,
        tile_cracked_ruin,
        tile_outpost_pillar,
        tile_platform_left,
        tile_platform_mid,
        tile_platform_right,
        tile_ember_rock,
        tile_sand_corner_l,
        tile_sand_corner_r,
        tile_quicksand_top,
        tile_quicksand_deep,
        tile_outpost_spikes,
        tile_burnt_alcove,
        tile_sand_flagstone,
        tile_crystal_ore,
    ]
    for idx, fn in enumerate(custom_tiles):
        t = make_tile(fn)
        sheet.paste(t, ((idx % cols) * tile_size, (2 + idx // cols) * tile_size))

    out_tiles_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_tiles_path)
    return {
        "file": str(out_tiles_path),
        "tileSize": [16, 16],
        "columns": cols,
        "rows": rows,
        "sourceSurtTilesSampled": min(16, len(sampled_tiles)),
        "customOutpostTilesAdded": len(custom_tiles),
    }


def draw_ira_chibi_frame(pose: str, frame_idx: int, palette: list[tuple[int, int, int]]) -> Image.Image:
    # Build crisp 32x32 chibi Ira (~2.5 heads tall: ~10px head + ~12px torso/legs = ~22px inside 32x32)
    # Kept inside [1..30] before 1px outline so outline #1B1124 never clips on frame borders.
    c = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)

    bob = 0
    leg_l_dx, leg_r_dx = 0, 0
    leg_l_dy, leg_r_dy = 0, 0
    scarf_dx = -1

    if pose == "idle":
        bob = 1 if frame_idx in (1, 2) else 0
        scarf_dx = -2 if frame_idx % 2 == 1 else -1
    elif pose == "run":
        cycle = [(-3, 2, -1, 0), (-1, 1, 0, -1), (2, -2, 0, 0), (3, -2, -1, 0), (1, -1, 0, -1), (-2, 2, 0, 0)]
        leg_l_dx, leg_r_dx, leg_l_dy, leg_r_dy = cycle[frame_idx % len(cycle)]
        bob = -1 if frame_idx in (1, 4) else 0
        scarf_dx = -3 - (frame_idx % 2)
    elif pose == "jump":
        bob = -3 - (frame_idx % 2)
        leg_l_dx, leg_r_dx = -1, 2 - (frame_idx % 2)
        leg_l_dy, leg_r_dy = -2, -1
        scarf_dx = -2 - (frame_idx % 2)
    elif pose == "fall":
        bob = -1 + (frame_idx % 2)
        leg_l_dx, leg_r_dx = -2, 2
        scarf_dx = -3 + (frame_idx % 2)
    elif pose == "wallslide":
        bob = -1 + (frame_idx % 2)
        leg_l_dx, leg_r_dx = 2, 3
        scarf_dx = -3 - (frame_idx % 2)
    elif pose == "roll":
        cx, cy = 16, 22
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(214, 87, 59, 255))
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(60, 110, 113, 255))
        start_deg = (frame_idx * 72) % 360
        d.arc([cx - 5, cy - 5, cx + 5, cy + 5], start_deg, start_deg + 160, fill=(245, 207, 135, 255))
        return add_unified_outline(remap_to_palette(c, palette))
    elif pose == "hurt":
        bob = -1 if frame_idx == 0 else 0
        leg_l_dx = -3 + frame_idx
        scarf_dx = 2 - frame_idx
    elif pose == "death":
        if frame_idx >= 3:
            dy = 1 if frame_idx == 5 else 0
            d.rectangle([8, 25 + dy, 24, 29 + dy], fill=(168, 55, 50, 255))
            d.rectangle([5, 24 + dy, 12, 29 + dy], fill=(235, 184, 150, 255))
            d.rectangle([14, 24 + dy, 20, 28 + dy], fill=(60, 110, 113, 255))
            if frame_idx == 3:
                d.point((17, 25), fill=(41, 242, 184, 255))
            return add_unified_outline(remap_to_palette(c, palette))
        bob = frame_idx
    elif pose in ("attack1", "attack2", "attack3"):
        bob = 0 if frame_idx == 0 else (-1 if frame_idx in (1, 2) else 1)
        leg_l_dx, leg_r_dx = (-1, 1) if frame_idx == 0 else (-2, 3)
        scarf_dx = 1 if frame_idx == 0 else -3

    base_y = 29 + bob
    hx, hy = 11, base_y - 20

    # Flowing desert scarf
    d.rectangle([hx - 2 + scarf_dx, hy + 8, hx + 2, hy + 12], fill=(60, 110, 113, 255))
    if pose in ("run", "jump", "fall", "wallslide", "attack1", "attack2", "attack3"):
        d.rectangle([max(1, hx - 5 + scarf_dx), hy + 9, max(2, hx - 2 + scarf_dx), hy + 11], fill=(60, 110, 113, 255))

    # Legs & boots
    d.rectangle([11 + leg_l_dx, base_y - 5 + leg_l_dy, 13 + leg_l_dx, base_y + leg_l_dy], fill=(89, 51, 37, 255))
    d.rectangle([16 + leg_r_dx, base_y - 5 + leg_r_dy, 18 + leg_r_dx, base_y + leg_r_dy], fill=(89, 51, 37, 255))

    # Torso tunic
    d.rectangle([11, base_y - 11, 18, base_y - 5], fill=(214, 87, 59, 255))
    d.rectangle([12, base_y - 11, 17, base_y - 9], fill=(60, 110, 113, 255))
    d.rectangle([11, base_y - 7, 18, base_y - 6], fill=(138, 86, 51, 255))
    d.point((15, base_y - 7), fill=(41, 242, 184, 255))

    # Chibi Head + desert hood
    skin = (250, 240, 220, 255) if (pose == "hurt" and frame_idx == 0) else (235, 184, 150, 255)
    d.rectangle([hx, hy, hx + 8, hy + 8], fill=skin)
    d.rectangle([hx, hy + 6, hx + 8, hy + 8], fill=(196, 140, 110, 255))
    d.rectangle([hx - 1, hy - 2, hx + 9, hy + 2], fill=(223, 163, 91, 255))
    d.rectangle([hx - 1, hy - 2, hx + 9, hy - 1], fill=(245, 207, 135, 255))
    d.rectangle([hx - 1, hy, hx + 1, hy + 6], fill=(184, 122, 70, 255))
    eye_color = (230, 72, 107, 255) if pose == "hurt" else (27, 17, 36, 255)
    d.rectangle([hx + 4, hy + 3, hx + 4, hy + 4], fill=eye_color)
    d.rectangle([hx + 7, hy + 3, hx + 7, hy + 4], fill=eye_color)

    # Weapons & distinct tapered slash trails for Attack1-3 & Shoot (Dao Cong / Kiem Luoi Gio / No Cat)
    if pose == "attack1":
        if frame_idx == 0:
            d.line([11, base_y - 12, 6, base_y - 17], fill=(245, 207, 135, 255))
        elif frame_idx == 1:
            d.line([18, base_y - 9, 29, base_y - 9], fill=(250, 240, 220, 255), width=2)
            d.line([16, base_y - 13, 27, base_y - 12], fill=(245, 207, 135, 255))
            d.line([19, base_y - 6, 28, base_y - 8], fill=(255, 255, 255, 255))
            d.point((30, base_y - 9), fill=(255, 255, 255, 255))
        elif frame_idx == 2:
            d.line([18, base_y - 8, 28, base_y - 5], fill=(245, 207, 135, 255))
            d.line([21, base_y - 11, 29, base_y - 7], fill=(250, 240, 220, 255))
        else:
            d.line([18, base_y - 7, 25, base_y - 4], fill=(223, 163, 91, 255))
    elif pose == "attack2":
        if frame_idx == 0:
            d.line([13, base_y - 6, 7, base_y - 3], fill=(242, 136, 75, 255))
        elif frame_idx == 1:
            d.line([17, base_y - 6, 28, base_y - 15], fill=(242, 136, 75, 255), width=2)
            d.line([20, base_y - 4, 29, base_y - 12], fill=(250, 240, 220, 255))
            d.point((29, base_y - 16), fill=(255, 255, 255, 255))
        elif frame_idx == 2:
            d.line([18, base_y - 9, 27, base_y - 17], fill=(250, 240, 220, 255))
            d.line([15, base_y - 12, 23, base_y - 18], fill=(245, 207, 135, 255))
        else:
            d.line([17, base_y - 12, 24, base_y - 16], fill=(245, 207, 135, 255))
    elif pose == "attack3":
        if frame_idx == 0:
            d.line([13, base_y - 14, 8, base_y - 22], fill=(41, 242, 184, 255), width=2)
        elif frame_idx == 1:
            d.polygon([(17, base_y - 15), (30, base_y - 10), (26, base_y - 3), (18, base_y - 7)], fill=(41, 242, 184, 255))
            d.line([18, base_y - 11, 30, base_y - 10], fill=(255, 255, 255, 255), width=2)
            d.line([20, base_y - 14, 29, base_y - 12], fill=(184, 255, 235, 255))
        elif frame_idx == 2:
            d.line([18, base_y - 10, 30, base_y - 6], fill=(41, 242, 184, 255), width=2)
            d.line([21, base_y - 13, 29, base_y - 9], fill=(184, 255, 235, 255))
        else:
            d.line([18, base_y - 8, 27, base_y - 4], fill=(184, 255, 235, 255))
    elif pose == "shoot":
        y_off = -1 if frame_idx == 1 else (1 if frame_idx == 2 else 0)
        d.rectangle([18, base_y - 10 + y_off, 25, base_y - 8 + y_off], fill=(138, 86, 51, 255))
        d.line([22, base_y - 13 + y_off, 22, base_y - 5 + y_off], fill=(223, 163, 91, 255))
        if frame_idx == 0:
            d.line([19, base_y - 9, 24, base_y - 9], fill=(255, 217, 74, 255))
        elif frame_idx == 1:
            d.line([25, base_y - 9 + y_off, 30, base_y - 9 + y_off], fill=(41, 242, 184, 255))

    remapped = remap_to_palette(c, palette)
    return add_unified_outline(remapped)


def generate_ira_sheets(out_dir: Path, palette: list[tuple[int, int, int]]) -> list[dict]:
    specs = [
        ("idle", 4, 6),
        ("run", 6, 12),
        ("jump", 2, 8),
        ("fall", 2, 8),
        ("wallslide", 2, 8),
        ("roll", 5, 16),
        ("attack1", 4, 14),
        ("attack2", 4, 14),
        ("attack3", 4, 14),
        ("shoot", 3, 12),
        ("hurt", 2, 10),
        ("death", 6, 10),
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    metadata = []
    for anim, count, fps in specs:
        sheet = Image.new("RGBA", (count * 32, 32), (0, 0, 0, 0))
        for i in range(count):
            frame = draw_ira_chibi_frame(anim, i, palette)
            sheet.paste(frame, (i * 32, 0))
        out_png = out_dir / f"ira_{anim}.png"
        sheet.save(out_png)
        meta = {"entity": "ira", "animation": anim, "frameSize": [32, 32], "frameCount": count, "fps": fps, "pivot": "bottom_center"}
        (out_dir / f"ira_{anim}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        metadata.append(meta)
    return metadata


def generate_placeholders(out_boss: Path, out_bg: Path, palette: list[tuple[int, int, int]]) -> None:
    # Boss Zaru 96x96 PLACEHOLDER + Cutscene 320x180 PLACEHOLDER (marked explicitly PLACEHOLDER)
    out_boss.mkdir(parents=True, exist_ok=True)
    zaru_sheet = Image.new("RGBA", (96 * 4, 96), (0, 0, 0, 0))
    for i in range(4):
        f = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        d = ImageDraw.Draw(f)
        dy = (i % 2) * 3
        d.ellipse([16, 40 + dy, 80, 92], fill=(168, 55, 50, 255))
        d.ellipse([26, 20 + dy, 70, 60 + dy], fill=(214, 87, 59, 255))
        d.polygon([(34, 48 + dy), (40, 58 + dy), (44, 48 + dy)], fill=(250, 240, 220, 255))
        d.polygon([(52, 48 + dy), (58, 58 + dy), (62, 48 + dy)], fill=(250, 240, 220, 255))
        d.rectangle([34, 30 + dy, 40, 35 + dy], fill=(230, 72, 107, 255))
        d.rectangle([56, 30 + dy, 62, 35 + dy], fill=(230, 72, 107, 255))
        f = add_unified_outline(remap_to_palette(f, palette))
        zaru_sheet.paste(f, (i * 96, 0))
    zaru_sheet.save(out_boss / "zaru_idle_PLACEHOLDER.png")

    out_bg.mkdir(parents=True, exist_ok=True)
    for idx, (sky, dune, accent) in enumerate([
        ((45, 27, 59), (168, 55, 50), (242, 136, 75)),
        ((74, 43, 79), (223, 163, 91), (41, 242, 184)),
    ], start=1):
        slide = Image.new("RGBA", (320, 180), (*sky, 255))
        d = ImageDraw.Draw(slide)
        d.ellipse([230, 24, 272, 66], fill=(*accent, 255))
        d.polygon([(0, 130), (95, 92), (190, 128), (320, 98), (320, 180), (0, 180)], fill=(*dune, 255))
        d.rectangle([140, 56, 158, 125], fill=(59, 45, 56, 255))  # Wind Tower silhouette
        slide = remap_to_palette(slide, palette)
        slide.save(out_bg / f"cutscene_slide{idx}_PLACEHOLDER.png")


def process_cc0_person_base(src_png: Path, out_png: Path, palette: list[tuple[int, int, int]]) -> dict:
    # Convert CC0 16x16 person sprite sheet into 32x32 palette-unified sheet for reference/alt frames
    img = Image.open(src_png).convert("RGBA")
    w, h = img.size
    cols = max(1, w // 16)
    rows = max(1, h // 16)
    out = Image.new("RGBA", (cols * 32, rows * 32), (0, 0, 0, 0))
    count = 0
    for r in range(rows):
        for c in range(cols):
            cell = img.crop((c * 16, r * 16, (c + 1) * 16, (r + 1) * 16))
            if cell.getbbox() is None:
                continue
            remapped = add_unified_outline(remap_to_palette(cell, palette))
            placed = trim_and_place_in_frame(remapped, 32, 32, "bottom_center")
            out.paste(placed, (c * 32, r * 32))
            count += 1
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_png)
    return {"source": str(src_png), "framesProcessed": count, "output": str(out_png)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Sandbound Pixel Art Pipeline (Pillow, Nearest-Neighbor + Palette Remap)")
    parser.add_argument("--palette", required=True, help="Path to .gpl palette")
    parser.add_argument("--palette-png", required=True, help="Output path for palette PNG")
    parser.add_argument("--surt-tiles", help="Optional path to Surt CC0 generic_platformer_tiles_0.png")
    parser.add_argument("--person-png", help="Optional path to CC0 person_sprite_sheet.png")
    parser.add_argument("--assets-art", required=True, help="Output Assets/Art root directory")
    args = parser.parse_args()

    palette = load_gpl_palette(Path(args.palette))
    export_palette_png(palette, Path(args.palette_png))

    art_root = Path(args.assets_art)
    report: dict = {"paletteColors": len(palette)}

    if args.surt_tiles and Path(args.surt_tiles).exists():
        report["biome1Tileset"] = build_desert_outpost_tileset(
            Path(args.surt_tiles),
            art_root / "Tiles" / "biome1_outpost_16x16.png",
            palette,
        )

    # CC0 person sheet (`pboop`) is a labeled showcase with green/white borders; skip direct slicing to avoid junk artifacts.
    if args.person_png:
        report["cc0BaseRef"] = {"source": args.person_png, "status": "SKIPPED_LABELED_PREVIEW_SHEET"}

    report["iraSheets"] = generate_ira_sheets(art_root / "Characters", palette)
    generate_placeholders(art_root / "Bosses", art_root / "Backgrounds", palette)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
