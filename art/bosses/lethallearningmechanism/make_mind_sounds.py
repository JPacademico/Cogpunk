"""The Lethal Learning Mechanism's sounds (0.87.0). Run from the repo root:

    python -P art/bosses/lethallearningmechanism/make_mind_sounds.py

Synthesised (no samples), 22050 Hz, 16-bit mono WAV, into Assets/Sounds/Bosses/:

    MindBoot      1.7 s  relays, then a machine that starts: a hum that comes up, a run of tones that finds its note
    MindGlitch    0.34 s a tape torn: steps of noise and of square waves, a new one every few ms
    MindLaugh     1.1 s  five short falling "ha"s out of a buzzing throat (a saw wave through two resonances), ring-modulated
    MindCharge    0.95 s a sweep that climbs and trembles faster and faster
    MindRoar      1.7 s  a deep torn saw under noise, beating against itself
    MindShutdown  1.7 s  a tone that runs down like a disc whose power is gone, and the click at the end

Short fades at every edge keep them click-free; peaks at -6 dBFS, as the Mech Army's.
"""
import math
import os
import random
import struct
import wave

RATE, OUT = 22050, "Assets/Sounds/Bosses/"
TAU = math.tau


def write(name, s, peak=0.5, ms=5):
    n = int(RATE * ms / 1000)
    for i in range(min(n, len(s) // 2)):
        s[i] *= i / n
        s[-1 - i] *= i / n
    top = max(1e-9, max(abs(v) for v in s))
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v / top * peak)) * 32767)) for v in s))
    print("%s.wav %.2f s" % (name, len(s) / RATE))


def saw(phase, harmonics):
    return sum(math.sin(phase * k) / k for k in range(1, harmonics + 1)) * 0.6


def square(phase, harmonics):
    return sum(math.sin(phase * k) / k for k in range(1, 2 * harmonics, 2)) * 1.2


class Low:
    """One pole: what is above the cut goes."""

    def __init__(self, cut):
        self.k, self.y = 1 - math.exp(-TAU * cut / RATE), 0.0

    def __call__(self, x):
        self.y += (x - self.y) * self.k
        return self.y


class Ring:
    """A resonance."""

    def __init__(self, hz, wide):
        r = math.exp(-math.pi * wide / RATE)
        self.a, self.b, self.g, self.y1, self.y2 = 2 * r * math.cos(TAU * hz / RATE), -r * r, (1 - r) * 2, 0.0, 0.0

    def __call__(self, x):
        y = self.g * x + self.a * self.y1 + self.b * self.y2
        self.y1, self.y2 = y, self.y1
        return y


def boot():
    rng, out, phase, hum = random.Random(3), [0.0] * int(RATE * 1.7), 0.0, 0.0
    for at in (0.0, 0.11, 0.17, 0.42):                                # relays
        for i in range(int(RATE * 0.03)):
            out[int(at * RATE) + i] += rng.uniform(-1, 1) * math.exp(-i / 60.0) * 0.9 + math.sin(i * 0.33) * math.exp(-i / 90.0) * 0.6
    notes = [196, 262, 330, 247, 392, 330, 523, 494, 523]
    for i in range(len(out)):
        t = i / RATE
        hum += TAU * (48 + 34 * min(1.0, t / 1.2)) / RATE
        out[i] += saw(hum, 9) * 0.34 * min(1.0, t / 0.9) * (1.0 - max(0.0, t - 1.35) / 0.35)
        if t > 0.45:
            k = min(len(notes) - 1, int((t - 0.45) / 0.075))
            since = (t - 0.45) - k * 0.075
            phase += TAU * notes[k] * 2 / RATE
            out[i] += square(phase, 6) * 0.42 * (math.exp(-since * (18 if k < len(notes) - 1 else 3.2)))
    return out


def glitch():
    rng, out, low = random.Random(11), [], Low(7000)
    while len(out) < int(RATE * 0.34):
        kind, hz, n = rng.random(), rng.choice((90, 140, 310, 620, 1240, 2300)), int(RATE * rng.uniform(0.006, 0.030))
        loud, held, step = rng.uniform(0.35, 1.0), 0.0, rng.choice((1, 3, 6, 11))
        for i in range(n):
            if i % step == 0:
                held = rng.uniform(-1, 1) if kind < 0.45 else math.copysign(1.0, math.sin(TAU * hz * i / RATE)) if kind < 0.9 else 0.0
            out.append(low(held * loud))
    fall = len(out)
    return [v * (1 - 0.7 * i / fall) for i, v in enumerate(out)]


def laugh():
    out, phase, a, b = [], 0.0, Ring(620, 110), Ring(1180, 160)
    lens = (0.17, 0.15, 0.15, 0.16, 0.30)
    for k, n in enumerate(lens):
        total = int(RATE * n)
        for i in range(total):
            u, t = i / total, len(out) / RATE
            hz = (196 - k * 13) * (1.0 - 0.26 * u)
            phase += TAU * hz / RATE
            env = min(1.0, u / 0.10) * max(0.0, 1.0 - u / (0.74 if k < 4 else 0.95)) ** 0.8
            v = saw(phase, 24) * env
            out.append((a(v) * 1.5 + b(v) + v * 0.22) * (0.72 + 0.28 * math.sin(TAU * 73 * t)))
    return out


def charge():
    out, phase, wobble = [], 0.0, 0.0
    total = int(RATE * 0.95)
    for i in range(total):
        u = i / total
        phase += TAU * (110 * (13.0 ** u)) / RATE
        wobble += TAU * (7 + 34 * u * u) / RATE
        out.append((square(phase, 5) * 0.6 + math.sin(phase * 2.01) * 0.5) * (0.62 + 0.38 * math.sin(wobble)) * (0.18 + 0.82 * u) * (1.0 if u < 0.94 else (1 - u) / 0.06))
    return out


def roar():
    rng, out, p, q, low, chest = random.Random(5), [], 0.0, 0.0, Low(2600), Ring(260, 150)
    total = int(RATE * 1.7)
    for i in range(total):
        u = i / total
        hz = 74 + 46 * math.sin(math.pi * min(1.0, u * 1.25)) - 22 * u
        p += TAU * hz * (1 + 0.05 * math.sin(TAU * 27 * i / RATE)) / RATE
        q += TAU * hz * 1.493 / RATE
        v = saw(p, 26) + 0.7 * saw(q, 18) + rng.uniform(-1, 1) * 0.55
        v = math.tanh(v * 2.6)
        env = min(1.0, u / 0.05) * (1.0 if u < 0.55 else max(0.0, 1 - (u - 0.55) / 0.45) ** 1.4)
        out.append((low(v) + chest(v) * 1.2) * env * (0.8 + 0.2 * math.sin(TAU * 41 * i / RATE)))
    return out


def shutdown():
    out, p, low = [], 0.0, Low(5200)
    total = int(RATE * 1.7)
    for i in range(total):
        u = i / total
        p += TAU * (24 + 560 * (1 - min(1.0, u / 0.9)) ** 2.1) / RATE
        out.append(low(square(p, 9) * 0.55 + saw(p * 0.5, 9) * 0.6) * (1.0 if u < 0.62 else max(0.0, 1 - (u - 0.62) / 0.28)) * (0.86 + 0.14 * math.sin(p * 0.03)))
    at = int(total * 0.93)
    for i in range(int(RATE * 0.03)):
        out[at + i] += math.sin(i * 0.5) * math.exp(-i / 45.0) * 0.8
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, make in (("MindBoot", boot), ("MindGlitch", glitch), ("MindLaugh", laugh), ("MindCharge", charge), ("MindRoar", roar), ("MindShutdown", shutdown)):
        write(name, make())
