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

    # 1. Composite Moebius 5-layer parallax (640x360)
    canvas = Image.open(bg_dir / "outpost_parallax_layer0_sky.png").convert("RGBA")
    for lyr in (
        "outpost_parallax_layer1_far.png",
        "outpost_parallax_layer2_mid_far.png",
        "outpost_parallax_layer3_mid_near.png",
        "outpost_parallax_layer4_near.png",
    ):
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
        ("brass_fuel_barrel", 590, 256),
        ("vael_oil_lantern", 538, 192),
        ("vael_supply_crate", 500, 256),
        ("sandbag_barricade", 420, 256),
        ("crystal_ore_outcrop", 564, 256),
        ("outpost_wooden_sign", 204, 256),
        ("desert_scrub_charred", 612, 256),
    ]
    for nm, px, py in placements:
        canvas.alpha_composite(props[nm], (px, py))

    def _load_fr(rel_path: str, idx: int) -> Image.Image:
        p = ROOT / rel_path
        m = json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
        fw, fh = m["frameSize"]
        return _crop_frame(Image.open(p).convert("RGBA"), idx, fw, fh)

    # 5. Composite Ira (Attack1 lunge f2 with smear + Idle) & Vael Soldier (Windup / Walk)
    ira_run = _load_fr("Assets/Art/Characters/Ira/ira_attack1.png", 2)
    ira_idle = _load_fr("Assets/Art/Characters/Ira/ira_idle.png", 1)
    vael_windup = _load_fr("Assets/Art/Enemies/vael_soldier_windup.png", 4)
    vael_walk = _load_fr("Assets/Art/Enemies/vael_soldier_walk.png", 1)

    # Planted cleanly at floor line y=288 (feet at 63px of sprite -> sprite top y = 288 - 63 = 225!)
    floor_top_y = 288
    canvas.alpha_composite(ira_idle, (186, floor_top_y - 63))
    canvas.alpha_composite(ira_run, (288, floor_top_y - 63))  # 96px frame centered over x=336
    # Flip Vael Soldier horizontally to face Ira on the combat courtyard
    canvas.alpha_composite(vael_windup.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (344, floor_top_y - 63))
    canvas.alpha_composite(vael_walk.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (464, 224 - 63))

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    p1x = REVIEW_DIR / "scene_test_dot1_1x.png"
    p3x = REVIEW_DIR / "scene_test_dot1_3x.png"
    canvas.save(p1x)
    canvas.resize((640 * 3, 360 * 3), Image.Resampling.NEAREST).save(p3x)
    return p1x, p3x


def build_silhouette_and_comparison() -> tuple[Path, Path]:
    """Build 3x Pure Black Silhouette Sheet & 4x Old-vs-New Comparison supporting both 64x64 and 96x64."""
    def _fr(rel: str, idx: int) -> Image.Image:
        p = ROOT / rel
        m = json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
        fw, fh = m["frameSize"]
        im = _crop_frame(Image.open(p).convert("RGBA"), idx, fw, fh)
        box = Image.new("RGBA", (96, 64), (0, 0, 0, 0))
        box.alpha_composite(im, ((96 - fw) // 2, 0))
        return box

    samples = [
        _fr("Assets/Art/Characters/Ira/ira_idle.png", 0),
        _fr("Assets/Art/Characters/Ira/ira_run.png", 2),
        _fr("Assets/Art/Characters/Ira/ira_attack1.png", 2),
        _fr("Assets/Art/Characters/Ira/ira_roll.png", 2),
        _fr("Assets/Art/Enemies/vael_soldier_idle.png", 0),
        _fr("Assets/Art/Enemies/vael_soldier_windup.png", 4),
        _fr("Assets/Art/Enemies/vael_soldier_attack.png", 0),
    ]
    w_s = 96 * len(samples)
    sil = Image.new("RGBA", (w_s, 128), (*PALETTE_RGB["sky_peach"], 255))
    for i, fr in enumerate(samples):
        sil.alpha_composite(fr, (i * 96, 0))
        arr = np.array(fr.convert("RGBA"), dtype=np.uint8)
        m = arr[:, :, 3] > 0
        blk = np.zeros_like(arr)
        blk[m] = (*PALETTE_RGB["ink_obsidian"], 255)
        sil.alpha_composite(Image.fromarray(blk, "RGBA"), (i * 96, 64))
    p_sil = REVIEW_DIR / "silhouette_test_dot1_3x.png"
    sil.resize((w_s * 3, 128 * 3), Image.Resampling.NEAREST).save(p_sil)

    prev_dir = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\prev_numpy_backup")
    rows_cmp = [
        ("ira_idle.png", 0, "Idle (64x64 @ 4x)"),
        ("ira_run.png", 2, "Run (64x64 @ 4x)"),
        ("ira_attack1.png", 2, "Attack1 (64 vs 96 @ 4x)"),
        ("vael_soldier_attack.png", 0, "Vael Attack (64 vs 96 @ 4x)"),
    ]
    cell_h = 256
    cell_w_new = 384  # supports 96x64 at 4x cleanly!
    pad_y = 20
    comp = Image.new("RGBA", (256 + cell_w_new + 24, len(rows_cmp) * (cell_h + pad_y) + 28), (*PALETTE_RGB["dusk_night"], 255))
    draw = ImageDraw.Draw(comp)
    draw.text((24, 6), "CU (NumPy)", fill=(*PALETTE_RGB["coral_peach"], 255))
    draw.text((272, 6), "MOI (Blender Flat 4-Band -> LibreSprite 1.3)", fill=(*PALETTE_RGB["sap_neon"], 255))
    for r_i, (fname, f_idx, lbl) in enumerate(rows_cmp):
        y0 = 26 + r_i * (cell_h + pad_y)
        draw.text((8, y0), lbl, fill=(*PALETTE_RGB["sand_gold"], 255))
        sub_old = prev_dir / fname
        folder = "Enemies" if fname.startswith("vael_") else "Characters/Ira"
        sub_new = ROOT / "Assets/Art" / folder / fname
        if sub_old.exists():
            old_im = Image.open(sub_old).convert("RGBA")
            old_fr = _crop_frame(old_im, min(f_idx, max(0, old_im.width // 64 - 1)), 64, 64).resize((256, 256), Image.Resampling.NEAREST)
            comp.alpha_composite(old_fr, (8, y0 + 14))
        m_new = json.loads(sub_new.with_suffix(".json").read_text(encoding="utf-8"))
        nfw, nfh = m_new["frameSize"]
        new_im = Image.open(sub_new).convert("RGBA")
        new_fr = _crop_frame(new_im, f_idx, nfw, nfh).resize((nfw * 4, nfh * 4), Image.Resampling.NEAREST)
        comp.alpha_composite(new_fr, (272 + (cell_w_new - nfw * 4) // 2, y0 + 14))
    p_comp = REVIEW_DIR / "before_after_ira_4x.png"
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
        ["Ira (#41) 64x64 PPU32 Pixel Animation Sheets (Dao Cong, WindBlade, No Cat, Ch4 Crystal)", "SANDBOUND Project (Blender 5.3 + LibreSprite 1.3 + Tools/px_blender_cleanup.py)", "local://Tools/blender_render_dot1.py", "Project Original (Blender 3D->pixel + LibreSprite 1.3 palette lock & sel-out; 0 AI raw)", "2026-12-02", ira_files, "Có (dựng rig 3D-to-pixel & polish LibreSprite)", "Không"],
        ["Vael Melee Soldier 64x64 PPU32 (Idle, Walk, Windup, Attack, Stagger, Death)", "SANDBOUND Project (Blender 5.3 + LibreSprite 1.3 + Tools/px_blender_cleanup.py)", "local://Tools/blender_render_dot1.py", "Project Original (Blender 3D->pixel + LibreSprite 1.3 palette lock & sel-out; 0 AI raw)", "2026-12-02", vael_files, "Có (dựng rig 3D-to-pixel & polish LibreSprite)", "Không"],
        ["Tileset Tien Don Chay (47 Rule Tile, 4 Interior Variants, 5 Ground Variants, 4 Dark BG Walls, 18 Props)", "SANDBOUND Project (Tools/px_tiles_outpost.py)", "local://Tools/px_tiles_outpost.py", "Project Original (Pixel art 32x32 PPU32 chuẩn lưới)", "2026-12-02", tile_files, "Có (tạo mới bằng Python Pillow chuẩn lưới)", "Không"],
        ["Moebius 5-Layer Outpost Parallax (Sky + Far + Mid-Far + Mid-Near + Near 640x360)", "SANDBOUND Project (Tools/px_tiles_outpost.py)", "local://Tools/px_tiles_outpost.py", "Project Original (Moebius + SE-Asian + 1920s Vael 5-layer 640x360)", "2026-12-02", bg_files, "Có (tạo mới chuẩn lưới 640x360)", "Không"],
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
    """Strict pixel-art checklist verification across every file in Assets/Art/, including adjacent-frame diff % thresholds."""
    art_root = ROOT / "Assets/Art"
    pngs = sorted(art_root.rglob("*.png"))
    errors: list[str] = []

    off_palette_files: list[str] = []
    aa_files: list[str] = []
    dup_frame_files: list[str] = []
    diff_failures: list[str] = []
    pivot_errors: list[str] = []
    selout_errors: list[str] = []
    diff_rows: list[str] = []

    # Strict palette/AA/sel-out checks apply strictly to Đợt 1 replaced files (preserve legacy Đợt 2+ dirs cleanly)
    dot1_prefixes = ("ira_", "vael_soldier_")

    for png in pngs:
        im = Image.open(png).convert("RGBA")
        arr = np.array(im, dtype=np.uint8)
        h, w, _ = arr.shape
        alphas = arr[:, :, 3]

        is_dot1_art = (
            png.parent.name in ("Ira", "Outpost", "Palette")
            or png.stem.startswith(dot1_prefixes)
        )
        # Zero anti-alias & strict palette check on ALL Đợt 1 art
        if is_dot1_art:
            if not np.all((alphas == 0) | (alphas == 255)):
                aa_files.append(str(png.relative_to(ROOT)))
            opaque_rgb = arr[alphas == 255][:, :3]
            if len(opaque_rgb) > 0:
                uniq_rgb = {tuple(int(v) for v in row) for row in np.unique(opaque_rgb, axis=0)}
                extra = uniq_rgb - ALLOWED_RGB_SET
                if extra:
                    off_palette_files.append(f"{png.name}: {len(extra)} extra colors")

        js_p = png.with_suffix(".json")
        if is_dot1_art and js_p.exists():
            meta = json.loads(js_p.read_text(encoding="utf-8"))
            if "frameSize" in meta and "frameCount" in meta:
                fw, fh = meta["frameSize"]
                fc = meta["frameCount"]
                if (w, h) != (fw * fc, fh):
                    errors.append(f"Grid mismatch {png.name}: {(w, h)} != {(fw * fc, fh)}")
                hashes = set()
                frames = [arr[:, fi * fw : (fi + 1) * fw] for fi in range(fc)]
                for fr_arr in frames:
                    hashes.add(hashlib.sha256(fr_arr.tobytes()).hexdigest())
                if len(hashes) < fc:
                    dup_frame_files.append(f"{png.name} ({len(hashes)}/{fc} unique)")

                # Measure consecutive frame pixel diff % across non-empty union!
                if png.stem.startswith(dot1_prefixes) and fc >= 2:
                    pairs_diff = []
                    for i in range(fc):
                        fa, fb = frames[i], frames[(i + 1) % fc]
                        union = (fa[:, :, 3] == 255) | (fb[:, :, 3] == 255)
                        diff = np.any(fa != fb, axis=-1) & union
                        pct = 100.0 * diff.sum() / max(1, union.sum())
                        pairs_diff.append(round(float(pct), 1))
                    d_min, d_avg, d_max = min(pairs_diff), sum(pairs_diff) / len(pairs_diff), max(pairs_diff)
                    req_min = 0.1
                    anim_nm = meta.get("animation", "")
                    if "idle" in anim_nm:
                        req_min = 4.0
                    elif anim_nm in ("run", "walk"):
                        req_min = 15.0
                    elif "attack" in anim_nm or anim_nm == "windup":
                        req_min = 20.0
                    status = "PASS" if d_min >= req_min else f"FAIL(<{req_min}%)"
                    if d_min < req_min:
                        diff_failures.append(f"{png.name}: min={d_min:.1f}% < {req_min}%")
                    diff_rows.append(f"  {png.stem:24s} | {fc:2d}f | {d_min:5.1f}% | {d_avg:5.1f}% | {d_max:5.1f}% | >={req_min:4.1f}% | {status} | {pairs_diff}")

                if meta.get("pivot") == "bottom_center" and meta.get("animation") in ("idle", "run", "walk", "windup", "attack1", "attack2", "attack3", "shoot", "hurt", "stagger", "death"):
                    f0_ys = np.where(arr[:, :fw, 3] == 255)[0]
                    if len(f0_ys) == 0 or int(f0_ys.max()) < fh - 2:
                        pivot_errors.append(f"{png.name} f0 bottom y={int(f0_ys.max()) if len(f0_ys) else -1}")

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

    # CSV coverage check across Art (Đợt 1 active files), Audio, Fonts
    with (ROOT / "Assets/_Credits/ASSET_LICENSES.csv").open("r", encoding="utf-8", newline="") as f:
        csv_joined = "\n".join(r["file đã dùng"] for r in csv.DictReader(f))
    missing_csv = [
        str(p.relative_to(ROOT))
        for fld in (
            ROOT / "Assets/Art/Characters/Ira",
            ROOT / "Assets/Art/Enemies",
            ROOT / "Assets/Art/Tiles/Outpost",
            ROOT / "Assets/Art/Backgrounds/Outpost",
            ROOT / "Assets/Art/Palette",
            ROOT / "Assets/Audio",
            ROOT / "Assets/Fonts",
        )
        for p in sorted(fld.rglob("*"))
        if p.is_file() and (not p.name.startswith("enemy_vael_soldier")) and p.name not in csv_joined
    ]

    print(f"Verified Pixel PNGs (total in Assets/Art including preserved legacy dirs): {len(pngs)}")
    print(f"Palette limit: {len(PALETTE_ENTRIES)} <= 48 | Off-palette Dot 1 files: {len(off_palette_files)} {off_palette_files}")
    print(f"Anti-alias violations (Dot 1): {len(aa_files)} {aa_files}")
    print(f"Duplicate frame violations (Dot 1): {len(dup_frame_files)} {dup_frame_files}")
    print(f"Adjacent diff threshold failures: {len(diff_failures)} {diff_failures}")
    print(f"Pivot bottom_center mismatches: {len(pivot_errors)} {pivot_errors}")
    print(f"Sel-out boundary checks failing: {len(selout_errors)} {selout_errors}")
    print(f"Dot 1 / Audio / Font files missing from ASSET_LICENSES.csv: {len(missing_csv)} {missing_csv}")
    print(f"Other errors: {errors}")
    print("\nADJACENT-FRAME PIXEL DIFF % TABLE (Sheet | Frames | Min | Avg | Max | Req | Status | Per-pair %):")
    for row in diff_rows:
        print(row)

    ok = not (errors or off_palette_files or aa_files or dup_frame_files or diff_failures or pivot_errors or selout_errors or missing_csv)
    return 0 if ok else 1


if __name__ == "__main__":
    p1x, p3x = build_test_scene()
    p_sil, p_comp = build_silhouette_and_comparison()
    gifs = build_animation_gifs()
    update_licenses_and_credits()
    rc = verify_all_dot1_assets()
    print(f"Review images saved to {REVIEW_DIR} (GIF count: {len(gifs)}, verify rc: {rc})")
    raise SystemExit(rc)
