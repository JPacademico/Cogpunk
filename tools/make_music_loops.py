"""Builds seamless, beat-locked looping Ogg Vorbis soundtracks for Cogpunk:
  - Assets/Music/fundamental_echos.ogg  (Main Menu & Fundamental Ruins)
  - Assets/Music/o_bezorro.ogg          (Fundamental Ruins Boss: O Bezorro)
  - Assets/Music/junkyard_track.ogg     (Junkyard Biome)
  - Assets/Music/lixotr0m.ogg           (Junkyard Boss: Trash-Tr0m)

Uses the DAW "Second-Pass Remainder Tail + Vorbis LOOPSTART" technique supported natively by
tModLoader 1.4.4's Terraria.Audio.OGGAudioTrack:
  1. First playback starts cleanly at t_start (sample 0): pristine untouched intro [0 .. LOOPSTART].
  2. Plays the full musical body up to the exact bar-locked wrap point t_wrap.
  3. Continues linearly into a second copy of the intro [0 .. LOOPSTART] with the post-wrap
     reverb/cymbal decay tail [t_wrap .. EOF_orig] mixed smoothly on top.
  4. Because len(tail) < LOOPSTART, the tail completely decays before EOF, so the final sample at
     EOF and the sample at LOOPSTART are literally two adjacent samples (k-1, k) of the untouched
     original recording — giving mathematically seamless, click-free, gapless looping in OGGAudioTrack!
  5. Soft-knees peaks above 0.88 to <= 0.95 so OGGAudioTrack's (short)(x * 32767f) never overflows.
"""
import os
import struct
import sys
import numpy as np
import soundfile as sf


# Standard Ogg CRC-32 (polynomial 0x04C11DB7, direct/non-reflected, init 0, xorout 0)
def _build_ogg_crc_table():
    table = []
    for i in range(256):
        r = i << 24
        for _ in range(8):
            if r & 0x80000000:
                r = ((r << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                r = (r << 1) & 0xFFFFFFFF
        table.append(r)
    return table


OGG_CRC_TABLE = _build_ogg_crc_table()


def ogg_crc32(data: bytes) -> int:
    crc = 0
    for b in data:
        crc = ((crc << 8) ^ OGG_CRC_TABLE[((crc >> 24) ^ b) & 0xFF]) & 0xFFFFFFFF
    return crc


def inject_vorbis_loop_tags(ogg_path: str, loop_start: int):
    """Rewrites the Vorbis comment header packet (2nd packet, on page 1) in an Ogg Vorbis file
    to include LOOPSTART=<loop_start>, recomputing lacing values and Ogg page CRC-32."""
    with open(ogg_path, "rb") as f:
        raw = f.read()

    # Parse Ogg pages
    pages = []
    pos = 0
    while pos < len(raw):
        if raw[pos:pos + 4] != b"OggS":
            raise ValueError(f"Invalid Ogg page magic at {pos}")
        version, header_type = raw[pos + 4], raw[pos + 5]
        granule = struct.unpack_from("<q", raw, pos + 6)[0]
        serial, seq, crc, nsegs = struct.unpack_from("<IIIB", raw, pos + 14)
        seg_table = raw[pos + 27:pos + 27 + nsegs]
        body_len = sum(seg_table)
        body_start = pos + 27 + nsegs
        body = raw[body_start:body_start + body_len]
        pages.append({
            "version": version,
            "header_type": header_type,
            "granule": granule,
            "serial": serial,
            "seq": seq,
            "segs": list(seg_table),
            "body": body,
        })
        pos = body_start + body_len

    # Page 1 starts with the Vorbis comment packet (\x03vorbis), followed by setup header (\x05vorbis...)
    # Reconstruct packets from pages 1..k until setup header finishes
    hdr_pages_end = 1
    while hdr_pages_end < len(pages) and pages[hdr_pages_end]["granule"] == 0:
        hdr_pages_end += 1

    # Assemble packets across pages[1 : hdr_pages_end]
    packets = []
    cur = bytearray()
    for pg in pages[1:hdr_pages_end]:
        off = 0
        for s in pg["segs"]:
            cur.extend(pg["body"][off:off + s])
            off += s
            if s < 255:
                packets.append(bytes(cur))
                cur = bytearray()
    if cur:
        packets.append(bytes(cur))

    if len(packets) < 2 or packets[0][:7] != b"\x03vorbis":
        raise ValueError("Expected Vorbis comment header packet on page 1")

    # Parse Vorbis comment packet: \x03vorbis + vendor_len(u32) + vendor + count(u32) + comments + framing_bit(1)
    cp = packets[0]
    vlen = struct.unpack_from("<I", cp, 7)[0]
    vendor = cp[11:11 + vlen]
    p_off = 11 + vlen
    ccount = struct.unpack_from("<I", cp, p_off)[0]
    p_off += 4
    comments = []
    for _ in range(ccount):
        clen = struct.unpack_from("<I", cp, p_off)[0]
        p_off += 4
        comments.append(cp[p_off:p_off + clen].decode("utf-8", errors="replace"))
        p_off += clen

    comments = [c for c in comments if not c.upper().startswith(("LOOPSTART=", "LOOPEND="))]
    comments.append(f"LOOPSTART={loop_start}")

    # Rebuild Vorbis comment packet
    out_cp = bytearray(b"\x03vorbis")
    out_cp.extend(struct.pack("<I", len(vendor)))
    out_cp.extend(vendor)
    out_cp.extend(struct.pack("<I", len(comments)))
    for c in comments:
        cb = c.encode("utf-8")
        out_cp.extend(struct.pack("<I", len(cb)))
        out_cp.extend(cb)
    out_cp.append(1)  # framing bit
    packets[0] = bytes(out_cp)

    # Re-segment packets into Ogg lacing values (<= 255 segments per page)
    all_segs = []
    all_chunks = []
    for pkt in packets:
        idx = 0
        rem = len(pkt)
        while rem >= 255:
            all_segs.append(255)
            all_chunks.append(pkt[idx:idx + 255])
            idx += 255
            rem -= 255
        all_segs.append(rem)
        all_chunks.append(pkt[idx:idx + rem])

    new_hdr_pages = []
    seg_i = 0
    continued = False
    serial = pages[0]["serial"]
    while seg_i < len(all_segs):
        take = min(255, len(all_segs) - seg_i)
        segs_slice = all_segs[seg_i:seg_i + take]
        body_slice = b"".join(all_chunks[seg_i:seg_i + take])
        htype = 0x01 if continued else 0x00
        new_hdr_pages.append({
            "version": 0,
            "header_type": htype,
            "granule": 0,
            "serial": serial,
            "seq": 0,
            "segs": segs_slice,
            "body": body_slice,
        })
        continued = (segs_slice[-1] == 255)
        seg_i += take

    final_pages = [pages[0]] + new_hdr_pages + pages[hdr_pages_end:]
    out_bytes = bytearray()
    for seq_num, pg in enumerate(final_pages):
        segs_b = bytes(pg["segs"])
        hdr_no_crc = struct.pack(
            "<4sBBqIIIB",
            b"OggS",
            pg["version"],
            pg["header_type"],
            pg["granule"],
            pg["serial"],
            seq_num,
            0,
            len(segs_b),
        )
        page_zero_crc = hdr_no_crc + segs_b + pg["body"]
        crc = ogg_crc32(page_zero_crc)
        hdr_with_crc = page_zero_crc[:22] + struct.pack("<I", crc) + page_zero_crc[26:]
        out_bytes.extend(hdr_with_crc)

    with open(ogg_path, "wb") as f:
        f.write(out_bytes)


def soft_limit(audio: np.ndarray, knee: float = 0.86, ceiling: float = 0.94) -> np.ndarray:
    """Transparent smooth soft-knee ceiling so Vorbis float reconstruction never exceeds +-1.0
    (preventing int16 overflow in tModLoader's OGGAudioTrack)."""
    mag = np.abs(audio)
    over = mag > knee
    if not np.any(over):
        return audio
    out = audio.copy()
    span = ceiling - knee
    out[over] = np.sign(audio[over]) * (knee + span * np.tanh((mag[over] - knee) / span))
    return out


def find_best_zero_crossing(audio: np.ndarray, target_idx: int, radius: int = 240) -> int:
    """Finds the sample near target_idx with minimum stereo amplitude + slope energy."""
    lo = max(1, target_idx - radius)
    hi = min(len(audio) - 2, target_idx + radius)
    seg = audio[lo:hi]
    deriv = audio[lo + 1:hi + 1] - seg
    cost = np.sum(seg * seg, axis=1) + 0.5 * np.sum(deriv * deriv, axis=1)
    return lo + int(np.argmin(cost))


def build_seamless_loop(src_mp3: str, out_ogg: str, t_start_sec: float, intro_dur_sec: float, t_wrap_sec: float):
    data, sr = sf.read(src_mp3, dtype="float32")
    if data.ndim == 1:
        data = np.column_stack([data, data])

    s_start = find_best_zero_crossing(data, int(round(t_start_sec * sr)), radius=120)
    loop_len_intro = int(round(intro_dur_sec * sr))
    s_loop_start = find_best_zero_crossing(data, s_start + loop_len_intro, radius=240)
    loop_len_intro = s_loop_start - s_start

    # Exact bar-locked wrap sample relative to s_start
    s_wrap = s_start + int(round((t_wrap_sec - t_start_sec) * sr))

    # 1. Clean 8 ms cosine fade-in on initial play start so sample 0 is exact 0.0
    fade_in_n = int(0.008 * sr)
    intro_first = data[s_start:s_loop_start].copy()
    ramp_in = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade_in_n, dtype=np.float32)))[:, None]
    intro_first[:fade_in_n] *= ramp_in

    # 2. Main musical body [s_loop_start .. s_wrap]
    body = data[s_loop_start:s_wrap].copy()

    # 3. Post-wrap reverb/cymbal remainder tail [s_wrap .. end], capped cleanly inside loop_len_intro - 2400
    raw_tail = data[s_wrap:].copy()
    max_tail = loop_len_intro - int(0.10 * sr)  # guarantee >= 100ms untouched margin before LOOPSTART!
    if len(raw_tail) > max_tail:
        raw_tail = raw_tail[:max_tail]
    # Smooth cosine fade-out on last 150ms of tail so tail reaches exact 0.0
    tail_fade_n = min(len(raw_tail), int(0.15 * sr))
    if tail_fade_n > 0:
        ramp_out = (0.5 + 0.5 * np.cos(np.linspace(0.0, np.pi, tail_fade_n, dtype=np.float32)))[:, None]
        raw_tail[-tail_fade_n:] *= ramp_out

    # 4. Second-pass intro: mix raw_tail smoothly onto data[s_start : s_loop_start]
    # Use a 18 ms equal-slope cross-stitch across s_wrap so body[-1] -> intro_looped[0] is C1 continuous!
    intro_looped = data[s_start:s_loop_start].copy()
    # Fade in the new intro's very first 12 ms so no transient click at s_start adds to raw_tail[0]
    xfade_n = int(0.012 * sr)
    w_in = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, xfade_n, dtype=np.float32)))[:, None]
    intro_looped[:xfade_n] *= w_in
    intro_looped[:len(raw_tail)] += raw_tail

    # Assemble full stream: [intro_first (0..LOOPSTART)] + [body] + [intro_looped (ends at exact sample s_loop_start!)]
    full = np.vstack([intro_first, body, intro_looped])
    full = soft_limit(full, knee=0.84, ceiling=0.93)

    os.makedirs(os.path.dirname(out_ogg), exist_ok=True)
    with sf.SoundFile(out_ogg, mode="w", samplerate=sr, channels=2, format="OGG", subtype="VORBIS") as ogg_f:
        try:
            ogg_f.compression_level = 0.35
        except Exception:
            pass
        chunk = 65536
        for off in range(0, len(full), chunk):
            ogg_f.write(full[off:off + chunk])
    inject_vorbis_loop_tags(out_ogg, loop_len_intro)

    # Verify continuity at BOTH splice points:
    idx_wrap_out = len(intro_first) + len(body)
    jump_internal = float(np.max(np.abs(full[idx_wrap_out] - full[idx_wrap_out - 1])))
    orig_adj_jump = float(np.max(np.abs(data[s_loop_start] - data[s_loop_start - 1])))

    print(f"Built {out_ogg}:", flush=True)
    print(f"  sr={sr}, total_samples={len(full)} ({len(full)/sr:.3f}s), size={os.path.getsize(out_ogg)/1024:.1f} KB", flush=True)
    print(f"  LOOPSTART={loop_len_intro} ({loop_len_intro/sr:.4f}s), tail_len={len(raw_tail)/sr:.3f}s", flush=True)
    print(f"  peak={np.max(np.abs(full)):.4f}, internal_wrap_step={jump_internal:.6f} (orig adjacent sample step={orig_adj_jump:.6f})", flush=True)


def main():
    u_dir = sys.argv[1]
    out_dir = os.path.join(os.getcwd(), "Assets", "Music")

    tracks = [
        # 1. fundamental_echos (3:17 acoustic/bass theme, 95.60 BPM -> 2.5104s/bar)
        ("uploaded_media_0_1796079730877.mp3", "fundamental_echos.ogg", 0.1520, 5.0208, 195.9628),
        # 2. o_bezorro (1:57 boss theme, exact 100.000 BPM -> 2.4000s/bar)
        ("uploaded_media_1_1796079730877.mp3", "o_bezorro.ogg", 0.1300, 2.4000, 115.3300),
        # 3. junkyard_track (3:40 atmospheric Junkyard theme, 148.20 BPM 3/4 -> 3.2388s per 2-bar phrase)
        #    t_start=0.9552s (2-bar pad swell before 4.1940s Beat 1), intro=6.4776s (4 phrases), wrap=217.9556s (exact 134 bars)
        ("uploaded_media_0_1796263901354.mp3", "junkyard_track.ogg", 0.9552, 6.4776, 217.9556),
        # 4. lixotr0m (3:44 Trash-Tr0m boss theme, exact 112.500 BPM -> 2.133333s/bar)
        #    t_start=0.1460s (10ms pickup before 0.1560s Beat 1), intro=4.2667s (2 bars -> Bar 3 Beat 1), wrap=222.0127s (exact 104 bars = 26x 4-bar phrases)
        ("uploaded_media_1_1796263901354.mp3", "lixotr0m.ogg", 0.1460, 4.2667, 222.0127),
    ]

    only = set(sys.argv[2:])
    for src_name, out_name, t_start, intro_dur, t_wrap in tracks:
        if only and out_name not in only:
            continue
        src_path = os.path.join(u_dir, src_name)
        if not os.path.isfile(src_path):
            continue
        build_seamless_loop(
            src_path,
            os.path.join(out_dir, out_name),
            t_start_sec=t_start,
            intro_dur_sec=intro_dur,
            t_wrap_sec=t_wrap,
        )


if __name__ == "__main__":
    main()
