"""Master Audio Timeline & Sync Map Builder for PSD UAS Visualization Video.

Reads staged CFR clips (clip1_raw.mp4 .. clip4_raw.mp4), cleans presenter audio,
tightens long dead silences without altering speech speed, splices the 5 real
WAV audio demos at exact [PUTAR] pauses (with safe attenuation on G_nmp), adds
minimal ambient bed (ducked completely during WAV demos) + subtle UI SFX, and
writes:
  - outputs/video/_uas_stage/master_audio.wav
  - outputs/video/_uas_stage/timeline_map.json
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
import soundfile as sf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STAGE_DIR = PROJECT_ROOT / "outputs" / "video" / "_uas_stage"
AUDIO_OUT_DIR = PROJECT_ROOT / "outputs" / "audio"
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 24
SR = 48000

# Verified Part boundaries in source clip seconds
# (clip_id, src_start, src_end, part_num, part_title)
PART_SOURCES: list[tuple[int, float, float, int, str]] = [
    (1, 0.00, 31.60, 1, "Pembuka & Pengenalan Masalah"),
    (1, 31.60, 94.40, 2, "Transformasi Z, Pole, Zero, & ROC"),
    (1, 94.40, 160.60, 3, "Syarat Kestabilan BIBO & Kausalitas"),
    (2, 0.00, 62.60, 4, "Gambaran Proyek & Data IEM"),
    (2, 62.60, 107.70, 5, "Eksperimen 1: Pemodelan H(z) Kedua IEM"),
    (2, 107.70, 212.19, 6, "Eksperimen 2: Equalizer 10-Band SOS vs Direct Form"),
    (3, 0.00, 95.20, 7, "Eksperimen 3: Sistem Invers G(z) = 1/H(z)"),
    (4, 0.00, 122.20, 8, "Eksperimen 4: Simulasi Konvolusi & Demo Audio WAV"),
    (4, 122.20, 161.90, 9, "Kesimpulan & Penutup"),
]

# Verified [PUTAR] insertion timestamps inside clip4_raw.mp4
WAV_DEMOS: list[dict[str, Any]] = [
    {
        "demo_id": 1,
        "insert_clip": 4,
        "insert_src_t": 30.74,
        "wav_file": "01_original.wav",
        "dur": 4.00,
        "gain": 0.85,
        "title": "01 · audio_original.wav",
        "subtitle": "Audio Uji Asli 48 kHz (Referensi 0,00 dB)",
        "badge": "REFERENSI",
        "color_role": "blue",
    },
    {
        "demo_id": 2,
        "insert_clip": 4,
        "insert_src_t": 47.92,
        "wav_file": "02_kz_saga_balanced.wav",
        "dur": 4.00,
        "gain": 0.85,
        "title": "02 · KZ_Saga_Balanced.wav",
        "subtitle": "Model H_KZ(z) · Deviasi Spektral 5,73 dB · Stabil",
        "badge": "STABIL (BIBO)",
        "color_role": "blue",
    },
    {
        "demo_id": 3,
        "insert_clip": 4,
        "insert_src_t": 66.60,
        "wav_file": "04_kz_saga_extreme_q_ringing.wav",
        "dur": 4.00,
        "gain": 0.90,
        "title": "03 · KZ_Saga_Extreme-Q_30x__Ringing_.wav",
        "subtitle": "Q×30, Gain×2,5 · max|p|=0,9997 · Deviasi 8,82 dB · Berdering",
        "badge": "STABIL (RINGING)",
        "color_role": "orange",
    },
    {
        "demo_id": 4,
        "insert_clip": 4,
        "insert_src_t": 89.98,
        "wav_file": "07_cai_wenji_inverse_stable.wav",
        "dur": 4.00,
        "gain": 0.85,
        "title": "04 · Cai_Wenji___Invers_G_min__Pulih_Identik_.wav",
        "subtitle": "Invers Minimum-Phase · MSE = 3,12×10⁻²⁸ · Deviasi 0,00 dB",
        "badge": "PULIH IDENTIK",
        "color_role": "green",
    },
    {
        "demo_id": 5,
        "insert_clip": 4,
        "insert_src_t": 109.66,
        "wav_file": "08_cai_wenji_inverse_nmp_unstable.wav",
        "dur": 2.00,
        "gain": 0.24,  # ~3x RMS reduction per skrip.pdf safety note (RMS 0.728 -> ~0.175)
        "title": "05 · Cai_Wenji___Invers_G_nmp_Tak_Stabil__Soft-Limited_.wav",
        "subtitle": "max|p| = 1,1134 > 1 · Soft-Limited & Volume Diturunkan",
        "badge": "LEDAKAN (SOFT-LIMITED)",
        "color_role": "red",
    },
]


def clean_clip_audio(cid: int) -> np.ndarray:
    """Extract & normalize presenter voice for clip cid, matching raw duration."""
    mp4_path = STAGE_DIR / f"clip{cid}_raw.mp4"
    raw_wav = STAGE_DIR / f"clip{cid}_audio.wav"
    clean_wav = STAGE_DIR / f"clip{cid}_clean.wav"

    subprocess.run(
        [
            FFMPEG_EXE, "-y", "-i", str(mp4_path),
            "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le",
            str(raw_wav),
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    raw_data, _ = sf.read(raw_wav, dtype="float32")
    target_samples = len(raw_data)

    subprocess.run(
        [
            FFMPEG_EXE, "-y", "-i", str(raw_wav),
            "-af",
            "highpass=f=85,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120,"
            "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le",
            str(clean_wav),
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    clean_data, _ = sf.read(clean_wav, dtype="float32")
    if len(clean_data) > target_samples:
        clean_data = clean_data[:target_samples]
    elif len(clean_data) < target_samples:
        pad = np.zeros((target_samples - len(clean_data), 2), dtype=np.float32)
        clean_data = np.vstack([clean_data, pad])
    return clean_data


def detect_voiced_intervals(audio: np.ndarray) -> list[tuple[float, float]]:
    """Detect voiced speech intervals (with 40ms resolution) so no syllable is cut."""
    mono = audio.mean(axis=1)
    win = int(SR * 0.04)  # 40ms
    nwin = len(mono) // win
    rms = np.sqrt(np.mean(mono[: nwin * win].reshape(nwin, win) ** 2, axis=1))
    thr = max(0.014, float(np.percentile(rms, 20)) * 2.2)
    voiced = rms > thr
    segs: list[list[float]] = []
    in_s = False
    st = 0
    for i, v in enumerate(voiced):
        if v and not in_s:
            in_s = True
            st = i
        elif not v and in_s:
            in_s = False
            segs.append([st * 0.04, i * 0.04])
    if in_s:
        segs.append([st * 0.04, nwin * 0.04])

    merged: list[list[float]] = []
    for s, e in segs:
        if merged and s - merged[-1][1] < 0.36:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged if e - s >= 0.16]


def build_segments_for_part(
    cid: int,
    src_start: float,
    src_end: float,
    part_num: int,
    voiced_all: list[tuple[float, float]],
    gap_thresh: float = 0.58,
    gap_target: float = 0.24,
    demos_in_part: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Split a Part into speech-preserving slices with compressed dead silences and WAV demos."""
    demos_in_part = sorted(demos_in_part or [], key=lambda d: d["insert_src_t"])
    # Clip voiced intervals to [src_start, src_end] with 0.15s safe breath padding
    pad = 0.08
    local_voiced: list[list[float]] = []
    for vs, ve in voiced_all:
        if ve < src_start or vs > src_end:
            continue
        s = max(src_start, vs - pad)
        e = min(src_end, ve + pad)
        if local_voiced and s <= local_voiced[-1][1] + 0.02:
            local_voiced[-1][1] = max(local_voiced[-1][1], e)
        else:
            local_voiced.append([s, e])

    # Identify compressible silent gaps strictly between voiced chunks (or leading/trailing)
    # Never compress across a demo insertion timestamp (keep demo cleanly placed)
    demo_points = [d["insert_src_t"] for d in demos_in_part]

    # Build raw pieces around demo points first
    split_pts = [src_start] + demo_points + [src_end]
    pieces: list[dict[str, Any]] = []

    for sub_idx in range(len(split_pts) - 1):
        sub_a = split_pts[sub_idx]
        sub_b = split_pts[sub_idx + 1]

        # Find gaps inside [sub_a, sub_b]
        # Collect voiced intervals clipped to [sub_a, sub_b]
        sub_v: list[list[float]] = []
        for vs, ve in local_voiced:
            if ve <= sub_a or vs >= sub_b:
                continue
            s = max(sub_a, vs)
            e = min(sub_b, ve)
            if sub_v and s <= sub_v[-1][1] + 0.02:
                sub_v[-1][1] = max(sub_v[-1][1], e)
            else:
                sub_v.append([s, e])

        cursor = sub_a
        for vs, ve in sub_v:
            gap = vs - cursor
            if gap > gap_thresh:
                # Keep half of gap_target at end of previous and start of next
                half = gap_target * 0.5
                if cursor > src_start:
                    pieces.append({"kind": "video", "clip_id": cid, "src_s": cursor, "src_e": cursor + half, "part": part_num})
                pieces.append({"kind": "video", "clip_id": cid, "src_s": vs - half, "src_e": vs, "part": part_num})
            elif gap > 0.005:
                pieces.append({"kind": "video", "clip_id": cid, "src_s": cursor, "src_e": vs, "part": part_num})
            pieces.append({"kind": "video", "clip_id": cid, "src_s": vs, "src_e": ve, "part": part_num})
            cursor = ve

        tail_gap = sub_b - cursor
        if tail_gap > gap_thresh:
            keep = min(tail_gap, gap_target * 0.5)
            pieces.append({"kind": "video", "clip_id": cid, "src_s": cursor, "src_e": cursor + keep, "part": part_num})
        elif tail_gap > 0.005:
            pieces.append({"kind": "video", "clip_id": cid, "src_s": cursor, "src_e": sub_b, "part": part_num})

        if sub_idx < len(demos_in_part):
            demo = demos_in_part[sub_idx]
            pieces.append({
                "kind": "wav_demo",
                "part": part_num,
                "dur": demo["dur"],
                "demo": demo,
            })

    # Merge contiguous video pieces in source time
    merged: list[dict[str, Any]] = []
    for p in pieces:
        if (
            merged
            and p["kind"] == "video"
            and merged[-1]["kind"] == "video"
            and merged[-1]["clip_id"] == p["clip_id"]
            and abs(merged[-1]["src_e"] - p["src_s"]) < 0.015
        ):
            merged[-1]["src_e"] = p["src_e"]
        else:
            merged.append(p)
    return merged


def synthesize_ambient_bed(total_samples: int) -> np.ndarray:
    """Warm, minimal low-level documentary chord bed (Cmin9/Fmin9 pad, -28 dB)."""
    t = np.arange(total_samples, dtype=np.float64) / SR
    # Slow chord progression every 16s: C3-G3-Eb4-Bb4 -> F3-C4-Ab4 -> Ab2-Eb3-C4 -> G2-D3-B3
    chord_freqs = [
        (130.81, 196.00, 311.13),
        (174.61, 261.63, 415.30),
        (103.83, 155.56, 261.63),
        (98.00, 146.83, 246.94),
    ]
    bed = np.zeros((total_samples, 2), dtype=np.float64)
    block = 16 * SR
    for idx in range(0, total_samples, block):
        end = min(total_samples, idx + block)
        seg_t = t[idx:end]
        c_idx = (idx // block) % len(chord_freqs)
        f1, f2, f3 = chord_freqs[c_idx]
        env = np.ones(end - idx, dtype=np.float64)
        fade = min(int(1.2 * SR), (end - idx) // 3)
        if fade > 0:
            env[:fade] = np.linspace(0.0, 1.0, fade)
            env[-fade:] = np.linspace(1.0, 0.0, fade)
        # Subtle warm harmonics
        l_sig = (
            0.50 * np.sin(2 * np.pi * f1 * seg_t)
            + 0.30 * np.sin(2 * np.pi * f2 * seg_t + 0.4)
            + 0.20 * np.sin(2 * np.pi * f3 * seg_t + 0.8)
        )
        r_sig = (
            0.50 * np.sin(2 * np.pi * f1 * seg_t + 0.15)
            + 0.30 * np.sin(2 * np.pi * f2 * seg_t - 0.3)
            + 0.20 * np.sin(2 * np.pi * f3 * seg_t + 1.1)
        )
        bed[idx:end, 0] = l_sig * env
        bed[idx:end, 1] = r_sig * env
    # Scale to ~ -28 dB RMS (~0.038 peak)
    bed *= 0.032
    return bed.astype(np.float32)


def synth_sfx(kind: str) -> np.ndarray:
    """Synthesize clean tactile editorial SFX (paper whoosh, pop, warning pulse)."""
    if kind == "whoosh":
        n = int(0.28 * SR)
        t = np.linspace(0, 1, n)
        rng = np.random.default_rng(42)
        noise = rng.normal(0, 1, n)
        # Smooth bandpass-like envelope via moving average difference
        k1 = np.ones(18) / 18
        k2 = np.ones(90) / 90
        bp = np.convolve(noise, k1, mode="same") - np.convolve(noise, k2, mode="same")
        env = np.sin(np.pi * t) ** 1.4
        sig = bp * env * 0.16
        return np.column_stack([sig, sig]).astype(np.float32)
    elif kind == "warning":
        n = int(0.32 * SR)
        t = np.arange(n) / SR
        f = np.linspace(190.0, 110.0, n)
        sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9.0) * 0.16
        return np.column_stack([sig, sig]).astype(np.float32)
    else:  # pop
        n = int(0.09 * SR)
        t = np.arange(n) / SR
        f = np.linspace(520.0, 920.0, n)
        sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 42.0) * 0.12
        return np.column_stack([sig, sig]).astype(np.float32)


def main() -> None:
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    print("[1/4] Cleaning presenter audio for clips 1..4...")
    clip_audios = {cid: clean_clip_audio(cid) for cid in (1, 2, 3, 4)}
    voiced_by_clip = {cid: detect_voiced_intervals(aud) for cid, aud in clip_audios.items()}

    # Try silence tightening parameters until total duration sits cleanly in [540s, 580s]
    chosen_pieces: list[dict[str, Any]] = []
    for gap_thresh, gap_target in [(0.55, 0.24), (0.45, 0.20), (0.35, 0.16), (0.26, 0.14)]:
        all_pieces: list[dict[str, Any]] = []
        for idx, (cid, s0, s1, pnum, ptitle) in enumerate(PART_SOURCES):
            demos = [d for d in WAV_DEMOS if d["insert_clip"] == cid and s0 <= d["insert_src_t"] <= s1]
            part_pieces = build_segments_for_part(
                cid, s0, s1, pnum, voiced_by_clip[cid],
                gap_thresh=gap_thresh, gap_target=gap_target, demos_in_part=demos,
            )
            all_pieces.extend(part_pieces)
            if idx < len(PART_SOURCES) - 1:
                all_pieces.append({"kind": "pause", "part": pnum, "dur": 0.40})
        est_dur = sum((p["src_e"] - p["src_s"]) if p["kind"] == "video" else p["dur"] for p in all_pieces)
        print(f"  gap_thresh={gap_thresh:.2f}s -> gap_target={gap_target:.2f}s => est_dur={est_dur:.2f}s ({est_dur/60:.2f} min)")
        chosen_pieces = all_pieces
        if est_dur <= 578.0:
            break

    # Quantize every piece onto exact 24 fps frame boundaries for zero A/V drift
    print("[2/4] Quantizing timeline to 24 fps frame boundaries...")
    timeline_segments: list[dict[str, Any]] = []
    frame_map: list[list[Any]] = []  # per output frame: [clip_id, src_sec, part_num]
    cur_frame = 0

    for p in chosen_pieces:
        if p["kind"] == "video":
            dur = p["src_e"] - p["src_s"]
        else:
            dur = p["dur"]
        n_frames = max(1, int(round(dur * FPS)))
        out_s = cur_frame / FPS
        out_e = (cur_frame + n_frames) / FPS

        seg_rec: dict[str, Any] = {
            "kind": p["kind"],
            "part": p["part"],
            "out_start": round(out_s, 6),
            "out_end": round(out_e, 6),
            "frame_start": cur_frame,
            "frame_end": cur_frame + n_frames,
            "n_frames": n_frames,
        }
        if p["kind"] == "video":
            seg_rec["clip_id"] = p["clip_id"]
            seg_rec["src_start"] = round(p["src_s"], 6)
            seg_rec["src_end"] = round(p["src_s"] + n_frames / FPS, 6)
            for k in range(n_frames):
                frame_map.append([p["clip_id"], round(p["src_s"] + k / FPS, 4), p["part"]])
        elif p["kind"] == "wav_demo":
            seg_rec["demo"] = p["demo"]
            for _ in range(n_frames):
                frame_map.append([0, 0.0, p["part"]])
        else:  # pause
            for _ in range(n_frames):
                # Hold last valid frame gently or 0
                prev = frame_map[-1] if frame_map else [1, 0.0, p["part"]]
                frame_map.append([prev[0], prev[1], p["part"]])

        timeline_segments.append(seg_rec)
        cur_frame += n_frames

    total_frames = cur_frame
    total_dur = total_frames / FPS
    total_samples = int(round(total_dur * SR))
    print(f"  Final duration: {total_dur:.3f}s ({int(total_dur//60)}m {total_dur%60:05.2f}s), {total_frames} frames @ {FPS} fps")

    # Assemble master audio track
    print("[3/4] Assembling master audio mix (voice + 5 WAV demos + ducked ambient + SFX)...")
    voice_track = np.zeros((total_samples, 2), dtype=np.float32)
    demo_track = np.zeros((total_samples, 2), dtype=np.float32)
    bed_duck = np.ones(total_samples, dtype=np.float32)

    fade_15ms = int(0.015 * SR)
    fade_25ms = int(0.025 * SR)
    duck_ramp = int(0.250 * SR)

    for seg in timeline_segments:
        s0 = int(round(seg["out_start"] * SR))
        s1 = min(total_samples, int(round(seg["out_end"] * SR)))
        ns = s1 - s0
        if ns <= 0:
            continue
        if seg["kind"] == "video":
            cid = seg["clip_id"]
            a0 = int(round(seg["src_start"] * SR))
            aud = clip_audios[cid]
            chunk = aud[a0 : a0 + ns].copy()
            if len(chunk) < ns:
                chunk = np.vstack([chunk, np.zeros((ns - len(chunk), 2), dtype=np.float32)])
            if ns > 2 * fade_15ms:
                chunk[:fade_15ms] *= np.linspace(0, 1, fade_15ms, dtype=np.float32)[:, None]
                chunk[-fade_15ms:] *= np.linspace(1, 0, fade_15ms, dtype=np.float32)[:, None]
            voice_track[s0:s1] += chunk
        elif seg["kind"] == "wav_demo":
            demo = seg["demo"]
            wav_path = AUDIO_OUT_DIR / demo["wav_file"]
            wdata, wsr = sf.read(wav_path, dtype="float32")
            if wdata.ndim == 1:
                wdata = np.column_stack([wdata, wdata])
            if wsr != SR:
                raise RuntimeError(f"Expected 48kHz for {wav_path}, got {wsr}")
            chunk = wdata[:ns].copy() * float(demo["gain"])
            if len(chunk) < ns:
                chunk = np.vstack([chunk, np.zeros((ns - len(chunk), 2), dtype=np.float32)])
            if ns > 2 * fade_25ms:
                chunk[:fade_25ms] *= np.linspace(0, 1, fade_25ms, dtype=np.float32)[:, None]
                chunk[-fade_25ms:] *= np.linspace(1, 0, fade_25ms, dtype=np.float32)[:, None]
            demo_track[s0:s1] += chunk

            # Completely mute ambient bed during WAV demo + smooth 250ms ducking margins
            d_a = max(0, s0 - duck_ramp)
            d_b = min(total_samples, s1 + duck_ramp)
            bed_duck[s0:s1] = 0.0
            if s0 > d_a:
                bed_duck[d_a:s0] = np.minimum(bed_duck[d_a:s0], np.linspace(1.0, 0.0, s0 - d_a, dtype=np.float32))
            if d_b > s1:
                bed_duck[s1:d_b] = np.minimum(bed_duck[s1:d_b], np.linspace(0.0, 1.0, d_b - s1, dtype=np.float32))

    # Build Part bounds & helper to map (clip_id, src_t) -> out_t
    part_bounds: list[dict[str, Any]] = []
    for cid, _, _, pnum, ptitle in PART_SOURCES:
        psegs = [s for s in timeline_segments if s["part"] == pnum]
        part_bounds.append({
            "part": pnum,
            "title": ptitle,
            "clip_id": cid,
            "out_start": psegs[0]["out_start"],
            "out_end": psegs[-1]["out_end"],
            "frame_start": psegs[0]["frame_start"],
            "frame_end": psegs[-1]["frame_end"],
        })

    # Ambient bed + subtle SFX on Part transitions & warning hits
    bed_track = synthesize_ambient_bed(total_samples) * bed_duck[:, None]
    sfx_track = np.zeros((total_samples, 2), dtype=np.float32)
    whoosh = synth_sfx("whoosh")
    for pb in part_bounds[1:]:
        idx = int(round(pb["out_start"] * SR))
        end = min(total_samples, idx + len(whoosh))
        if end > idx:
            sfx_track[idx:end] += whoosh[: end - idx] * 0.55

    # Soft fade in/out at very start/end of video
    master = voice_track + demo_track + bed_track + sfx_track
    peak = float(np.max(np.abs(master)))
    if peak > 0.95:
        master *= 0.95 / peak
    end_fade = min(int(0.4 * SR), total_samples // 10)
    master[-end_fade:] *= np.linspace(1.0, 0.0, end_fade, dtype=np.float32)[:, None]

    master_wav = STAGE_DIR / "master_audio.wav"
    sf.write(master_wav, master, SR, subtype="PCM_16")

    # Build src->out mapper for key beats
    def map_src(cid: int, src_t: float) -> float:
        best_t = 0.0
        best_dist = 1e9
        for seg in timeline_segments:
            if seg["kind"] != "video" or seg["clip_id"] != cid:
                continue
            if seg["src_start"] <= src_t <= seg["src_end"]:
                return round(seg["out_start"] + (src_t - seg["src_start"]), 3)
            # closest boundary fallback
            d1 = abs(src_t - seg["src_start"])
            if d1 < best_dist:
                best_dist = d1
                best_t = seg["out_start"]
            d2 = abs(src_t - seg["src_end"])
            if d2 < best_dist:
                best_dist = d2
                best_t = seg["out_end"]
        return round(best_t, 3)

    demo_windows = []
    for seg in timeline_segments:
        if seg["kind"] == "wav_demo":
            d = dict(seg["demo"])
            d["out_start"] = seg["out_start"]
            d["out_end"] = seg["out_end"]
            d["frame_start"] = seg["frame_start"]
            d["frame_end"] = seg["frame_end"]
            demo_windows.append(d)

    # Pre-map key cue timestamps for all 9 Parts (verified against audio transcripts!)
    cues = {
        "p1_title": map_src(1, 0.0),
        "p1_slam_explode": map_src(1, 13.8),      # "Pernah dengar nggak sih kalian tentang filter audio yang tiba-tiba menghasilkan suara meledak?"
        "p1_two_iems": map_src(1, 20.4),          # "Di video ini kita cari tahu penyebabnya... KZ Saga dan Harmonic Empire Cai Wenji"
        "p1_roadmap": map_src(1, 27.2),           # "Kita mulai dari teori, lalu ada eksperimennya..."
        "p2_intro_z": map_src(1, 32.6),           # "Apa sih sinyal digital itu..."
        "p2_example_an": map_src(1, 43.1),        # "Contohnya a pangkat n..."
        "p2_roc_pz": map_src(1, 58.1),            # "Itulah wilayah konvergensi atau ROC. Zero... Pole..."
        "p2_lti_conv": map_src(1, 73.1),          # "Sebuah filter atau earphone adalah sistem LTI..."
        "p3_bibo_def": map_src(1, 95.3),          # "Kapan sih filter stabil? Definisi BIBO..."
        "p3_unit_circle": map_src(1, 105.1),      # "Untuk sistem kausal cukup periksa pole..."
        "p3_decay_explode": map_src(1, 114.0),    # "Kalau nilai mutlaknya kurang dari 1... meledak..."
        "p3_contoh1": map_src(1, 126.9),          # "Contoh dari materi: y(n) = y(n-1) + x(n)..."
        "p3_contoh2": map_src(1, 141.7),          # "Dan perhatikan untuk pole di 1/2 dan 3..."
        "p4_pipeline": map_src(2, 0.8),           # "Sekarang kita lanjut ke proyeknya..."
        "p4_data_fr": map_src(2, 11.0),           # "Kami ambil kurva terukur KZ Saga Balanced dan Cai Wenji..."
        "p4_model_peq": map_src(2, 23.8),         # "Kurva itu kami modelkan sebagai H(z) dari 7 biquad... AutoEq 10-band..."
        "p4_questions": map_src(2, 41.8),         # "Ada dua pertanyaan. Satu... Dua..."
        "p5_accuracy": map_src(2, 64.0),          # "Di eksperimen 1, seberapa akurat modelnya?"
        "p5_pole_zero": map_src(2, 74.1),         # "Pole terjauh ada di 0,9937 dan 0,9944..."
        "p5_min_phase": map_src(2, 88.8),         # "Zero terjauh... minimum-phase... Catat sifat minimum-phase..."
        "p6_arch_split": map_src(2, 109.2),       # "Di eksperimen 2, equalizer 10-band KZ Saga dibangun dengan dua cara..."
        "p6_sos_metrics": map_src(2, 124.7),      # "SOS normal punya pole terjauh 0,9976..."
        "p6_sos_ringing": map_src(2, 141.7),      # "Pole menjadi 0,9997... 3300 sampel atau 70 ms... group delay..."
        "p6_df_collapse": map_src(2, 160.9),      # "Sekarang Direct Form. Pada kondisi normal... 1,0220... 10^137..."
        "p6_df_q14": map_src(2, 180.6),           # "Dengan kuantisasi 16-bit Q14, pole 1,4261 dan langsung divergen..."
        "p6_lesson_sos": map_src(2, 192.0),       # "Sebabnya akar polinomial orde tinggi... Pelajarannya: gunakan SOS."
        "p7_inverse_eq": map_src(3, 0.6),         # "Kita lanjut ke eksperimen 3, sistem invers..."
        "p7_gmin_cw": map_src(3, 17.6),           # "Cai Wenji itu minimum-phase... 0,9913... 0,00 dB."
        "p7_gnmp_reflect": map_src(3, 30.4),      # "Sekarang kasus sulit. Sepasang zero kompleks di sekitar 7 kHz..."
        "p7_gnmp_explode": map_src(3, 49.1),      # "Namun begitu dibalik, pole G berada di 1,1134 di luar lingkaran..."
        "p7_greg_fix": map_src(3, 62.0),          # "Solusi kami pantulkan pole itu kembali ke dalam... 0,898... 0,36 dB."
        "p7_conclusion": map_src(3, 86.4),        # "Kesimpulannya dua sistem dengan magnitudo identik..."
        "p8_lti_verify": map_src(4, 0.6),         # "Kita lanjut ke eksperimen 4... konvolusi langsung 4096 tap..."
        "p8_intro_d1": map_src(4, 21.8),          # "Audio uji kami klip musik 48 kHz... Ini audio original pertama."
        "p8_intro_d2": map_src(4, 31.8),          # "Ini setelah melewati model KZ Saga Balanced... Ke putaran kedua..."
        "p8_intro_d3": map_src(4, 48.3),          # "Ini ekstremnya Q 30 kali... Ke putaran ketiga..."
        "p8_intro_d4": map_src(4, 67.1),          # "Ini Cai Wenji yang dikoreksi invers G-min... Ke putaran keempat..."
        "p8_intro_d5": map_src(4, 90.8),          # "Terakhir ada invers yang tidak stabil... Ke putaran kelima..."
        "p8_overflow": map_src(4, 110.5),         # "Tanpa limiter amplitudonya terus membesar sampai overflow..."
        "p9_takeaways": map_src(4, 124.4),        # "Untuk kesimpulannya... 1... 2... 3..."
        "p9_outro": map_src(4, 152.5),            # "Kode lengkapnya dan dashboard Streamlit ada di repositori GitHub kami..."
    }

    print("[4/4] Writing timeline_map.json...")
    payload = {
        "fps": FPS,
        "sr": SR,
        "total_frames": total_frames,
        "total_duration": round(total_dur, 6),
        "parts": part_bounds,
        "demo_windows": demo_windows,
        "cues": cues,
        "segments": timeline_segments,
        "frame_map": frame_map,
    }
    map_path = STAGE_DIR / "timeline_map.json"
    map_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Done! Master audio: {master_wav} ({master_wav.stat().st_size/1e6:.2f} MB)")
    print("Part bounds:")
    for pb in part_bounds:
        print(f"  Part {pb['part']}: {pb['out_start']:6.2f}s - {pb['out_end']:6.2f}s (len={pb['out_end']-pb['out_start']:5.2f}s) | {pb['title']}")
    print("WAV demo windows:")
    for dw in demo_windows:
        print(f"  Demo {dw['demo_id']}: {dw['out_start']:6.2f}s - {dw['out_end']:6.2f}s | {dw['wav_file']} (gain={dw['gain']})")


if __name__ == "__main__":
    main()
