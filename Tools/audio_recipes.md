# SANDBOUND — Audio Pipeline & SFX Recipes (Đợt 1)

Tất cả SFX cốt lõi Đợt 1 trong `Assets/Audio/SFX/` đều được chuẩn hóa qua `Tools/audio_pipeline.py` về định dạng thống nhất:
- **Sample Rate:** `44100 Hz`
- **Channels:** `1` (Mono)
- **Bit Depth:** `16-bit Signed PCM`
- **Trimming:** Cắt khoảng lặng đầu/cuối tại điểm zero-crossing (ngưỡng biên độ `0.008`)
- **Normalization:** Peak `-1.0 dBFS` (`TARGET_PEAK = 10 ** (-1.0 / 20.0) ≈ 0.89125`)

## 1. Bảng ánh xạ nguồn CC0 thực tế (Đợt 1)

| SfxKind (`SoundBankData.cs`) | File đầu ra | Nguồn CC0 gốc (`Assets_Raw/`) | Tác giả / License | Thời lượng sau trim | Peak |
|---|---|---|---|---|---|
| `Jump` | `Assets/Audio/SFX/Jump.wav` | `oga_512_sfx/.../Movement/Jumping and Landing/sfx_movement_jump2.wav` | SubspaceAudio (Juhani Junkala) — CC0 | `0.186s` | `-1.0 dBFS` |
| `Roll` | `Assets/Audio/SFX/Roll.wav` | `oga_rpg_sound_pack/.../RPG Sound Pack/inventory/cloth-heavy.wav` (24-bit 44.1kHz -> 16-bit mono) | artisticdude — CC0 | `0.257s` | `-1.0 dBFS` |
| `MeleeSwing` | `Assets/Audio/SFX/MeleeSwing.wav` | `oga_rpg_sound_pack/.../RPG Sound Pack/battle/swing.wav` (24-bit 44.1kHz -> 16-bit mono) | artisticdude — CC0 | `0.103s` | `-1.0 dBFS` |
| `CrossbowShoot` | `Assets/Audio/SFX/CrossbowShoot.wav` | `oga_512_sfx/.../Weapons/Single Shot Sounds/sfx_weapon_singleshot1.wav` | SubspaceAudio (Juhani Junkala) — CC0 | `0.139s` | `-1.0 dBFS` |
| `HitImpact` | `Assets/Audio/SFX/HitImpact.wav` | `oga_512_sfx/.../General Sounds/Impacts/sfx_sounds_impact1.wav` | SubspaceAudio (Juhani Junkala) — CC0 | `0.093s` | `-1.0 dBFS` |
| `PlayerHurt` | `Assets/Audio/SFX/PlayerHurt.wav` | `oga_512_sfx/.../General Sounds/Simple Damage Sounds/sfx_damage_hit1.wav` | SubspaceAudio (Juhani Junkala) — CC0 | `0.059s` | `-1.0 dBFS` |
| `CrystalPickup` | `Assets/Audio/SFX/CrystalPickup.wav` | `oga_512_sfx/.../General Sounds/Coins/sfx_coin_single2.wav` | SubspaceAudio (Juhani Junkala) — CC0 | `0.170s` | `-1.0 dBFS` |
| `WaterRestore` | `Assets/Audio/SFX/WaterRestore.wav` | `oga_rpg_sound_pack/.../RPG Sound Pack/inventory/bubble.wav` (24-bit 44.1kHz -> 16-bit mono) | artisticdude — CC0 | `0.324s` | `-1.0 dBFS` |
| `UiClick` | `Assets/Audio/SFX/UiClick.wav` | `oga_rpg_sound_pack/.../RPG Sound Pack/interface/interface1.wav` (24-bit 44.1kHz -> 16-bit mono) | artisticdude — CC0 | `0.097s` | `-1.0 dBFS` |

## 2. Công thức Synth dự phòng (Deterministic Fallback Recipes trong `audio_pipeline.py`)

Đợt 1 đã có **9/9 SFX lấy từ gói CC0 gốc**. Các recipe dự phòng vẫn được giữ trong `Tools/audio_pipeline.py` để tái tạo lại hoặc thay thế nếu cần thử biến thể (seed cố định):

| Key | Seed | Duration | Wave | Start Freq | Freq Slide | Attack | Envelope Pow |
|---|---|---|---|---|---|---|---|
| `CrossbowShoot` | `104` | `0.14s` | `saw` | `540.0 Hz` | `-360.0 Hz` | `0.02` | `1.8` |
| `UiClick` | `208` | `0.07s` | `square` | `920.0 Hz` | `+180.0 Hz` | `0.04` | `2.0` |
| `CrystalPickup` | `312` | `0.24s` | `sine` | `880.0 Hz` | `+660.0 Hz` | `0.03` | `1.4` |

## 3. Hạng mục để dành Đợt 3–4 (Chưa tạo ở Đợt 1)
- `BossRoar` (`SoundBankData.SfxKind.BossRoar` — dự kiến lấy từ `oga_80_cc0_rpg_sfx/extracted/creature_roar_01.ogg` của `rubberduck` CC0)
- `SandstormWind` & `FootstepSand` (`wind1` CC0 & `Different steps` CC0)
- 3 bản nhạc nền (`Hub`, `DesertRun`, `BossZaru` — Incompetech CC-BY 4.0)
