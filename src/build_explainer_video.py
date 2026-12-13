"""Renderer Video Edukasi Animasi 1080p (~5 Menit) untuk Proyek PSD IEM.

Membaca manifest narasi dari `outputs/video/_tts_cache/manifest.json` dan menyusun
video edukasi lengkap (`1920x1080`, 15 fps, H.264 + AAC 48 kHz) sesuai 5 segmen
pada `docs/03_skrip_video_edukasi_minggu3.md`:
1. `outputs/video/video_edukasi_psd_iem_full_narasi.mp4` (dengan narasi AI 3 pembicara + demo audio asli)
2. `outputs/video/video_edukasi_psd_iem_backing_tanpa_vo.mp4` (tanpa VO, siap untuk dubbing suara tim)
"""

from __future__ import annotations

import json
import math
import subprocess
import textwrap
from pathlib import Path

import imageio.v2 as iio
import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = PROJECT_ROOT / "outputs" / "audio"
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"
ANIM_DIR = PROJECT_ROOT / "outputs" / "animations"
VIDEO_DIR = PROJECT_ROOT / "outputs" / "video"
CACHE_DIR = VIDEO_DIR / "_tts_cache"
MANIFEST_PATH = CACHE_DIR / "manifest.json"
SAMPLE_MUSIC_PATH = PROJECT_ROOT / "data" / "audio" / "sample_music_48k.wav"

OUT_FULL_MP4 = VIDEO_DIR / "video_edukasi_psd_iem_full_narasi.mp4"
OUT_BACKING_MP4 = VIDEO_DIR / "video_edukasi_psd_iem_backing_tanpa_vo.mp4"
KEYFRAME_DIR = Path(
    r"C:\Users\renal\.gemini\antigravity\brain\1df9458e-47f2-449b-97ee-061e108b3bc0\scratch\video_keyframes"
)

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1920, 1080
FPS = 15
SR = 48000

# Palet warna
C_NAVY = (15, 23, 42)
C_SLATE_DARK = (30, 41, 59)
C_SLATE = (51, 65, 85)
C_MUTED = (100, 116, 139)
C_BG_LIGHT = (248, 250, 252)
C_WHITE = (255, 255, 255)
C_BORDER = (203, 213, 225)
C_CYAN = (2, 132, 199)
C_CYAN_BRIGHT = (56, 189, 248)
C_CYAN_TINT = (240, 249, 255)
C_AMBER = (217, 119, 6)
C_AMBER_TINT = (255, 251, 235)
C_EMERALD = (5, 150, 105)
C_EMERALD_TINT = (236, 253, 245)
C_RED = (220, 38, 38)
C_RED_TINT = (254, 242, 242)
C_PURPLE = (124, 58, 237)
C_PURPLE_TINT = (245, 243, 255)

SEG_TITLES = {
    1: "SEGMEN 1/5  ·  Pembukaan, Latar Belakang, & Data Riil",
    2: "SEGMEN 2/5  ·  Pemodelan H(z) & Uji PEQ Berantai KZ Saga",
    3: "SEGMEN 3/5  ·  Uji Sistem Invers Cai Wenji G(z) = 1/H(z)",
    4: "SEGMEN 4/5  ·  Demo Kode GitHub & Dashboard Streamlit",
    5: "SEGMEN 5/5  ·  Ringkasan Metrik, Kesimpulan, & Penutup",
}

SPEAKER_COLORS = {
    "anggota1": C_CYAN,
    "anggota2": C_AMBER,
    "anggota3": C_EMERALD,
}

# Font loader
FONT_REG_PATH = Path(r"C:\Windows\Fonts\segoeui.ttf")
FONT_BOLD_PATH = Path(r"C:\Windows\Fonts\segoeuib.ttf")
FONT_MONO_PATH = Path(r"C:\Windows\Fonts\consola.ttf")


def _font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO_PATH if mono else (FONT_BOLD_PATH if bold else FONT_REG_PATH)
    return ImageFont.truetype(str(path), size=size)


F_H1 = _font(44, bold=True)
F_H2 = _font(32, bold=True)
F_H3 = _font(25, bold=True)
F_BODY = _font(22, bold=False)
F_BODY_B = _font(22, bold=True)
F_SMALL = _font(19, bold=False)
F_SMALL_B = _font(19, bold=True)
F_SUB = _font(25, bold=True)
F_MONO = _font(20, mono=True)
F_MONO_SM = _font(17, mono=True)


# ==============================================================================
# Bagian 1: Konstruksi Master Audio (48 kHz Stereo) & Timeline Scene
# ==============================================================================


def _fade_edges(x: np.ndarray, fade_ms: float = 25.0) -> np.ndarray:
    n_fade = min(int(SR * fade_ms / 1000.0), len(x) // 4)
    if n_fade <= 1:
        return x
    y = x.copy()
    ramp = np.linspace(0.0, 1.0, n_fade)
    y[:n_fade] *= ramp
    y[-n_fade:] *= ramp[::-1]
    return y


def _load_mono_48k(path: Path) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float64")
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    if sr != SR:
        n_new = int(round(len(data) * SR / sr))
        data = np.interp(np.linspace(0, len(data) - 1, n_new), np.arange(len(data)), data)
    return data


def build_audio_and_timeline(manifest: list[dict]) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """Bangun track audio full VO & track backing tanpa VO, plus jadwal frame tiap scene."""
    intro_pad_s = 1.6
    inter_gap_s = 0.28
    outro_pad_s = 2.0

    timeline: list[dict] = []
    vo_segments: list[tuple[int, np.ndarray]] = []
    demo_segments: list[tuple[int, np.ndarray]] = []
    mute_bgm_ranges: list[tuple[int, int]] = []

    cursor_n = int(intro_pad_s * SR)

    # Intro card singkat sebelum s1_01_intro
    timeline.append(
        {
            "id": "s0_title_card",
            "segment": 1,
            "speaker": "anggota1",
            "speaker_label": "Ariq Yusran (Ketua)",
            "subtitle": "Kelompok 9 • Proyek Pengolahan Sinyal Digital (PSD) — KZ Saga Balanced vs Harmonic Empire Cai Wenji",
            "start_n": 0,
            "end_n": cursor_n,
            "vo_end_n": cursor_n,
            "demo_wav": None,
        }
    )

    for entry in manifest:
        vo_wav = _load_mono_48k(Path(entry["wav_file"]))
        peak = np.max(np.abs(vo_wav)) if len(vo_wav) else 1.0
        if peak > 1e-6:
            vo_wav = vo_wav * (0.68 / peak)
        vo_wav = _fade_edges(vo_wav, fade_ms=18.0)

        scene_start = cursor_n
        vo_segments.append((scene_start, vo_wav))
        cursor_n += len(vo_wav)
        vo_end = cursor_n

        demo_info = entry.get("demo_wav")
        if demo_info:
            cursor_n += int(0.18 * SR)
            demo_start = cursor_n
            raw_demo = _load_mono_48k(AUDIO_DIR / demo_info["file"])
            i0 = int(demo_info["start_sec"] * SR)
            n_demo = int(demo_info["duration"] * SR)
            seg_demo = raw_demo[i0 : i0 + n_demo].copy()
            if len(seg_demo) < n_demo:
                seg_demo = np.pad(seg_demo, (0, n_demo - len(seg_demo)))
            # Untuk klip tak stabil yang berpotensi clipping penuh, amankan amplitudo
            seg_demo = np.clip(seg_demo, -1.0, 1.0) * float(demo_info["gain"])
            seg_demo = _fade_edges(seg_demo, fade_ms=35.0)
            demo_segments.append((demo_start, seg_demo))
            cursor_n += len(seg_demo)
            demo_end = cursor_n
            mute_bgm_ranges.append((max(0, demo_start - int(0.25 * SR)), demo_end + int(0.25 * SR)))
            demo_meta = {**demo_info, "start_n": demo_start, "end_n": demo_end}
        else:
            demo_meta = None

        cursor_n += int(inter_gap_s * SR)
        timeline.append(
            {
                "id": entry["id"],
                "segment": entry["segment"],
                "speaker": entry["speaker"],
                "speaker_label": entry["speaker_label"],
                "subtitle": entry["subtitle"],
                "start_n": scene_start,
                "end_n": cursor_n,
                "vo_end_n": vo_end,
                "demo_wav": demo_meta,
            }
        )

    # Outro hold
    outro_start = cursor_n
    total_n = cursor_n + int(outro_pad_s * SR)
    timeline.append(
        {
            "id": "s5_outro_hold",
            "segment": 5,
            "speaker": "anggota1",
            "speaker_label": "Ariq Yusran (Ketua)",
            "subtitle": "Kelompok 9 — Repositori GitHub & Kode Program Reproducible — Terima Kasih!",
            "start_n": outro_start,
            "end_n": total_n,
            "vo_end_n": total_n,
            "demo_wav": None,
        }
    )

    # Susun background music lembut dari sample_music_48k.wav
    bgm_src = _load_mono_48k(SAMPLE_MUSIC_PATH)
    bgm_loop = np.resize(bgm_src, total_n).astype(np.float64)
    bgm_env = np.full(total_n, 0.022, dtype=np.float64)  # ~ -33 dB di bawah VO
    bgm_env[: int(intro_pad_s * SR)] = 0.042
    bgm_env[outro_start:] = np.linspace(0.038, 0.0, total_n - outro_start)
    for m0, m1 in mute_bgm_ranges:
        m0_c, m1_c = max(0, m0), min(total_n, m1)
        bgm_env[m0_c:m1_c] = 0.0
    # Haluskan transisi envelope BGM
    win = int(0.12 * SR)
    if win > 1:
        kernel = np.ones(win) / win
        bgm_env = np.convolve(bgm_env, kernel, mode="same")
    bgm_track = bgm_loop * bgm_env

    # Track 1: Full Narasi + Demo + BGM
    mix_full = bgm_track.copy()
    for pos, seg in vo_segments:
        mix_full[pos : pos + len(seg)] += seg
    for pos, seg in demo_segments:
        mix_full[pos : pos + len(seg)] += seg

    # Track 2: Backing tanpa VO (BGM + Demo Audio tetap ada)
    mix_backing = bgm_track.copy()
    for pos, seg in demo_segments:
        mix_backing[pos : pos + len(seg)] += seg

    mix_full = np.clip(mix_full, -0.96, 0.96)
    mix_backing = np.clip(mix_backing, -0.96, 0.96)

    stereo_full = np.column_stack([mix_full, mix_full]).astype(np.float32)
    stereo_backing = np.column_stack([mix_backing, mix_backing]).astype(np.float32)

    # Tambahkan indeks frame pada timeline
    for sc in timeline:
        sc["f0"] = int(round(sc["start_n"] / SR * FPS))
        sc["f1"] = int(round(sc["end_n"] / SR * FPS))
        if sc["demo_wav"]:
            sc["demo_wav"]["f0"] = int(round(sc["demo_wav"]["start_n"] / SR * FPS))
            sc["demo_wav"]["f1"] = int(round(sc["demo_wav"]["end_n"] / SR * FPS))
    timeline[-1]["f1"] = int(math.ceil(total_n / SR * FPS))
    return stereo_full, stereo_backing, timeline


# ==============================================================================
# Bagian 2: Utilitas Penggambaran Visual 1920x1080
# ==============================================================================


def _load_fit_image(path: Path, max_w: int, max_h: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    ratio = min(max_w / im.width, max_h / im.height)
    new_size = (int(round(im.width * ratio)), int(round(im.height * ratio)))
    return im.resize(new_size, Image.Resampling.LANCZOS)


def _draw_card(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    fill: tuple[int, int, int] = C_WHITE,
    outline: tuple[int, int, int] | None = C_BORDER,
    width: int = 2,
    radius: int = 14,
) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def _draw_wrapped(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    max_chars: int = 48,
    line_h: int = 30,
) -> int:
    cur_y = y
    for raw_line in text.split("\n"):
        lines = textwrap.wrap(raw_line, width=max_chars) or [""]
        for ln in lines:
            draw.text((x, cur_y), ln, font=font, fill=fill)
            cur_y += line_h
    return cur_y


def _draw_chrome_and_subtitle(
    canvas: Image.Image,
    segment: int,
    speaker: str,
    speaker_label: str,
    subtitle: str,
    progress_frac: float,
    demo_active: bool = False,
) -> Image.Image:
    im = canvas.copy()
    draw = ImageDraw.Draw(im)

    # Top Header Bar (y=0..84)
    draw.rectangle((0, 0, W, 84), fill=C_NAVY)
    draw.rectangle((0, 0, W // 2, 5), fill=C_CYAN)
    draw.rectangle((W // 2, 0, W, 5), fill=C_AMBER)

    seg_title = SEG_TITLES[segment]
    draw.text((48, 25), seg_title, font=F_H3, fill=C_WHITE)

    # Pill Pembicara Kanan Atas
    sp_col = SPEAKER_COLORS[speaker]
    pill_w = 340
    _draw_card(draw, (W - 48 - pill_w, 18, W - 48, 66), fill=C_SLATE_DARK, outline=sp_col, width=2, radius=18)
    draw.ellipse((W - 48 - pill_w + 18, 35, W - 48 - pill_w + 32, 49), fill=sp_col)
    draw.text((W - 48 - pill_w + 44, 29), speaker_label, font=F_SMALL_B, fill=C_WHITE)

    if demo_active:
        badge_w = 376
        bx0 = W - 48 - badge_w
        _draw_card(draw, (bx0, 100, W - 48, 144), fill=C_EMERALD, outline=C_WHITE, width=2, radius=18)
        draw.polygon([(bx0 + 22, 113), (bx0 + 22, 131), (bx0 + 36, 122)], fill=C_WHITE)
        draw.text((bx0 + 48, 110), "MEMUTAR DEMO AUDIO (.WAV)", font=F_SMALL_B, fill=C_WHITE)

    # Bottom Subtitle Bar (y=948..1072)
    draw.rectangle((0, 948, W, 1072), fill=C_NAVY)
    draw.line((0, 948, W, 948), fill=C_SLATE, width=2)

    sub_lines = textwrap.wrap(subtitle, width=88)[:2]
    total_txt_h = len(sub_lines) * 36
    y_sub = 948 + (124 - total_txt_h) // 2 - 2
    for ln in sub_lines:
        bbox = draw.textbbox((0, 0), ln, font=F_SUB)
        tw = bbox[2] - bbox[0]
        draw.text(((W - tw) // 2, y_sub), ln, font=F_SUB, fill=C_WHITE)
        y_sub += 36

    # Global Progress Bar (y=1072..1080)
    draw.rectangle((0, 1072, W, H), fill=C_SLATE_DARK)
    fill_w = max(0, min(W, int(round(W * progress_frac))))
    if fill_w > 0:
        draw.rectangle((0, 1072, fill_w, H), fill=C_CYAN_BRIGHT)

    return im


def _decode_mp4_frames(path: Path, target_size: tuple[int, int]) -> list[Image.Image]:
    reader = iio.get_reader(str(path))
    frames = []
    for frm in reader:
        pil = Image.fromarray(frm).convert("RGB").resize(target_size, Image.Resampling.BILINEAR)
        frames.append(pil)
    reader.close()
    return frames


def _compute_waveform_envelope(wav_file: str, start_sec: float, duration: float, width_px: int) -> tuple[np.ndarray, np.ndarray]:
    x = _load_mono_48k(AUDIO_DIR / wav_file)
    i0 = int(start_sec * SR)
    n = int(duration * SR)
    seg = x[i0 : i0 + n]
    if len(seg) < n:
        seg = np.pad(seg, (0, n - len(seg)))
    seg = np.clip(seg, -1.0, 1.0)
    bins = np.array_split(seg, width_px)
    mins = np.array([float(b.min()) if len(b) else 0.0 for b in bins])
    maxs = np.array([float(b.max()) if len(b) else 0.0 for b in bins])
    return mins, maxs


# ==============================================================================
# Bagian 3: Renderer Stage Khusus untuk Setiap Scene
# ==============================================================================


class VideoAssets:
    """Memuat seluruh gambar, animasi, dan gelombang audio sekali di awal."""

    def __init__(self) -> None:
        self.fig0 = _load_fit_image(FIG_DIR / "fig0_diagram_alur_pengerjaan.png", 1740, 790)
        self.fig1 = _load_fit_image(FIG_DIR / "fig1_iem_fr_and_pole_zero.png", 1230, 790)
        self.fig2 = _load_fit_image(FIG_DIR / "fig2_kz_saga_peq_stability.png", 1230, 790)
        self.fig3 = _load_fit_image(FIG_DIR / "fig3_cai_wenji_inverse_stability.png", 1230, 790)
        self.fig4 = _load_fit_image(FIG_DIR / "fig4_audio_simulation_comparison.png", 1230, 790)

        print("  Mendekode animasi anim1 & anim2 ...")
        self.anim1_frames = _decode_mp4_frames(ANIM_DIR / "anim1_iem_pole_stability.mp4", (1185, 790))
        self.anim2_frames = _decode_mp4_frames(ANIM_DIR / "anim2_iem_spectrum_comparison.mp4", (1185, 790))

        # Amplop waveform untuk player demo Segmen 2 & 3
        self.wave_w = 1220
        self.waves_s2 = [
            ("01_original.wav — Audio Musik Referensi (48 kHz)", C_CYAN, _compute_waveform_envelope("01_original.wav", 1.0, 3.0, self.wave_w)),
            ("04_kz_saga_extreme_q_ringing.wav — PEQ Extreme-Q 30× (Ringing, GD 70,32 ms)", C_PURPLE, _compute_waveform_envelope("04_kz_saga_extreme_q_ringing.wav", 1.0, 3.0, self.wave_w)),
            ("05_kz_saga_directform_unstable.wav — Direct Form 16-bit Q14 (Overflow |p|=1,4261)", C_RED, _compute_waveform_envelope("05_kz_saga_directform_unstable.wav", 0.0, 2.0, self.wave_w)),
        ]
        self.waves_s3 = [
            ("06_cai_wenji_analog.wav — Karakter Suara Cai Wenji (Stabil, H_CW)", C_AMBER, _compute_waveform_envelope("06_cai_wenji_analog.wav", 1.0, 2.5, self.wave_w)),
            ("07_cai_wenji_inverse_stable.wav — Dipulihkan Invers G_min (MSE 3,12×10⁻²⁸)", C_EMERALD, _compute_waveform_envelope("07_cai_wenji_inverse_stable.wav", 1.0, 2.5, self.wave_w)),
            ("08_cai_wenji_inverse_nmp_unstable.wav — Invers G_nmp (Overflow sejak 9 ms)", C_RED, _compute_waveform_envelope("08_cai_wenji_inverse_nmp_unstable.wav", 0.0, 2.0, self.wave_w)),
        ]


def _make_base_bg(dark: bool = False) -> Image.Image:
    return Image.new("RGB", (W, H), C_NAVY if dark else C_BG_LIGHT)


def _render_hero_stage(assets: VideoAssets, local_p: float) -> Image.Image:
    im = _make_base_bg(dark=True)
    draw = ImageDraw.Draw(im)

    # Judul kiri
    _draw_card(draw, (80, 145, 760, 198), fill=C_SLATE_DARK, outline=C_CYAN_BRIGHT, width=2, radius=20)
    draw.text((108, 159), "PROYEK PENGOLAHAN SINYAL DIGITAL (PSD)", font=F_SMALL_B, fill=C_CYAN_BRIGHT)

    _draw_wrapped(
        draw,
        80,
        235,
        "Analisis Kestabilan &\nFungsi Transfer Domain-Z\npada Pemrosesan Suara IEM",
        F_H1,
        C_WHITE,
        max_chars=30,
        line_h=60,
    )
    draw.text((80, 445), "Studi Perbandingan: KZ Saga Balanced vs Cai Wenji", font=F_H3, fill=C_CYAN_BRIGHT)

    _draw_card(draw, (80, 520, 1020, 690), fill=C_SLATE_DARK, outline=C_SLATE, width=2, radius=16)
    draw.rectangle((80, 520, 92, 690), fill=C_CYAN)
    _draw_wrapped(
        draw,
        118,
        545,
        "Memodelkan data Frequency Response riil menjadi fungsi alih H(z), memetakan pergeseran pole terhadap lingkaran satuan |z| = 1, dan memperdengarkan langsung dampaknya pada audio 48 kHz.",
        F_BODY,
        (226, 232, 240),
        max_chars=66,
        line_h=34,
    )

    _draw_card(draw, (80, 718, 1020, 882), fill=C_SLATE_DARK, outline=C_AMBER, width=2, radius=16)
    draw.text((112, 738), "Kelompok 9  •  Pengolahan Sinyal Digital (PSD)", font=F_BODY_B, fill=C_WHITE)
    draw.text(
        (112, 780),
        "Ariq Yusran (25031554070)   •   Gilang Hidayat (25031554123)",
        font=F_SMALL,
        fill=C_CYAN_BRIGHT,
    )
    draw.text(
        (112, 818),
        "Renaldo Agatha S. (25031554211)",
        font=F_SMALL,
        fill=C_CYAN_BRIGHT,
    )

    # Lingkaran Satuan Animasi di Kanan
    cx, cy, rad = 1460, 515, 250
    _draw_card(draw, (1120, 155, 1810, 865), fill=C_SLATE_DARK, outline=C_SLATE, width=2, radius=20)
    draw.text((1265, 185), "Lingkaran Satuan Bidang-Z (|z| = 1)", font=F_H3, fill=C_WHITE)

    draw.line((cx - 295, cy, cx + 295, cy), fill=C_SLATE, width=2)
    draw.line((cx, cy - 285, cx, cy + 285), fill=C_SLATE, width=2)
    draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(22, 46, 62), outline=C_CYAN_BRIGHT, width=3)

    # Titik pole berdenyut lembut di dalam |z| = 1
    ang = 0.72 + 0.15 * math.sin(local_p * 2 * math.pi)
    pr = 0.80 * rad
    for sign in (1, -1):
        px = int(cx + pr * math.cos(ang))
        py = int(cy + sign * pr * math.sin(ang))
        draw.line((px - 11, py - 11, px + 11, py + 11), fill=C_AMBER, width=4)
        draw.line((px - 11, py + 11, px + 11, py - 11), fill=C_AMBER, width=4)
    draw.text((1305, 800), "Syarat Stabil BIBO: |p| < 1", font=F_BODY_B, fill=C_EMERALD)
    return im


def _render_fig_with_panel(
    fig_img: Image.Image,
    panel_title: str,
    panel_accent: tuple[int, int, int],
    cards: list[tuple[str, str, tuple[int, int, int]]],
    fig_left: bool = True,
) -> Image.Image:
    im = _make_base_bg(dark=False)
    draw = ImageDraw.Draw(im)

    fx = 56 if fig_left else 634
    px = 1320 if fig_left else 56
    pw = 544

    # Frame gambar
    _draw_card(
        draw,
        (fx - 10, 114, fx + fig_img.width + 10, 124 + fig_img.height + 10),
        fill=C_WHITE,
        outline=C_BORDER,
        width=2,
        radius=14,
    )
    im.paste(fig_img, (fx, 124))

    # Panel kartu informasi
    _draw_card(draw, (px, 114, px + pw, 914), fill=C_WHITE, outline=C_BORDER, width=2, radius=16)
    draw.rounded_rectangle((px, 114, px + pw, 178), radius=14, fill=panel_accent)
    draw.rectangle((px, 150, px + pw, 178), fill=panel_accent)
    draw.text((px + 22, 132), panel_title, font=F_H3, fill=C_WHITE)

    y_c = 202
    for title, body, tint in cards:
        _draw_card(draw, (px + 20, y_c, px + pw - 20, y_c + 195), fill=tint, outline=C_BORDER, width=1, radius=12)
        draw.text((px + 36, y_c + 16), title, font=F_BODY_B, fill=C_NAVY)
        _draw_wrapped(draw, px + 36, y_c + 52, body, F_SMALL, C_SLATE, max_chars=40, line_h=27)
        y_c += 218
    return im


def _render_video_embed_stage(
    anim_frame: Image.Image,
    card_title: str,
    accent: tuple[int, int, int],
    bullets: list[tuple[str, str, tuple[int, int, int]]],
) -> Image.Image:
    im = _make_base_bg(dark=False)
    draw = ImageDraw.Draw(im)

    _draw_card(
        draw,
        (46, 114, 46 + anim_frame.width + 16, 122 + anim_frame.height + 16),
        fill=C_WHITE,
        outline=accent,
        width=3,
        radius=14,
    )
    im.paste(anim_frame, (54, 122))

    px, pw = 1272, 600
    _draw_card(draw, (px, 114, px + pw, 914), fill=C_WHITE, outline=C_BORDER, width=2, radius=16)
    draw.rounded_rectangle((px, 114, px + pw, 178), radius=14, fill=accent)
    draw.rectangle((px, 150, px + pw, 178), fill=accent)
    draw.text((px + 22, 132), card_title, font=F_H3, fill=C_WHITE)

    y_c = 202
    for title, body, tint in bullets:
        _draw_card(draw, (px + 20, y_c, px + pw - 20, y_c + 205), fill=tint, outline=C_BORDER, width=1, radius=12)
        draw.text((px + 36, y_c + 18), title, font=F_BODY_B, fill=C_NAVY)
        _draw_wrapped(draw, px + 36, y_c + 54, body, F_SMALL, C_SLATE, max_chars=44, line_h=27)
        y_c += 225
    return im


def _render_waveform_player_stage(
    title: str,
    tracks: list[tuple[str, tuple[int, int, int], tuple[np.ndarray, np.ndarray]]],
    active_idx: int,
    play_frac: float,
    note_lines: list[str],
) -> Image.Image:
    im = _make_base_bg(dark=False)
    draw = ImageDraw.Draw(im)

    # Header panel stage
    draw.text((64, 112), title, font=F_H2, fill=C_NAVY)

    # 3 track oscilloscope di kiri (x=64..1344)
    y_top = 172
    track_h = 225
    gap = 22
    wx0, wx1 = 92, 92 + 1220
    for idx, (label, col, (mins, maxs)) in enumerate(tracks):
        is_active = idx == active_idx
        y0 = y_top + idx * (track_h + gap)
        y1 = y0 + track_h
        bg = C_WHITE if is_active else (241, 245, 249)
        brd = col if is_active else C_BORDER
        _draw_card(draw, (64, y0, 1348, y1), fill=bg, outline=brd, width=3 if is_active else 1, radius=14)

        badge_txt = "SEDANG DIPUTAR" if is_active else ("SIAP" if idx > active_idx else "SELESAI")
        draw.text((92, y0 + 16), label, font=F_BODY_B, fill=col if is_active else C_MUTED)
        _draw_card(draw, (1165, y0 + 14, 1326, y0 + 48), fill=col if is_active else C_BORDER, outline=None, radius=12)
        draw.text((1178, y0 + 19), badge_txt, font=F_MONO_SM, fill=C_WHITE if is_active else C_SLATE)

        # Sumbu tengah waveform
        ymid = y0 + 135
        amp_scale = 68.0
        draw.line((wx0, ymid, wx1, ymid), fill=C_BORDER, width=1)
        for px_i in range(len(mins)):
            x_px = wx0 + px_i
            ya = int(ymid - maxs[px_i] * amp_scale)
            yb = int(ymid - mins[px_i] * amp_scale)
            line_col = col if is_active else (148, 163, 184)
            draw.line((x_px, ya, x_px, yb), fill=line_col, width=1)

        # Garis playhead bergerak pada track aktif
        if is_active:
            ph_x = wx0 + int(round(max(0.0, min(1.0, play_frac)) * (len(mins) - 1)))
            draw.line((ph_x, y0 + 58, ph_x, y1 - 14), fill=C_NAVY, width=4)
            draw.polygon([(ph_x - 8, y0 + 54), (ph_x + 8, y0 + 54), (ph_x, y0 + 66)], fill=C_NAVY)

    # Panel kanan catatan verifikasi konvolusi
    px = 1380
    _draw_card(draw, (px, 172, 1856, 891), fill=C_WHITE, outline=C_BORDER, width=2, radius=16)
    draw.rounded_rectangle((px, 172, 1856, 236), radius=14, fill=C_NAVY)
    draw.rectangle((px, 210, 1856, 236), fill=C_NAVY)
    draw.text((px + 22, 190), "Bukti Auditif & Konvolusi", font=F_H3, fill=C_CYAN_BRIGHT)

    cur_y = 266
    for i_n, n_txt in enumerate(note_lines):
        tint = [C_CYAN_TINT, C_EMERALD_TINT, C_AMBER_TINT][i_n % 3]
        _draw_card(draw, (px + 20, cur_y, 1836, cur_y + 172), fill=tint, outline=C_BORDER, width=1, radius=12)
        _draw_wrapped(draw, px + 36, cur_y + 20, n_txt, F_SMALL, C_NAVY, max_chars=34, line_h=28)
        cur_y += 196

    return im


def _render_github_terminal_stage(local_p: float) -> Image.Image:
    im = _make_base_bg(dark=False)
    draw = ImageDraw.Draw(im)

    # Kiri: Struktur Repo GitHub
    _draw_card(draw, (64, 114, 930, 910), fill=C_WHITE, outline=C_BORDER, width=2, radius=16)
    draw.rounded_rectangle((64, 114, 930, 178), radius=14, fill=C_NAVY)
    draw.rectangle((64, 150, 930, 178), fill=C_NAVY)
    draw.text((90, 132), "Repositori GitHub: psd-iem-stability (Reproducible)", font=F_H3, fill=C_WHITE)

    tree_lines = [
        ("data/", "FR Squiglink L/R, AutoEq 10-band, sample_music_48k.wav", C_CYAN_TINT),
        ("src/", "download_data.py, iem_dsp.py, run_experiments.py, animations", C_BG_LIGHT),
        ("notebooks/", "analisis_kestabilan_iem_domain_z.ipynb (12 sel siap pakai)", C_AMBER_TINT),
        ("outputs/", "4 grafik 300 DPI, 4 tabel CSV, 8 file .wav, 2 animasi MP4", C_BG_LIGHT),
        ("app/", "streamlit_app.py (Dashboard Web Interaktif 4 Tab)", C_EMERALD_TINT),
        ("README.md", "Dokumentasi alur instalasi (.venv) & reproduksi hasil", C_BG_LIGHT),
    ]
    y_t = 202
    for folder, desc, tint in tree_lines:
        _draw_card(draw, (90, y_t, 904, y_t + 100), fill=tint, outline=C_BORDER, width=1, radius=10)
        draw.text((112, y_t + 14), folder, font=F_MONO, fill=C_CYAN)
        _draw_wrapped(draw, 112, y_t + 46, desc, F_SMALL, C_SLATE, max_chars=66, line_h=24)
        y_t += 114

    # Kanan: Terminal Animasi Typing
    _draw_card(draw, (966, 114, 1856, 910), fill=C_NAVY, outline=C_SLATE, width=2, radius=16)
    draw.ellipse((996, 138, 1014, 156), fill=C_RED)
    draw.ellipse((1026, 138, 1044, 156), fill=C_AMBER)
    draw.ellipse((1056, 138, 1074, 156), fill=C_EMERALD)
    draw.text((1104, 135), "PowerShell — Reproduksi & Demo Streamlit", font=F_MONO_SM, fill=(148, 163, 184))
    draw.line((966, 178, 1856, 178), fill=C_SLATE, width=2)

    cmds = [
        "$ git clone https://github.com/kelompok/psd-iem-stability.git",
        "$ cd psd-iem-stability && .venv\\Scripts\\Activate.ps1",
        "$ python src/run_experiments.py",
        "  [OK] Fit RMSE KZ Saga = 0.15 dB | Cai Wenji = 0.43 dB",
        "  [OK] Saved 4 tables CSV & 8 clips .wav",
        "$ streamlit run app/streamlit_app.py",
        "  Local URL: http://localhost:8501",
    ]
    n_vis = max(2, int(round(local_p * len(cmds))))
    y_cmd = 212
    for line in cmds[:n_vis]:
        col = C_EMERALD if "[OK]" in line or "http://" in line else (C_CYAN_BRIGHT if line.startswith("$") else C_WHITE)
        _draw_wrapped(draw, 996, y_cmd, line, F_MONO, col, max_chars=64, line_h=30)
        y_cmd += 84
    return im


def _render_streamlit_sliders_stage(local_p: float) -> Image.Image:
    im = _make_base_bg(dark=False)
    draw = ImageDraw.Draw(im)

    # Frame Browser Streamlit
    _draw_card(draw, (56, 110, 1864, 916), fill=C_WHITE, outline=C_BORDER, width=2, radius=16)
    draw.rounded_rectangle((56, 110, 1864, 168), radius=14, fill=(241, 245, 249))
    draw.rectangle((56, 145, 1864, 168), fill=(241, 245, 249))
    draw.text((90, 125), "http://localhost:8501  —  Dashboard Analisis Kestabilan IEM (Streamlit)", font=F_MONO, fill=C_SLATE)

    # Tabs Bar
    tabs = ["Tab 1: FR & H(z)", "Tab 2: PEQ KZ Saga (Aktif)", "Tab 3: Invers Cai Wenji", "Tab 4: Audio & .wav"]
    tx = 88
    for i, t_lbl in enumerate(tabs):
        active = i == 1
        _draw_card(
            draw,
            (tx, 184, tx + 290, 226),
            fill=C_CYAN if active else C_BG_LIGHT,
            outline=C_CYAN if active else C_BORDER,
            width=2 if active else 1,
            radius=10,
        )
        draw.text((tx + 18, 194), t_lbl, font=F_SMALL_B, fill=C_WHITE if active else C_SLATE)
        tx += 308

    # Sidebar Kontrol Kiri
    _draw_card(draw, (88, 246, 620, 886), fill=C_BG_LIGHT, outline=C_BORDER, width=1, radius=14)
    draw.text((116, 272), "Parameter Uji Kestabilan PEQ", font=F_H3, fill=C_NAVY)

    # Animasi 2 fase: Fase A (0..0.60) geser Q 1x->30x pada SOS; Fase B (0.60..1.0) pilih Direct Form 16-bit Q14
    in_df_phase = local_p >= 0.60
    q_val = 1.0 + 29.0 * min(1.0, local_p / 0.55) if not in_df_phase else 1.0

    # Slider Q-factor
    draw.text((116, 336), f"Skala Q-Factor: {q_val:.1f}x", font=F_BODY_B, fill=C_NAVY)
    draw.rounded_rectangle((116, 378, 588, 392), radius=7, fill=C_BORDER)
    frac_q = (q_val - 1.0) / 29.0
    hx = 116 + int(round(frac_q * (588 - 116)))
    draw.rounded_rectangle((116, 378, max(124, hx), 392), radius=7, fill=C_CYAN)
    draw.ellipse((hx - 14, 371, hx + 14, 399), fill=C_NAVY, outline=C_WHITE, width=3)

    # Slider Gain
    draw.text((116, 444), "Skala Gain: 2.5x", font=F_BODY_B, fill=C_NAVY)
    draw.rounded_rectangle((116, 486, 588, 500), radius=7, fill=C_CYAN)
    draw.ellipse((558, 479, 586, 507), fill=C_NAVY, outline=C_WHITE, width=3)

    # Toggle Struktur Filter
    draw.text((116, 550), "Arsitektur & Kuantisasi:", font=F_BODY_B, fill=C_NAVY)
    _draw_card(draw, (116, 594, 588, 646), fill=C_WHITE if in_df_phase else C_CYAN_TINT, outline=C_BORDER if in_df_phase else C_CYAN, width=2, radius=10)
    draw.text((134, 608), "( ) Second-Order Sections (SOS float64)" if in_df_phase else "(•) Second-Order Sections (SOS float64)", font=F_SMALL_B, fill=C_NAVY)

    _draw_card(draw, (116, 662, 588, 714), fill=C_RED_TINT if in_df_phase else C_WHITE, outline=C_RED if in_df_phase else C_BORDER, width=2, radius=10)
    draw.text((134, 676), "(•) Direct Form (b, a) 16-bit Q14" if in_df_phase else "( ) Direct Form (b, a) 16-bit Q14", font=F_SMALL_B, fill=C_RED if in_df_phase else C_NAVY)

    # Status Kestabilan Card
    if in_df_phase:
        st_bg, st_col, st_txt, p_txt = C_RED_TINT, C_RED, "TIDAK STABIL (|p| > 1)", "max|p| = 1,4261  •  Overflow!"
    elif q_val > 15.0:
        st_bg, st_col, st_txt, p_txt = C_AMBER_TINT, C_AMBER, "STABIL — RINGING EKSTREM", f"max|p| = {0.9976 + 0.0021 * frac_q:.4f}  •  GD 70,3 ms"
    else:
        st_bg, st_col, st_txt, p_txt = C_EMERALD_TINT, C_EMERALD, "STABIL (BIBO)", f"max|p| = {0.9976 + 0.0021 * frac_q:.4f} < 1"

    _draw_card(draw, (116, 748, 588, 858), fill=st_bg, outline=st_col, width=2, radius=12)
    draw.text((136, 766), st_txt, font=F_H3, fill=st_col)
    draw.text((136, 808), p_txt, font=F_MONO, fill=C_NAVY)

    # Kanan: Peta Bidang-Z Live Interaktif
    _draw_card(draw, (652, 246, 1832, 886), fill=C_WHITE, outline=C_BORDER, width=1, radius=14)
    draw.text((684, 272), "Peta Pole-Zero Real-Time terhadap Lingkaran Satuan |z| = 1", font=F_H3, fill=C_NAVY)

    cx, cy, rad = 1242, 578, 225
    draw.line((cx - 320, cy, cx + 320, cy), fill=C_BORDER, width=2)
    draw.line((cx, cy - 265, cx, cy + 265), fill=C_BORDER, width=2)
    draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(240, 253, 244), outline=C_NAVY, width=3)

    # Gambar pole bergerak halus atau meloncat keluar lingkaran satuan
    angles = [0.18, 0.42, 0.78, 1.15]
    for a in angles:
        r_plot = (1.4261 if a == 0.42 else 1.18) if in_df_phase else (0.90 + 0.098 * frac_q)
        for sign in (1, -1):
            px = int(cx + r_plot * rad * math.cos(a))
            py = int(cy + sign * r_plot * rad * math.sin(a))
            p_col = C_RED if (in_df_phase and r_plot > 1.0) else C_CYAN
            draw.line((px - 10, py - 10, px + 10, py + 10), fill=p_col, width=4)
            draw.line((px - 10, py + 10, px + 10, py - 10), fill=p_col, width=4)

    return im


def _render_streamlit_audio_stage(local_p: float) -> Image.Image:
    im = _make_base_bg(dark=False)
    draw = ImageDraw.Draw(im)

    _draw_card(draw, (56, 110, 1864, 916), fill=C_WHITE, outline=C_BORDER, width=2, radius=16)
    draw.rounded_rectangle((56, 110, 1864, 168), radius=14, fill=(241, 245, 249))
    draw.rectangle((56, 145, 1864, 168), fill=(241, 245, 249))
    draw.text((90, 125), "http://localhost:8501  —  Tab 3 (Invers Cai Wenji) & Tab 4 (Simulasi Audio .wav)", font=F_MONO, fill=C_SLATE)

    # Panel Kiri: Uji Invers G_min vs G_nmp
    _draw_card(draw, (88, 196, 940, 884), fill=C_BG_LIGHT, outline=C_BORDER, width=1, radius=14)
    draw.text((116, 222), "Tab 3 — Mode Invers Cai Wenji G(z) = 1/H(z)", font=F_H3, fill=C_NAVY)

    nmp_on = local_p >= 0.45
    _draw_card(draw, (116, 276, 910, 344), fill=C_AMBER_TINT if nmp_on else C_EMERALD_TINT, outline=C_AMBER if nmp_on else C_EMERALD, width=2, radius=12)
    draw.text(
        (138, 296),
        "[AKTIF] Non-Minimum-Phase (Pantulan Pita 7007 Hz → |p| = 1,1134)" if nmp_on else "[AKTIF] Minimum-Phase Stabil (G_min → max|p| = 0,9913)",
        font=F_BODY_B,
        fill=C_NAVY,
    )

    kpis = [
        ("MSE Pemulihan G_min", "3,12 × 10⁻²⁸", C_EMERALD),
        ("Spectral RMSE", "0,00 dB", C_CYAN),
        ("G_nmp Overflow", "t ≈ 9 ms" if nmp_on else "Stabil", C_RED if nmp_on else C_EMERALD),
    ]
    kx = 116
    for k_lbl, k_val, k_col in kpis:
        _draw_card(draw, (kx, 376, kx + 250, 506), fill=C_WHITE, outline=k_col, width=2, radius=12)
        draw.text((kx + 18, 396), k_lbl, font=F_SMALL, fill=C_MUTED)
        draw.text((kx + 18, 438), k_val, font=F_H2, fill=k_col)
        kx += 268

    _draw_card(draw, (116, 540, 910, 854), fill=C_WHITE, outline=C_BORDER, width=1, radius=12)
    draw.text((138, 564), "Perbandingan Respon Invers:", font=F_BODY_B, fill=C_NAVY)
    _draw_wrapped(
        draw,
        138,
        610,
        "• G_min(z) memulihkan audio Cai Wenji kembali bersih identik ke sinyal referensi.\n"
        "• G_nmp(z) membuktikan zero di luar lingkaran satuan langsung meledak saat dibalik.\n"
        "• G_reg(z) memantulkan pole keluar kembali ke dalam |z| < 1 (RMSE 0,36 dB).",
        F_BODY,
        C_SLATE,
        max_chars=52,
        line_h=36,
    )

    # Panel Kanan: Tab 4 Upload & Play Audio
    _draw_card(draw, (972, 196, 1832, 884), fill=C_BG_LIGHT, outline=C_BORDER, width=1, radius=14)
    draw.text((1000, 222), "Tab 4 — Unggah .wav Kustom & Pemutar Audio", font=F_H3, fill=C_NAVY)

    _draw_card(draw, (1000, 280, 1802, 412), fill=C_WHITE, outline=C_CYAN, width=2, radius=12)
    draw.text((1030, 304), "Unggah Audio (.wav 48 kHz) — sample_music_48k.wav (8,0 dtk)", font=F_BODY_B, fill=C_CYAN)
    draw.text((1030, 352), "Drag and drop file here  •  Limit 200MB per file  •  WAV", font=F_SMALL, fill=C_MUTED)

    players = [
        ("01_original.wav — Referensi Asli", C_CYAN, False),
        ("07_cai_wenji_inverse_stable.wav — Pulih G_min", C_EMERALD, not nmp_on),
        ("08_cai_wenji_inverse_nmp_unstable.wav — G_nmp Pecah", C_RED, nmp_on),
    ]
    py = 448
    for p_txt, p_col, playing in players:
        _draw_card(draw, (1000, py, 1802, py + 110), fill=C_WHITE, outline=p_col if playing else C_BORDER, width=3 if playing else 1, radius=12)
        draw.polygon([(1026, py + 22), (1026, py + 40), (1040, py + 31)], fill=p_col if playing else C_NAVY)
        draw.text((1052, py + 18), p_txt, font=F_BODY_B, fill=p_col if playing else C_NAVY)
        draw.rounded_rectangle((1024, py + 62, 1774, py + 76), radius=7, fill=C_BORDER)
        bar_w = int(round((local_p if playing else 0.35) * (1774 - 1024)))
        draw.rounded_rectangle((1024, py + 62, 1024 + max(16, bar_w), py + 76), radius=7, fill=p_col)
        py += 136

    return im


def _render_takeaways_stage(local_p: float) -> Image.Image:
    im = _make_base_bg(dark=True)
    draw = ImageDraw.Draw(im)

    draw.text((88, 138), "Dua Pelajaran Rekayasa Utama & Penutup", font=F_H1, fill=C_WHITE)

    # 2 Kartu Kesimpulan
    _draw_card(draw, (88, 224, 932, 626), fill=C_SLATE_DARK, outline=C_CYAN_BRIGHT, width=3, radius=18)
    draw.rounded_rectangle((88, 224, 932, 294), radius=16, fill=C_CYAN)
    draw.rectangle((88, 266, 932, 294), fill=C_CYAN)
    draw.text((118, 242), "1. Wajib Pakai Struktur SOS pada Filter EQ", font=F_H3, fill=C_WHITE)
    _draw_wrapped(
        draw,
        118,
        326,
        "• Second-Order Sections (SOS) memecah filter orde tinggi menjadi blok orde-2 sehingga tahan kuantisasi 16-bit Q14 (max|p| = 0,9978).\n\n"
        "• Direct Form (b, a) orde 20 sangat rentan pembulatan polinomial dan pecah (max|p| = 1,4261 > 1).",
        F_BODY,
        (226, 232, 240),
        max_chars=50,
        line_h=33,
    )

    _draw_card(draw, (988, 224, 1832, 626), fill=C_SLATE_DARK, outline=C_AMBER, width=3, radius=18)
    draw.rounded_rectangle((988, 224, 1832, 294), radius=16, fill=C_AMBER)
    draw.rectangle((988, 266, 1832, 294), fill=C_AMBER)
    draw.text((1018, 242), "2. Invers Filter Wajib Minimum-Phase", font=F_H3, fill=C_WHITE)
    _draw_wrapped(
        draw,
        1018,
        326,
        "• Pembalikan G(z) = 1/H(z) menukar zero menjadi pole. Zero non-minimum-phase (|z| > 1) meledakkan sistem (max|p| = 1,1134).\n\n"
        "• Solusinya adalah koreksi minimum-phase (G_min, MSE 3,12×10⁻²⁸) atau regularisasi pantulan pole (G_reg).",
        F_BODY,
        (226, 232, 240),
        max_chars=50,
        line_h=33,
    )

    # Kartu Penutup GitHub & Ucapan Terima Kasih
    _draw_card(draw, (88, 668, 1832, 882), fill=C_SLATE_DARK, outline=C_EMERALD, width=3, radius=18)
    draw.text((126, 698), "Terima Kasih Telah Menonton — Sampai Jumpa pada Presentasi UAS!", font=F_H2, fill=C_EMERALD)
    draw.text(
        (126, 758),
        "Kelompok 9  •  Ariq Yusran (25031554070)  •  Gilang Hidayat (25031554123)  •  Renaldo Agatha S. (25031554211)",
        font=F_BODY_B,
        fill=C_WHITE,
    )
    draw.text(
        (126, 806),
        "Repositori Reproducible: psd-iem-stability  •  KZ Saga Balanced vs Harmonic Empire Cai Wenji  •  PSD 2026",
        font=F_SMALL,
        fill=C_CYAN_BRIGHT,
    )
    return im


def _build_scene_static_base(sc_id: str, assets: VideoAssets) -> Image.Image | None:
    """Bangun frame dasar statis untuk scene yang hanya butuh chrome/fade/progress."""
    if sc_id == "s1_02_flow":
        return _render_fig_with_panel(
            _load_fit_image(FIG_DIR / "fig0_diagram_alur_pengerjaan.png", 1230, 790),
            "Alur Kerja Proyek (5 Tahap)",
            C_CYAN,
            [
                ("1. Akuisisi Data Riil", "FR Squiglink satu rig (KZ Saga Balanced & Cai Wenji), PEQ AutoEq, & musik 48 kHz.", C_CYAN_TINT),
                ("2. Pemodelan & Uji Bidang-Z", "Fitting H(z) 7-band RBJ lalu uji batas lingkaran satuan |p| < 1 pada PEQ & Invers.", C_AMBER_TINT),
                ("3. Simulasi Audio & Luaran", "Konvolusi y[n] = x[n]*h[n] menjadi 8 klip .wav, grafik 300 DPI, animasi, & Streamlit.", C_EMERALD_TINT),
            ],
        )
    if sc_id == "s1_03_data":
        return _render_fig_with_panel(
            assets.fig1,
            "Sumber Data Riil (Non-Sintetis)",
            C_CYAN,
            [
                ("Frequency Response (REW)", "Pengukuran rig identik fernandagunsan.squig.link (688–689 titik, 1 Hz–20 kHz).", C_CYAN_TINT),
                ("AutoEq PEQ KZ Saga (10-Band)", "Profil resmi jaakkopasanen/AutoEq: filter LSC, PK, HSC dengan Preamp -3,6 dB.", C_AMBER_TINT),
                ("Audio Musik Riil 48 kHz", "Klip musik publik (librosa/data), mono 8 detik aktif ternormalisasi -3 dBFS.", C_EMERALD_TINT),
            ],
        )
    if sc_id == "s2_01_hz_fit":
        return _render_fig_with_panel(
            assets.fig1,
            "Hasil 1: Model H(z) 7-Band",
            C_NAVY,
            [
                ("KZ Saga Balanced (Orde 14)", "Fit RMSE = 0,15 dB  •  max|p| = 0,9937  •  max|z| = 0,9935  •  Stabil BIBO & Min-Phase.", C_CYAN_TINT),
                ("Harmonic Empire Cai Wenji", "Fit RMSE = 0,43 dB  •  max|p| = 0,9944  •  max|z| = 0,9913  •  Stabil BIBO & Min-Phase.", C_AMBER_TINT),
                ("Makna Fisis Pole Awal", "Seluruh 14 pole kedua model berada aman di dalam lingkaran satuan (|p| < 1).", C_EMERALD_TINT),
            ],
        )
    if sc_id == "s2_03_directform":
        return _render_fig_with_panel(
            assets.fig2,
            "SOS vs Direct Form 16-bit Q14",
            C_RED,
            [
                ("SOS 16-bit Q14 Tetap Aman", "Struktur bertingkat menjaga pole tetap di dalam lingkaran satuan (max|p| = 0,9978).", C_EMERALD_TINT),
                ("Direct Form Orde 20 Gagal", "Penggabungan polinomial (b, a) rentan galat pembulatan: Q 3× pecah (max|p| = 1,0220).", C_AMBER_TINT),
                ("Direct Form 16-bit Meledak!", "Kuantisasi Q14 melempar pole ke max|p| = 1,4261 > 1 dan sinyal audio overflow!", C_RED_TINT),
            ],
        )
    if sc_id == "s3_01_inverse_theory":
        return _render_fig_with_panel(
            assets.fig3,
            "Konsep Invers G(z) = 1/H(z)",
            C_AMBER,
            [
                ("Pertukaran Zero ↔ Pole", "Membalik sistem H(z) = B(z)/A(z) ke G(z) = A(z)/B(z) menjadikan zero H(z) sebagai pole G(z).", C_AMBER_TINT),
                ("Invers Minimum-Phase (G_min)", "Karena semua zero H_CW berada di |z| < 1, G_min stabil di max|p| = 0,9913 (RMSE 0,00 dB).", C_EMERALD_TINT),
                ("Risiko Non-Minimum-Phase", "Cukup satu pasang zero di luar |z| = 1 untuk membuat sistem invers meledak eksponensial.", C_RED_TINT),
            ],
        )
    if sc_id == "s3_02_nmp_reg":
        return _render_fig_with_panel(
            assets.fig3,
            "G_min vs G_nmp vs G_reg",
            C_NAVY,
            [
                ("Ilusi Kurva Magnitudo Identik", "Refleksi all-pass pita 7007 Hz menjaga |H| nyaris identik (selisih hanya 1,63×10⁻¹⁴ dB)!", C_CYAN_TINT),
                ("G_nmp Meledak (max|p| = 1,1134)", "Begitu dibalik, zero di |z| = 1,1134 berubah menjadi pole tak stabil; g[n] overflow sejak 9 ms.", C_RED_TINT),
                ("Solusi Stabilized G_reg(z)", "Pantulan pole balik ke dalam |z| < 1 memulihkan kestabilan (flat target RMSE hanya 0,36 dB).", C_EMERALD_TINT),
            ],
        )
    if sc_id == "s5_01_metrics":
        return _render_fig_with_panel(
            assets.fig4,
            "Ringkasan Metrik Audio (48 kHz)",
            C_CYAN,
            [
                ("Konvolusi LTI Tervalidasi", "Konvolusi langsung y = x * h (4096 tap) ekuivalen sosfilt hingga RMSE = 4,19 × 10⁻¹⁴.", C_CYAN_TINT),
                ("Pemulihan Identik vs Distorsi", "G_min memulihkan Cai Wenji (MSE = 3,12×10⁻²⁸); Extreme-Q 30× merusak spektrum 8,82 dB.", C_EMERALD_TINT),
                ("Batas Kestabilan Mutlak", "Direct Form 16-bit & invers G_nmp melampaui |z| = 1 sehingga mengalami clipping/overflow 100%.", C_RED_TINT),
            ],
        )
    return None


def render_scene_frame(
    sc: dict,
    frame_idx: int,
    total_frames: int,
    assets: VideoAssets,
    static_cache: dict[str, Image.Image],
) -> Image.Image:
    sc_id = sc["id"]
    f0, f1 = sc["f0"], max(sc["f0"] + 1, sc["f1"])
    local_p = max(0.0, min(1.0, (frame_idx - f0) / (f1 - f0)))
    demo = sc.get("demo_wav")
    demo_active = False
    demo_frac = 0.0
    if demo and frame_idx >= demo["f0"]:
        demo_active = True
        demo_frac = max(0.0, min(1.0, (frame_idx - demo["f0"]) / max(1, demo["f1"] - demo["f0"])))

    if sc_id in static_cache:
        stage = static_cache[sc_id]
    elif sc_id in ("s0_title_card", "s1_01_intro"):
        stage = _render_hero_stage(assets, local_p)
    elif sc_id == "s2_02_anim1_peq":
        a_idx = int(local_p * (len(assets.anim1_frames) - 1))
        stage = _render_video_embed_stage(
            assets.anim1_frames[a_idx],
            "Animasi Bidang-Z: Pergeseran Pole PEQ",
            C_CYAN,
            [
                ("Q Naik → Pole Mendekati |z| = 1", "Pada Extreme-Q 30× di SOS, max|p| bergeser hingga 0,9997 (sangat dekat batas lingkaran satuan).", C_CYAN_TINT),
                ("Efek Ringing & Group Delay", "Energi impuls bertahan lama: Norm Σ|h[n]| naik ke 9,75 dan Group Delay mencapai 70,32 ms.", C_PURPLE_TINT),
                ("Melewati Lingkaran Satuan", "Begitu |p| ≥ 1, respon impuls h[n] tak lagi meluruh dan sinyal keluaran audio meledak.", C_RED_TINT),
            ],
        )
    elif sc_id in ("s2_04_demo_ori", "s2_05_demo_ringing", "s2_06_demo_df_explode"):
        act_idx = {"s2_04_demo_ori": 0, "s2_05_demo_ringing": 1, "s2_06_demo_df_explode": 2}[sc_id]
        stage = _render_waveform_player_stage(
            "Uji Dengar Audio 48 kHz — Filter PEQ Berantai KZ Saga Balanced",
            assets.waves_s2,
            active_idx=act_idx,
            play_frac=demo_frac if demo_active else 0.0,
            note_lines=[
                "1. Audio Referensi (48 kHz): bersih tanpa pewarnaan filter maupun distorsi fase.",
                "2. Extreme-Q 30× (SOS): masih stabil (|p|=0,9997), namun terdengar efek ringing & Spectral RMSE 8,82 dB.",
                "3. Direct Form 16-bit Q14: pole di 1,4261 membuat amplitudo overflow! (Diturunkan -14 dB agar aman di speaker).",
            ],
        )
    elif sc_id == "s3_03_anim2_demo_cw":
        if not demo_active:
            vo_frac = max(0.0, min(1.0, (frame_idx - f0) / max(1, demo["f0"] - f0)))
            a_idx = int(vo_frac * (len(assets.anim2_frames) - 1))
            stage = _render_video_embed_stage(
                assets.anim2_frames[a_idx],
                "Animasi Spektrum Real-Time & Konvolusi",
                C_AMBER,
                [
                    ("Ekuivalensi Konvolusi LTI", "Konvolusi langsung y[n] = x[n]*h[n] (4096 tap) cocok dengan sosfilt hingga RMSE 4,19 × 10⁻¹⁴.", C_CYAN_TINT),
                    ("Karakter Berbeda Kedua IEM", "Kurva spektrum menampilkan warna vokal/bass berbeda antara KZ Saga Balanced dan Cai Wenji.", C_AMBER_TINT),
                    ("Pemulihan Identik oleh G_min", "Keluaran Cai Wenji + G_min bertumpuk sempurna dengan spektrum audio Original (0,00 dB).", C_EMERALD_TINT),
                ],
            )
        else:
            stage = _render_waveform_player_stage(
                "Uji Dengar Audio 48 kHz — Sistem Invers Harmonic Empire Cai Wenji",
                assets.waves_s3,
                active_idx=0,
                play_frac=demo_frac,
                note_lines=[
                    "1. Cai Wenji Analog (H_CW): sinyal melewati respon akustik 7-band Cai Wenji (SNR 9,89 dB).",
                    "2. Invers G_min: membalik respon dengan aman dan mengembalikan sinyal asli (MSE 3,12×10⁻²⁸).",
                    "3. Invers G_nmp: overflow sejak t ≈ 9 ms akibat pole di |p| = 1,1134 > 1!",
                ],
            )
    elif sc_id in ("s3_04_demo_gmin", "s3_05_demo_gnmp"):
        act_idx = 1 if sc_id == "s3_04_demo_gmin" else 2
        stage = _render_waveform_player_stage(
            "Uji Dengar Audio 48 kHz — Sistem Invers Harmonic Empire Cai Wenji",
            assets.waves_s3,
            active_idx=act_idx,
            play_frac=demo_frac if demo_active else 0.0,
            note_lines=[
                "1. Cai Wenji Analog (H_CW): sinyal melewati respon akustik 7-band Cai Wenji (SNR 9,89 dB).",
                "2. Invers G_min: membalik respon dengan aman dan mengembalikan sinyal asli (MSE 3,12×10⁻²⁸).",
                "3. Invers G_nmp: overflow sejak t ≈ 9 ms akibat pole di |p| = 1,1134 > 1! (Diturunkan -14 dB).",
            ],
        )
    elif sc_id == "s4_01_github":
        stage = _render_github_terminal_stage(local_p)
    elif sc_id == "s4_02_streamlit_sliders":
        stage = _render_streamlit_sliders_stage(local_p)
    elif sc_id == "s4_03_streamlit_audio":
        stage = _render_streamlit_audio_stage(local_p)
    elif sc_id in ("s5_02_takeaways", "s5_outro_hold"):
        stage = _render_takeaways_stage(local_p)
    else:
        stage = _make_base_bg(dark=False)

    return _draw_chrome_and_subtitle(
        stage,
        segment=sc["segment"],
        speaker=sc["speaker"],
        speaker_label=sc["speaker_label"],
        subtitle=sc["subtitle"],
        progress_frac=frame_idx / max(1, total_frames - 1),
        demo_active=demo_active,
    )


# ==============================================================================
# Bagian 4: Pipeline Encoding Video 1080p & Pembuatan Keyframes
# ==============================================================================


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest TTS tidak ditemukan: {MANIFEST_PATH}. Jalankan src/generate_video_narration.py dulu.")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    KEYFRAME_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/4] Menyusun master audio 48 kHz (Full Narasi & Backing Tanpa VO)...")
    stereo_full, stereo_backing, timeline = build_audio_and_timeline(manifest)
    wav_full_tmp = VIDEO_DIR / "_tmp_full_audio.wav"
    wav_back_tmp = VIDEO_DIR / "_tmp_backing_audio.wav"
    sf.write(str(wav_full_tmp), stereo_full, SR, subtype="PCM_16")
    sf.write(str(wav_back_tmp), stereo_backing, SR, subtype="PCM_16")

    total_frames = timeline[-1]["f1"]
    total_sec = total_frames / FPS
    print(f"      Total durasi: {total_sec:.2f} detik ({total_frames} frame @ {FPS} fps)")

    print("[2/4] Memuat figur, animasi MP4, dan amplop waveform...")
    assets = VideoAssets()
    static_cache: dict[str, Image.Image] = {}
    for sc in timeline:
        built = _build_scene_static_base(sc["id"], assets)
        if built is not None:
            static_cache[sc["id"]] = built

    # Pilih 6 frame representatif (termasuk hero & outro identitas) untuk inspeksi visual cepat
    kf_targets = {
        "kf0_seg1_hero.png": next(sc["f0"] + 15 for sc in timeline if sc["id"] == "s1_01_intro"),
        "kf1_seg1_flow.png": next(sc["f0"] + 12 for sc in timeline if sc["id"] == "s1_02_flow"),
        "kf2_seg2_demo_wave.png": next(sc["demo_wav"]["f0"] + 12 for sc in timeline if sc["id"] == "s2_05_demo_ringing"),
        "kf3_seg3_anim2.png": next(sc["f0"] + 18 for sc in timeline if sc["id"] == "s3_03_anim2_demo_cw"),
        "kf4_seg4_streamlit.png": next(int(0.75 * sc["f1"] + 0.25 * sc["f0"]) for sc in timeline if sc["id"] == "s4_02_streamlit_sliders"),
        "kf5_seg5_outro.png": next(sc["f0"] + 10 for sc in timeline if sc["id"] == "s5_outro_hold"),
    }
    kf_frame_to_name = {v: k for k, v in kf_targets.items()}

    print(f"[3/4] Merender dan meng-encode {OUT_FULL_MP4.name} via FFmpeg pipe...")
    cmd_encode = [
        FFMPEG_EXE,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(wav_full_tmp),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(OUT_FULL_MP4),
    ]
    proc = subprocess.Popen(cmd_encode, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    sc_idx = 0
    prev_arr: np.ndarray | None = None
    crossfade_frames = 4  # ~0.27 detik crossfade halus antar scene

    for f_idx in range(total_frames):
        while sc_idx + 1 < len(timeline) and f_idx >= timeline[sc_idx]["f1"]:
            sc_idx += 1
        sc = timeline[sc_idx]

        frame_img = render_scene_frame(sc, f_idx, total_frames, assets, static_cache)
        arr = np.asarray(frame_img, dtype=np.uint8)

        # Crossfade halus di awal scene baru (kecuali demo lanjutan agar playhead langsung jalan)
        frames_into_sc = f_idx - sc["f0"]
        if frames_into_sc < crossfade_frames and prev_arr is not None and sc_idx > 0:
            alpha = (frames_into_sc + 1) / (crossfade_frames + 1)
            blended = ((1.0 - alpha) * prev_arr + alpha * arr).astype(np.uint8)
            out_bytes = blended.tobytes()
            if f_idx in kf_frame_to_name:
                Image.fromarray(blended).save(KEYFRAME_DIR / kf_frame_to_name[f_idx])
        else:
            out_bytes = arr.tobytes()
            if f_idx in kf_frame_to_name:
                frame_img.save(KEYFRAME_DIR / kf_frame_to_name[f_idx])

        prev_arr = arr
        proc.stdin.write(out_bytes)

        if f_idx % (FPS * 45) == 0 and f_idx > 0:
            print(f"      Progress render: {f_idx}/{total_frames} frame ({100.0 * f_idx / total_frames:.0f}%)")

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg encode gagal dengan kode {ret}")

    print(f"[4/4] Mem-mux versi backing tanpa VO: {OUT_BACKING_MP4.name} ...")
    subprocess.run(
        [
            FFMPEG_EXE,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(OUT_FULL_MP4),
            "-i",
            str(wav_back_tmp),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(OUT_BACKING_MP4),
        ],
        check=True,
    )

    wav_full_tmp.unlink(missing_ok=True)
    wav_back_tmp.unlink(missing_ok=True)

    print(f"\nSelesai! Video Full Narasi : {OUT_FULL_MP4} ({OUT_FULL_MP4.stat().st_size} bytes)")
    print(f"Selesai! Video Backing     : {OUT_BACKING_MP4} ({OUT_BACKING_MP4.stat().st_size} bytes)")
    print(f"Keyframes inspeksi         : {KEYFRAME_DIR}")


if __name__ == "__main__":
    main()
