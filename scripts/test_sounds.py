#!/usr/bin/env python3
"""
Checks the engine sounds in numbers: they join without a click or a gap, and they are quiet and deep.

Run from the repo root: ``python3 -I scripts/test_sounds.py``.
"""

import cmath
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_sounds import ENGINE_LEVEL, ENGINE_PERIOD, ENGINES, HORNS, RATE, mix, normalize, rms  # noqa: E402

# One game tick; the next sound can come this much too early or too late
TICK = 0.05
SOUNDS = 12
WINDOW = int(0.1 * RATE)


def decibels(value: float) -> float:
    return 20 * math.log10(max(value, 1e-9))


def driving(sound: list[float], seed: int) -> list[float]:
    """What a driver hears: one sound after the other, each a little late or early."""
    rng = random.Random(seed)
    out: list[float] = []
    for number in range(SOUNDS):
        mix(out, sound, (number + 1) * ENGINE_PERIOD + rng.uniform(-TICK, TICK))
    # Without the first and the last fade
    return out[int(2 * ENGINE_PERIOD * RATE) : int((SOUNDS - 0.5) * ENGINE_PERIOD * RATE)]


def fft(values: list[float]) -> list[complex]:
    if len(values) == 1:
        return [complex(values[0])]
    even, odd = fft(values[::2]), fft(values[1::2])
    turned = [cmath.exp(-2j * math.pi * k / len(values)) * value for k, value in enumerate(odd)]
    return [a + b for a, b in zip(even, turned)] + [a - b for a, b in zip(even, turned)]


def level_above(sound: list[float], limit: float) -> float:
    """The part of the energy above a frequency, in decibels."""
    size = 4096
    middle = sound[len(sound) // 2 - size // 2 :][:size]
    window = [value * (0.5 - 0.5 * math.cos(2 * math.pi * i / size)) for i, value in enumerate(middle)]
    energy = [abs(value) ** 2 for value in fft(window)[: size // 2]]
    return 10 * math.log10(sum(energy[int(limit * size / RATE) :]) / sum(energy))


class Engines(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sounds = {name: build() for name, build in ENGINES.items()}

    def test_starts_and_ends_with_silence(self) -> None:
        for name, sound in self.sounds.items():
            self.assertLess(max(abs(sound[0]), abs(sound[-1])), 1e-6, name)

    def test_no_click_where_two_sounds_meet(self) -> None:
        """No step between two samples is much larger than within the sound itself."""
        for name, sound in self.sounds.items():
            inside = max(abs(b - a) for a, b in zip(sound, sound[1:]))
            heard = driving(sound, 1)
            step = max(abs(b - a) for a, b in zip(heard, heard[1:]))
            print(f"{name}: largest step {step:.4f}, within the sound {inside:.4f}")
            self.assertLess(step, inside * 1.5, name)

    def test_as_loud_where_two_sounds_meet(self) -> None:
        for name, sound in self.sounds.items():
            heard = driving(sound, 2)
            levels = [decibels(rms(heard[i : i + WINDOW])) for i in range(0, len(heard) - WINDOW, WINDOW // 2)]
            print(f"{name}: {min(levels):.1f} to {max(levels):.1f} dB while driving")
            self.assertLess(max(levels) - min(levels), 6, name)

    def test_much_quieter_than_every_horn(self) -> None:
        horn = min(rms(normalize(build())) for build in HORNS.values())
        print(f"quietest horn: average {decibels(horn):.1f} dB")
        for name, sound in self.sounds.items():
            peak = max(abs(value) for value in sound)
            print(f"{name}: average {decibels(rms(sound)):.1f} dB, peak {decibels(peak):.1f} dB")
            self.assertLess(rms(sound), ENGINE_LEVEL, name)
            self.assertLess(rms(sound), horn / 2, name)
            self.assertLess(peak, 0.4, name)

    def test_nothing_whistles(self) -> None:
        for name, sound in self.sounds.items():
            above = level_above(sound, 1000)
            print(f"{name}: above 1 kHz {above:.1f} dB")
            self.assertLess(above, -15, name)


if __name__ == "__main__":
    unittest.main()
