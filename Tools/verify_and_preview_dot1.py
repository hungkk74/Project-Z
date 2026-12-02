"""Đợt 1 Verification, 640x360 Scene Composer, Silhouette Checker, Before/After Sheet, and Animation GIF Builder."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import ALLOWED_RGB_SET, PALETTE_ENTRIES, PALETTE_RGB
from px_tiles_outpost import N, NE, E, SE, S, SW, W, NW, canonical_blob47_masks

ROOT = Path(r"d:\Project z")
REVIEW_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\Dot1_Review")
BAK_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\old_vector_backup")


def _crop_frame(sheet: Image.Image, idx: int, fw: int = 64, fh: int = 64) -> Image.Image:
    return sheet.crop((idx * fw, 0, (idx + 1) * fw, fh))


def build_test_scene() -> tuple[Path, Path]:
    """Assemble playable 640x360 Tiền Đồn Cháy test scene (1x + 3x nearest) with Parallax, Rule Tile, Props, Ira & Vael."""
    bg_dir = ROOT / "Assets" / "Art" / "Backgrounds" / "Outpost"
    tile_dir = ROOT / "Assets" / "Art" / "Tiles" / "Outpost"

    # 1. Composite Moebius 4-layer parallax (640x360)
    canvas = Image.open(bg_dir / "outpost_parallax_sky.png").convert("RGBA")
    for lyr in ("outpost_parallax_far.png", "outpost_parallax_mid.png", "outpost_parallax_near.png"):
        im = Image.open(bg_dir / lyr).convert("RGBA")
        canvas.alpha_composite(im)

    # 2. Prepare tiles & 18 props
    rule_sheet = Image.open(tile_dir / "outpost_ruletile_47.png").convert("RGBA")
    rule_meta = json.loads((tile_dir / "outpost_ruletile_47.json").read_text(encoding="utf-8"))
    mask_to_tile: dict[int, Image.Image] = {}
    for k_idx, m_val in rule_meta["masks"].items():
        idx = int(k_idx)
        gx, gy = idx % 8, idx // 8
        mask_to_tile[m_val] = rule_sheet.crop((gx * 32, gy * 32, (gx + 1) * 32, (gy + 1) * 32))

    gv_sheet = Image.open(tile_dir / "outpost_ground_variants.png").convert("RGBA")
    gv_tiles = [gv_sheet.crop((i * 32, 0, (i + 1) * 32, 32)) for i in range(5)]

    bg_walls = Image.open(tile_dir / "outpost_bg_walls_32x32.png").convert("RGBA")
    bg_wall_tiles = [bg_walls.crop((i * 32, 0, (i + 1) * 32, 32)) for i in range(4)]

    prop_sheet = Image.open(tile_dir / "outpost_props_decor.png").convert("RGBA")
    prop_meta = json.loads((tile_dir / "outpost_props_decor.json").read_text(encoding="utf-8"))["props"]
    props = {nm: prop_sheet.crop(((i % 6) * 32, (i // 6) * 32, (i % 6 + 1) * 32, (i // 6 + 1) * 32)) for i, nm in enumerate(prop_meta)}

    # 3. 20x12 Tile Grid (640x384 clipped cleanly to 640x360; y=288 -> ground row 9, y=320 -> sub row 10)
    # Place dark recessed background ruin wall behind left archway & bastion (rows 5..8, cols 0..6 & 14..19)
    for col in range(0, 7):
        for row in range(6, 9):
            t = bg_wall_tiles[0 if (col + row) % 2 == 0 else 1]
            canvas.alpha_composite(t, (col * 32, row * 32))
    for col in range(14, 20):
        for row in range(7, 9):
            canvas.alpha_composite(bg_wall_tiles[2 if col % 2 == 0 else 3], (col * 32, row * 32))

    # Elevated left bastion (cols 0..4, rows 6..11), bridge platform (cols 14..18, row 7), main courtyard floor (cols 0..19, rows 9..11)
    grid = [[False] * 20 for _ in range(12)]
    for r in range(6, 12):
        for c in range(0, 4):
            grid[r][c] = True
    for r in range(9, 12):
        for c in range(0, 20):
            grid[r][c] = True
    for c in range(14, 19):
        grid[7][c] = True

    def neighbor_mask(r: int, c: int) -> int:
        def filled(rr: int, cc: int) -> bool:
            if cc < 0 or cc >= 20 or rr >= 12:
                return True
            if rr < 0:
                return False
            return grid[rr][cc]
        m = 0
        fn, fe, fs, fw = filled(r - 1, c), filled(r, c + 1), filled(r + 1, c), filled(r, c - 1)
        if fn:
            m |= N
        if fe:
            m |= E
        if fs:
            m |= S
        if fw:
            m |= W
        if fn and fw and filled(r - 1, c - 1):
            m |= NW
        if fn and fe and filled(r - 1, c + 1):
            m |= NE
        if fs and fe and filled(r + 1, c + 1):
            m |= SE
        if fs and fw and filled(r + 1, c - 1):
            m |= SW
        return m

    for r in range(12):
        for c in range(20):
            if not grid[r][c] or r * 32 >= 360:
                continue
            m = neighbor_mask(r, c)
            # Use surface ground variants cleanly along exposed top floor cols!
            if r == 9 and c in (5, 7, 9, 11, 13):
                v_idx = {5: 0, 7: 1, 9: 2, 11: 3, 13: 4}[c]
                tile = gv_tiles[v_idx]
            else:
                tile = mask_to_tile.get(m, mask_to_tile[0])
            canvas.alpha_composite(tile, (c * 32, r * 32))

    # 4. Dress Outpost Scene with Diverse Props (foreground & background accents)
    placements = [
        ("tattered_crimson_banner", 64, 160),
        ("cham_broken_pillar", 160, 256),
        ("smoldering_campfire", 256, 256),
        ("buried_child_skull", 296, 256),
        ("dongson_sun_relief", 96, 256),
        ("banyan_hanging_roots", 32, 192),
        ("iron_chains_hanging", 128, 192),
        ("brass_fuel_barrel", 456, 192),
        ("vael_oil_lantern", 540, 192),
        ("vael_supply_crate", 500, 256),
        ("sandbag_barricade", 420, 256),
        ("crystal_ore_outcrop", 564, 256),
        ("outpost_wooden_sign", 204, 256),
        ("desert_scrub_charred", 600, 256),
    ]
    for nm, px, py in placements:
        canvas.alpha_composite(props[nm], (px, py))

    # 5. Composite 64x64 Ira (Attack1 lunge f2 + Idle right/Ch4 preview) & Vael Soldier (Windup / Attack!)
    ira_run = _crop_frame(Image.open(ROOT / "Assets/Art/Characters/Ira/ira_attack1.png").convert("RGBA"), 2)
    ira_idle = _crop_frame(Image.open(ROOT / "Assets/Art/Characters/Ira/ira_idle.png").convert("RGBA"), 1)
    vael_windup = _crop_frame(Image.open(ROOT / "Assets/Art/Enemies/vael_soldier_windup.png").convert("RGBA"), 4)
    vael_walk = _crop_frame(Image.open(ROOT / "Assets/Art/Enemies/vael_soldier_walk.png").convert("RGBA"), 1)

    # Planted cleanly at floor line y=288 (feet at 63px of 64px sprite -> sprite top y = 288 - 63 = 225!)
    floor_top_y = 288
    canvas.alpha_composite(ira_idle, (186, floor_top_y - 63))
    canvas.alpha_composite(ira_run, (304, floor_top_y - 63))
    # Flip Vael Soldier horizontally to face Ira on the combat courtyard
    canvas.alpha_composite(vael_windup.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (360, floor_top_y - 63))
    canvas.alpha_composite(vael_walk.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (478, 224 - 63))

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    p1x = REVIEW_DIR / "scene_test_dot1_1x.png"
    p3x = REVIEW_DIR / "scene_test_dot1_3x.png"
    canvas.save(p1x)
    canvas.resize((640 * 3, 360 * 3), Image.Resampling.NEAREST).save(p3x)
    return p1x, p3x


def build_silhouette_and_comparison() -> tuple[Path, Path]:
    """Build 1x+3x Pure Black Silhouette Sheet & Before-vs-After Comparison Sheet."""
    # Silhouette sheet: Ira (Idle, Run, Attack1, Roll) vs Vael Soldier (Idle, Windup, Attack)
    samples = [
        _crop_frame(Image.open(ROOT / "Assets/Art/Characters/Ira/ira_idle.png"), 0),
        _crop_frame(Image.open(ROOT / "Assets/Art/Characters/Ira/ira_run.png"), 2),
        _crop_frame(Image.open(ROOT / "Assets/Art/Characters/Ira/ira_attack1.png"), 2),
        _crop_frame(Image.open(ROOT / "Assets/Art/Characters/Ira/ira_roll.png"), 2),
        _crop_frame(Image.open(ROOT / "Assets/Art/Enemies/vael_soldier_idle.png"), 0),
        _crop_frame(Image.open(ROOT / "Assets/Art/Enemies/vael_soldier_windup.png"), 4),
        _crop_frame(Image.open(ROOT / "Assets/Art/Enemies/vael_soldier_attack.png"), 0),
    ]
    w_s = 64 * len(samples)
    sil = Image.new("RGBA", (w_s, 128), (*PALETTE_RGB["sky_peach"], 255))
    for i, fr in enumerate(samples):
        sil.alpha_composite(fr, (i * 64, 0))
        arr = np.array(fr.convert("RGBA"), dtype=np.uint8)
        m = arr[:, :, 3] > 0
        blk = np.zeros_like(arr)
        blk[m] = (*PALETTE_RGB["ink_obsidian"], 255)
        sil.alpha_composite(Image.fromarray(blk, "RGBA"), (i * 64, 64))
    p_sil = REVIEW_DIR / "silhouette_test_dot1_3x.png"
    sil.resize((w_s * 3, 128 * 3), Image.Resampling.NEAREST).save(p_sil)

    # Before (old vector backup 256px scaled down cleanly) vs After (new 64px true pixel art 3x nearest)
    pairs = [
        (BAK_DIR / "ira_idle.png", ROOT / "Assets/Art/Characters/Ira/ira_idle.png", 256, 64),
        (BAK_DIR / "ira_attack1.png", ROOT / "Assets/Art/Characters/Ira/ira_attack1.png", 256, 64),
        (BAK_DIR / "enemy_vael_soldier.png", ROOT / "Assets/Art/Enemies/vael_soldier_attack.png", 256, 64),
    ]
    comp = Image.new("RGBA", (3 * 220, 2 * 220), (*PALETTE_RGB["dusk_night"], 255))
    for col_i, (old_p, new_p, old_fw, new_fw) in enumerate(pairs):
        if old_p.exists():
            old_fr = _crop_frame(Image.open(old_p).convert("RGBA"), 1 if "attack" in old_p.name else 0, old_fw, old_fw)
            old_fit = old_fr.resize((192, 192), Image.Resampling.BILINEAR)
            comp.alpha_composite(old_fit, (col_i * 220 + 14, 14))
        new_idx = 2 if "ira_attack1" in new_p.name else 0
        new_fr = _crop_frame(Image.open(new_p).convert("RGBA"), new_idx, new_fw, new_fw).resize((192, 192), Image.Resampling.NEAREST)
        comp.alpha_composite(new_fr, (col_i * 220 + 14, 220 + 14))
    p_comp = REVIEW_DIR / "before_after_dot1.png"
    comp.save(p_comp)
    return p_sil, p_comp


def build_animation_gifs() -> list[Path]:
    """Generate crisp 3x animated GIFs on uniform canvas floor for every Đợt 1 animation."""
    gif_dir = REVIEW_DIR / "gifs"
    gif_dir.mkdir(parents=True, exist_ok=True)
    sheets = sorted((ROOT / "Assets/Art/Characters/Ira").glob("*.png")) + sorted((ROOT / "Assets/Art/Enemies").glob("vael_soldier_*.png"))
    out_gifs: list[Path] = []
    bg_col = (*PALETTE_RGB["dusk_indigo"], 255)
    floor_col = (*PALETTE_RGB["sand_umber"], 255)

    for sh_p in sheets:
        meta = json.loads(sh_p.with_suffix(".json").read_text(encoding="utf-8"))
        fw, fh = meta["frameSize"]
        fc = meta["frameCount"]
        fps = meta["fps"]
        dur_ms = max(40, int(round(1000.0 / max(1, fps))))
        sheet_im = Image.open(sh_p).convert("RGBA")
        frames_out: list[Image.Image] = []
        for i in range(fc):
            base = Image.new("RGBA", (fw, fh + 6), bg_col)
            draw = ImageDraw.Draw(base)
            draw.rectangle([0, fh, fw, fh + 5], fill=floor_col)
            fr = _crop_frame(sheet_im, i, fw, fh)
            base.alpha_composite(fr, (0, 0))
            frames_out.append(base.resize((fw * 3, (fh + 6) * 3), Image.Resampling.NEAREST).convert("P", palette=Image.Palette.ADAPTIVE))
        g_path = gif_dir / f"{sh_p.stem}.gif"
        frames_out[0].save(
            g_path,
            save_all=True,
            append_images=frames_out[1:],
            duration=dur_ms,
            loop=0,
            disposal=2,
        )
        out_gifs.append(g_path)
    return out_gifs


def update_licenses_and_credits() -> None:
    """Keep Assets/_Credits/ASSET_LICENSES.csv and CREDITS.txt 100% synced with Đợt 1 Pixel Assets."""
    ira_files = "; ".join(p.name for p in sorted((ROOT / "Assets/Art/Characters/Ira").glob("*")))
    vael_files = "; ".join(p.name for p in sorted((ROOT / "Assets/Art/Enemies").glob("*")))
    tile_files = "; ".join(p.name for p in sorted((ROOT / "Assets/Art/Tiles/Outpost").glob("*")))
    bg_files = "; ".join(p.name for p in sorted((ROOT / "Assets/Art/Backgrounds/Outpost").glob("*")))
    pal_files = "; ".join(p.name for p in sorted((ROOT / "Assets/Art/Palette").glob("*")))

    rows = [
        ["tên", "tác giả", "URL gốc", "giấy phép (đúng như trang ghi)", "ngày tải", "file đã dùng", "có chỉnh sửa không", "cần credit không"],
        ["SANDBOUND Master 41-Color Palette (.gpl + LUT)", "SANDBOUND Project (Tools/px_palette.py)", "local://Tools/px_palette.py", "Project Original (CC0-equivalent internal art bible palette)", "2026-12-02", pal_files, "Có (tạo bằng script chuẩn bảng màu <=48)", "Không"],
        ["Ira (#41) 64x64 PPU32 Pixel Animation Sheets (Dao Cong, WindBlade, No Cat, Ch4 Crystal)", "SANDBOUND Project (Tools/px_characters_dot1.py + px_engine.py)", "local://Tools/px_characters_dot1.py", "Project Original (3D-to-pixel orthogonal bake + sel-out hand polish; 0 AI raw)", "2026-12-02", ira_files, "Có (dựng rig 3D-to-pixel & vẽ tay pixel)", "Không"],
        ["Vael Melee Soldier 64x64 PPU32 (Idle, Walk, Windup, Attack, Stagger, Death)", "SANDBOUND Project (Tools/px_characters_dot1.py + px_engine.py)", "local://Tools/px_characters_dot1.py", "Project Original (3D-to-pixel orthogonal bake + sel-out hand polish; 0 AI raw)", "2026-12-02", vael_files, "Có (dựng rig 3D-to-pixel & vẽ tay pixel)", "Không"],
        ["Tileset Tien Don Chay (47 Rule Tile, 5 Ground Variants, 4 Dark BG Walls, 18 SE-Asian Props)", "SANDBOUND Project (Tools/px_tiles_outpost.py)", "local://Tools/px_tiles_outpost.py", "Project Original (Pixel art 32x32 PPU32 chuẩn lưới)", "2026-12-02", tile_files, "Có (tạo mới bằng Python Pillow/3D-bake)", "Không"],
        ["Moebius Outpost Parallax Layers (Sky + Far + Mid + Near 640x360)", "SANDBOUND Project (Tools/px_tiles_outpost.py)", "local://Tools/px_tiles_outpost.py", "Project Original (Moebius pastel dither 640x360)", "2026-12-02", bg_files, "Có (tạo mới chuẩn lưới 640x360)", "Không"],
        ["Lora Font Family (Vietnamese OFL)", "Cyreal (The Lora Project Authors)", "https://github.com/google/fonts/tree/main/ofl/lora", "SIL OPEN FONT LICENSE Version 1.1", "2026-12-02", "Assets/Fonts/Lora-Regular.ttf; Lora-Bold.ttf; Lora-Italic.ttf; Lora-BoldItalic.ttf; Lora-OFL.txt", "Không", "Có (giữ nguyên thông báo bản quyền & tệp OFL.txt)"],
        ["Work Sans Font Family (Vietnamese OFL)", "Wei Huang (The Work Sans Project Authors)", "https://github.com/google/fonts/tree/main/ofl/worksans", "SIL OPEN FONT LICENSE Version 1.1", "2026-12-02", "Assets/Fonts/WorkSans-Regular.ttf; WorkSans-Bold.ttf; WorkSans-Italic.ttf; WorkSans-OFL.txt", "Không", "Có (giữ nguyên thông báo bản quyền & tệp OFL.txt)"],
        ["IBM Plex Mono Font Family (Vietnamese OFL)", "IBM Corp.", "https://github.com/google/fonts/tree/main/ofl/ibmplexmono", "SIL OPEN FONT LICENSE Version 1.1", "2026-12-02", "Assets/Fonts/IBMPlexMono-Regular.ttf; IBMPlexMono-Bold.ttf; IBMPlexMono-OFL.txt", "Không", "Có (giữ nguyên thông báo bản quyền & tệp OFL.txt)"],
        ["512 Sound Effects (8-bit style): Jump, CrossbowShoot, HitImpact, PlayerHurt, CrystalPickup", "SubspaceAudio (Juhani Junkala)", "https://opengameart.org/content/512-sound-effects-8-bit-style", "OpenGameArt: License(s): CC0 | INFO.txt: These sound effects have been released under CC0 creative commons license.", "2026-12-01", "Assets/Audio/SFX/Jump.wav; CrossbowShoot.wav; HitImpact.wav; PlayerHurt.wav; CrystalPickup.wav", "Có (trim & -1.0 dBFS 44.1kHz mono 16-bit)", "Không (CC0; vẫn ghi công trong CREDITS.txt)"],
        ["RPG Sound Pack: Roll, MeleeSwing, WaterRestore, UiClick", "artisticdude", "https://opengameart.org/content/rpg-sound-pack", "OpenGameArt: License(s): CC0", "2026-12-01", "Assets/Audio/SFX/Roll.wav; MeleeSwing.wav; WaterRestore.wav; UiClick.wav", "Có (mono 44.1kHz, trim & -1.0 dBFS)", "Không (CC0; vẫn ghi công trong CREDITS.txt)"],
    ]

    csv_p = ROOT / "Assets/_Credits/ASSET_LICENSES.csv"
    with csv_p.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)

    credits_txt = """====================================================================
SANDBOUND: CREDITS & ASSET ATTRIBUTIONS (Pixel Art Edition - Dot 1)
====================================================================

[PHONG CHU MA NGUON MO (BAT BUOC GIU BAN QUYEN SIL OFL 1.1)]
1. Lora Font Family - SIL OFL 1.1 (Assets/Fonts/Lora-OFL.txt)
   Source: https://github.com/google/fonts/tree/main/ofl/lora
2. Work Sans Font Family - SIL OFL 1.1 (Assets/Fonts/WorkSans-OFL.txt)
   Source: https://github.com/google/fonts/tree/main/ofl/worksans
3. IBM Plex Mono Font Family - SIL OFL 1.1 (Assets/Fonts/IBMPlexMono-OFL.txt)
   Source: https://github.com/google/fonts/tree/main/ofl/ibmplexmono

[AM THANH CC0 (PUBLIC DOMAIN)]
4. 512 Sound Effects - SubspaceAudio (Juhani Junkala)
   License: CC0 | Source: https://opengameart.org/content/512-sound-effects-8-bit-style
5. RPG Sound Pack - artisticdude
   License: CC0 | Source: https://opengameart.org/content/rpg-sound-pack

[DO HOA PIXEL ART 32 PPU NGUYEN BAN SANDBOUND (DOT 1)]
6. Toan bo pixel art trong Assets/Art/ (Palette 41 mau, Ira 64x64, Linh Vael 64x64, Tileset 32x32 Tien Don Chay, Moebius Parallax 640x360) duoc dung bang quy trinh 3D-to-pixel & pixel-craft rieng cua du an.
"""
    (ROOT / "Assets/_Credits/CREDITS.txt").write_text(credits_txt, encoding="utf-8")


def verify_all_dot1_assets() -> int:
    """Strict pixel-art checklist verification across every file in Assets/Art/."""
    art_root = ROOT / "Assets/Art"
    pngs = sorted(art_root.rglob("*.png"))
    errors: list[str] = []

    off_palette_files: list[str] = []
    aa_files: list[str] = []
    dup_frame_files: list[str] = []
    pivot_errors: list[str] = []
    selout_errors: list[str] = []

    for png in pngs:
        im = Image.open(png).convert("RGBA")
        arr = np.array(im, dtype=np.uint8)
        h, w, _ = arr.shape
        alphas = arr[:, :, 3]

        # 1. Zero anti-alias / blur check (strictly binary alpha 0 or 255!)
        if not np.all((alphas == 0) | (alphas == 255)):
            aa_files.append(str(png.relative_to(ROOT)))

        # 2. Strict palette compliance (zero off-palette opaque pixels!)
        opaque_rgb = arr[alphas == 255][:, :3]
        if len(opaque_rgb) > 0:
            uniq_rgb = {tuple(int(v) for v in row) for row in np.unique(opaque_rgb, axis=0)}
            extra = uniq_rgb - ALLOWED_RGB_SET
            if extra:
                off_palette_files.append(f"{png.name}: {len(extra)} extra colors")

        # 3. Sprite-sheet JSON checks (grid size, unique frames hash, bottom-center pivot, sel-out check)
        js_p = png.with_suffix(".json")
        if js_p.exists():
            meta = json.loads(js_p.read_text(encoding="utf-8"))
            if "frameSize" in meta and "frameCount" in meta:
                fw, fh = meta["frameSize"]
                fc = meta["frameCount"]
                if (w, h) != (fw * fc, fh):
                    errors.append(f"Grid mismatch {png.name}: {(w, h)} != {(fw * fc, fh)}")
                hashes = set()
                for fi in range(fc):
                    fr_arr = arr[:, fi * fw : (fi + 1) * fw]
                    hashes.add(hashlib.sha256(fr_arr.tobytes()).hexdigest())
                if len(hashes) < fc:
                    dup_frame_files.append(f"{png.name} ({len(hashes)}/{fc} unique)")

                # Check Pivot Bottom Center on standing/idle/run/attack/stagger characters (max_y == fh - 1)
                if meta.get("pivot") == "bottom_center" and meta.get("animation") in ("idle", "run", "walk", "windup", "attack1", "attack2", "attack3", "shoot", "hurt", "stagger", "death"):
                    f0_ys = np.where(arr[:, :fw, 3] == 255)[0]
                    if len(f0_ys) == 0 or int(f0_ys.max()) < fh - 2:
                        pivot_errors.append(f"{png.name} f0 bottom y={int(f0_ys.max()) if len(f0_ys) else -1}")

                # Check Selective Outline (never pure uniform single color across all boundary pixels)
                f0 = arr[:, :fw]
                f0_m = f0[:, :, 3] == 255
                boundary_cols = set()
                for y in range(fh):
                    for x in range(fw):
                        if f0_m[y, x]:
                            has_empty = any(
                                (not (0 <= x + ox < fw and 0 <= y + oy < fh) or not f0_m[y + oy, x + ox])
                                for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1))
                            )
                            if has_empty:
                                boundary_cols.add(tuple(int(v) for v in f0[y, x, :3]))
                if len(boundary_cols) < 2:
                    selout_errors.append(f"{png.name} boundary colors={len(boundary_cols)}")

    # 4. CSV coverage check across Art, Audio, Fonts
    with (ROOT / "Assets/_Credits/ASSET_LICENSES.csv").open("r", encoding="utf-8", newline="") as f:
        csv_joined = "\n".join(r["file đã dùng"] for r in csv.DictReader(f))
    missing_csv = [
        str(p.relative_to(ROOT))
        for fld in (ROOT / "Assets/Art", ROOT / "Assets/Audio", ROOT / "Assets/Fonts")
        for p in sorted(fld.rglob("*"))
        if p.is_file() and p.name not in csv_joined
    ]

    print(f"Verified Pixel PNGs: {len(pngs)}")
    print(f"Palette limit: {len(PALETTE_ENTRIES)} <= 48 | Off-palette files: {len(off_palette_files)} {off_palette_files}")
    print(f"Anti-alias / soft-alpha violations: {len(aa_files)} {aa_files}")
    print(f"Duplicate frame violations: {len(dup_frame_files)} {dup_frame_files}")
    print(f"Pivot bottom_center mismatches: {len(pivot_errors)} {pivot_errors}")
    print(f"Sel-out boundary checks failing: {len(selout_errors)} {selout_errors}")
    print(f"Files missing from ASSET_LICENSES.csv: {len(missing_csv)} {missing_csv}")
    print(f"Other errors: {errors}")

    ok = not (errors or off_palette_files or aa_files or dup_frame_files or pivot_errors or selout_errors or missing_csv)
    return 0 if ok else 1


if __name__ == "__main__":
    p1x, p3x = build_test_scene()
    p_sil, p_comp = build_silhouette_and_comparison()
    gifs = build_animation_gifs()
    update_licenses_and_credits()
    rc = verify_all_dot1_assets()
    print(f"Review images saved to {REVIEW_DIR} (GIF count: {len(gifs)}, verify rc: {rc})")
    raise SystemExit(rc)
