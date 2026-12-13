"""Skrip pengunduh dan pemuat dataset riil IEM (fernandagunsan.squig.link, AutoEq, & audio librosa/data).

Mengunduh secara idempoten:
1. Pengukuran Frequency Response (FR) format REW V5.31.3 dari satu rig coupler yang sama
   (`https://fernandagunsan.squig.link/data/`) untuk KZ Saga Balanced, KZ Saga Bass,
   dan Harmonic Empire Cai Wenji (kanal L & R lengkap).
2. Parameter Parametric EQ resmi `KZ Saga ParametricEQ.txt` dari repositori GitHub
   `jaakkopasanen/AutoEq`.
3. Klip audio musik riil publik dari repositori GitHub `librosa/data` (48.000 Hz, mono 8 s).
"""

from __future__ import annotations

import json
import math
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
from scipy import signal
import soundfile as sf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
FR_DIR = DATA_DIR / "fr"
PEQ_DIR = DATA_DIR / "peq"
AUDIO_DIR = DATA_DIR / "audio"

SQUIG_BASE_URL = "https://fernandagunsan.squig.link/data/"
AUTOEQ_KZ_URL = (
    "https://raw.githubusercontent.com/jaakkopasanen/AutoEq/master/"
    "results/Regan%20Cipher/in-ear/KZ%20Saga/KZ%20Saga%20ParametricEQ.txt"
)
LIBROSA_API_AUDIO = "https://api.github.com/repos/librosa/data/contents/audio"
LIBROSA_RAW_BASE = "https://raw.githubusercontent.com/librosa/data/main/audio/"

FR_SPECS: dict[str, tuple[str, ...]] = {
    "KZ Saga Balanced": ("L", "R"),
    "KZ Saga Bass": ("L", "R"),
    "Harmonic Empire Cai Wenji": ("L", "R"),
}
FR_STEMS = list(FR_SPECS.keys())

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def _download_file(url: str, dest: Path) -> None:
    """Unduh file dari `url` ke `dest` secara idempoten."""
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[SKIP] Sudah ada: {dest.name}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        content = resp.read()
    dest.write_bytes(content)
    print(f"[OK] Diunduh ({len(content):,} B): {dest.name}")


def _fetch_sample_audio(audio_dir: Path = AUDIO_DIR, target_fs: int = 48000, duration_sec: float = 8.0) -> Path:
    """Unduh audio musik riil publik dari `librosa/data`, resample ke 48 kHz, dan simpan 8 detik aktif."""
    wav_path = audio_dir / "sample_music_48k.wav"
    if wav_path.exists() and wav_path.stat().st_size > 0:
        print(f"[SKIP] Sudah ada: {wav_path.name}")
        return wav_path

    audio_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(LIBROSA_API_AUDIO, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        entries = json.loads(resp.read().decode("utf-8"))

    available_names = [e["name"] for e in entries if e.get("type") == "file"]
    preferred = ["nutcracker.ogg", "choice.ogg", "vibeace.ogg", "trumpet.ogg", "brahms.ogg"]
    chosen_name = next((c for c in preferred if c in available_names), None)
    if chosen_name is None:
        ogg_files = [n for n in available_names if n.lower().endswith((".ogg", ".wav", ".flac"))]
        if not ogg_files:
            raise RuntimeError(f"Tidak ada file audio kompatibel soundfile di {LIBROSA_API_AUDIO}: {available_names}")
        chosen_name = ogg_files[0]

    raw_audio_path = audio_dir / chosen_name
    _download_file(LIBROSA_RAW_BASE + urllib.parse.quote(chosen_name), raw_audio_path)

    data, sr = sf.read(str(raw_audio_path), dtype="float64", always_2d=False)
    if data.ndim > 1:
        data = np.mean(data, axis=1)

    if int(sr) != target_fs:
        g = math.gcd(int(target_fs), int(sr))
        data = signal.resample_poly(data, int(target_fs) // g, int(sr) // g)

    n_target = int(round(duration_sec * target_fs))
    if len(data) > n_target:
        hop = target_fs // 2
        best_start = max(
            range(0, len(data) - n_target + 1, hop),
            key=lambda s: float(np.sum(data[s : s + n_target] ** 2)),
        )
        seg = data[best_start : best_start + n_target].copy()
    else:
        seg = data.copy()

    fade_n = min(int(0.015 * target_fs), len(seg) // 10)
    if fade_n > 0:
        ramp = np.linspace(0.0, 1.0, fade_n)
        seg[:fade_n] *= ramp
        seg[-fade_n:] *= ramp[::-1]

    peak = float(np.max(np.abs(seg)))
    target_peak = 10.0 ** (-3.0 / 20.0)
    if peak > 0:
        seg = seg * (target_peak / peak)

    sf.write(str(wav_path), seg, target_fs, subtype="PCM_16")
    (audio_dir / "source_info.txt").write_text(
        f"Source repo : https://github.com/librosa/data/tree/main/audio\n"
        f"Source file : {chosen_name}\n"
        f"Original SR : {sr} Hz\n"
        f"Output file : {wav_path.name} ({target_fs} Hz, mono, {len(seg)/target_fs:.2f} s)\n",
        encoding="utf-8",
    )
    print(f"[OK] Audio diproses ke {wav_path.name} (sumber: {chosen_name}, {sr} Hz -> {target_fs} Hz)")
    return wav_path


def download_all_data(data_dir: Path | str | None = None) -> Path:
    """Unduh seluruh data FR IEM, file AutoEq PEQ KZ Saga, dan sampel audio musik riil."""
    base_dir = Path(data_dir) if data_dir is not None else DATA_DIR
    fr_dir = base_dir / "fr"
    peq_dir = base_dir / "peq"
    audio_dir = base_dir / "audio"

    print("=== 1. Mengunduh Data Frequency Response (fernandagunsan.squig.link) ===")
    for stem, channels in FR_SPECS.items():
        for ch in channels:
            fname = f"{stem} {ch}.txt"
            url = SQUIG_BASE_URL + urllib.parse.quote(fname)
            _download_file(url, fr_dir / fname)

    print("\n=== 2. Mengunduh Parameter AutoEq KZ Saga (jaakkopasanen/AutoEq) ===")
    _download_file(AUTOEQ_KZ_URL, peq_dir / "kz_saga_autoeq.txt")

    print("\n=== 3. Memastikan Audio Musik Riil (librosa/data) ===")
    _fetch_sample_audio(audio_dir=audio_dir, target_fs=48000, duration_sec=8.0)
    return base_dir


def _read_rew_txt(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Baca file teks pengukuran REW (kolom: Frekuensi Hz, SPL dB, Fase deg)."""
    freqs, spls, phases = [], [], []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("*"):
            continue
        parts = re.split(r"[\s,;]+", s)
        if len(parts) < 2:
            continue
        try:
            f_val = float(parts[0])
            spl_val = float(parts[1])
            ph_val = float(parts[2]) if len(parts) >= 3 else 0.0
        except ValueError:
            continue
        freqs.append(f_val)
        spls.append(spl_val)
        phases.append(ph_val)
    return np.asarray(freqs, dtype=np.float64), np.asarray(spls, dtype=np.float64), np.asarray(phases, dtype=np.float64)


def load_rew_fr(stem_name: str, data_dir: Path | str | None = None) -> dict[str, Any]:
    """Muat pengukuran FR L & R dari folder lokal, rata-ratakan, dan normalisasi 0 dB @ 1 kHz."""
    base_dir = Path(data_dir) if data_dir is not None else DATA_DIR
    fr_dir = base_dir / "fr"
    path_l = fr_dir / f"{stem_name} L.txt"
    path_r = fr_dir / f"{stem_name} R.txt"
    if not path_l.exists() and not path_r.exists():
        download_all_data(base_dir)

    if path_l.exists() and path_r.exists():
        freqs_l, spl_l, phase_l = _read_rew_txt(path_l)
        freqs_r, spl_r, phase_r = _read_rew_txt(path_r)
        if len(freqs_l) != len(freqs_r) or not np.allclose(freqs_l, freqs_r, rtol=1e-3):
            spl_r_interp = np.interp(freqs_l, freqs_r, spl_r)
            phase_r_interp = np.interp(freqs_l, freqs_r, phase_r)
        else:
            spl_r_interp = spl_r
            phase_r_interp = phase_r
        freqs = freqs_l
        spl_avg = 0.5 * (spl_l + spl_r_interp)
        channels_used = ["L", "R"]
    elif path_r.exists():
        freqs, spl_r_interp, phase_r_interp = _read_rew_txt(path_r)
        spl_l, phase_l = spl_r_interp.copy(), phase_r_interp.copy()
        spl_avg = spl_r_interp.copy()
        channels_used = ["R"]
    elif path_l.exists():
        freqs, spl_l, phase_l = _read_rew_txt(path_l)
        spl_r_interp, phase_r_interp = spl_l.copy(), phase_l.copy()
        spl_avg = spl_l.copy()
        channels_used = ["L"]
    else:
        raise FileNotFoundError(f"Tidak ditemukan file FR untuk {stem_name} di {fr_dir}")

    ref_1k = float(np.interp(1000.0, freqs, spl_avg))
    spl_norm = spl_avg - ref_1k

    return {
        "stem_name": stem_name,
        "channels_used": channels_used,
        "freqs": freqs,
        "spl_l": spl_l,
        "spl_r": spl_r_interp,
        "spl_avg": spl_avg,
        "spl_norm": spl_norm,
        "ref_1k_db": ref_1k,
        "phase_l": phase_l,
        "phase_r": phase_r_interp,
    }


def parse_autoeq_peq(path: Path | str | None = None) -> dict[str, Any]:
    """Parse file format EqualizerAPO ParametricEQ.txt menjadi preamp dan daftar filter biquad."""
    peq_path = Path(path) if path is not None else PEQ_DIR / "kz_saga_autoeq.txt"
    if not peq_path.exists():
        download_all_data(DATA_DIR)

    preamp_db = 0.0
    filters: list[dict[str, Any]] = []
    pattern = re.compile(
        r"^Filter\s+\d+:\s+(ON|OFF)\s+(LSC|HSC|PK)\s+Fc\s+([\d.]+)\s+Hz\s+Gain\s+([+-]?[\d.]+)\s+dB\s+Q\s+([\d.]+)",
        re.IGNORECASE,
    )

    for line in peq_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.lower().startswith("preamp:"):
            m_pre = re.search(r"([+-]?[\d.]+)\s*dB", s, re.IGNORECASE)
            if m_pre:
                preamp_db = float(m_pre.group(1))
            continue
        m_flt = pattern.match(s)
        if m_flt and m_flt.group(1).upper() == "ON":
            filters.append({
                "type": m_flt.group(2).upper(),
                "fc": float(m_flt.group(3)),
                "gain_db": float(m_flt.group(4)),
                "q": float(m_flt.group(5)),
            })

    return {"preamp_db": preamp_db, "filters": filters, "path": str(peq_path)}


def load_sample_audio(data_dir: Path | str | None = None) -> tuple[np.ndarray, int]:
    """Muat klip audio musik riil mono 48 kHz."""
    base_dir = Path(data_dir) if data_dir is not None else DATA_DIR
    wav_path = base_dir / "audio" / "sample_music_48k.wav"
    if not wav_path.exists():
        download_all_data(base_dir)
    audio, sr = sf.read(str(wav_path), dtype="float64")
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)
    return np.asarray(audio, dtype=np.float64), int(sr)


def verify_all_data() -> None:
    """Verifikasi seluruh data yang diunduh dan cetak ringkasan numeriknya."""
    print("\n=== Verifikasi Data FR IEM (fernandagunsan.squig.link) ===")
    for stem in FR_STEMS:
        d = load_rew_fr(stem)
        f = d["freqs"]
        s = d["spl_norm"]
        print(
            f"- {stem:26s}: {len(f)} titik ({f[0]:.1f}–{f[-1]:.1f} Hz), "
            f"rentang norm={np.min(s):+.2f} s/d {np.max(s):+.2f} dB (ref 1kHz={d['ref_1k_db']:.2f} dB)"
        )

    peq = parse_autoeq_peq()
    print(f"\n=== Verifikasi AutoEq KZ Saga ===")
    print(f"- Preamp: {peq['preamp_db']:+.1f} dB | Jumlah Filter ON: {len(peq['filters'])}")
    for idx, flt in enumerate(peq["filters"], 1):
        print(f"  {idx:2d}. {flt['type']:3s} | Fc={flt['fc']:7.1f} Hz | Gain={flt['gain_db']:+5.1f} dB | Q={flt['q']:.2f}")

    audio, sr = load_sample_audio()
    rms = float(np.sqrt(np.mean(audio ** 2)))
    peak = float(np.max(np.abs(audio)))
    print(f"\n=== Verifikasi Audio Musik Riil ===")
    print(f"- sample_music_48k.wav: fs={sr} Hz, len={len(audio)} sampel ({len(audio)/sr:.2f} s), RMS={rms:.4f}, Peak={peak:.4f}")


if __name__ == "__main__":
    download_all_data()
    verify_all_data()
