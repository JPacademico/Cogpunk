"""Source for the Star of Honor's weak-spot ping (0.17.1, user: "add a diferent sound queue for when the player hits the area so
its gives more sensorial pleasure"). Run from the repo root:

    python -P art/oldbrasstown/make_star_sounds.py

Synthesised (no samples), 22050 Hz, 16-bit mono WAV (tModLoader loads .wav sounds), the way
art/junkyard/make_tar_weapon_sounds.py makes the Metal Wrench's clash:

    Assets/Sounds/Weapons/WeakSpotPing.wav   0.55 s: a sheriff's star struck true. A 3 ms click of bright noise (the
                                             strike), then two bell-like tones a fifth apart, E6 and 45 ms later B6, each
                                             its fundamental with a twin a few hertz off (so it shimmers) and two fading
                                             harmonics, both dying fast: a short reward chime that sits above the gunfire.
                                             The game varies its pitch a little and limits how often it plays.

A soft attack and a short fade at the end keep it click-free; the peak stays at -6 dBFS so it sits under vanilla's own
effects.
"""
import math
import os
import random
import struct
import wave

RATE = 22050
OUT = "Assets/Sounds/Weapons/"
# (ratio, amplitude, share of the note's decay time): the fundamental and its shimmering twin, then two harmonics
PARTIALS = ((1.0, 1.0, 1.0), (1.0035, 0.55, 0.9), (2.0, 0.3, 0.45), (3.0, 0.12, 0.25))
NOTES = ((1318.51, 0.000, 1.0, 0.16), (1975.53, 0.045, 0.85, 0.22))      # (Hz, start s, amplitude, decay s): E6, B6


def write(name, samples, peak=0.5):
    top = max(1e-9, max(abs(s) for s in samples))
    path = os.path.join(OUT, name)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s / top * peak)) * 32767)) for s in samples))
    print("wrote", path, "(%.2f s)" % (len(samples) / RATE))


def ping(length=0.55):
    rng = random.Random(11)
    n = int(RATE * length)
    out = [0.0] * n
    for f0, start, amp, decay in NOTES:
        phases = [rng.uniform(0.0, math.tau) for _ in PARTIALS]
        s0 = int(start * RATE)
        for i in range(s0, n):
            t = (i - s0) / RATE
            v = 0.0
            for (ratio, a, share), ph in zip(PARTIALS, phases):
                v += a * math.exp(-t / (decay * share)) * math.sin(math.tau * f0 * ratio * t + ph)
            ramp = min(1.0, t / 0.001)                                  # a 1 ms attack: no click of its own
            out[i] += amp * ramp * v
    # the strike: bright noise through a one-pole high-pass, 3 ms with a fast decay
    prev, hp = 0.0, 0.0
    for i in range(int(RATE * 0.003)):
        x = rng.uniform(-1.0, 1.0)
        hp = 0.9 * (hp + x - prev)
        prev = x
        out[i] += 0.9 * hp * math.exp(-i / (RATE * 0.0012))
    for i in range(int(RATE * 0.0005)):                                # a 0.5 ms fade-in: the strike starts from silence
        out[i] *= i / (RATE * 0.0005)
    fade = int(RATE * 0.03)
    for i in range(fade):
        out[-1 - i] *= i / fade
    return out


if __name__ == "__main__":
    write("WeakSpotPing.wav", ping())
