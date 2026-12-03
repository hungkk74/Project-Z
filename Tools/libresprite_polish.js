// LibreSprite 1.3 Batch Export & Strict 41-Palette Verification Pass (Zero Boiling)
const PAL = [[20, 15, 28], [42, 26, 31], [74, 42, 46], [122, 59, 46], [168, 83, 47], [208, 122, 58], [232, 168, 90], [242, 207, 138], [255, 241, 207], [30, 24, 48], [36, 53, 71], [58, 45, 82], [59, 92, 120], [94, 71, 119], [138, 106, 158], [197, 163, 196], [243, 217, 177], [233, 184, 160], [159, 183, 200], [13, 59, 58], [19, 115, 107], [31, 181, 154], [111, 242, 200], [214, 255, 240], [43, 47, 56], [74, 80, 92], [125, 132, 145], [91, 76, 54], [140, 122, 82], [185, 176, 154], [201, 162, 76], [154, 149, 140], [200, 196, 187], [233, 230, 223], [184, 49, 47], [255, 122, 61], [255, 211, 107], [90, 46, 42], [142, 75, 59], [201, 115, 90], [233, 165, 138]];
const TARGET_FILES = [
  "d:/Project z/Assets/Art/Characters/Ira/ira_idle.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_crystal_arm_idle.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_run.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_jump.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_fall.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_wallslide.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_hurt.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_roll.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_attack1.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_attack2.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_attack3.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_windblade_attack1.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_windblade_attack2.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_windblade_attack3.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_shoot.png",
  "d:/Project z/Assets/Art/Characters/Ira/ira_death.png",
  "d:/Project z/Assets/Art/Enemies/vael_soldier_idle.png",
  "d:/Project z/Assets/Art/Enemies/vael_soldier_walk.png",
  "d:/Project z/Assets/Art/Enemies/vael_soldier_stagger.png",
  "d:/Project z/Assets/Art/Enemies/vael_soldier_windup.png",
  "d:/Project z/Assets/Art/Enemies/vael_soldier_attack.png",
  "d:/Project z/Assets/Art/Enemies/vael_soldier_death.png",
  "d:/Project z/Assets/Art/Enemies/enemy_vael_soldier.png"
];
const GPL_PATH = "d:/Project z/Assets/Art/Palette/sandbound_master.gpl";

function isInPal(r, g, b) {
  for (let i = 0; i < PAL.length; ++i) {
    if (PAL[i][0] === r && PAL[i][1] === g && PAL[i][2] === b) return true;
  }
  return false;
}

for (let fi = 0; fi < TARGET_FILES.length; ++fi) {
  const doc = app.open(TARGET_FILES[fi]);
  const spr = app.activeSprite;
  spr.loadPalette(GPL_PATH);
  const img = spr.layer(0).cel(0).image;
  const w = img.width;
  const h = img.height;
  const data = img.getImageData();
  const out = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; ++i) {
    const o = i * 4;
    if (data[o + 3] < 128) {
      out[o] = 0; out[o + 1] = 0; out[o + 2] = 0; out[o + 3] = 0;
    } else {
      out[o] = data[o]; out[o + 1] = data[o + 1]; out[o + 2] = data[o + 2]; out[o + 3] = 255;
      if (!isInPal(out[o], out[o + 1], out[o + 2])) {
        throw new Error("Off-palette color leaked into " + TARGET_FILES[fi]);
      }
    }
  }
  img.putImageData(out);
  spr.commit();
  spr.save();
  doc.close();
}
