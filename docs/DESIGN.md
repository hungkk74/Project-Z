# SANDBOUND Design System and Art Direction

**Reading this as:** 2D tragic-mystery action roguelite UI and character/world art system for core indie players, crafted in a Hollow-Knight-inspired crisp cel-inked sandstone and calcified-coral style, dial **ENERGY 2 / RHYTHM 3 / MOTION 2**.

---

## 1. Visual Identity and Anti-Slop Principles (R-20, R-31)

- **Core Aesthetic:** Hand-inked vector silhouettes (`#140F17` tapered ink contour) enclosing hard, matte cel-shaded planes of sun-baked terracotta, bleached bone sand, and deep root cavern shadow.
- **No Pixel Art:** Every runtime sprite, portrait, boss sheet, cutscene slide, and HUD frame renders at high resolution (`PPU = 100`, `256px` to `1920px`, anti-aliased Bezier geometry, smooth transparency).
- **Material Anchors (Replacing Generic SaaS Cards):** UI containers echo native artifacts of Kharsa: carved bark tablets from Ashkar, tarnished brass compass bezels (`41` perimeter notches), and etched salt-mine iron frames.
- **Swap Test (R-20):** Remove the title and any UI frame still unmistakably belongs to Kharsa through its repeating 41-notch brass arc, split coral-bark borders, and single glowing Lệ sap center.

## 2. Color Palette (R-29 Strict Cap: 3 Core + 1 Accent + Neutrals)

| Token | Hex | Role | Written Reason (R-31) |
|---|---|---|---|
| `ink-cavern` | `#140F17` | Neutrals (deep ink outline, cavern shadow) | Anchors every silhouette with Hollow-Knight-grade graphic separation against dusty desert midtones. |
| `ivory-parchment` | `#EDE2D1` | Neutrals (high-contrast text >= 11:1 on cavern) | Delivers effortless Vietnamese diacritic legibility without sterile pure white glare. |
| `dust-slate` | `#5A5B6B` | Core 3 (Hãng Vael salt iron, Listening Council ships) | Separates colonial industrial steel and cold archive records from organic Kharsa earth. |
| `terracotta-bark` | `#9E4B33` | Core 1 (Chồi coral shell, Root City walls, Zaru body) | Ties the living God-Root and Zaru into one warm, earthen biological family (shadow: `#5D2824`). |
| `sand-brass` | `#D69A5C` | Core 2 (Ira desert scarf, sun-bleached ruins, compass ring) | Gives Ira's silhouette immediate readability against dark root shadows (highlight: `#EAB97E`). |
| `sap-cyan` | `#2AF0B8` | **Single Accent (R-13 Dose Cap: max 1-2 focal points)** | Reserved strictly for Lệ Thủy Tinh sap, compass needle core, crystal flower tips, and Ira's Chapter 4 arm; never used as ambient UI wallpaper. |

## 3. Typography (R-06, Verified 100% Vietnamese Glyphs)

All three families come from SIL OFL 1.1 fonts verified with zero missing Vietnamese diacritics:

1. **`Lora` (`Lora-Regular`, `Lora-Bold`, `Lora-Italic`):** Chapter titles, Carved Root scriptures, Ending epigraphs. Reason (R-31): Classical serif stroke modulation echoes names carved into ancient root bark.
2. **`Work Sans` (`WorkSans-Regular`, `WorkSans-Bold`):** HUD labels, dialogue body, wound/scar notes (`<= 72` chars per line). Reason (R-31): Tall x-height keeps dense Vietnamese tone stacks (`ắằẳẵặ`, `ếềểễệ`) crisp down to `14px`.
3. **`IBM Plex Mono` (`IBMPlexMono-Regular`, `IBMPlexMono-Bold`):** Child index stamps (`#01` to `#41`), hidden `"Đã dùng: X viên"` counter, and subterranean water coordinates ONLY. Reason (R-31): Encodes cold colonial archive tracking of nameless orphans, never used as decorative headings (R-06).

## 4. Layout, State Resilience and Motion Rules (R-02 to R-38)

- **Three Dials:**
  - `ENERGY 2`: Restrained dignity; gravity carries emotion without flashing banners.
  - `RHYTHM 3`: Asymmetric visual contrast between screens (spacious campfire revival tablet vs combat edge-pinned HUD vs tall vertical Wind Tower archive).
  - `MOTION 2`: Purposeful kinetic feedback only: hit-stop slash crescents, compass needle lock onto Chồi flowers, 60-second silent fade on the post-credit Start prompt. Zero idle looping glow pulses (R-19).
- **Border Radius Hierarchy (R-11):** Structural dialogue plates and altar slabs use sharp `45deg` chamfered corners (`0px` roundness); only circular compass bezels and sap drops are round.
- **Shadows & Glow (R-12, R-13):** Hard flat layering for combat readability; glow exists on at most 2 active focal elements per frame (compass core + crystal bloom).
- **Hard States Built Into UI:** Empty (zero children sleeping / no upgrades left), Loading (syncing subterranean save record), Error (corrupted save / locked camp), and Keyboard Focus (bold `#D69A5C` outer bevel + `2px` `#EDE2D1` inner rim for `Tab/Enter/Esc` navigation).
- **Text Discipline (R-02, R-16, R-17):** Zero em dashes (`U+2014`), zero decorative arrows (`->`) on buttons, zero invented metrics or capsules. All counters display either real save state (`0` deaths / `37` deaths) or labeled prototype bindings.

## 5. Story-Aligned 2D Asset Architecture (`Assets/Art/`)

1. **Characters (`Characters/Ira/`):** Female Ira (`#41`, scar strip on left wrist, brass compass on belt, desert cloak), 12 combat/locomotion sheets (`256x256/frame`) + Chapter 4 glowing crystal-arm idle sheet.
2. **Bosses (`Bosses/`):**
   - Ch 1 `Zaru` (`512x512/frame`, Idle + Flower-Bloom Attack sheets): Terracotta coral-bark segmented sprout with 5-petal cyan crystal flower head (NOT a giant sandworm).
   - Ch 2 `Cỗ Máy Đào Hàm Sắt` (`512x512`): Vael toothed iron bore soaked in glowing sap.
   - Ch 3 `Kael` (`512x512`): Zealot curved root-cleaver silhouette.
   - Ch 4 `Số 39` (`512x512`): Mirror mirror-move set fighter, half-calcified crystal torso, scarf stitched `39`.
   - Ch 5 `Lõi Rễ Thần` (`768x768`): Giant coral-root heart crowned with crystal bloom.
3. **Enemies (`Enemies/`):** Vael Contractor Soldier, Vael Crossbowman, Vael Compass-Tracker Drone, Wild Coral Chồi Crawler, Fire Sap Beetle, Mini-boss Captain Raske (`384x384`).
4. **Portraits (`Portraits/`):** `512x512` crisp dialogues for Ira (Normal / Memory-Glitch / Crystal Ch 4), Sera (Camp Keeper / Aged High Priestess), Elder Ashkar, Kael, Captain Raske, Governor Ilsa Vael, Số 39, Dask (Normal / Glitch Ch 1).
5. **Cutscenes (`Cutscenes/` `1920x1080`):** 7 key narrative paintings encoding seeded twists (Ch 1 double-shadow glitch prologue, Zaru flower compass-turn, Ch 2 Root Wall names, Ch 3 Dawn White Ships harvesting, Ch 4 40 Sap Cocoons under Sera's tent, Ch 5B/Ending A Broken Compass Statue vs Ending B Closed Crystal Flower Statue).
6. **Showcase Monograph (`Showcase/`):** Museum-grade `.pdf` + `.png` archival plate embodying the *Calcified Strata* visual philosophy.
