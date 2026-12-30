"""The Hellish Data Center's sounds (0.98.0). Run from the repo root:

    python -P art/helldatacenter/make_center_sounds.py

Synthesised (no samples), 22050 Hz, 16-bit mono WAV, into Assets/Sounds/Ambience/:

    CoreBeat     1.5 s  the stone's heart: two deep thumps, and a chord of the organ that is only just there behind them
    ServerHum    8 s    a loop: mains hum that beats against itself, fans, a relay now and then
    FelFire      5 s    a loop: the fire in the gate, low, crackling
    FelGateBreak 2.6 s  the seal cracks, its pieces fall, the fire goes down with a groan
Loops join without a click: their tones fit the length a whole number of times, their noise is faded into its own beginning.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bosses", "lethallearningmechanism"))
import make_mind_sounds as m  # noqa: E402

RATE, TAU = m.RATE, math.tau
m.OUT = "Assets/Sounds/Ambience/"
os.makedirs(m.OUT, exist_ok=True)


def loop(samples, fade):
    """The last `fade` seconds laid into the first."""
    n = int(RATE * fade)
    body = samples[:-n]
    for i in range(n):
        k = i / n
        body[i] = body[i] * math.sqrt(k) + samples[len(body) + i] * math.sqrt(1 - k)
    return body


def beat():
    out, low = [0.0] * int(RATE * 1.5), m.Low(160)
    rnd = random.Random(3)
    for start, deep, loud in ((0.02, 1.0, 1.0), (0.31, 1.18, 0.72)):
        phase = 0.0
        for i in range(int(RATE * 0.55)):
            t = i / RATE
            f = (34 + 44 * math.exp(-t * 22)) * deep
            phase += TAU * f / RATE
            v = math.sin(phase) + 0.35 * math.sin(phase * 2) * math.exp(-t * 14)
            v = math.tanh(v * 1.7) * math.exp(-t * 7.5) * min(1.0, t * 260)
            k = int(start * RATE) + i
            if k < len(out):
                out[k] += v * loud
    for i in range(len(out)):
        t = i / RATE
        air = low(rnd.uniform(-1, 1)) * 0.25 * math.exp(-abs(t - 0.10) * 5)
        chord = sum(math.sin(TAU * f * t) for f in (110.0, 130.8, 164.8, 196.0)) * 0.018 * math.sin(math.pi * min(1.0, t / 1.5)) ** 2
        out[i] += air + chord
    return out


def hum():
    seconds, fade = 8, 1.0
    n = int(RATE * (seconds + fade))
    rnd = random.Random(8)
    fan, hiss, whirr = m.Low(420), m.Low(2600), m.Low(900)
    clicks = [0.0] * n
    for _ in range(9):
        at, ring = rnd.randrange(int(RATE * 1.1), int(RATE * 7.9)), rnd.uniform(1400, 2600)
        for k in range(260):
            if at + k < n:
                clicks[at + k] += math.sin(TAU * ring * k / RATE) * math.exp(-k / 34) * rnd.uniform(0.5, 1.0) * 0.30
    out = []
    for i in range(n):
        t = i / RATE
        tone = 0.55 * math.sin(TAU * 55 * t) + 0.34 * math.sin(TAU * 110 * t) + 0.20 * math.sin(TAU * 110.25 * t) + 0.12 * math.sin(TAU * 165 * t) + 0.05 * math.sin(TAU * 330.125 * t)
        noise = rnd.uniform(-1, 1)
        air = fan(noise) * (0.85 + 0.15 * math.sin(TAU * 0.25 * t)) + (hiss(noise) - whirr(noise)) * 0.10 * (0.8 + 0.2 * math.sin(TAU * 6 * t))
        out.append(tone * 0.34 + air * 0.85 + clicks[i])
    return loop(out, fade)


def fire():
    seconds, fade = 5, 0.8
    n = int(RATE * (seconds + fade))
    rnd = random.Random(21)
    deep, mid = m.Low(170), m.Low(700)
    snaps = [0.0] * n
    for _ in range(46):
        at, loud, ring = rnd.randrange(0, n - 800), rnd.uniform(0.15, 0.75), rnd.uniform(500, 2400)
        for k in range(rnd.randrange(60, 420)):
            snaps[at + k] += rnd.uniform(-1, 1) * math.exp(-k / 55) * loud * (0.6 + 0.4 * math.sin(TAU * ring * k / RATE))
    out = []
    for i in range(n):
        t = i / RATE
        noise = rnd.uniform(-1, 1)
        swell = 0.75 + 0.25 * math.sin(TAU * 0.4 * t) * math.sin(TAU * 1.4 * t + 1)
        out.append(deep(noise) * 3.4 * swell + mid(noise) * 0.55 * swell + snaps[i] * 0.55)
    return loop(out, fade)


def fall():
    rnd = random.Random(5)
    n = int(RATE * 2.6)
    deep, low, glass = m.Low(230), m.Low(900), [(rnd.uniform(900, 4200), rnd.uniform(0.05, 0.9), rnd.uniform(0.12, 0.4)) for _ in range(30)]
    out, phase = [], 0.0
    for i in range(n):
        t = i / RATE
        noise = rnd.uniform(-1, 1)
        crack = noise * math.exp(-t * 26) * 1.2 + (noise * math.exp(-abs(t - 0.16) * 60) * 0.7 if t > 0.1 else 0)
        shards = sum(math.sin(TAU * f * (t - at)) * math.exp(-(t - at) * 14) * loud for f, at, loud in glass if t > at) * 0.30
        f = 92 * math.exp(-t * 0.75) + 24
        phase += TAU * f / RATE
        groan = math.tanh(m.saw(phase, 10) * 1.6) * min(1.0, t * 5) * max(0.0, 1 - t / 2.5) ** 1.3 * 0.62
        roar = (deep(noise) * 3.0 + low(noise) * 0.5) * max(0.0, 1 - t / 2.1) ** 1.6
        out.append(crack + shards + groan + roar)
    return out


for name, make, peak in (("CoreBeat", beat, 0.62), ("ServerHum", hum, 0.40), ("FelFire", fire, 0.45), ("FelGateBreak", fall, 0.60)):
    m.write(name, make(), peak, ms=5 if name in ("CoreBeat", "FelGateBreak") else 0)
