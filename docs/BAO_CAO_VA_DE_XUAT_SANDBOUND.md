# BÁO CÁO TIẾN ĐỘ & ĐỀ XUẤT TRIỂN KHAI ASSET — DỰ ÁN "SANDBOUND: KHÚC DẠO ĐẦU"

**Ngày lập:** 01/12/2026  
**Phạm vi:** Vertical Slice Chương 1 (~20–30 phút chơi) — Game 2D Action Roguelite Platformer (Unity 2D URP, C#)  
**Mục đích tài liệu:** Báo cáo hiện trạng kỹ thuật và trình duyệt phương án nguồn Art/Audio miễn phí bản quyền an toàn thương mại trước khi lắp ráp hoàn chỉnh trong Unity Editor.

---

## 1. Tóm tắt điều hành (Executive Summary)

- **Phần lập trình cốt lõi (Milestone 1 → Milestone 7):** Đã hoàn thiện toàn bộ hệ thống gameplay và kiến trúc C# (**83 script C#** + **1 file cấu hình Input System** = **84 file** trong `Assets/`). Toàn bộ mã nguồn đã qua kiểm tra biên dịch tự động bằng `.NET 10.0.114` SDK cho cả hai phiên bản **Unity 2022.3 LTS** và **Unity 6 (`UNITY_6000_0_OR_NEWER`)** với **0 lỗi biên dịch** và **45/45 bài kiểm thử logic đạt (PASS)**.
- **Tiến độ tổng thể dự án:**
  - Nếu tính theo **hệ thống code & kiến trúc C#:** đạt **~95%**.
  - Nếu tính để **chạy thử hoàn chỉnh bằng hình khối placeholder trong Unity Editor:** đạt **~45–50%**.
  - Nếu tính theo **bản Vertical Slice hoàn chỉnh (đủ Art, Audio, Tilemap 3 Biome, Playtest cân bằng):** đạt **~35%**.
- **Hạng mục cần duyệt ngay:** Chọn bộ **Art & Audio nguồn mở/miễn phí (CC0 / CC-BY 4.0)** để triển khai đồng nhất phong cách sa mạc chibi (`PPU = 16`, pixel art `32x32` / `16x16` / `96x96`), sau đó tiến hành dựng Scene/Prefab và chạy thử trong Unity Editor.

---

## 2. Báo cáo hiện trạng kỹ thuật (Đã hoàn thành trong mã nguồn)

Toàn bộ kiến trúc game đã được xây dựng theo hướng sạch, tách dữ liệu qua `ScriptableObject`, dùng State Machine và `ObjectPool<T>` để tối ưu hiệu năng 60 FPS:

| Giai đoạn | Hệ thống đã xây dựng trong code | Tình trạng kiểm chứng |
|---|---|---|
| **M1 — Nền tảng & Di chuyển** | `GameManager`, `PlayerInputHandler` (New Input System), `PlayerController`, State Machine (`Idle/Run/Jump/Fall/Roll/WallSlide`), Coyote Time, Jump Buffer, Variable Jump, i-frames lăn né, Double Jump (mở khóa sau). | Biên dịch sạch (.NET), chưa chạy Play Mode trong Unity Editor. |
| **M2 — Chiến đấu & Hit Feedback** | 2 slot vũ khí (combo 3 đòn cận chiến + vũ khí tầm xa bắn đạn pooled), `IDamageable` / `Health`, `Hitbox` / `Hurtbox` tách riêng (chống đánh trùng 2 lần), `HitStopController`, `CameraShakeController` (pixel-snapped URP), `HitFlashFeedback`, `DamageNumberPopup` (pooled), Lính Vael cận chiến. | Biên dịch sạch (.NET), pass unit test `Health`, `Hitbox`, combo & cooldown, `PrefabPool`. |
| **M3 — Sinh tồn Sa Mạc & Loot** | Thanh Nước (`PlayerHydration` giảm theo thời gian/chạy/lăn, hết nước trừ máu không gây giật stun), `OasisZone`, `SandstormController` + `ShelterZone` (đẩy gió & che tầm nhìn, có khu trú bão), `QuicksandZone` (làm chậm, nhảy thoát được), 2 slot kỹ năng (`PlayerSkills`), `LootTableData` 3 độ hiếm (`Common/Rare/Epic`), `GameplayHUDController`. | Biên dịch sạch (.NET), pass unit test `PlayerHydration`, `LootTableData`, `CrystalWallet`. |
| **M4 — Địch & Ghép phòng Biome 1–2** | Base `EnemyBase` + 5 loại địch còn lại (`VaelArcher`, `VaelDrone`, `SandSerpent` chui cát ambush, `FireBeetle` tự nổ, Mini-boss `VaelCaptainMiniBoss`), `RoomData`, `RoomInstance`, `RoomExitDoor`, `LevelGenerator` ghép phòng tuần tự qua 3 Biome. | Biên dịch sạch (.NET), pass unit test chuỗi phòng Chapter 1 & khóa/mở cửa phòng. |
| **M5 — Boss Zaru & Biome 3** | Boss `ZaruBoss` 3 phase (húc dưới cát có telegraph, phun cát, gọi bão cát), `BossArenaController`, `BossHealthBarUI`. | Biên dịch sạch (.NET), pass unit test chuyển Phase 1 → 2 → 3 theo tỉ lệ máu. |
| **M6 — Hub, Nâng cấp, Save & Cốt truyện** | `SaveSystem` (lưu file JSON), `ProgressionManager` (giữ Lệ Thủy Tinh nâng cấp Máu/Nước/Sát thương/Double Jump/Mở vũ khí), `DialogueController` (hội thoại NPC Sera, hiệu ứng gõ chữ 0 GC), `CutscenePlayer` (mở đầu & kết hook Chương 2), `HubInteractable`. | Biên dịch sạch (.NET), pass unit test JSON Save/Load, nâng cấp & dialogue. |
| **M7 — Âm thanh, VFX & UI** | `AudioManager` (BGM + pool 8 kênh SFX), `SoundBankData`, `VFXSpawner` + `PooledVFX`, `RunSessionController`, `MenuController`, `UpgradeShopUI`. | Biên dịch sạch (.NET), pass unit test clamp âm lượng. |

> **Lưu ý minh bạch về kiểm chứng:**  
> Toàn bộ 45 bài test ở trên được thực hiện bằng `.NET 10.0.114` ngoài Unity (sử dụng shim tối thiểu cho API Unity). Việc **compile trong Unity Editor, dựng 5 Scene (`.unity`), Prefab, kiểm tra Pixel Perfect Camera, Animation và đo FPS thực tế** hiện ở trạng thái **CHƯA KIỂM CHỨNG** do chưa khởi tạo project Unity Editor hoàn chỉnh và chưa nhập Art/Audio.

---

## 3. Đề xuất phương án Art & Audio (An toàn bản quyền thương mại)

### 3.1. Nguyên tắc chọn nguồn & Quy trình xử lý
- **Pháp lý:** Chỉ sử dụng tài nguyên **CC0 / Public Domain** (không ràng buộc) hoặc **CC-BY 4.0** (được phép sửa và thương mại, chỉ cần ghi công trong `CREDITS.txt`). **Loại bỏ** các gói `NC` (cấm thương mại), `ND` (cấm chỉnh sửa), `GPL/CC-BY-SA` (lây lan bản quyền), hàng rip hoặc AI-gen không rõ điều khoản.
- **Đồng nhất hình ảnh (Technical Art Pipeline):** Vì asset miễn phí đến từ nhiều tác giả khác nhau, đội ngũ sẽ dùng pipeline script Python (Pillow, chạy cô lập) để:
  1. Định nghĩa bảng màu chuẩn **24–32 màu sa mạc** (cam, đỏ gạch, vàng cát, tím chiều tà + xanh neon cho Lệ Thủy Tinh).
  2. Ép toàn bộ sprite về chung palette, đổi kích thước strictly bằng **nearest-neighbor** (không làm mờ ảnh), thêm **outline 1px đồng nhất**, đổi màu phe Vael sang tông tím-đỏ.
  3. Xuất sprite sheet chuẩn lưới (`32x32` cho Ira/địch thường, `16x16` cho tile, `96x96` cho Boss Zaru) kèm file mô tả frame/FPS.
- **Đồng nhất âm thanh:** Chuẩn hóa toàn bộ SFX sang `.wav` (`-1 dBFS` peak), BGM sang `.ogg` (`≈ -18 LUFS`, cắt điểm loop mượt), bổ sung âm còn thiếu bằng công cụ mã nguồn mở `jsfxr` (lưu công thức tái tạo).

---

### 3.2. Danh sách ứng viên ART đã kiểm tra nguồn & giấy phép

| Hạng mục | Gói ứng viên đề xuất | Tác giả | URL gốc | Giấy phép | Độ khớp | Mức độ cần chỉnh / Ghi chú |
|---|---|---|---|---|---|---|
| **Nhân vật chibi 32x32 (Ira)** | **1. Pixel Adventure 1** *(Khuyên chọn làm gốc)* | Pixel Frog | `https://pixelfrog-assets.itch.io/pixel-adventure-1` | **CC0 1.0** | 4/5 | Recolor sa mạc + khăn choàng; vẽ/ghép thêm frame `Roll`, `Attack1-3`, `Shoot`. |
| | 2. Hero Knight | LuizMelo | `https://luizmelo.itch.io/hero-knight` | **CC0 1.0** | 3/5 | Tỉ lệ người cao → phải nới đầu to thành chibi 32x32, remap màu. |
| | 3. 16x16 DungeonTileset II | 0x72 | `https://0x72.itch.io/dungeontileset-ii` | **CC0 1.0** | 3/5 | Gốc compact ~16x24, thiếu anim hành động platformer. |
| **6 loại địch** | **1. Pixel Adventure 2** *(Khuyên chọn)* | Pixel Frog | `https://pixelfrog-assets.itch.io/pixel-adventure-2` | **CC0 1.0** | 4/5 | Cùng nét với gói 1; chỉnh màu tím-đỏ cho phe Vael, dùng làm Drone/Bọ/Cung thủ; vẽ bổ sung Rắn cát chui đất. |
| | 2. 16x16 DungeonTileset II | 0x72 | `https://0x72.itch.io/dungeontileset-ii` | **CC0 1.0** | 4/5 | Đa dạng quái nhỏ, cần vẽ thêm frame telegraph/đánh. |
| | 3. Hero Knight *(dành riêng Mini-boss Đội trưởng Vael)* | LuizMelo | `https://luizmelo.itch.io/hero-knight` | **CC0 1.0** | 3/5 | Thu gọn về 48x48 + remap palette để đồng bộ outline. |
| **Tileset 16x16 (3 Biome)** | **1. Tiny Biomes: Desert** *(Khuyên chọn)* | Aldrin572 | `https://aldrin572.itch.io` | **CC0** | 5/5 | Đúng chủ đề sa mạc; nhân bản recolor thành 3 biome (cháy cam / cồn cát & ốc đảo / hẻm núi tím). |
| | 2. Pixel Platformer | Kenney | `https://kenney.nl/assets/pixel-platformer` | **CC0 1.0** | 4/5 | Đủ khối địa hình, cần recolor toàn bộ sang sa mạc. |
| | 3. Paper Pixels | VEXED | `https://v3x3d.itch.io/paper-pixels` | **CC0 1.0** | 3/5 | Gốc 8x8, phải phóng 2x lên 16x16 (nét đơn giản hơn). |
| **Icon / Vật phẩm / Vũ khí** | **1. 10 Pixel Weapons** + **Potions** *(Khuyên chọn)* | pixelmannen / tshirtman | `https://opengameart.org/content/10-pixel-weapons-0` & `https://opengameart.org/content/potions-1` | **CC0** | 4/5 | Chỉnh thành Dao Cong, Kiếm Lưỡi Gió, Nỏ Cát, Túi Nước và Lệ Thủy Tinh xanh neon. |
| | 2. OSARE Weapon Icons / 10 Item Icons | Blarumyrran / DeadKir | `https://opengameart.org/content/osare-weapon-icons` & `https://opengameart.org/content/10-item-icons-64x64` | **CC0** | 3/5 | Cần thu nhỏ nearest-neighbor từ 64x64 về 16x16/32x32. |
| **VFX (Hit spark, bụi cát, nổ)** | **1. Free Pixel Art Effects** *(Khuyên chọn)* | SpritePilot | `https://spritepilot.com` | **CC0** | 5/5 | Có sẵn sheet 16/32px cho hit spark, bụi tiếp đất, nổ; chỉ cần recolor vàng-cam. |
| | 2. Pixel Art Explosion Sprite Sheet | Artem Skulimovskiy | `https://skulitom.itch.io` | **CC0** | 4/5 | Hợp cho hiệu ứng nổ của Bọ lửa; frame hơi lớn cần cắt gọn. |
| **UI & Font pixel** | **1. UI Pack - Pixel Adventure** + **Kenney Fonts** *(Khuyên chọn)* | Kenney | `https://kenney.nl/assets/ui-pack-pixel-adventure` & `https://kenney.nl/assets/kenney-fonts` | **CC0 1.0** | 5/5 | Đủ thanh máu, khung nút, slider; recolor theo tông sa mạc. *(Lưu ý: cần thêm 1 font pixel hỗ trợ dấu tiếng Việt).* |
| | 2. 16-bit Gilded Bitmap Font | artisticdude | `https://opengameart.org/content/16-bit-gilded-bitmap-font` | **CC0** | 3/5 | Chỉ dùng cho số damage/tiêu đề ASCII, không có dấu tiếng Việt. |
| **Nền Parallax Sa Mạc** | **1. Tiny Biomes: Desert** *(Khuyên chọn)* | Aldrin572 | `https://aldrin572.itch.io` | **CC0** | 4/5 | Tách layer trời/đồi cát/tàn tích, recolor cho 3 biome + ghép bóng Tháp Gió. |
| | 2. Free Pixel Art Effects / Parallax | SpritePilot | `https://spritepilot.com` | **CC0** | 3/5 | Dùng làm nền phụ nếu thiếu layer mây/bụi. |

---

### 3.3. Danh sách ứng viên AUDIO đã kiểm tra nguồn & giấy phép

| Hạng mục | Gói / Track đề xuất | Tác giả | URL gốc | Giấy phép | Độ khớp | Ghi chú xử lý |
|---|---|---|---|---|---|---|
| **3 BGM** (`Hub`, `DesertRun`, `BossZaru`) | **Incompetech**: `"Desert City"` (Hub), `"Desert of Lost Souls"` (DesertRun), `"Curse of the Scarab"` / `"8bit Dungeon Boss"` (BossZaru) | Kevin MacLeod | `https://incompetech.com/music/royalty-free` | **CC-BY 4.0** *(ghi credit)* | 5/5 | Cắt điểm loop mượt, chuẩn hóa `-18 LUFS`, xuất `.ogg`; ghi công chuẩn vào `CREDITS.txt`. |
| **SFX Combat / UI / Foley** | **Kenney**: `Impact Sounds`, `RPG Audio`, `Interface Sounds`, `Digital Audio` | Kenney | `https://kenney.nl/assets/impact-sounds` (+ `/rpg-audio`, `/interface-sounds`, `/digital-audio`) | **CC0 1.0** | 5/5 | Phủ tốt `HitImpact`, `MeleeSwing`, `PlayerHurt`, `UiClick`, `Roll`. |
| **SFX Retro / Pickup / Cung** | **512 Sound Effects (8-bit)** + **RPG Sound Pack** + **80 CC0 RPG SFX** | Juhani Junkala / artisticdude / rubberduck | `https://opengameart.org/content/512-sound-effects-8-bit-style` (+ `/rpg-sound-pack`, `/80-cc0-rpg-sfx`) | **CC0 1.0** | 4/5 | Phủ `Jump`, `CrossbowShoot`, `CrystalPickup`, `WaterRestore`. |
| **SFX Gió bão cát & Bước chân cát** | **wind1** + **Different steps on wood, stone, leaves, gravel and mud** | Luke.RUSTLTD / TinyWorlds | `https://opengameart.org/content/wind1` & `https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud` | **CC0** | 4/5 | Cắt từ lớp gravel/mud & wind, chỉnh EQ/loop cho tiếng bão cát & bước cát. |
| **SFX Tổng hợp bổ sung (`BossRoar`, v.v.)** | **jsfxr** *(tự tổng hợp có lưu seed)* | DrPetter / sfxr.me | `https://sfxr.me` | **Public Domain** | 4/5 | Sinh các tiếng còn thiếu hoặc layer với foley cho `BossRoar`, lưu công thức vào `Tools/audio_recipes.md`. |

---

### 3.4. Các gói ngoại lệ & phần phải tự vẽ / tạo bổ sung (Cần xác nhận)

1. **Nhóm gói có giấy phép tùy chỉnh (Custom License — tạm loại khỏi đề xuất mặc định):**
   - `Free Parallax Desert Background` (Digital Moons — `https://digitalmoons.itch.io/free-parallax-desert-background`): miễn phí thương mại có ghi credit nhưng là văn bản điều khoản riêng, không phải chuẩn CC0/CC-BY.
   - `Free Desert Tileset` (oliveiramiro2), `Free Pixel Platformer Desert Ruins` (reodesuxz), `Fantasy Knight` (aamatniekss): ghi miễn phí nhưng điều khoản custom (không phải nhãn CC0/CC-BY chuẩn).
   - **Khuyến nghị:** Không dùng nhóm này để tránh rủi ro pháp lý về sau; bộ **CC0 + Incompetech CC-BY 4.0** ở mục 3.2–3.3 đã đủ sạch.
2. **Phần không có gói CC0 khớp hoàn toàn (cần vẽ bổ sung bằng script/tay hoặc họa sĩ):**
   - **Boss Zaru (`96x96`, 8 animation):** Chưa có asset CC0 đúng hình tượng Sandwyrm 3 phase. Đề xuất tạm dùng sprite ghép + pixel-by-pixel sinh bằng Python cho bản chạy thử, hoặc giao họa sĩ vẽ theo khung lưới 96x96.
   - **Ảnh tĩnh Cutscene mở đầu & kết + Portrait Ira/Sera:** Các gói CC0 miễn phí không có tranh minh họa cốt truyện riêng của Kharsa. Đề xuất dùng khung placeholder theo palette sa mạc để test luồng cutscene trước, rồi thay tranh vẽ tay.
   - **Font pixel hỗ trợ tiếng Việt có dấu:** Cần bổ sung 1 font pixel mã nguồn mở giấy phép **SIL Open Font License (OFL)** hoặc **CC0** hỗ trợ Unicode tiếng Việt để hiển thị chuẩn UI/Dialogue.

---

## 4. Lộ trình triển khai tiếp theo (4 đợt nghiệm thu)

| Đợt | Nội dung thực hiện | Đầu ra nghiệm thu |
|---|---|---|
| **Đợt 1** *(Làm ngay sau khi duyệt)* | Tải & lưu gói vào `Assets_Raw/`, viết script Pillow chuẩn hóa palette sa mạc, xuất bộ **Ira (`32x32`) + Tileset Biome 1 (`16x16`) + SFX cốt lõi**, tạo Unity Project 2D URP và chạy thử cảnh đầu tiên. | Nhân vật Ira chạy/nhảy/lăn/chém được trên map Biome 1, màu đồng nhất, 0 lỗi Console. |
| **Đợt 2** | Xử lý **6 loại địch** (recolor tím-đỏ phe Vael + ghép/vẽ bổ sung Rắn cát/Bọ lửa) + **HUD/UI** + font tiếng Việt. | Chiến đấu đủ 6 loại địch, hiển thị thanh Máu/Nước/Kỹ năng/Damage số chuẩn tiếng Việt. |
| **Đợt 3** | Recolor **Tileset Biome 2 & 3**, dựng các phòng handcrafted ghép ngẫu nhiên + **Boss Zaru (`96x96`)**. | Chơi thông suốt từ Biome 1 → Biome 2 → hạ Boss Zaru ở Biome 3. |
| **Đợt 4** | Chuẩn hóa **3 BGM + toàn bộ SFX**, chạy kiểm tra cuối cùng (`ASSET_LICENSES.csv`, `CREDITS.txt`), Playtest cân bằng 20–30 phút. | Bản Vertical Slice Chương 1 hoàn chỉnh, sạch pháp lý, sẵn sàng demo. |

---

## 5. Các mục đề nghị Sếp phê duyệt (Tick chọn)

1. **[ ] Đồng ý phương án pháp lý mặc định:** Chỉ sử dụng **CC0** + **Incompetech (CC-BY 4.0 có ghi credit)**, loại bỏ các gói custom license *(hoặc ghi rõ nếu muốn bổ sung `Free Parallax Desert Background` của Digital Moons)*.
2. **[ ] Đồng ý hướng xử lý Boss Zaru (`96x96`) & Tranh Cutscene:** Dùng sprite ghép/pixel-by-pixel tạo bằng script ở giai đoạn prototype-alpha để chạy thông luồng game trước, sau đó quyết định có đặt họa sĩ vẽ lại cho bản final hay không.
3. **[ ] Đồng ý bổ sung Font pixel Unicode tiếng Việt (OFL/CC0):** Để hiển thị đầy đủ dấu tiếng Việt trong UI và hội thoại NPC Sera.
4. **[ ] Phê duyệt bắt đầu Đợt 1:** Cho phép triển khai tạo Unity Project 2D URP + xử lý bộ Asset Đợt 1 (Ira + Tileset Biome 1 + SFX cốt lõi) để báo cáo bản chạy thử đầu tiên.
