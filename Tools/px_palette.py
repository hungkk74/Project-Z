"""Master 41-color SANDBOUND pixel-art palette, hue-shifted material ramps, and .gpl/.png exporters."""

from pathlib import Path
import numpy as np
from PIL import Image

# Base 37 colors from art bible + 4 calibrated material-ramp / SE-Asian indigo / bronze additions (total = 41 <= 48)
PALETTE_ENTRIES: list[tuple[str, str, str]] = [
    # Deep Occlusion Ink (1 added dark anchor)
    ("ink_obsidian", "#140f1c", "Added: deep warm-violet occlusion ink darker than #1e1830/#2a1a1f"),
    # Sa mac (Desert Sandstone / Earth / Cloth)
    ("sand_deep", "#2a1a1f", "Sa mac: darkest warm umber shadow"),
    ("sand_umber", "#4a2a2e", "Sa mac: umber shadow"),
    ("sand_sienna", "#7a3b2e", "Sa mac: terracotta-sienna cloth shadow"),
    ("sand_ochre", "#a8532f", "Sa mac: rich ochre terracotta"),
    ("sand_copper", "#d07a3a", "Sa mac: warm sunlit desert cloak/sand"),
    ("sand_amber", "#e8a85a", "Sa mac: bright warm highlight"),
    ("sand_gold", "#f2cf8a", "Sa mac: sunlit sand highlight"),
    ("sand_cream", "#fff1cf", "Sa mac: warm specular glint"),
    # Chieu ta & Vai nhuom cham (Dusk Violet & SE-Asian Indigo)
    ("dusk_night", "#1e1830", "Chieu ta: midnight violet cavity shadow"),
    ("cham_deep", "#243547", "Added: SE-Asian dark indigo dye shadow + steel cold shift"),
    ("dusk_indigo", "#3a2d52", "Chieu ta: indigo-violet shadow"),
    ("cham_mid", "#3b5c78", "Added: SE-Asian weathered indigo cloth (vai nhuom cham)"),
    ("dusk_plum", "#5e4777", "Chieu ta: mid twilight / indigo-violet bounce"),
    ("dusk_lavender", "#8a6a9e", "Chieu ta: distant mesa haze"),
    ("dusk_pastel", "#c5a3c4", "Chieu ta: cool Dead-Cells cloth rim / dusk cloud"),
    # Troi (Moebius Pastel Sky & Cool Rim)
    ("sky_peach", "#f3d9b1", "Troi: horizon sand-cream sky"),
    ("sky_blush", "#e9b8a0", "Troi: warm pastel rose sky"),
    ("sky_slate", "#9fb7c8", "Troi: pale cerulean sky & Dead-Cells cool rim highlight"),
    # Le Thuy Tinh / Dong xanh ri (Bio-Crystal Sap & Verdigris Bronze)
    ("sap_abyss", "#0d3b3a", "Le: deepest verdigris shadow"),
    ("sap_verdigris", "#13736b", "Le: Dong Son oxidized green bronze & crystal shade"),
    ("sap_jade", "#1fb59a", "Le: emerald-turquoise crystal body"),
    ("sap_neon", "#6ff2c8", "Le: saturated bioluminescent cyan-mint glow"),
    ("sap_core", "#d6fff0", "Le: crystal specular & core flash"),
    # Hang Vael (1920s Industrial Steel, Khaki & Brass)
    ("vael_iron_dark", "#2b2f38", "Vael: dark cold riveted gunmetal"),
    ("vael_iron_mid", "#4a505c", "Vael: brushed industrial steel"),
    ("vael_iron_lit", "#7d8491", "Vael: steel specular slope"),
    ("vael_bronze_dark", "#5b4c36", "Added: oiled 1920s bronze / wet khaki deep shadow"),
    ("vael_khaki_dark", "#8c7a52", "Vael: khaki fabric & tarnished brass shadow"),
    ("vael_khaki_lit", "#b9b09a", "Vael: pale colonial khaki / bleached dustcloth"),
    ("vael_brass", "#c9a24c", "Vael: polished Dong Son / industrial brass"),
    # Hoi Thinh Gia / Bang vai / Gom trang
    ("ceramic_shadow", "#9a958c", "Hoi Thinh Gia: ceramic / clean bandage shadow"),
    ("ceramic_mid", "#c8c4bb", "Hoi Thinh Gia: glazed stoneware / wrap cloth"),
    ("ceramic_lit", "#e9e6df", "Hoi Thinh Gia: high-value white glaze / linen specular"),
    # Lua / Mau / Tia chop / Seo
    ("fire_blood", "#b8312f", "Lua/Mau: crimson blood / wrist stitch / heat ember"),
    ("fire_orange", "#ff7a3d", "Lua/Mau: glowing coal & smear trail accent"),
    ("fire_yellow", "#ffd36b", "Lua/Mau: intense spark & electric coil arc"),
    # Re / San ho / Gach Cham
    ("coral_deep", "#5a2e2a", "Re/San ho: Cham burnt brick / root crevice shadow"),
    ("coral_mid", "#8e4b3b", "Re/San ho: weathered terracotta bark & temple brick"),
    ("coral_lit", "#c9735a", "Re/San ho: porous sunlit coral / brick face"),
    ("coral_peach", "#e9a58a", "Re/San ho: pale coral rim / salt-dusted terracotta"),
]

BY_NAME: dict[str, str] = {n: h for n, h, _ in PALETTE_ENTRIES}


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


PALETTE_RGB: dict[str, tuple[int, int, int]] = {n: hex_to_rgb(h) for n, h, _ in PALETTE_ENTRIES}
ALLOWED_RGB_SET: set[tuple[int, int, int]] = set(PALETTE_RGB.values())
PALETTE_ARRAY: np.ndarray = np.array([PALETTE_RGB[n] for n, _, _ in PALETTE_ENTRIES], dtype=np.uint8)
NAME_TO_IDX: dict[str, int] = {n: i for i, (n, _, _) in enumerate(PALETTE_ENTRIES)}

# Explicit hue-shifted >=4-tone material ramps (darkest cool/plum shadow -> mid -> lit -> warm specular)
RAMPS: dict[str, list[str]] = {
    "desert_cloak": ["ink_obsidian", "sand_deep", "sand_umber", "sand_sienna", "sand_ochre", "sand_copper", "sand_amber"],
    "headwrap_sand": ["sand_deep", "sand_sienna", "sand_copper", "sand_amber", "sand_gold", "sand_cream"],
    "cham_indigo": ["ink_obsidian", "dusk_night", "cham_deep", "cham_mid", "dusk_plum", "sky_slate"],
    "patch_red": ["sand_deep", "coral_deep", "fire_blood", "coral_lit", "coral_peach"],
    "leather_pouch": ["ink_obsidian", "sand_deep", "sand_umber", "sand_sienna", "sand_copper", "sand_gold"],
    "skin_shadow": ["ink_obsidian", "dusk_night", "sand_deep", "sand_umber", "sand_sienna"],
    "vael_steel": ["ink_obsidian", "vael_iron_dark", "cham_deep", "vael_iron_mid", "vael_iron_lit", "sky_slate"],
    "vael_brass": ["ink_obsidian", "vael_bronze_dark", "vael_khaki_dark", "vael_brass", "sand_gold", "sand_cream"],
    "vael_khaki": ["dusk_night", "vael_bronze_dark", "vael_khaki_dark", "vael_khaki_lit", "ceramic_lit"],
    "verdigris": ["ink_obsidian", "sap_abyss", "sap_verdigris", "sap_jade", "sap_neon", "sap_core"],
    "crystal_sap": ["sap_abyss", "sap_verdigris", "sap_jade", "sap_neon", "sap_core"],
    "bandage": ["dusk_indigo", "ceramic_shadow", "ceramic_mid", "ceramic_lit", "sand_cream"],
    "cham_brick": ["ink_obsidian", "coral_deep", "sand_umber", "coral_mid", "coral_lit", "coral_peach"],
    "ember_fire": ["sand_deep", "fire_blood", "fire_orange", "fire_yellow", "sand_cream"],
    "blade_steel": ["dusk_night", "vael_iron_mid", "vael_iron_lit", "sky_slate", "ceramic_lit"],
}

# Cold Dead-Cells rim highlight target mapped per general surface brightness
RIM_COOL = {
    "dark": "dusk_plum",
    "mid": "dusk_pastel",
    "bright": "sky_slate",
}

# Tiny crisp 3x5 bitmap glyphs for 0-9 (only using palette colors)
_DIGITS_3X5 = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
}


def quantize_to_palette(rgb: np.ndarray) -> np.ndarray:
    """Nearest Euclidean match strictly onto the 41-color palette (for LUT fallback)."""
    flat = rgb.reshape(-1, 3).astype(np.int32)
    pal = PALETTE_ARRAY.astype(np.int32)
    diff = flat[:, None, :] - pal[None, :, :]
    dist = np.sum(diff * diff, axis=2)
    idx = np.argmin(dist, axis=1)
    return PALETTE_ARRAY[idx].reshape(rgb.shape)


def export_palette(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # 1. GIMP / Aseprite / LibreSprite .gpl
    lines = [
        "GIMP Palette",
        "Name: SANDBOUND Master (41)",
        "Columns: 8",
        "# Exact hue-shifted palette for SANDBOUND 32-PPU Pixel Art",
    ]
    for name, hx, desc in PALETTE_ENTRIES:
        r, g, b = PALETTE_RGB[name]
        lines.append(f"{r:3d} {g:3d} {b:3d}\t{name} ({hx}) - {desc}")
    (out_dir / "sandbound_master.gpl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. Pure 1x41 exact palette lookup strip (1px per swatch) + Swatch sheet (strictly palette colors!)
    strip = Image.new("RGBA", (len(PALETTE_ENTRIES), 1))
    strip_px = strip.load()
    for i, (name, _, _) in enumerate(PALETTE_ENTRIES):
        strip_px[i, 0] = (*PALETTE_RGB[name], 255)
    strip.save(out_dir / "sandbound_palette_lut_41x1.png")

    cols = 8
    rows = (len(PALETTE_ENTRIES) + cols - 1) // cols
    cell = 24
    pad = 4
    w = cols * cell + pad * 2
    h = rows * cell + pad * 2
    board = Image.new("RGBA", (w, h), (*PALETTE_RGB["ink_obsidian"], 255))
    bpx = board.load()
    for i, (name, _, _) in enumerate(PALETTE_ENTRIES):
        gx, gy = i % cols, i // cols
        x0, y0 = pad + gx * cell, pad + gy * cell
        c = PALETTE_RGB[name]
        lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        fg = PALETTE_RGB["ink_obsidian"] if lum > 135 else PALETTE_RGB["sand_cream"]
        for y in range(y0 + 1, y0 + cell - 1):
            for x in range(x0 + 1, x0 + cell - 1):
                bpx[x, y] = (*c, 255)
        # Index stamp 01..41 in pure crisp pixels
        txt = f"{i + 1:02d}"
        for di, ch in enumerate(txt):
            glyph = _DIGITS_3X5[ch]
            for ry in range(5):
                for rx in range(3):
                    if glyph[ry][rx] == "1":
                        bpx[x0 + 3 + di * 4 + rx, y0 + 3 + ry] = (*fg, 255)
    # Resize 2x nearest only on preview grid? Keep native 1x crisp (or 196x152 crisp nearest-neighbor)
    board.resize((w * 2, h * 2), Image.Resampling.NEAREST).save(out_dir / "sandbound_master.png")


if __name__ == "__main__":
    export_palette(Path(r"d:\Project z\Assets\Art\Palette"))
    print(f"Exported {len(PALETTE_ENTRIES)}-color palette (.gpl, .png LUT, swatch sheet).")
