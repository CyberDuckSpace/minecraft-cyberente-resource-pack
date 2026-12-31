"""Generates the car horn sounds of the CyberEnte plugin (vehicle.json "packSound"), the engines of the vehicles, the calls of the
animals of Verdania, the quack of the ducks of Quakenburg and the shot of the laser rifle.

Every sound is synthesized from sine partials and noise (no recordings, no licences), written as mono WAV and
converted to Ogg Vorbis with ffmpeg. Mono matters: Java only plays mono sounds positionally.

Writes:
  java/assets/cyberente/sounds/vehicle/horn/<name>.ogg   + java/assets/cyberente/sounds.json
  bedrock/sounds/vehicle/horn/<name>.ogg                 + bedrock/sounds/sound_definitions.json
  the same with vehicle/engine/<name>.ogg, animal/<name>.ogg, duck/<name>.ogg and gun/<name>.ogg

Sound IDs: cyberente:vehicle/horn.<name> (Java event vehicle/horn.<name> in namespace cyberente; Geyser passes the
Java ID unchanged to Bedrock, so the Bedrock definition has the same name), cyberente:vehicle/engine.<name>,
cyberente:animal.<name>, cyberente:duck.<name> and cyberente:gun.<name>.

Usage (from the repository root): python3 -I scripts/generate_sounds.py
Needs ffmpeg with libvorbis. Only the Python standard library otherwise.
"""

import json
import math
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA_SOUNDS = ROOT / "java" / "assets" / "cyberente" / "sounds"
BEDROCK_SOUNDS = ROOT / "bedrock" / "sounds"

# Sound events are named after the plugin command /vehicle: cyberente:vehicle/horn.<name>
EVENT_PREFIX = "vehicle/horn."
# Folder of the .ogg files below sounds/
FOLDER = "vehicle/horn"

RATE = 44100
# Peak level of every sound (about -1 dBFS)
PEAK = 0.89
# Ogg Vorbis quality (0-10)
QUALITY = "5"
# Bedrock: distance at which a sound fades out completely (Java uses 16 blocks per volume)
BEDROCK_MAX_DISTANCE = 48.0


# region Building blocks
def silence(seconds):
    return [0.0] * int(seconds * RATE)


def mix(target, source, start_seconds, gain=1.0):
    """Adds source into target from start_seconds on (target grows if needed)."""
    start = int(start_seconds * RATE)
    end = start + len(source)
    if end > len(target):
        target.extend([0.0] * (end - len(target)))
    for i, value in enumerate(source):
        target[start + i] += value * gain
    return target


def envelope(n, attack, release):
    """Linear attack, flat, linear release (all in seconds)."""
    a = max(1, int(attack * RATE))
    r = max(1, int(release * RATE))
    out = []
    for i in range(n):
        level = 1.0
        if i < a:
            level = i / a
        if i > n - r:
            level = min(level, max(0.0, (n - i) / r))
        out.append(level)
    return out


def brass(freq_at, seconds, harmonics=12, rolloff=1.0, drive=1.6, attack=0.02, release=0.05):
    """A horn-like tone: harmonic partials with 1/n^rolloff, soft clipped for a buzzy edge.

    freq_at(t) gives the frequency at time t (for glides and bends).
    """
    n = int(seconds * RATE)
    env = envelope(n, attack, release)
    phase = 0.0
    out = []
    norm = sum(1.0 / k**rolloff for k in range(1, harmonics + 1))
    for i in range(n):
        f = freq_at(i / RATE)
        phase += 2 * math.pi * f / RATE
        value = 0.0
        for k in range(1, harmonics + 1):
            if k * f >= RATE / 2:
                break
            value += math.sin(k * phase) / k**rolloff
        out.append(math.tanh(drive * value / norm) * env[i])
    return out


def chord(freqs, seconds, **kwargs):
    """Several brass tones at once, slightly detuned against each other like separate horns."""
    out = []
    for f in freqs:
        mix(out, brass(lambda t, f=f: f, seconds, **kwargs), 0, 1.0 / len(freqs))
    return out


def echo(samples, delay, feedback, repeats):
    """A few fading repeats (cheap room/harbour echo)."""
    out = list(samples)
    gain = 1.0
    for r in range(1, repeats + 1):
        gain *= feedback
        mix(out, samples, delay * r, gain)
    return out


def lowpass(samples, cutoff):
    """One-pole low-pass, takes the harshness off the clipped tones."""
    alpha = 1 - math.exp(-2 * math.pi * cutoff / RATE)
    out = []
    y = 0.0
    for x in samples:
        y += alpha * (x - y)
        out.append(y)
    return out


def normalize(samples):
    peak = max(abs(s) for s in samples) or 1.0
    return [s * PEAK / peak for s in samples]


# endregion


# region The horns
def classic():
    """Car horn "möp möp": two tones a major third apart (like twin car horns), two short honks."""
    honk = chord([415.0, 523.0], 0.2, harmonics=14, rolloff=0.9, drive=2.2, attack=0.01, release=0.03)
    out = silence(0.0)
    mix(out, honk, 0.0)
    mix(out, honk, 0.25)
    return lowpass(out, 5000)


def melody():
    """La Cucaracha on a musical air horn: C C C F A, twice, the last A held (same notes and ticks as the
    note block version in the plugin, 1 tick = 0.05 s)."""
    c, f, a = 523.25, 698.46, 880.0
    phrase = [(c, 3), (c, 3), (c, 3), (f, 6), (a, 9), (c, 3), (c, 3), (c, 3), (f, 6), (a, 12)]
    out = silence(0.0)
    start = 0.0
    for i, (freq, ticks) in enumerate(phrase):
        last = i == len(phrase) - 1
        length = ticks * 0.05 - (0.0 if last else 0.015)
        tone = brass(
            lambda t, f=freq: f, length, harmonics=10, rolloff=1.1, drive=1.8, attack=0.01,
            release=0.2 if last else 0.04,
        )
        mix(out, tone, start)
        start += ticks * 0.05
    return lowpass(out, 6000)


def siren():
    """German Martinshorn: a' (440 Hz) and d'' (587 Hz), 0.6 s each, twice, with short glides between."""
    low, high, tone, glide = 440.0, 587.33, 0.6, 0.04
    cycles = 2

    def freq_at(t):
        position = t % (2 * tone)
        target = low if position < tone else high
        other = high if position < tone else low
        into = position % tone
        if t >= glide and into < glide:
            return other + (target - other) * into / glide
        return target

    out = brass(freq_at, 2 * tone * cycles, harmonics=10, rolloff=0.8, drive=2.5, attack=0.03, release=0.08)
    return lowpass(echo(out, 0.09, 0.25, 2), 4500)


def truck():
    """Truck air horn: a low, buzzy chord that bends up at the start, two blasts."""

    def blast():
        out = []
        for f in (155.6, 196.0, 233.1):
            bend = lambda t, f=f: f * (0.94 + 0.06 * min(1.0, t / 0.06))
            mix(out, brass(bend, 0.45, harmonics=24, rolloff=0.7, drive=3.0, attack=0.02, release=0.06), 0, 1 / 3)
        return out

    out = silence(0.0)
    mix(out, blast(), 0.0)
    mix(out, blast(), 0.5)
    return lowpass(echo(out, 0.12, 0.2, 2), 3500)


def bell():
    """Bicycle bell "ring ring": a struck metal dome (inharmonic partials, two close ones beating),
    the striker hits several times quickly per ring."""
    partials = [(2350.0, 1.0, 0.55), (2368.0, 0.8, 0.5), (5820.0, 0.35, 0.25), (5861.0, 0.3, 0.22), (9310.0, 0.12, 0.1)]
    length = 1.2

    def strike():
        n = int(length * RATE)
        fade = envelope(n, 0.001, 0.15)
        out = []
        for i in range(n):
            t = i / RATE
            value = sum(a * math.exp(-t / decay) * math.sin(2 * math.pi * f * t) for f, a, decay in partials)
            out.append(value * fade[i])
        return out

    hit = strike()
    out = silence(0.0)
    for ring in (0.0, 0.3):
        for k in range(4):
            mix(out, hit, ring + k * 0.035, 1.0 if k == 0 else 0.55)
    return out


def boat():
    """Ship's horn: a very deep tone with its fifth, slow start, long blast, echo over the water."""
    seconds = 2.2

    def tone(f):
        bend = lambda t: f * (0.97 + 0.03 * min(1.0, t / 0.25))
        return brass(bend, seconds, harmonics=30, rolloff=0.85, drive=2.2, attack=0.18, release=0.35)

    out = []
    mix(out, tone(73.4), 0, 0.6)
    mix(out, tone(110.0), 0, 0.4)
    # Slow wobble of the air column
    rng = random.Random(7)
    wobble_phase = rng.random() * 2 * math.pi
    out = [s * (0.92 + 0.08 * math.sin(2 * math.pi * 3.1 * i / RATE + wobble_phase)) for i, s in enumerate(out)]
    return lowpass(echo(out, 0.35, 0.3, 3), 2200)


HORNS = {
    "classic": classic,
    "melody": melody,
    "siren": siren,
    "truck": truck,
    "bell": bell,
    "boat": boat,
}
# endregion


# region The engines
# The plugin (EngineKind in CyberEnte-Space) starts the next sound this long after the last one, at the usual pitch. Both overlap
# for the fade: one gets louder while the other gets quieter.
ENGINE_PERIOD = 1.1
ENGINE_FADE = 0.4
# Average level (about -22 dBFS), far below the horns; the plugin makes it even quieter for slow vehicles
ENGINE_LEVEL = 0.08
# Changes slower than this would be heard as a beat that comes back with every sound
ENGINE_FLAT = 0.12


def rumble(seconds, partials, wander=0.015, seed=1):
    """Deep tones (frequency, level) that each drift a little on their own, so two sounds never cancel each other out."""
    rng = random.Random(seed)
    out = silence(seconds)
    for freq, level in partials:
        phase, drift = rng.uniform(0, 2 * math.pi), 0.0
        for i in range(len(out)):
            # About 5 changes per second
            drift += (rng.gauss(0, 1) * 38 - drift) * 31 / RATE
            phase += 2 * math.pi * freq * (1 + wander * drift) / RATE
            out[i] += level * math.sin(phase)
    return out


def rush(seconds, low, high, seed=1):
    """Air or water: noise between two frequencies, with an average level of 1."""
    rng = random.Random(seed)
    noise = lowpass(lowpass([rng.gauss(0, 1) for _ in range(int(seconds * RATE))], high), high)
    deep = lowpass(noise, low)
    out = [value - below for value, below in zip(noise, deep)]
    average = rms(out)
    return [value / average for value in out]


def rms(samples):
    return math.sqrt(sum(value * value for value in samples) / len(samples))


def flatten(samples):
    """Takes out slow changes of the loudness."""
    half = int(ENGINE_FLAT * RATE / 2)
    sums = [0.0]
    for value in samples:
        sums.append(sums[-1] + value * value)
    out = []
    for i, value in enumerate(samples):
        start, end = max(0, i - half), min(len(samples), i + half)
        out.append(value / math.sqrt((sums[end] - sums[start]) / (end - start)))
    return out


def engine(build):
    """The same loudness all the time, with a fade at both ends that adds up with the next sound."""
    seconds = ENGINE_PERIOD + ENGINE_FADE
    samples = flatten(build(seconds))
    fade = int(ENGINE_FADE * RATE)
    last = len(samples) - 1
    return [
        value * ENGINE_LEVEL * math.sin(math.pi / 2 * min(1.0, i / fade, (last - i) / fade))
        for i, value in enumerate(samples)
    ]


def car_engine(seconds):
    """A calm, round purr."""
    tones = rumble(seconds, [(55 * k, 1 / k**0.7) for k in range(1, 9)], seed=11)
    return lowpass(mix(tones, rush(seconds, 90, 380, 12), 0, 0.7), 600)


def boat_engine(seconds):
    """Deeper than the car, with water around it."""
    tones = rumble(seconds, [(41 * k, 1 / k**0.6) for k in range(1, 9)], seed=21)
    return lowpass(mix(tones, rush(seconds, 250, 700, 22), 0, 0.6), 700)


def plane_engine(seconds):
    """A propeller: a hum that trembles softly, and the wind."""
    tones = rumble(seconds, [(78 * k, 1 / k**0.8) for k in range(1, 8)], seed=31)
    tremble = [value * (1 + 0.2 * math.sin(2 * math.pi * 19 * i / RATE)) for i, value in enumerate(tones)]
    return lowpass(mix(tremble, rush(seconds, 150, 600, 32), 0, 0.8), 750)


def ship_engine(seconds):
    """Thrusters: a soft rush over a deep fifth."""
    tones = rumble(seconds, [(65, 0.7), (97.5, 0.6), (130, 0.35), (195, 0.2)], seed=41)
    return lowpass(mix(tones, rush(seconds, 110, 480, 42), 0, 1.1), 800)


ENGINES = {
    "car": lambda: engine(car_engine),
    "boat": lambda: engine(boat_engine),
    "plane": lambda: engine(plane_engine),
    "ship": lambda: engine(ship_engine),
}
# endregion


# region The animals of Verdania
def voice(freq_at, level_at, seconds, partials, breath=0.0, seed=1):
    """A soft voice: partials (multiple of the tone, level) on a gliding tone, with a bit of breath."""
    rng = random.Random(seed)
    phase, air, out = 0.0, 0.0, []
    for i in range(int(seconds * RATE)):
        t = i / RATE
        phase += 2 * math.pi * freq_at(t) / RATE
        air += 0.12 * (rng.uniform(-1, 1) - air)
        tone = sum(level * math.sin(multiple * phase) for multiple, level in partials)
        out.append((tone + breath * air) * level_at(t))
    return out


def swell(seconds, attack):
    """Rises quickly, falls softly to 0."""
    return lambda t: min(1.0, t / attack) * max(0.0, 1 - t / seconds) ** 1.4


def chime(freq, seconds=1.4):
    """Struck crystal."""
    partials = ((1.0, 1.0, 0.5), (2.76, 0.45, 0.28), (5.4, 0.2, 0.14))
    n = int(seconds * RATE)
    fade = envelope(n, 0.003, 0.2)
    return [
        fade[i] * sum(a * math.exp(-i / RATE / d) * math.sin(2 * math.pi * freq * m * i / RATE) for m, a, d in partials)
        for i in range(n)
    ]


def glow_panda():
    """A cosy, low double hum."""
    out = silence(0.0)
    for start, freq, length in ((0.0, 150.0, 0.45), (0.42, 185.0, 0.75)):
        bend = lambda t, f=freq, l=length: f * (1 + 0.18 * math.sin(math.pi * t / l) + 0.012 * math.sin(2 * math.pi * 17 * t))
        hum = voice(bend, swell(length, 0.08), length, ((1, 1.0), (2, 0.5), (3, 0.28), (4, 0.1)), 0.5)
        mix(out, hum, start)
    mix(out, chime(1318.5, 0.7), 0.5, 0.07)
    return lowpass(out, 2200)


def crystal_deer():
    """A clear call over ringing crystals."""
    call = voice(
        lambda t: 392.0 * (1 + 0.5 * min(1.0, t / 0.3)) * (1 + 0.008 * math.sin(2 * math.pi * 6 * t)),
        swell(1.1, 0.12), 1.1, ((1, 1.0), (2, 0.25), (3, 0.12)), 0.25,
    )
    out = silence(0.0)
    mix(out, call, 0.0, 0.7)
    for index, freq in enumerate((1174.7, 1568.0, 1760.0, 2349.3)):
        mix(out, chime(freq), 0.12 + index * 0.13, 0.3)
    return echo(lowpass(out, 6500), 0.17, 0.3, 2)


def glow_parrot():
    """Three warbling whistles and a trill."""
    out = silence(0.0)
    for start, low, high, length in ((0.0, 1500, 2500, 0.14), (0.17, 1800, 2900, 0.14), (0.36, 2600, 1700, 0.22)):
        glide = lambda t, a=low, b=high, l=length: a + (b - a) * t / l
        mix(out, voice(glide, swell(length, 0.015), length, ((1, 1.0), (2, 0.18)), 0.1), start)
    trill = voice(
        lambda t: 2100 + 420 * math.sin(2 * math.pi * 27 * t), swell(0.4, 0.03), 0.4, ((1, 1.0), (2, 0.12)), 0.1
    )
    mix(out, trill, 0.62, 0.8)
    return lowpass(out, 7000)


def fog_cat():
    """A meow from far away, more breath than voice."""
    seconds = 1.0
    meow = voice(
        lambda t: 430 + 330 * math.sin(math.pi * min(1.0, t / seconds) ** 0.8),
        swell(seconds, 0.14), seconds, ((1, 0.8), (2, 0.6), (3, 0.35), (4, 0.15)), 2.2, 5,
    )
    return echo(lowpass(meow, 2600), 0.14, 0.45, 4)


ANIMALS = {
    "glow_panda": glow_panda,
    "crystal_deer": crystal_deer,
    "glow_parrot": glow_parrot,
    "fog_cat": fog_cat,
}
# endregion


# region The ducks of Quakenburg
def resonance(samples, freq, width):
    """Lets one range of tones ring, like the hollow of a bill."""
    pull = math.exp(-math.pi * width / RATE)
    turn, damp = 2 * pull * math.cos(2 * math.pi * freq / RATE), pull * pull
    before, last, out = 0.0, 0.0, []
    for value in samples:
        before, last = last, value * (1 - pull) + turn * last - damp * before
        out.append(last)
    return out


def quack():
    """Two quacks, the second shorter and lower: a reedy buzz through the bill, "wa" at the start and falling at the end."""
    out = silence(0.0)
    for start, high, seconds, gain in ((0.0, 265, 0.2, 1.0), (0.24, 235, 0.15, 0.75)):
        glide = lambda t, f=high, l=seconds: f * (0.86 + 0.3 * math.sin(math.pi * min(1.0, t / l) ** 0.6)) * (1 - 0.1 * t / l)
        reed = brass(glide, seconds, harmonics=30, rolloff=0.35, drive=4.0, attack=0.008, release=seconds * 0.55)
        rng = random.Random(9)
        # The rasp: the voice of a duck breaks about 70 times a second
        rough = [value * (0.8 + 0.2 * math.sin(2 * math.pi * 70 * i / RATE)) + abs(value) * rng.uniform(-0.12, 0.12) for i, value in enumerate(reed)]
        bill = silence(0.0)
        for freq, width, level in ((1150, 260, 1.0), (1750, 320, 0.8), (3100, 500, 0.35)):
            mix(bill, resonance(rough, freq, width), 0, level)
        mix(bill, rough, 0, 0.05)
        mix(out, bill, start, gain)
    return lowpass(out, 6500)


DUCKS = {"quack": quack}
# endregion


# region Weapons
def laser_rifle():
    """A heavy shot: a crack, a tone that falls fast from high to low, and a deep thump that rings out."""
    rng = random.Random(3)
    crack = lowpass([rng.uniform(-1, 1) * math.exp(-i / RATE / 0.018) for i in range(int(0.12 * RATE))], 6000)
    beam = brass(
        lambda t: 160 + 1900 * math.exp(-t / 0.07), 0.45, harmonics=8, rolloff=1.2, drive=2.0, attack=0.002, release=0.3
    )
    thump = voice(lambda t: 52 + 90 * math.exp(-t / 0.05), swell(0.55, 0.004), 0.55, ((1, 1.0), (2, 0.3)), 0.4, 3)
    out = silence(0.0)
    mix(out, crack, 0.0, 0.7)
    mix(out, beam, 0.0, 0.6)
    mix(out, thump, 0.0, 0.9)
    return echo(lowpass(out, 5500), 0.11, 0.28, 3)


GUNS = {"laser_rifle": laser_rifle}
# endregion

# Prefix of the event, folder below sounds/, sounds, how loud (None: as built), Bedrock: distance at which it fades out completely
GROUPS = (
    (EVENT_PREFIX, FOLDER, HORNS, normalize, BEDROCK_MAX_DISTANCE),
    ("vehicle/engine.", "vehicle/engine", ENGINES, None, 16.0),
    ("animal.", "animal", ANIMALS, normalize, 20.0),
    ("duck.", "duck", DUCKS, normalize, 20.0),
    ("gun.", "gun", GUNS, normalize, 32.0),
)


def write_wav(path, samples):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
        out.writeframes(frames)


def to_ogg(wav, ogg):
    ogg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y", "-i", str(wav),
            "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
            "-c:a", "libvorbis", "-q:a", QUALITY, str(ogg),
        ],
        check=True,
    )


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")


def main():
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg not found (needed for Ogg Vorbis)")
    java_events = {}
    bedrock_definitions = {}
    with tempfile.TemporaryDirectory() as tmp:
        for prefix, folder, sounds, level, distance in GROUPS:
            for name, build in sounds.items():
                samples = level(build()) if level else build()
                wav = Path(tmp) / f"{name}.wav"
                write_wav(wav, samples)
                to_ogg(wav, JAVA_SOUNDS / folder / f"{name}.ogg")
                (BEDROCK_SOUNDS / folder).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(JAVA_SOUNDS / folder / f"{name}.ogg", BEDROCK_SOUNDS / folder / f"{name}.ogg")
                java_events[f"{prefix}{name}"] = {
                    "sounds": [{"name": f"cyberente:{folder}/{name}"}],
                }
                bedrock_definitions[f"cyberente:{prefix}{name}"] = {
                    "category": "neutral",
                    "max_distance": distance,
                    "sounds": [{"name": f"sounds/{folder}/{name}", "load_on_low_memory": True}],
                }
                print(f"{prefix}{name}: {len(samples) / RATE:.2f} s")
    write_json(ROOT / "java" / "assets" / "cyberente" / "sounds.json", java_events)
    write_json(
        BEDROCK_SOUNDS / "sound_definitions.json",
        {"format_version": "1.20.20", "sound_definitions": bedrock_definitions},
    )


if __name__ == "__main__":
    main()
