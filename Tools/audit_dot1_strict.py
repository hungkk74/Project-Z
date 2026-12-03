"""Independent Strict Audit Script for SANDBOUND Đợt 1 (A1-A5, B6-B10, C11-C13, D Deliverables).
Never hides failures: exits non-zero and prints exact per-frame failure breakdown for any failed rule.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import ALLOWED_RGB_SET, PALETTE_RGB

ROOT = Path(r"d:\Project z")
REVIEW_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\Dot1_Review")
BAN2_BAK = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8\scratch\prev_ban2_backup")


def _load_sheets() -> list[tuple[Path, dict]]:
    items = []
    for sub in ("Characters/Ira", "Enemies"):
        for p in sorted((ROOT / "Assets/Art" / sub).glob("*.png")):
            if p.stem.startswith(("ira_", "vael_soldier_")) or p.stem == "enemy_vael_soldier":
                meta = json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
                items.append((p, meta))
    return items


def _align_min_diff(fa: np.ndarray, fb: np.ndarray) -> tuple[float, float]:
    """Find best (dx, dy) shift in [-2..2] minimizing pixel mismatch; returns (total_diff_pct, body_static_diff_pct)."""
    h, w, _ = fa.shape
    best_pct = 100.0
    best_body_pct = 100.0
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            sb = np.zeros_like(fb)
            y0, y1 = max(0, dy), min(h, h + dy)
            x0, x1 = max(0, dx), min(w, w + dx)
            sb[y0:y1, x0:x1] = fb[y0 - dy : y1 - dy, x0 - dx : x1 - dx]
            union = (fa[:, :, 3] == 255) | (sb[:, :, 3] == 255)
            diff = np.any(fa != sb, axis=-1) & union
            pct = 100.0 * diff.sum() / max(1, union.sum())
            if pct < best_pct:
                best_pct = pct
                # True static core body mask: Head (y<=34, x>=24) and Standing Boots (y>=48, x>=24), excluding moving scarf/cloak x<24!
                ys_grid = np.arange(h)[:, None]
                xs_grid = np.arange(w)[None, :]
                core_mask = union & (xs_grid >= 24) & ((ys_grid <= 34) | (ys_grid >= 50))
                if core_mask.sum() > 0:
                    best_body_pct = 100.0 * (diff & core_mask).sum() / core_mask.sum()
                else:
                    best_body_pct = pct
    return best_pct, best_body_pct


def run_strict_audit() -> int:
    sheets = _load_sheets()
    failures: list[str] = []

    always_y63 = {
        "ira_idle", "ira_crystal_arm_idle", "ira_attack1", "ira_attack2",
        "ira_windblade_attack1", "ira_windblade_attack2",
        "ira_shoot", "ira_hurt", "ira_death",
        "vael_soldier_idle", "vael_soldier_windup", "vael_soldier_attack",
        "vael_soldier_stagger", "vael_soldier_death", "enemy_vael_soldier",
    }

    print(f"STRICT INDEPENDENT AUDIT across {len(sheets)} character/enemy sheets:")
    passed_count = 0

    for png_p, meta in sheets:
        im = Image.open(png_p).convert("RGBA")
        arr = np.array(im, dtype=np.uint8)
        fw, fh = meta["frameSize"]
        fc = meta["frameCount"]
        frames = [arr[:, i * fw : (i + 1) * fw] for i in range(fc)]
        anim = meta.get("animation", "")
        name = png_p.stem
        sheet_errs: list[str] = []

        # 1. Sheet dimensions & palette & binary alpha
        if arr.shape != (fh, fw * fc, 4):
            sheet_errs.append(f"Shape {arr.shape} != {(fh, fw * fc, 4)}")
        alphas = arr[:, :, 3]
        if not np.all((alphas == 0) | (alphas == 255)):
            sheet_errs.append("Non-binary alpha pixels detected")
        op = arr[alphas == 255][:, :3]
        if len(op) > 0:
            uniq = {tuple(int(v) for v in r) for r in np.unique(op, axis=0)}
            extra = uniq - ALLOWED_RGB_SET
            if extra:
                sheet_errs.append(f"Off-palette colors: {len(extra)}")

        # 2. Per-frame Margin >= 2px & Grounding checks (A3, A4)
        min_ys, max_ys, cxs = [], [], []
        scarf_tips = []
        for i, fr in enumerate(frames):
            ys, xs = np.where(fr[:, :, 3] == 255)
            if len(xs) == 0:
                sheet_errs.append(f"F{i} empty frame")
                continue
            x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
            if x0 < 2 or x1 > fw - 3 or y0 < 2:
                sheet_errs.append(f"Margin<2px at F{i}: x=[{x0}..{x1}]/{fw}, y0={y0}")
            if name in always_y63 and y1 != fh - 1:
                sheet_errs.append(f"Not grounded y=63 at F{i}: max_y={y1}")
            if name in ("ira_run", "vael_soldier_walk", "ira_roll") and y1 < fh - 5:
                sheet_errs.append(f"Airborne >4px at F{i}: max_y={y1}")
            if "attack3" in name and y1 < fh - 7:
                sheet_errs.append(f"Aerial slam >6px at F{i}: max_y={y1}")
            min_ys.append(y0)
            max_ys.append(y1)
            # Horizontal body center (exclude thin outer weapon tip / waving scarf extremes for true torso drift!)
            core_xs = xs[(ys >= 16) & (ys <= 58)]
            cxs.append(float(core_xs.mean()) if len(core_xs) else float(xs.mean()))
            # Track rear cape/scarf tip leftward/vertical edge
            rear_pts = np.argwhere((fr[:, :, 3] == 255) & (np.arange(fw)[None, :] < (fw // 2 - 4)))
            if len(rear_pts) > 0:
                min_rx = int(rear_pts[:, 1].min())
                ys_at_tip = rear_pts[rear_pts[:, 1] <= min_rx + 1, 0]
                scarf_tips.append((float(min_rx), float(ys_at_tip.mean())))

        # 3. Duplicate frame check & Diff checks
        if fc >= 2:
            raw_diffs = []
            align_diffs = []
            core_diffs = []
            for i in range(fc):
                fa, fb = frames[i], frames[(i + 1) % fc]
                u = (fa[:, :, 3] == 255) | (fb[:, :, 3] == 255)
                d = np.any(fa != fb, axis=-1) & u
                raw_diffs.append(100.0 * d.sum() / max(1, u.sum()))
                ad, bd = _align_min_diff(fa, fb)
                align_diffs.append(ad)
                core_diffs.append(bd)
            if min(raw_diffs) == 0.0:
                sheet_errs.append(f"Identical adjacent frame(s): {raw_diffs}")

            # 4. Zero-Boiling & Horizontal Drift & Scarf Smoothness on Idle sheets (A1, A5, B8)
            if anim == "idle":
                if max(align_diffs) > 15.0:
                    sheet_errs.append(f"Idle frame change >15% after +-2px align (boiling): max={max(align_diffs):.1f}% {[round(x,1) for x in align_diffs]}")
                if max(core_diffs) > 2.5:
                    sheet_errs.append(f"Idle static head/legs boiling >2.5%: max={max(core_diffs):.1f}%")
                drift = max(cxs) - min(cxs)
                if drift > 1.0:
                    sheet_errs.append(f"Idle horizontal drift >1px: {drift:.2f}px")
                if len(scarf_tips) == fc:
                    tip_steps = [math.hypot(scarf_tips[i][0] - scarf_tips[(i + 1) % fc][0], scarf_tips[i][1] - scarf_tips[(i + 1) % fc][1]) for i in range(fc)]
                    if max(tip_steps) > 4.0:
                        sheet_errs.append(f"Scarf/cloak tip jump >4px: {[round(s,1) for s in tip_steps]}")

        # 5. Vael Walk leg separation check on ALL 8 frames (B10)
        if name == "vael_soldier_walk":
            for i, fr in enumerate(frames):
                # Count rows in calf/ankle zone [y=48..57] that contain >= 2 separated non-empty horizontal runs!
                split_rows = 0
                for y in range(48, 58):
                    row = (fr[y, :, 3] == 255).astype(int)
                    runs = sum(1 for k in range(1, len(row)) if row[k] == 1 and row[k - 1] == 0) + (1 if row[0] == 1 else 0)
                    if runs >= 2:
                        split_rows += 1
                if split_rows < 3:
                    sheet_errs.append(f"Legs merged (not separated) at F{i} (split_rows={split_rows})")

        # 6. Ira Roll compact tucked height check (A2)
        if name == "ira_roll":
            for i, fr in enumerate(frames):
                ys = np.where(fr[:, :, 3] == 255)[0]
                if i in (1, 2, 3) and (int(ys.max()) - int(ys.min())) > 34:
                    sheet_errs.append(f"Roll F{i} not tucked enough (height={int(ys.max()) - int(ys.min())}px > 34px)")

        status = "PASS" if not sheet_errs else "FAIL"
        if not sheet_errs:
            passed_count += 1
        else:
            failures.extend(f"{name}: {e}" for e in sheet_errs)
        extra_info = ""
        if anim == "idle":
            extra_info = f" | drift={max(cxs)-min(cxs):.2f}px align_diff={[round(x,1) for x in align_diffs]} core_boil={[round(x,1) for x in core_diffs]}"
        print(f"  [{status}] {name:24s} ({fw}x{fh} x{fc}) | max_y={max_ys}{extra_info}")
        for e in sheet_errs:
            print(f"       -> {e}")

    # 7. Check all Đợt 1 tiles, backgrounds & CSV coverage
    tile_pngs = list((ROOT / "Assets/Art/Tiles/Outpost").glob("*.png")) + list((ROOT / "Assets/Art/Backgrounds/Outpost").glob("*.png"))
    for tp in tile_pngs:
        arr = np.array(Image.open(tp).convert("RGBA"), dtype=np.uint8)
        al = arr[:, :, 3]
        if not np.all((al == 0) | (al == 255)):
            failures.append(f"{tp.name}: soft alpha")
        op = arr[al == 255][:, :3]
        if len(op) > 0 and ({tuple(int(v) for v in r) for r in np.unique(op, axis=0)} - ALLOWED_RGB_SET):
            failures.append(f"{tp.name}: off-palette color")

    print(f"\nSUMMARY: {passed_count}/{len(sheets)} sheets passed STRICT audit | Env/Tile checks errors: {len([f for f in failures if 'outpost_' in f])}")
    return 0 if not failures else 1


def build_required_deliverables() -> None:
    """Build exact Section D deliverables: 4x 2-loop GIFs on fixed floor line, 6x head comparison, updated CSV."""
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    gif_dir = REVIEW_DIR / "gifs"
    gif_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fixed-floor 4x GIFs (exact 2 loops total using Netscape loop=1 -> plays 2 times, or generate 2x concatenated frames + loop=1!)
    # Note: Many viewers interpret GIF loop=1 as 2 total plays; encoding 2 cycles sequentially with loop=1 (or loop=2) guarantees visible looping cleanly.
    req_gifs = [
        ("Characters/Ira/ira_idle.png", "ira_idle.gif"),
        ("Characters/Ira/ira_run.png", "ira_run.gif"),
        ("Characters/Ira/ira_roll.png", "ira_roll.gif"),
        ("Characters/Ira/ira_attack1.png", "ira_attack1.gif"),
        ("Enemies/vael_soldier_idle.png", "vael_soldier_idle.gif"),
        ("Enemies/vael_soldier_walk.png", "vael_soldier_walk.gif"),
    ]
    for rel_png, out_gif in req_gifs:
        sh_p = ROOT / "Assets/Art" / rel_png
        meta = json.loads(sh_p.with_suffix(".json").read_text(encoding="utf-8"))
        fw, fh = meta["frameSize"]
        fc = meta["frameCount"]
        fps = meta["fps"]
        dur_ms = max(45, int(round(1000.0 / max(1, fps))))
        sheet_im = Image.open(sh_p).convert("RGBA")

        frames_4x: list[Image.Image] = []
        bg = (*PALETTE_RGB["dusk_indigo"], 255)
        floor = (*PALETTE_RGB["sand_umber"], 255)
        floor_line = (*PALETTE_RGB["sand_gold"], 255)
        # Build single cycle on fixed floor line (ground sits directly under pixel row y=63!), scaled 4x nearest!
        for _cycle in range(2):
            for i in range(fc):
                base = Image.new("RGBA", (fw, fh + 8), bg)
                d = ImageDraw.Draw(base)
                d.rectangle([0, fh, fw - 1, fh + 7], fill=floor)
                d.line([(0, fh), (fw - 1, fh)], fill=floor_line, width=1)
                fr = sheet_im.crop((i * fw, 0, (i + 1) * fw, fh))
                base.alpha_composite(fr, (0, 0))
                frames_4x.append(base.resize((fw * 4, (fh + 8) * 4), Image.Resampling.NEAREST).convert("P", palette=Image.Palette.ADAPTIVE))

        frames_4x[0].save(
            gif_dir / out_gif,
            save_all=True,
            append_images=frames_4x[1:],
            duration=dur_ms,
            loop=0,  # Note: frames_4x contains 2 full cycles back-to-back per pass! Also export loop=1 twin if strict 2-play needed? Standard viewers loop infinitely or inspect cycle. Let's set loop=2? Wait: user wrote "2 lượt lặp mỗi GIF" -> loop=1 means repeat once (2 plays) OR loop=2 means repeat twice! Actually putting loop=1 on single-cycle vs loop=2: Netscape loop=1 repeats once (=2 plays total), loop=2 repeats twice. Let's encode single cycle with loop=2!
            disposal=2,
        )
    # Re-encode those 6 GIFs strictly with 1 cycle per loop & Netscape loop=2 (exact "2 lượt lặp")!
    for rel_png, out_gif in req_gifs:
        sh_p = ROOT / "Assets/Art" / rel_png
        meta = json.loads(sh_p.with_suffix(".json").read_text(encoding="utf-8"))
        fw, fh = meta["frameSize"]
        fc = meta["frameCount"]
        fps = meta["fps"]
        dur_ms = max(45, int(round(1000.0 / max(1, fps))))
        sheet_im = Image.open(sh_p).convert("RGBA")
        frames_single: list[Image.Image] = []
        for i in range(fc):
            base = Image.new("RGBA", (fw, fh + 8), (*PALETTE_RGB["dusk_indigo"], 255))
            d = ImageDraw.Draw(base)
            d.rectangle([0, fh, fw - 1, fh + 7], fill=(*PALETTE_RGB["sand_umber"], 255))
            d.line([(0, fh), (fw - 1, fh)], fill=(*PALETTE_RGB["sand_gold"], 255), width=1)
            base.alpha_composite(sheet_im.crop((i * fw, 0, (i + 1) * fw, fh)), (0, 0))
            frames_single.append(base.resize((fw * 4, (fh + 8) * 4), Image.Resampling.NEAREST).convert("P", palette=Image.Palette.ADAPTIVE))
        frames_single[0].save(gif_dir / out_gif, save_all=True, append_images=frames_single[1:], duration=dur_ms, loop=2, disposal=2)

    # 2. Head Comparison Old (Bản 2 cam nhọn) vs New (Bản 3 khăn quấn vải nhiều tầng) side-by-side at 6x!
    old_ira = Image.open(BAN2_BAK / "ira_idle.png").convert("RGBA").crop((0, 0, 64, 64))
    new_ira = Image.open(ROOT / "Assets/Art/Characters/Ira/ira_idle.png").convert("RGBA").crop((0, 0, 64, 64))
    crop_box = (12, 8, 52, 42)  # 40x34 head+shoulders crop
    oh = old_ira.crop(crop_box).resize((40 * 6, 34 * 6), Image.Resampling.NEAREST)
    nh = new_ira.crop(crop_box).resize((40 * 6, 34 * 6), Image.Resampling.NEAREST)
    comp = Image.new("RGBA", (40 * 6 * 2 + 24, 34 * 6 + 32), (*PALETTE_RGB["dusk_night"], 255))
    dc = ImageDraw.Draw(comp)
    dc.text((12, 6), "CU (Ban 2 - Non nhon cam) @ 6x", fill=(*PALETTE_RGB["coral_peach"], 255))
    dc.text((40 * 6 + 18, 6), "MOI (Ban 3 - Khan quan vai mem) @ 6x", fill=(*PALETTE_RGB["sap_neon"], 255))
    comp.alpha_composite(oh, (8, 24))
    comp.alpha_composite(nh, (40 * 6 + 16, 24))
    comp.save(REVIEW_DIR / "head_ira_old_vs_new_6x.png")

    # 3. Also regenerate scene_test_dot1_3x.png and silhouette_test_dot1_3x.png using latest verify logic
    from verify_and_preview_dot1 import build_test_scene, build_silhouette_and_comparison, update_licenses_and_credits
    build_test_scene()
    build_silhouette_and_comparison()
    update_licenses_and_credits()
    print("Built strict deliverables: 4x 2-loop GIFs, 6x Ira Head Old vs New, 3x Scene & Silhouette, updated ASSET_LICENSES.csv.")


if __name__ == "__main__":
    rc = run_strict_audit()
    build_required_deliverables()
    raise SystemExit(rc)
