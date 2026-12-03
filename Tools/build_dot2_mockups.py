"""Composite UI Mockups (1920x1080 PNG + PDF) Exclusively from Real Final SANDBOUND Đợt 2 Assets."""

from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import PALETTE_RGB

ROOT = Path(r"d:\Project z")
ART = ROOT / "Assets" / "Art"
MOCKUPS = ART / "UI_Mockups"
FONTS = ROOT / "Assets" / "Fonts"

F_TITLE = ImageFont.truetype(str(FONTS / "Lora-Bold.ttf"), 84)
F_H1 = ImageFont.truetype(str(FONTS / "Lora-Bold.ttf"), 38)
F_H2 = ImageFont.truetype(str(FONTS / "Lora-Bold.ttf"), 28)
F_BODY = ImageFont.truetype(str(FONTS / "WorkSans-Regular.ttf"), 25)
F_BOLD = ImageFont.truetype(str(FONTS / "WorkSans-Bold.ttf"), 25)
F_MONO = ImageFont.truetype(str(FONTS / "IBMPlexMono-Bold.ttf"), 20)
F_SMALL = ImageFont.truetype(str(FONTS / "IBMPlexMono-Regular.ttf"), 17)

PAL_ARR = np.array(list(PALETTE_RGB.values()), dtype=np.int32)


def _c(name: str, alpha: int = 255) -> tuple[int, ...]:
    rgb = PALETTE_RGB[name]
    return (*rgb, alpha) if alpha < 255 else rgb


def _paste_nn(canvas: Image.Image, path: Path, xy: tuple[int, int], scale: int = 1, crop_first: bool = False) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    if crop_first:
        # Extract first frame cleanly for square/rectangular sheet strips
        # Heuristic: infer frame width from height (except known 96x64 or 192x144)
        fw = im.height
        if "zaru_" in path.name:
            fw = 192
        elif "ironjaw" in path.name:
            fw = 224
        im = im.crop((0, 0, min(fw, im.width), im.height))
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
    canvas.alpha_composite(im, xy)
    return im


def _paste_contain(canvas: Image.Image, path: Path, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    im = Image.open(path).convert("RGBA")
    im_r = im.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
    canvas.alpha_composite(im_r, (x0, y0))


def _panel_bg(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], fill_col="dusk_night", border_col="vael_brass", alpha=232) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=_c(fill_col, alpha), outline=_c(border_col), width=4)
    draw.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=_c("ink_obsidian"), width=2)


def _draw_wrapped(draw: ImageDraw.ImageDraw, text: str, xy: tuple[int, int], max_w: int, font: ImageFont.FreeTypeFont, fill, line_h: int = 34) -> None:
    x, y = xy
    words = text.split()
    line = ""
    for w_tok in words:
        cand = f"{line} {w_tok}".strip()
        if draw.textlength(cand, font=font) <= max_w:
            line = cand
        else:
            draw.text((x, y), line, font=font, fill=fill)
            y += line_h
            line = w_tok
    if line:
        draw.text((x, y), line, font=font, fill=fill)


def _save_mockup(canvas: Image.Image, stem: str) -> None:
    rgb = canvas.convert("RGB")
    arr = np.array(rgb, dtype=np.int32)
    flat = arr.reshape(-1, 3)
    out_f = flat.astype(np.float32)
    for st in range(0, len(flat), 200000):
        ch = flat[st:st + 200000]
        d2 = np.sum((ch[:, None, :] - PAL_ARR[None, :, :]) ** 2, axis=2)
        bi = np.argmin(d2, axis=1)
        ds = np.sqrt(d2[np.arange(len(ch)), bi])
        far = ds > 35.0
        if far.any():
            nr = PAL_ARR[bi[far]].astype(np.float32)
            pull = (ds[far] - 28.0) / ds[far]
            og = out_f[st:st + 200000][far]
            out_f[st:st + 200000][far] = og + (nr - og) * pull[:, None]
    final_im = Image.fromarray(np.clip(out_f, 0, 255).astype(np.uint8).reshape(1080, 1920, 3), "RGB")
    png_p = MOCKUPS / f"{stem}.png"
    pdf_p = MOCKUPS / f"{stem}.pdf"
    final_im.save(png_p)
    final_im.save(pdf_p, "PDF", resolution=150.0)
    print(f"  OK UI_Mockups/{png_p.name} + .pdf")


def _tile_ground_band(canvas: Image.Image, x0: int, x1: int, y_top: int, scale: int = 3) -> None:
    """Build genuine transparent-free dark pixel-art Outpost sandstone ground floor from Outpost rule/ground tiles (no solid cream backdrop)."""
    tile_sheet = Image.open(ART / "Tiles" / "Outpost" / "outpost_ground_variants.png").convert("RGBA")
    sub_sheet = Image.open(ART / "Tiles" / "Outpost" / "outpost_interior_variants.png").convert("RGBA")
    tw = 32 * scale
    top_tiles = [tile_sheet.crop((i * 32, 0, i * 32 + 32, 32)).resize((tw, tw), Image.Resampling.NEAREST) for i in range(4)]
    sub_tiles = [sub_sheet.crop((i * 32, 0, i * 32 + 32, 32)).resize((tw, tw), Image.Resampling.NEAREST) for i in range(4)]
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([x0, y_top, x1, 1080], fill=_c("sand_deep"))
    cols = (x1 - x0 + tw - 1) // tw
    rows = (1080 - y_top + tw - 1) // tw
    for r in range(rows):
        ry = y_top + r * tw
        for col in range(cols):
            rx = x0 + col * tw
            t_im = top_tiles[col % 4] if r == 0 else sub_tiles[(col + r) % 4]
            canvas.alpha_composite(t_im, (rx, ry))


def build_ui_01() -> None:
    c = Image.new("RGBA", (1920, 1080), _c("dusk_night"))
    bg_l = Image.open(ART / "Environments" / "env_biome1_outpost_ruins.png").convert("RGBA").resize((1920, 820), Image.Resampling.LANCZOS)
    c.alpha_composite(bg_l, (-340, 0))
    _tile_ground_band(c, 0, 1040, 792, scale=3)

    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([1040, 0, 1920, 1080], fill=_c("ink_obsidian", 225))
    c = Image.alpha_composite(c, ov)
    _tile_ground_band(c, 1040, 1920, 760, scale=3)
    d = ImageDraw.Draw(c)
    d.line([(1040, 0), (1040, 1080)], fill=_c("vael_brass"), width=4)

    d.text((92, 92), "SANDBOUND", font=F_TITLE, fill=_c("ink_obsidian"))
    d.text((88, 88), "SANDBOUND", font=F_TITLE, fill=_c("sand_cream"))
    d.text((92, 192), "HÀNH TRÌNH ĐI TÌM TÊN TRÊN VỎ CÂY", font=F_MONO, fill=_c("sand_gold"))

    menu_items = [
        ("TIẾP TỤC HÀNH TRÌNH", True),
        ("BẮT ĐẦU MỚI", False),
        ("PHÒNG TRƯNG BÀY DI TÍCH", False),
        ("CÀI ĐẶT HỆ THỐNG", False),
        ("THOÁT GAME", False),
    ]
    for idx, (lbl, active) in enumerate(menu_items):
        by = 300 + idx * 92
        _panel_bg(d, (88, by, 540, by + 72), "coral_deep" if active else "dusk_indigo", "sap_neon" if active else "vael_brass", 240)
        if active:
            px_i = Image.open(ART / "Items" / "item_le_compass.png").convert("RGBA").resize((48, 48), Image.Resampling.NEAREST)
            c.alpha_composite(px_i, (104, by + 12))
            d.text((170, by + 20), lbl, font=F_BOLD, fill=_c("sap_core"))
        else:
            d.text((120, by + 20), lbl, font=F_BODY, fill=_c("sand_cream"))

    _paste_nn(c, ART / "Characters" / "Ira" / "ira_idle.png", (1180, 504), scale=4, crop_first=True)
    d.rectangle([1418, 742, 1488, 760], fill=_c("sand_deep"), outline=_c("ink_obsidian"), width=2)
    d.ellipse([1424, 720, 1482, 756], fill=_c("fire_orange"))
    d.ellipse([1438, 728, 1468, 748], fill=_c("fire_yellow"))
    _paste_nn(c, ART / "Items" / "item_crystal_sap.png", (1560, 668), scale=3)
    _panel_bg(d, (1090, 72, 1860, 230), "dusk_night", "sap_jade", 230)
    d.text((1120, 94), "SAU KẾT CỤC B — ĐÊM TRẠI YÊN TĨNH", font=F_H2, fill=_c("sap_neon"))
    _draw_wrapped(d, "Cơn bão dừng lại. Nụ hoa thủy tinh khép kín bên bếp lửa, đánh dấu vòng lặp thời gian đã khép lại hoàn toàn.", (1120, 140), 710, F_BODY, _c("ceramic_lit"), 32)
    _panel_bg(d, (1090, 982, 1690, 1030), "ink_obsidian", "vael_brass", 225)
    d.text((1112, 994), "UI_01 | MÀN HÌNH CHÍNH & HẬU KỲ TRẠI LỬA", font=F_SMALL, fill=_c("sand_gold"))
    _save_mockup(c, "UI_01_Title_And_AfterCredits_Camp")


def build_ui_02() -> None:
    c = Image.new("RGBA", (1920, 1080), _c("sky_slate"))
    bg = Image.open(ART / "Environments" / "env_biome1_outpost_ruins.png").convert("RGBA").resize((1920, 820), Image.Resampling.LANCZOS)
    c.alpha_composite(bg, (0, 0))
    _tile_ground_band(c, 0, 1920, 756, scale=3)

    _paste_nn(c, ART / "Characters" / "Ira" / "ira_attack1.png", (420, 564), scale=3, crop_first=True)
    _paste_nn(c, ART / "Bosses" / "zaru_idle.png", (1040, 324), scale=3, crop_first=True)

    vig = Image.open(ART / "UI" / "sandstorm_vignette_overlay.png").convert("RGBA")
    c.alpha_composite(vig, (0, 0))
    d = ImageDraw.Draw(c)

    _paste_nn(c, ART / "UI" / "hud_vitals_frame.png", (36, 32), scale=3)
    d.rectangle([162, 62, 492, 86], fill=_c("fire_blood"))
    d.rectangle([162, 62, 465, 72], fill=_c("fire_orange"))
    d.rectangle([162, 104, 420, 122], fill=_c("sap_jade"))
    d.rectangle([162, 104, 385, 112], fill=_c("sap_neon"))
    _paste_nn(c, ART / "Items" / "item_crystal_sap.png", (52, 46), scale=2)
    d.text((168, 134), "SINH LỰC 140/160   LỆ THỦY TINH 78%", font=F_MONO, fill=_c("sand_cream"))

    _paste_nn(c, ART / "UI" / "hud_compass_widget.png", (1716, 32), scale=3)
    _panel_bg(d, (1320, 38, 1696, 126), "dusk_night", "vael_brass", 215)
    d.text((1344, 52), "TẦNG 1: TIỀN ĐỒN ĐỎ", font=F_BOLD, fill=_c("sand_gold"))
    d.text((1344, 86), "MỤC TIÊU: HẦM RỄ PHÍA ĐÔNG →", font=F_SMALL, fill=_c("sap_neon"))

    # Bottom-Left Hotbar at crisp 2x (96x96 slots) cleanly separated from center Boss Health Bar!
    slots = [
        ("weapon_curved_blade.png", "hud_slot_frame.png", "[J]"),
        ("weapon_sand_crossbow.png", "hud_slot_frame.png", "[K]"),
        ("weapon_wind_blade.png", "hud_slot_cooldown.png", "3.2s"),
        ("item_waterskin.png", "hud_slot_frame.png", "x2 [Q]"),
    ]
    for si, (icn, frm, keylbl) in enumerate(slots):
        sx = 36 + si * 114
        _paste_nn(c, ART / "UI" / frm, (sx, 912), scale=2)
        _paste_nn(c, ART / "Items" / icn, (sx + 16, 928), scale=2)
        d.text((sx + 12, 1016), keylbl, font=F_MONO, fill=_c("sand_cream"))

    # Bottom-Right-Center Boss Health Bar (x=640..1600, ZERO overlap with hotbar!)
    _paste_nn(c, ART / "UI" / "boss_health_bar_frame.png", (640, 922), scale=3)
    d.rectangle([688, 952, 1370, 988], fill=_c("fire_blood"))
    d.rectangle([688, 952, 1340, 968], fill=_c("coral_lit"))
    d.text((656, 878), "ZARU — CHỒI RỄ CỔ THỤ", font=F_H2, fill=_c("sand_cream"))
    _save_mockup(c, "UI_02_Gameplay_HUD_InAction")


def build_ui_03() -> None:
    c = Image.new("RGBA", (1920, 1080), _c("dusk_night"))
    bg = Image.open(ART / "Cutscenes" / "cutscene_02_zaru_flower.png").convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    c.alpha_composite(bg, (0, 0))
    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([0, 0, 1920, 1080], fill=_c("ink_obsidian", 160))
    c = Image.alpha_composite(c, ov)
    d = ImageDraw.Draw(c)

    # Top Section: Dialogue Box with real portrait_sera_young + dialogue_panel_frame
    _panel_bg(d, (110, 64, 1810, 504), "dusk_night", "vael_brass", 242)
    _paste_contain(c, ART / "Portraits" / "portrait_sera_young.png", (148, 96, 488, 436))
    d.rectangle([148, 96, 488, 436], outline=_c("vael_brass"), width=4)
    d.text((536, 98), "SERA — NGƯỜI KHẮC TÊN ĐỀN HOANG", font=F_H1, fill=_c("sand_gold"))
    _draw_wrapped(
        d,
        "\"Mỗi cái tên khắc trên vỏ cây đại thụ đều từng là một đứa trẻ cầm la bàn bước vào cát bụi. Đừng để cánh tay trái kia nuốt mất lý trí trước khi ngươi đến được Tháp Gió.\"",
        (536, 162), 1200, F_BODY, _c("ceramic_lit"), 38,
    )
    _panel_bg(d, (536, 360, 960, 428), "coral_deep", "sap_neon", 235)
    d.text((566, 378), "> Hỏi về dấu tích Chồi Zaru", font=F_BOLD, fill=_c("sap_core"))
    _panel_bg(d, (990, 360, 1410, 428), "dusk_indigo", "vael_brass", 225)
    d.text((1020, 378), "  Rời khỏi phòng khắc tên", font=F_BODY, fill=_c("sand_cream"))

    # Bottom Section: 3-Stage Resilience & Crystal Arm Progression Strip
    d.text((110, 536), "TIẾN TRIỂN KẾT TINH LỆ & NHIỄU KÝ ỨC", font=F_H2, fill=_c("sap_neon"))
    stages = [
        ("GIAI ĐOẠN 1: BÌNH THƯỜNG", "Khăn nhiều lớp & Dao Cong thép nguội", ART / "Portraits" / "portrait_ira_normal.png", ART / "Characters" / "Ira" / "ira_idle.png", "vael_brass"),
        ("GIAI ĐOẠN 2: TAY TRÁI KẾT TINH", "Mảng tinh thể ngọc Lệ lan từ cẳng tay trái", ART / "Portraits" / "portrait_ira_crystal.png", ART / "Characters" / "Ira" / "ira_crystal_arm_idle.png", "sap_neon"),
        ("GIAI ĐOẠN 3: NHIỄU VÒNG LẶP", "Mảnh ký ức lệch pha như Số 39 & Dask", ART / "Portraits" / "portrait_ira_glitch.png", None, "fire_orange"),
    ]
    for idx, (st_title, st_desc, p_path, spr_path, b_col) in enumerate(stages):
        bx0 = 110 + idx * 580
        _panel_bg(d, (bx0, 592, bx0 + 540, 1020), "dusk_indigo", b_col, 235)
        _paste_contain(c, p_path, (bx0 + 24, 622, bx0 + 274, 872))
        d.rectangle([bx0 + 24, 622, bx0 + 274, 872], outline=_c(b_col), width=3)
        if spr_path:
            _paste_nn(c, spr_path, (bx0 + 300, 628), scale=3, crop_first=True)
        else:
            _paste_nn(c, ART / "Items" / "item_le_compass_broken.png", (bx0 + 345, 690), scale=4)
        d.text((bx0 + 24, 898), st_title, font=F_MONO, fill=_c(b_col))
        _draw_wrapped(d, st_desc, (bx0 + 24, 938), 492, F_BODY, _c("ceramic_lit"), 30)

    _save_mockup(c, "UI_03_Dialogue_And_Resilience_States")


def build_ui_04() -> None:
    c = Image.new("RGBA", (1920, 1080), _c("dusk_night"))
    bg = Image.open(ART / "Cutscenes" / "cutscene_03_ashkar_hall.png").convert("RGBA").resize((1920, 1080), Image.Resampling.LANCZOS)
    c.alpha_composite(bg, (0, 0))
    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([0, 0, 1920, 1080], fill=_c("ink_obsidian", 178))
    c = Image.alpha_composite(c, ov)
    d = ImageDraw.Draw(c)

    _panel_bg(d, (72, 48, 1848, 138), "dusk_night", "vael_brass", 240)
    d.text((104, 70), "ĐÀI TƯỞNG NIỆM & CƯỜNG HÓA VŨ KHÍ — SẢNH ASHKAR", font=F_H1, fill=_c("sand_gold"))
    d.text((1460, 78), "NHỰA LỆ HIỆN CÓ: 14", font=F_BOLD, fill=_c("sap_neon"))

    # Left Column: Relics & Key Items Ledger
    _panel_bg(d, (72, 168, 936, 1020), "dusk_night", "vael_brass", 238)
    d.text((104, 196), "DI VẬT & KÝ ỨC ĐÃ THU THẬP", font=F_H2, fill=_c("sand_cream"))
    items_ledger = [
        ("item_le_compass.png", "La Bàn Lệ (Cấp II)", "Kim phát sáng hướng về mạch Lệ dưới tầng cát."),
        ("item_le_compass_broken.png", "La Bàn Vỡ Vụn", "Di vật vòng lặp trước — vết nứt không dẫn đường."),
        ("item_waterskin.png", "Bầu Nước Da Dask", "Hồi 35% sinh lực; 2 lần dùng mỗi chặng."),
        ("relic_child_bones.png", "Thẻ Tên Trẻ Em (#12 - #40)", "+10% kháng kết tinh trong Hẻm Xương Trắng."),
        ("item_crystal_sap.png", "Nhựa Tinh Thể Lệ", "Nguyên liệu rèn vũ khí và phục hồi Đền Rễ."),
    ]
    for i, (fn, title, desc) in enumerate(items_ledger):
        iy = 262 + i * 144
        _paste_nn(c, ART / "UI" / "hud_slot_frame.png", (104, iy), scale=2)
        _paste_nn(c, ART / "Items" / fn, (120, iy + 16), scale=2)
        d.text((224, iy + 8), title, font=F_BOLD, fill=_c("sand_gold"))
        _draw_wrapped(d, desc, (224, iy + 46), 670, F_BODY, _c("ceramic_lit"), 28)

    # Right Column: Weapon Forge + Live Crystal-Arm Sprite Showcase
    _panel_bg(d, (968, 168, 1848, 1020), "dusk_night", "sap_jade", 238)
    d.text((1000, 196), "KHO VŨ KHÍ & NÂNG CẤP TINH THỂ", font=F_H2, fill=_c("sap_neon"))
    _paste_nn(c, ART / "Characters" / "Ira" / "ira_crystal_arm_idle.png", (1010, 260), scale=4, crop_first=True)
    d.text((1290, 290), "IRA — TRẠNG THÁI CHƯƠNG 4", font=F_BOLD, fill=_c("sand_cream"))
    _draw_wrapped(d, "Cánh tay trái đã kết tinh thành lưỡi tinh thể cộng hưởng trực tiếp với Gươm Phong Linh.", (1290, 336), 510, F_BODY, _c("dusk_pastel"), 30)

    weapons = [
        ("weapon_curved_blade.png", "Dao Cong Sa Mạc (+3)", "Tốc độ chém cao, hồi Nhựa Lệ khi kết liễu."),
        ("weapon_sand_crossbow.png", "Nỏ Đạn Cát Vael (+2)", "Bắn xuyên 1 mục tiêu, dùng đạn tinh thể."),
        ("weapon_wind_blade.png", "Kiếm Phong Linh (+4)", "Phát sóng gió dài tầm trung [ĐANG TRANG BỊ]."),
    ]
    for j, (wfn, wtitle, wdesc) in enumerate(weapons):
        wy = 540 + j * 144
        _panel_bg(d, (1000, wy, 1812, wy + 124), "coral_deep" if j == 2 else "dusk_indigo", "sap_neon" if j == 2 else "vael_brass", 235)
        _paste_nn(c, ART / "UI" / "hud_slot_frame.png", (1016, wy + 14), scale=2)
        _paste_nn(c, ART / "Items" / wfn, (1032, wy + 30), scale=2)
        d.text((1136, wy + 22), wtitle, font=F_BOLD, fill=_c("sap_core") if j == 2 else _c("sand_gold"))
        _draw_wrapped(d, wdesc, (1136, wy + 60), 650, F_BODY, _c("ceramic_lit"), 28)

    _save_mockup(c, "UI_04_Upgrade_Altar_Ledger")


def main() -> None:
    MOCKUPS.mkdir(parents=True, exist_ok=True)
    build_ui_01()
    build_ui_02()
    build_ui_03()
    build_ui_04()
    print("Generated all 4 crisp PNG + PDF UI_Mockups using final SANDBOUND assets.")


if __name__ == "__main__":
    main()
