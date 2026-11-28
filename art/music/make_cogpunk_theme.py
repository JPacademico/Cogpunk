"""Deterministic procedural synthesizer for Cogpunk's main theme (Assets/Music/CogpunkTheme.wav).
Run from the repo root:

    python -P art/music/make_cogpunk_theme.py

Produces a seamless 16-bar (32.0 s at 120 BPM) stereo 16-bit PCM WAV track in D Dorian / D Harmonic Minor:
- Pocket-watch escapement tick-tock & soft boiler steam chuffs
- Resonant brass/copper bassline (root-fifth clockwork ostinato)
- Stereophonic harpsichord / music-box clockwork arpeggios
- Warm French-horn / brass lead melody entering in phrase B with counter-melody harmony
- Sample-exact seamless loop (tail of bar 16 folded into bar 1 so loop boundary has zero click)
"""
import array
import math
import os
import struct
import wave

SAMPLE_RATE = 22050
BPM = 120.0
BEAT_SEC = 60.0 / BPM          # 0.5 s per beat
BARS = 16
BEATS_PER_BAR = 4
TOTAL_BEATS = BARS * BEATS_PER_BAR  # 64 beats = 32.0 s
TAIL_BEATS = 4                      # 2.0 s reverb/release tail wrapped into start for seamless loop
LOOP_SAMPLES = int(round(TOTAL_BEATS * BEAT_SEC * SAMPLE_RATE))
TAIL_SAMPLES = int(round(TAIL_BEATS * BEAT_SEC * SAMPLE_RATE))
RENDER_SAMPLES = LOOP_SAMPLES + TAIL_SAMPLES

TABLE_SIZE = 4096
TWO_PI = 2.0 * math.pi


def make_table(harmonics):
    """Build a normalized single-cycle wavetable from (harmonic_num, amplitude, phase) tuples."""
    tbl = [0.0] * TABLE_SIZE
    for n, amp, ph in harmonics:
        for i in range(TABLE_SIZE):
            tbl[i] += amp * math.sin(TWO_PI * n * (i / TABLE_SIZE) + ph)
    peak = max(abs(x) for x in tbl) or 1.0
    return [x / peak for x in tbl]


# Instrument wavetables
BRASS_TBL = make_table([
    (1, 1.00, 0.0), (2, 0.72, 0.2), (3, 0.52, 0.0), (4, 0.34, 0.4),
    (5, 0.20, 0.1), (6, 0.11, 0.0), (7, 0.06, 0.3),
])
PLUCK_TBL = make_table([
    (1, 1.00, 0.0), (2, 0.58, 0.0), (3, 0.36, 0.5), (4, 0.22, 0.1),
    (5, 0.14, 0.0), (6, 0.09, 0.2), (8, 0.05, 0.0),
])
BASS_TBL = make_table([
    (1, 1.00, 0.0), (2, 0.65, 0.1), (3, 0.30, 0.0), (4, 0.12, 0.2),
])
CHIME_TBL = make_table([
    (1, 1.00, 0.0), (2, 0.25, 0.0), (3, 0.45, 0.2), (5, 0.18, 0.4),
])


def midi_freq(note):
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))


def add_note(buf_l, buf_r, tbl, start_beat, dur_beat, midi, vol, pan=0.0,
             attack=0.02, decay_rate=2.5, vibrato_hz=0.0, vibrato_depth=0.0):
    """Render one note into stereo float buffers."""
    s0 = int(round(start_beat * BEAT_SEC * SAMPLE_RATE))
    n_samp = int(round(dur_beat * BEAT_SEC * SAMPLE_RATE))
    if s0 >= RENDER_SAMPLES or n_samp <= 0:
        return
    s1 = min(RENDER_SAMPLES, s0 + n_samp)
    freq = midi_freq(midi)
    step_base = freq * TABLE_SIZE / SAMPLE_RATE
    gain_l = vol * math.cos((pan + 1.0) * math.pi * 0.25)
    gain_r = vol * math.sin((pan + 1.0) * math.pi * 0.25)

    att_samp = max(1, int(attack * SAMPLE_RATE))
    rel_samp = max(1, min(n_samp // 3, int(0.08 * SAMPLE_RATE)))
    phase = 0.0
    inv_sr = 1.0 / SAMPLE_RATE
    mask = TABLE_SIZE - 1

    for i in range(s1 - s0):
        t = i * inv_sr
        if i < att_samp:
            env = i / att_samp
        else:
            env = math.exp(-decay_rate * (t - attack))
        rem = n_samp - i
        if rem < rel_samp:
            env *= rem / rel_samp

        if vibrato_depth > 0.0 and t > 0.12:
            vib = 1.0 + vibrato_depth * math.sin(TWO_PI * vibrato_hz * (t - 0.12))
            step = step_base * vib
        else:
            step = step_base

        idx = int(phase) & mask
        val = tbl[idx] * env
        pos = s0 + i
        buf_l[pos] += val * gain_l
        buf_r[pos] += val * gain_r
        phase += step


def add_tick(buf_l, buf_r, beat, accent=False, pan=0.0):
    """Crisp mechanical pocket-watch escapement click."""
    s0 = int(round(beat * BEAT_SEC * SAMPLE_RATE))
    dur = int(0.032 * SAMPLE_RATE)
    f1 = 2350.0 if accent else 1820.0
    f2 = 3680.0 if accent else 2910.0
    vol = 0.085 if accent else 0.052
    gain_l = vol * math.cos((pan + 1.0) * math.pi * 0.25)
    gain_r = vol * math.sin((pan + 1.0) * math.pi * 0.25)
    for i in range(min(dur, RENDER_SAMPLES - s0)):
        t = i / SAMPLE_RATE
        env = math.exp(-115.0 * t)
        v = (0.65 * math.sin(TWO_PI * f1 * t) + 0.35 * math.sin(TWO_PI * f2 * t)) * env
        buf_l[s0 + i] += v * gain_l
        buf_r[s0 + i] += v * gain_r


def add_steam_chuff(buf_l, buf_r, beat, dur_beat=0.35, vol=0.045, pan=0.0):
    """Filtered deterministic pseudo-noise steam valve breath."""
    s0 = int(round(beat * BEAT_SEC * SAMPLE_RATE))
    n_samp = int(round(dur_beat * BEAT_SEC * SAMPLE_RATE))
    gain_l = vol * math.cos((pan + 1.0) * math.pi * 0.25)
    gain_r = vol * math.sin((pan + 1.0) * math.pi * 0.25)
    state = 0x5A17C3 + int(beat * 97)
    lp = 0.0
    hp_prev = 0.0
    att = max(1, int(0.025 * SAMPLE_RATE))
    for i in range(min(n_samp, RENDER_SAMPLES - s0)):
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        white = (state / 1073741824.0) - 1.0
        lp = lp * 0.72 + white * 0.28
        band = lp - hp_prev * 0.88
        hp_prev = lp
        env = (i / att) if i < att else math.exp(-9.5 * ((i - att) / SAMPLE_RATE))
        v = band * env
        buf_l[s0 + i] += v * gain_l
        buf_r[s0 + i] += v * gain_r


def synthesize():
    buf_l = [0.0] * RENDER_SAMPLES
    buf_r = [0.0] * RENDER_SAMPLES

    # Chord progression (16 bars in D minor / D Dorian):
    # Bars 0-3 (Intro clockwork): Dm  | C/D | Bbmaj7 | A7
    # Bars 4-7 (Theme A):         Dm  | F   | Gm7    | A7
    # Bars 8-11 (Theme B soar):   Bb  | C   | Dm     | G/B -> A7
    # Bars 12-15 (Resolution):    Dm  | Bb  | Gm6    | A7sus4 -> A7
    chords = [
        # (bass_midi, [arp4_midis])
        (38, [50, 57, 62, 65]),   # 0: Dm
        (38, [48, 55, 60, 64]),   # 1: C/D
        (34, [46, 53, 58, 62]),   # 2: Bb
        (33, [45, 52, 57, 61]),   # 3: A7
        (38, [50, 57, 62, 65]),   # 4: Dm
        (41, [53, 57, 60, 65]),   # 5: F
        (43, [55, 58, 62, 67]),   # 6: Gm7
        (33, [49, 55, 57, 64]),   # 7: A7
        (34, [46, 53, 58, 62]),   # 8: Bb
        (36, [48, 55, 60, 64]),   # 9: C
        (38, [50, 57, 62, 65]),   # 10: Dm
        (33, [47, 55, 59, 61]),   # 11: G -> A7
        (38, [50, 57, 62, 65]),   # 12: Dm
        (34, [46, 53, 58, 62]),   # 13: Bb
        (43, [52, 55, 58, 62]),   # 14: Gm6
        (33, [45, 52, 57, 61]),   # 15: A7
    ]

    arp_pattern = [0, 1, 2, 3, 2, 1, 3, 2]

    for bar, (bass, arp) in enumerate(chords):
        b0 = bar * 4.0

        # 1. Clockwork tick-tock on eighth notes + steam chuff on beats 2 & 4
        for eighth in range(8):
            bt = b0 + eighth * 0.5
            add_tick(buf_l, buf_r, bt, accent=(eighth % 2 == 0), pan=-0.28 if eighth % 2 == 0 else 0.28)
        if bar >= 2:
            add_steam_chuff(buf_l, buf_r, b0 + 1.0, dur_beat=0.30, vol=0.042, pan=-0.18)
            add_steam_chuff(buf_l, buf_r, b0 + 3.0, dur_beat=0.36, vol=0.050, pan=0.18)

        # 2. Boiler bass ostinato (beats 1, 2.5, 3, 4)
        bass_vol = 0.20 if bar < 4 else 0.25
        add_note(buf_l, buf_r, BASS_TBL, b0 + 0.0, 1.35, bass, bass_vol, pan=0.0, attack=0.015, decay_rate=1.8)
        add_note(buf_l, buf_r, BASS_TBL, b0 + 1.5, 0.45, bass + 12, bass_vol * 0.72, pan=0.0, attack=0.012, decay_rate=3.2)
        add_note(buf_l, buf_r, BASS_TBL, b0 + 2.0, 0.90, bass + 7, bass_vol * 0.85, pan=0.0, attack=0.015, decay_rate=2.2)
        add_note(buf_l, buf_r, BASS_TBL, b0 + 3.0, 0.90, bass, bass_vol * 0.80, pan=0.0, attack=0.015, decay_rate=2.2)

        # 3. Harpsichord / music-box clockwork arpeggio (eighth notes)
        for eighth, idx in enumerate(arp_pattern):
            bt = b0 + eighth * 0.5
            pan = -0.35 + 0.22 * (idx % 4)
            note = arp[idx]
            if bar == 15 and eighth < 4 and idx == 3:
                note = 62  # A7sus4 -> A7 resolution on beat 3!
            add_note(buf_l, buf_r, PLUCK_TBL, bt, 0.65, note, 0.135, pan=pan, attack=0.006, decay_rate=4.2)
            if eighth in (0, 4):
                add_note(buf_l, buf_r, CHIME_TBL, bt, 1.1, note + 12, 0.055, pan=-pan, attack=0.004, decay_rate=3.4)

    # 4. Expressive Brass Horn Melody & Counter-Melody
    # Each tuple: (start_beat, dur_beat, midi_note, vol)
    melody = [
        # Intro bell motif (bars 2-3)
        (8.0, 1.5, 74, 0.10), (9.5, 0.5, 76, 0.09), (10.0, 2.0, 77, 0.11),
        (12.0, 3.5, 76, 0.11),

        # Phrase A (bars 4-7): Noble clockwork theme in D minor
        (16.0, 1.5, 62, 0.22), (17.5, 0.5, 65, 0.19), (18.0, 1.0, 69, 0.23), (19.0, 1.0, 67, 0.20),
        (20.0, 1.5, 65, 0.22), (21.5, 0.5, 69, 0.20), (22.0, 2.0, 72, 0.24),
        (24.0, 1.5, 70, 0.23), (25.5, 0.5, 69, 0.20), (26.0, 1.0, 67, 0.22), (27.0, 1.0, 65, 0.20),
        (28.0, 2.5, 64, 0.23), (30.5, 1.5, 61, 0.20),

        # Phrase B (bars 8-11): Soaring steampunk horizon
        (32.0, 1.5, 70, 0.25), (33.5, 0.5, 72, 0.22), (34.0, 1.5, 74, 0.26), (35.5, 0.5, 77, 0.23),
        (36.0, 1.5, 76, 0.25), (37.5, 0.5, 74, 0.22), (38.0, 2.0, 72, 0.25),
        (40.0, 1.5, 74, 0.26), (41.5, 0.5, 76, 0.23), (42.0, 1.5, 77, 0.27), (43.5, 0.5, 74, 0.22),
        (44.0, 2.0, 71, 0.24), (46.0, 2.0, 73, 0.25),

        # Phrase C (bars 12-15): Cadence & return to clockwork loop
        (48.0, 1.5, 74, 0.26), (49.5, 0.5, 69, 0.21), (50.0, 1.5, 65, 0.23), (51.5, 0.5, 67, 0.21),
        (52.0, 1.5, 70, 0.24), (53.5, 0.5, 69, 0.21), (54.0, 2.0, 65, 0.23),
        (56.0, 1.5, 67, 0.23), (57.5, 0.5, 65, 0.21), (58.0, 1.0, 64, 0.22), (59.0, 1.0, 62, 0.21),
        (60.0, 2.0, 62, 0.24), (62.0, 2.0, 61, 0.22),
    ]
    for st, dur, note, vol in melody:
        tbl = CHIME_TBL if st < 16.0 else BRASS_TBL
        add_note(buf_l, buf_r, tbl, st, dur, note, vol, pan=0.12,
                 attack=0.045 if st >= 16.0 else 0.008,
                 decay_rate=0.65 if st >= 16.0 else 2.2,
                 vibrato_hz=5.2, vibrato_depth=0.0035 if st >= 16.0 else 0.0)

    # Warm lower brass harmony in Phrase B & C (bars 8-15)
    harmony = [
        (32.0, 4.0, 62, 0.13), (36.0, 4.0, 64, 0.13),
        (40.0, 4.0, 65, 0.14), (44.0, 2.0, 62, 0.13), (46.0, 2.0, 64, 0.14),
        (48.0, 4.0, 62, 0.13), (52.0, 4.0, 58, 0.13),
        (56.0, 4.0, 55, 0.12), (60.0, 2.0, 57, 0.13), (62.0, 2.0, 57, 0.12),
    ]
    for st, dur, note, vol in harmony:
        add_note(buf_l, buf_r, BRASS_TBL, st, dur, note, vol, pan=-0.22,
                 attack=0.06, decay_rate=0.55, vibrato_hz=4.8, vibrato_depth=0.0025)

    # 5. Simple stereo room echo (2 taps: 187 ms & 375 ms = dotted-16th & dotted-8th)
    d1 = int(0.1875 * SAMPLE_RATE)
    d2 = int(0.3750 * SAMPLE_RATE)
    out_l = [0.0] * LOOP_SAMPLES
    out_r = [0.0] * LOOP_SAMPLES
    for i in range(RENDER_SAMPLES):
        vl = buf_l[i] + (buf_r[i - d1] * 0.22 if i >= d1 else 0.0) + (buf_l[i - d2] * 0.12 if i >= d2 else 0.0)
        vr = buf_r[i] + (buf_l[i - d1] * 0.22 if i >= d1 else 0.0) + (buf_r[i - d2] * 0.12 if i >= d2 else 0.0)
        target = i % LOOP_SAMPLES
        out_l[target] += vl
        out_r[target] += vr

    # Soft limiter & 16-bit PCM interleaving
    peak = max(max(abs(x) for x in out_l), max(abs(x) for x in out_r), 1e-6)
    norm = 0.88 / peak
    pcm = array.array("h", [0] * (LOOP_SAMPLES * 2))
    for i in range(LOOP_SAMPLES):
        sl = int(round(math.tanh(out_l[i] * norm * 1.15) * 30000.0))
        sr = int(round(math.tanh(out_r[i] * norm * 1.15) * 30000.0))
        pcm[2 * i] = max(-32767, min(32767, sl))
        pcm[2 * i + 1] = max(-32767, min(32767, sr))

    out_path = os.path.join(os.getcwd(), "Assets", "Music", "CogpunkTheme.wav")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    print(f"wrote {out_path} ({os.path.getsize(out_path) / 1024:.1f} KB, {LOOP_SAMPLES / SAMPLE_RATE:.2f}s stereo)")


if __name__ == "__main__":
    synthesize()
