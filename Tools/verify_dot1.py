import argparse
import csv
import json
import math
import struct
import wave
from pathlib import Path
from PIL import Image, ImageFont


def load_palette(gpl_path: Path) -> set[tuple[int, int, int]]:
    palette: set[tuple[int, int, int]] = set()
    for line in gpl_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith(("#", "GIMP", "Name:", "Columns:")):
            parts = s.split()
            if len(parts) >= 3 and all(x.isdigit() for x in parts[:3]):
                palette.add((int(parts[0]), int(parts[1]), int(parts[2])))
    return palette


def folder_bytes(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) if path.exists() else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sandbound Dot 1 Art/Audio/Font/License Audit")
    parser.add_argument("--root", required=True, help="Project root directory")
    args = parser.parse_args()

    root = Path(args.root)
    palette = load_palette(root / "Assets" / "Art" / "Palette" / "sandbound_palette.gpl")
    print(f"Palette colors loaded: {len(palette)}")

    art_root = root / "Assets" / "Art"
    png_errors = 0
    print("=== ART AUDIT ===")
    for png in sorted(art_root.rglob("*.png")):
        im = Image.open(png).convert("RGBA")
        w, h = im.size
        px = im.load()
        off_pal = 0
        bad_alpha = 0
        opaque = 0
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a not in (0, 255):
                    bad_alpha += 1
                if a > 0:
                    opaque += 1
                    if (r, g, b) not in palette:
                        off_pal += 1
        meta_note = ""
        if png.parent.name == "Characters" and png.name.startswith("ira_"):
            js = json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
            fw, fh = js["frameSize"]
            fc = js["frameCount"]
            if (w, h) != (fw * fc, fh):
                png_errors += 1
            frames = [im.crop((i * fw, 0, (i + 1) * fw, fh)).tobytes() for i in range(fc)]
            uniq = len(set(frames))
            meta_note = f"frames={fc} ({fw}x{fh}), distinct_frames={uniq}/{fc}"
            if uniq < min(2, fc):
                png_errors += 1
        elif png.name == "biome1_outpost_16x16.png":
            non_empty = sum(
                1
                for ty in range(0, h, 16)
                for tx in range(0, w, 16)
                if im.crop((tx, ty, tx + 16, ty + 16)).getbbox() is not None
            )
            meta_note = f"grid={w // 16}x{h // 16}, non_empty_tiles={non_empty}/32"
            if (w, h) != (128, 64) or non_empty != 32:
                png_errors += 1
        if off_pal > 0 or bad_alpha > 0 or opaque == 0:
            png_errors += 1
        print(f"  {png.relative_to(root)} | {w}x{h} | size={png.stat().st_size}B | off_pal={off_pal} | bad_alpha={bad_alpha} | {meta_note}")

    sfx_root = root / "Assets" / "Audio" / "SFX"
    wav_errors = 0
    print("=== AUDIO AUDIT ===")
    for wav_p in sorted(sfx_root.glob("*.wav")):
        with wave.open(str(wav_p), "rb") as wf:
            ch, sw, sr, nf = wf.getnchannels(), wf.getsampwidth(), wf.getframerate(), wf.getnframes()
            raw = wf.readframes(nf)
        samples = [v / 32768.0 for v in struct.unpack(f"<{nf * ch}h", raw)]
        peak = max((abs(s) for s in samples), default=0.0)
        peak_db = 20.0 * math.log10(max(peak, 1e-9))
        dur = nf / sr
        if ch != 1 or sw != 2 or sr != 44100 or not (-1.05 <= peak_db <= -0.95) or nf == 0:
            wav_errors += 1
        print(f"  {wav_p.relative_to(root)} | ch={ch} sw={sw} sr={sr} | dur={dur:.3f}s | peak={peak_db:.2f}dBFS | size={wav_p.stat().st_size}B")

    csv_p = root / "Assets" / "_Credits" / "ASSET_LICENSES.csv"
    with csv_p.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    csv_joined = "\n".join(r["file đã dùng"] for r in rows)
    missing_in_csv = [
        str(item.relative_to(root))
        for folder in (art_root, root / "Assets" / "Audio", root / "Assets" / "Fonts")
        for item in sorted(folder.rglob("*"))
        if item.is_file() and item.name not in csv_joined
    ]

    font_p = root / "Assets" / "Fonts" / "VT323-Regular.ttf"
    test_str = "Ưu đãi, ắằẳẵặ, ếềểễệ, ơớờởỡợ"
    font = ImageFont.truetype(str(font_p), 32)
    notdef = list(font.getmask("\ufffe"))
    font_miss = [c for c in test_str if c not in (" ", ",") and (list(font.getmask(c)) == notdef or font.getbbox(c) is None)]

    print("=== SUMMARY & BLOCKER CHECK ===")
    print(f"CSV rows: {len(rows)}, files missing from CSV: {len(missing_in_csv)} {missing_in_csv}")
    print(f"Font missing glyphs: {len(font_miss)} {font_miss}")
    print(
        f"Sizes: Assets/Art={folder_bytes(art_root)}B, "
        f"Assets/Audio={folder_bytes(root / 'Assets' / 'Audio')}B, "
        f"Assets/Fonts={folder_bytes(root / 'Assets' / 'Fonts')}B, "
        f"Assets/_Credits={folder_bytes(root / 'Assets' / '_Credits')}B, "
        f"Assets_Raw={folder_bytes(root / 'Assets_Raw')}B"
    )
    print(
        f"Unity project dirs present: Packages={(root / 'Packages').exists()}, "
        f"ProjectSettings={(root / 'ProjectSettings').exists()}, "
        f"Scenes={len(list((root / 'Assets').rglob('*.unity')))}"
    )
    print(f"ERRORS: png={png_errors}, wav={wav_errors}, csv={len(missing_in_csv)}, font={len(font_miss)}")
    return 0 if (png_errors == 0 and wav_errors == 0 and not missing_in_csv and not font_miss) else 1


if __name__ == "__main__":
    raise SystemExit(main())
