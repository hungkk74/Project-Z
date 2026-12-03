"""Process & Harmonize 12 Dot-2 Portraits (512x512 RGBA opaque, crystal left-arm fix, canon memory glitches)."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import PALETTE_RGB

ROOT = Path(r"d:\Project z")
BRAIN_DIR = Path(r"C:\Users\Hung\.gemini\antigravity\brain\8ab3ab87-fd71-4410-b2d5-f8f276c213c8")
OUT_DIR = ROOT / "Assets" / "Art" / "Portraits"


def _load_512(name: str) -> Image.Image:
    p = BRAIN_DIR / name
    return Image.open(p).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)


def _make_ira_crystal_left_arm(norm_img: Image.Image, cryst_src: Image.Image) -> Image.Image:
    """Extract only the glowing crystalized forearm/hand from cryst_src, mirror cleanly onto Ira's anatomical LEFT shoulder/chest."""
    norm_arr = np.array(norm_img, dtype=np.float32)
    flipped_src = cryst_src.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    fl_arr = np.array(flipped_src, dtype=np.float32)

    # Identify glowing turquoise/cyan crystal arm region vs norm_img dark cloak
    # After flip, the raised arm sits in lower-right -> center-right chest (x: 185..435, y: 205..512)
    h, w, _ = fl_arr.shape
    ys, xs = np.mgrid[0:h, 0:w]
    cyan_score = (fl_arr[:, :, 1] * 0.55 + fl_arr[:, :, 2] * 0.65 - fl_arr[:, :, 0] * 1.15)
    bright = np.max(fl_arr, axis=2)

    # Isolate the crystallized hand & forearm pixels (cyan-dominant OR dark ink contours immediately framing crystal arm)
    spatial_arm = (xs >= 165) & (xs <= 445) & (ys >= 210)
    # Exclude the upper face/scarf/compass core when isolating ink; crystal itself has strong cyan_score > 14 or bright blue-teal
    is_crystal = spatial_arm & ((cyan_score > 16) | ((fl_arr[:, :, 2] > fl_arr[:, :, 0] + 22) & (bright > 110)))

    # Dilate slightly (3px) to catch crisp dark Moebius ink outline right around crystal facets without grabbing outer body halo!
    mask_u8 = (is_crystal.astype(np.uint8) * 255)
    mask_img = Image.fromarray(mask_u8, "L")
    mask_img = mask_img.filter(ImageFilter.MaxFilter(5))
    # Keep mask strictly inside spatial arm corridor so background temple walls / head never halo
    m_arr = np.array(mask_img, dtype=np.float32) / 255.0
    corridor = np.clip((xs - 168.0) / 14.0, 0.0, 1.0) * np.clip((452.0 - xs) / 16.0, 0.0, 1.0) * np.clip((ys - 208.0) / 14.0, 0.0, 1.0)
    # Subtle localized cyan spill ONLY on immediate cloak next to arm (3px feather)
    soft_alpha = np.array(mask_img.filter(ImageFilter.GaussianBlur(radius=1.5)), dtype=np.float32) / 255.0
    alpha = np.clip(m_arr * 0.85 + soft_alpha * 0.45, 0.0, 1.0) * corridor

    # Cleanly exclude ONLY the mirrored compass disc on left chest without biting into crystal wrist (wrist starts at x>=226 at y=388)
    comp_dx = xs - 196.0
    comp_dy = ys - 388.0
    not_mirror_compass = np.clip((np.sqrt(comp_dx ** 2 + comp_dy ** 2) - 25.0) / 5.0, 0.0, 1.0)
    alpha *= not_mirror_compass

    # Also keep mask tightly wrapped around actual arm/hand (prevent outer turquoise head/shoulder halo!)
    strict_arm_band = (
        (ys >= 222)
        & ((ys >= 335) | ((xs >= 170) & (xs <= 305)))
        & (xs >= 170)
    )
    alpha *= strict_arm_band.astype(np.float32)

    alpha3 = alpha[:, :, None]
    # Keep cyan ambient bounce subtle and localized strictly near chest folds right under the crystal arm
    glow_mask = np.clip((np.array(mask_img.filter(ImageFilter.GaussianBlur(radius=6.0)), dtype=np.float32) / 255.0) * corridor * strict_arm_band * not_mirror_compass - alpha, 0.0, 0.20)
    cyan_tint = np.array([*PALETTE_RGB["sap_jade"]], dtype=np.float32)[None, None, :]
    lit_norm = np.clip(norm_arr + glow_mask[:, :, None] * 0.24 * cyan_tint, 0, 255)

    out_arr = np.clip(lit_norm * (1.0 - alpha3) + fl_arr * alpha3, 0, 255).astype(np.uint8)
    return Image.fromarray(out_arr, "RGB")


def _make_memory_glitch(base_img: Image.Image, seed: int, is_ira: bool) -> Image.Image:
    """Create canonical 'bug-like' horizontal scan-slice displacement & faint cyan memory ghost (story bible Ch1/Ch4)."""
    arr = np.array(base_img, dtype=np.int16).copy()
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed)

    # 1. Surgical memory-corruption tear slices centered across face/figure (no wide wall-to-wall stripes on white pillars)
    slice_ranges = [
        (166, 172, -10),
        (194, 200, +13),
        (214, 219, -16),
        (246, 251, +9),
        (294, 299, -11),
        (378, 383, +10),
    ]
    orig = arr.copy()
    x_s0, x_s1 = (90, 422) if not is_ira else (0, w)
    for y0, y1, shift in slice_ranges:
        arr[y0:y1, x_s0:x_s1] = np.roll(orig[y0:y1, x_s0:x_s1], shift, axis=1)
        arr[y0:y0 + 1, x_s0:x_s1, 1] = np.clip(arr[y0:y0 + 1, x_s0:x_s1, 1] + 45, 0, 255)
        arr[y0:y0 + 1, x_s0:x_s1, 2] = np.clip(arr[y0:y0 + 1, x_s0:x_s1, 2] + 55, 0, 255)

    # 2. Ghostly double-image offset flicker over eye corridor (reminiscent of previous dead children / overwritten memory)
    ghost = np.roll(orig, 9 if is_ira else -8, axis=1)
    y_e0, y_e1 = (176, 232) if is_ira else (158, 228)
    x_e0, x_e1 = (160, 355)
    # Blend faint 22% cyan-tinted memory trace over eye slice
    tint = np.clip(ghost[y_e0:y_e1, x_e0:x_e1].astype(np.float32) * np.array([0.75, 1.15, 1.18]), 0, 255)
    arr[y_e0:y_e1, x_e0:x_e1] = (arr[y_e0:y_e1, x_e0:x_e1] * 0.78 + tint * 0.22).astype(np.int16)

    # 3. Sparse corrupted digital/sap-shard block ticks in 2-3px rows ("nghĩ là bug" per story bible)
    c_cyan = np.array(PALETTE_RGB["sap_neon"], dtype=np.int16)
    c_dark = np.array(PALETTE_RGB["ink_obsidian"], dtype=np.int16)
    for _ in range(18):
        by = int(rng.integers(120, 420))
        bx = int(rng.integers(110, 390))
        bw = int(rng.integers(10, 36))
        arr[by:by + 2, bx:min(w, bx + bw)] = c_cyan if rng.random() < 0.65 else c_dark

    # Subtle overall cool dusk memory scanlines every 4 rows
    arr[::4] = np.clip(arr[::4] * 0.90, 0, 255).astype(np.int16)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pal_im = np.array(Image.open(ROOT / "Assets" / "Art" / "Palette" / "sandbound_master.png").convert("RGBA")).reshape(-1, 4)
    pal = np.unique(pal_im[pal_im[:, 3] == 255][:, :3], axis=0).astype(np.int32)

    ira_norm = _load_512("portrait_ira_normal_v2_1796233851180.jpg")
    ira_cryst_raw = _load_512("portrait_ira_crystal_arm_ch4_1796234044447.jpg")
    ira_cryst = _make_ira_crystal_left_arm(ira_norm, ira_cryst_raw)
    ira_glitch = _make_memory_glitch(ira_norm, seed=41, is_ira=True)

    sera_young = _load_512("portrait_sera_young_1796233821849.jpg")
    sera_priest = _load_512("portrait_sera_high_priestess_v2_1796234061212.jpg")
    ashkar = _load_512("elder_ashkar_portrait_1796234049510.jpg")
    kael = _load_512("sandbound_kael_portrait_1796234046799.jpg")
    raske = _load_512("sandbound_portrait_raske_1796234052064.jpg")
    ilsa = _load_512("ilsa_vael_portrait_1796234050895.jpg")
    no39 = _load_512("portrait_so39_boss_1796234054749.jpg")
    dask = _load_512("dask_portrait_1796234052277.jpg")
    dask_glitch = _make_memory_glitch(dask, seed=1, is_ira=False)

    outputs = {
        "portrait_ira_normal.png": ira_norm,
        "portrait_ira_crystal.png": ira_cryst,
        "portrait_ira_glitch.png": ira_glitch,
        "portrait_sera_young.png": sera_young,
        "portrait_sera_priestess.png": sera_priest,
        "portrait_ashkar.png": ashkar,
        "portrait_kael.png": kael,
        "portrait_raske.png": raske,
        "portrait_ilsa_vael.png": ilsa,
        "portrait_no39.png": no39,
        "portrait_dask.png": dask,
        "portrait_dask_glitch.png": dask_glitch,
    }

    for fn, img in outputs.items():
        rgba = img.convert("RGBA")
        arr = np.array(rgba)
        arr[:, :, 3] = 255
        Image.fromarray(arr, "RGBA").save(OUT_DIR / fn)
        pts = arr[:, :, :3].reshape(-1, 3).astype(np.int32)
        d = np.sqrt(np.min(np.sum((pts[:, None, :] - pal[None, :, :]) ** 2, axis=2), axis=1))
        pct40 = float((d <= 40.0).mean() * 100.0)
        assert pct40 >= 80.0, f"{fn} failed palette fidelity: {pct40:.1f}%"
        print(f"  {fn:30s} 512x512 | pct<=40={pct40:5.1f}% meanD={d.mean():4.1f}")


if __name__ == "__main__":
    main()
