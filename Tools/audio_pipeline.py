import argparse
import json
import math
import random
import struct
import wave
from pathlib import Path

TARGET_PEAK = 10 ** (-1.0 / 20.0)  # -1 dBFS (~0.89125)
SAMPLE_RATE = 44100


def read_wav_mono_float(path: Path) -> tuple[list[float], int]:
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)

    samples: list[float] = []
    if sampwidth == 2:
        total = nframes * channels
        samples = [v / 32768.0 for v in struct.unpack(f"<{total}h", raw)]
    elif sampwidth == 1:
        samples = [(b - 128) / 128.0 for b in raw]
    elif sampwidth == 3:
        for i in range(0, len(raw), 3):
            samples.append(int.from_bytes(raw[i:i + 3], "little", signed=True) / 8388608.0)
    elif sampwidth == 4:
        total = nframes * channels
        samples = [v / 2147483648.0 for v in struct.unpack(f"<{total}i", raw)]
    else:
        raise ValueError(f"Unsupported sample width {sampwidth} in {path}")

    mono = []
    for i in range(0, len(samples), channels):
        mono.append(sum(samples[i:i + channels]) / channels)

    if framerate != SAMPLE_RATE and len(mono) > 1:
        out_len = max(1, int(round(len(mono) * SAMPLE_RATE / framerate)))
        resampled = []
        last = len(mono) - 1
        for i in range(out_len):
            pos = i * framerate / SAMPLE_RATE
            idx = int(pos)
            if idx >= last:
                resampled.append(mono[last])
            else:
                frac = pos - idx
                resampled.append(mono[idx] * (1.0 - frac) + mono[idx + 1] * frac)
        return resampled, SAMPLE_RATE

    return mono, framerate


def trim_silence_zero_crossing(samples: list[float], threshold: float = 0.008) -> list[float]:
    if not samples:
        return samples
    start = 0
    end = len(samples) - 1
    while start < len(samples) and abs(samples[start]) < threshold:
        start += 1
    while end > start and abs(samples[end]) < threshold:
        end -= 1
    # Snap outward slightly to nearest zero-crossing
    while start > 0 and samples[start] * samples[start - 1] > 0:
        start -= 1
    while end < len(samples) - 1 and samples[end] * samples[end + 1] > 0:
        end += 1
    return samples[start:end + 1]


def normalize_peak(samples: list[float], target_peak: float = TARGET_PEAK) -> list[float]:
    peak = max((abs(s) for s in samples), default=0.0)
    if peak <= 1e-6:
        return samples
    gain = target_peak / peak
    return [max(-0.99, min(0.99, s * gain)) for s in samples]


def write_wav_16bit(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = bytearray()
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        pcm.extend(struct.pack("<h", int(clamped * 32767)))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(pcm))


def process_wav_file(src: Path, dst: Path) -> dict:
    samples, sr = read_wav_mono_float(src)
    trimmed = trim_silence_zero_crossing(samples)
    normed = normalize_peak(trimmed)
    write_wav_16bit(dst, normed, sr)
    peak_db = 20.0 * math.log10(max((abs(s) for s in normed), default=1e-6))
    return {"src": str(src), "dst": str(dst), "sampleRate": sr, "durationSec": round(len(normed) / sr, 3), "peakDbfs": round(peak_db, 2)}


def synth_sfx(recipe: dict) -> list[float]:
    rng = random.Random(recipe["seed"])
    dur = recipe["duration"]
    n = int(SAMPLE_RATE * dur)
    freq = recipe["start_freq"]
    freq_slide = recipe["freq_slide"]
    wave_type = recipe["wave"]
    attack = int(n * recipe.get("attack", 0.05))
    decay = max(1, n - attack)

    out = []
    phase = 0.0
    for i in range(n):
        t_norm = i / n
        cur_freq = max(40.0, freq + freq_slide * t_norm)
        phase += (2.0 * math.pi * cur_freq) / SAMPLE_RATE
        if wave_type == "square":
            val = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave_type == "noise":
            val = rng.uniform(-1.0, 1.0)
        elif wave_type == "saw":
            val = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
        else:
            val = math.sin(phase)

        env = (i / max(1, attack)) if i < attack else max(0.0, 1.0 - (i - attack) / decay)
        out.append(val * (env ** recipe.get("env_pow", 1.2)))
    return normalize_peak(out)


RECIPES = {
    "CrossbowShoot": {"seed": 104, "duration": 0.14, "start_freq": 540.0, "freq_slide": -360.0, "wave": "saw", "attack": 0.02, "env_pow": 1.8},
    "UiClick": {"seed": 208, "duration": 0.07, "start_freq": 920.0, "freq_slide": 180.0, "wave": "square", "attack": 0.04, "env_pow": 2.0},
    "CrystalPickup": {"seed": 312, "duration": 0.24, "start_freq": 880.0, "freq_slide": 660.0, "wave": "sine", "attack": 0.03, "env_pow": 1.4},
}


# Curated CC0 pack relative paths (ignoring __MACOSX AppleDouble junk)
CURATED_SOURCES = {
    "Jump": r"oga_512_sfx\extracted\The Essential Retro Video Game Sound Effects Collection [512 sounds] By Juhani Junkala\Movement\Jumping and Landing\sfx_movement_jump2.wav",
    "Roll": r"oga_rpg_sound_pack\extracted\RPG Sound Pack\inventory\cloth-heavy.wav",
    "MeleeSwing": r"oga_rpg_sound_pack\extracted\RPG Sound Pack\battle\swing.wav",
    "CrossbowShoot": r"oga_512_sfx\extracted\The Essential Retro Video Game Sound Effects Collection [512 sounds] By Juhani Junkala\Weapons\Single Shot Sounds\sfx_weapon_singleshot1.wav",
    "HitImpact": r"oga_512_sfx\extracted\The Essential Retro Video Game Sound Effects Collection [512 sounds] By Juhani Junkala\General Sounds\Impacts\sfx_sounds_impact1.wav",
    "PlayerHurt": r"oga_512_sfx\extracted\The Essential Retro Video Game Sound Effects Collection [512 sounds] By Juhani Junkala\General Sounds\Simple Damage Sounds\sfx_damage_hit1.wav",
    "CrystalPickup": r"oga_512_sfx\extracted\The Essential Retro Video Game Sound Effects Collection [512 sounds] By Juhani Junkala\General Sounds\Coins\sfx_coin_single2.wav",
    "WaterRestore": r"oga_rpg_sound_pack\extracted\RPG Sound Pack\inventory\bubble.wav",
    "UiClick": r"oga_rpg_sound_pack\extracted\RPG Sound Pack\interface\interface1.wav",
}


def find_first_matching_wav(raw_dirs: list[Path], keywords: tuple[str, ...]) -> Path | None:
    for d in raw_dirs:
        if not d.exists():
            continue
        for wav in sorted(d.rglob("*.wav")):
            if "__MACOSX" in wav.parts or wav.name.startswith("._"):
                continue
            low = wav.name.lower()
            if any(k in low for k in keywords):
                return wav
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Sandbound Audio Normalization & Reproducible Synth Pipeline")
    parser.add_argument("--raw-root", required=True, help="Assets_Raw root")
    parser.add_argument("--out-sfx", required=True, help="Assets/Audio/SFX output folder")
    args = parser.parse_args()

    raw_root = Path(args.raw_root)
    out_sfx = Path(args.out_sfx)
    raw_dirs = [
        raw_root / "oga_rpg_sound_pack",
        raw_root / "oga_512_sfx",
    ]

    # Mapping aligned with SoundBankData.SfxKind in Assets/Scripts/Data/SoundBankData.cs
    mapping = {
        "Jump": ("jump",),
        "Roll": ("cloth-heavy", "cloth", "whoosh"),
        "MeleeSwing": ("swing", "sword", "slash"),
        "CrossbowShoot": ("singleshot", "shoot", "arrow", "bow"),
        "HitImpact": ("impact", "hit", "punch", "thud"),
        "PlayerHurt": ("damage_hit", "damage", "hurt", "pain"),
        "CrystalPickup": ("coin_single", "coin", "gem", "pickup"),
        "WaterRestore": ("bubble", "water", "bottle", "heal"),
        "UiClick": ("interface", "button", "menu", "select"),
    }

    results = []
    for sfx_name, keys in mapping.items():
        dst = out_sfx / f"{sfx_name}.wav"
        curated = raw_root / CURATED_SOURCES[sfx_name] if sfx_name in CURATED_SOURCES else None
        found = curated if (curated is not None and curated.exists()) else find_first_matching_wav(raw_dirs, keys)
        if found is not None:
            info = process_wav_file(found, dst)
            info["sfxKind"] = sfx_name
            info["sourceType"] = "CC0_Pack"
            results.append(info)
        elif sfx_name in RECIPES:
            samples = synth_sfx(RECIPES[sfx_name])
            write_wav_16bit(dst, samples)
            peak_db = 20.0 * math.log10(max((abs(s) for s in samples), default=1e-6))
            results.append({
                "sfxKind": sfx_name,
                "sourceType": "Procedural_Recipe",
                "seed": RECIPES[sfx_name]["seed"],
                "dst": str(dst),
                "sampleRate": SAMPLE_RATE,
                "durationSec": RECIPES[sfx_name]["duration"],
                "peakDbfs": round(peak_db, 2),
            })
        else:
            results.append({"sfxKind": sfx_name, "sourceType": "MISSING"})

    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
