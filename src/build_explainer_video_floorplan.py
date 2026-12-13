"""Renderer Video Edukasi 9:16 Gaya Editorial Motion-Graphics (Referensi Floorplan).

Menggunakan narasi Kelompok 9 (Ariq Yusran, Gilang Hidayat, Renaldo Agatha S.) yang sudah
disintesis pada `outputs/video/_tts_cache/manifest.json` dan merender dua video Full HD
vertikal (1080x1920, 18 fps, H.264 + AAC 48 kHz) dengan estetika bersih ala referensi:
- Kanvas terang (#F8FAFC), progress bar tersegmentasi 5 bagian di atas
- Pill monospace ($ 01/05) + label pembicara di kanan
- Headline kinetik tebal (Segoe UI Black) dengan blok sorotan biru (#1668E3)
- Kartu jendela mengambang (macOS/App window), grid titik blueprint, kursor vektor,
  konektor putus-putus bergerak, animasi anim1/anim2, serta oscilloscope demo .wav

Keluaran:
1. `outputs/video/video_edukasi_psd_iem_style_floorplan_full.mp4`
2. `outputs/video/video_edukasi_psd_iem_style_floorplan_tanpa_vo.mp4`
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

OUT_FULL_MP4 = VIDEO_DIR / "video_edukasi_psd_iem_style_floorplan_full.mp4"
OUT_BACKING_MP4 = VIDEO_DIR / "video_edukasi_psd_iem_style_floorplan_tanpa_vo.mp4"
KEYFRAME_DIR = Path(
    r"C:\Users\renal\.gemini\antigravity\brain\1df9458e-47f2-449b-97ee-061e108b3bc0\scratch\floorplan_keyframes"
)

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1080, 1920
FPS = 18
SR = 48000

# Palet gaya referensi Floorplan (clean light editorial + electric blue)
C_BG = (248, 250, 252)          # #F8FAFC
C_WHITE = (255, 255, 255)
C_INK = (24, 24, 27)            # #18181B
C_SLATE = (71, 85, 105)         # #475569
C_MUTED = (100, 116, 139)       # #64748B
C_BORDER = (220, 227, 236)      # #DCE3EC
C_HAIRLINE = (226, 232, 240)    # #E2E8F0
C_SHADOW1 = (232, 237, 244)
C_SHADOW2 = (240, 244, 248)
C_DOT = (203, 213, 225)         # #CBD5E1

C_BLUE = (22, 104, 227)         # #1668E3 (Electric blue referensi)
C_BLUE_BG = (230, 242, 255)     # #E6F2FF
C_BLUE_BRD = (147, 197, 253)    # #93C5FD
C_TRACK = (218, 225, 235)

C_YELLOW_BG = (254, 249, 195)   # #FEF9C3 (badge "example")
C_YELLOW_BRD = (234, 179, 8)
C_YELLOW_TXT = (133, 77, 14)

C_GREEN = (22, 163, 74)         # #16A34A
C_GREEN_BG = (220, 252, 231)
C_GREEN_BRD = (134, 239, 172)

C_ORANGE = (234, 88, 12)        # #EA580C
C_ORANGE_BG = (255, 247, 237)
C_ORANGE_BRD = (253, 186, 116)

C_PURPLE = (124, 58, 237)       # #7C3AED
C_PURPLE_BG = (245, 243, 255)
C_PURPLE_BRD = (196, 181, 253)

C_RED = (220, 38, 38)           # #DC2626
C_RED_BG = (254, 242, 242)
C_RED_BRD = (252, 165, 165)

# Font Windows
F_BLACK_PATH = Path(r"C:\Windows\Fonts\seguibl.ttf")
F_BOLD_PATH = Path(r"C:\Windows\Fonts\segoeuib.ttf")
F_REG_PATH = Path(r"C:\Windows\Fonts\segoeui.ttf")
F_MONOB_PATH = Path(r"C:\Windows\Fonts\consolab.ttf")
F_MONO_PATH = Path(r"C:\Windows\Fonts\consola.ttf")


def _font(size: int, kind: str = "reg") -> ImageFont.FreeTypeFont:
    p = {
        "black": F_BLACK_PATH,
        "bold": F_BOLD_PATH,
        "reg": F_REG_PATH,
        "monob": F_MONOB_PATH,
        "mono": F_MONO_PATH,
    }[kind]
    return ImageFont.truetype(str(p), size=size)


F_HEAD = _font(62, "black")
F_HEAD_SM = _font(54, "black")
F_NUM_BIG = _font(74, "black")
F_H2 = _font(32, "bold")
F_H3 = _font(25, "bold")
F_BODY = _font(22, "reg")
F_BODY_B = _font(22, "bold")
F_SM = _font(19, "reg")
F_SM_B = _font(19, "bold")
F_MONO_B = _font(24, "monob")
F_MONO = _font(20, "mono")
F_MONO_SM = _font(17, "mono")
F_SUB = _font(21, "bold")


# Headline kinetik 2 baris untuk tiap beat (line1_dark, line2_blue_or_box, use_blue_box)
HEADLINES: dict[str, tuple[str, str, bool]] = {
    "s0_title_card": ("Dua IEM,", "satu peta domain-Z.", False),
    "s1_01_intro": ("KZ Saga vs", "Cai Wenji.", False),
    "s1_02_flow": ("Filter stabil?", "wajib |p| < 1", True),
    "s1_03_data": ("100% Data riil", "satu rig ukur.", False),
    "s2_01_hz_fit": ("Akurasi model", "RMSE 0,15 dB", True),
    "s2_02_anim1_peq": ("Q naik 30x,", "pole ke tepi.", False),
    "s2_03_directform": ("Direct Form 16-bit", "max|p| = 1,426", True),
    "s2_04_demo_ori": ("Dengar langsung", "audio asli 48 kHz", False),
    "s2_05_demo_ringing": ("Extreme-Q 30x,", "dengung 70,3 ms", True),
    "s2_06_demo_df_explode": ("Pole lewat 1,", "suara pecah!", True),
    "s3_01_inverse_theory": ("Sistem invers", "G(z) = 1/H(z)", True),
    "s3_02_nmp_reg": ("Zero di luar 1", "jadi pole liar.", False),
    "s3_03_anim2_demo_cw": ("Konvolusi LTI", "vs Cai Wenji.", False),
    "s3_04_demo_gmin": ("Invers G_min,", "pulih identik.", False),
    "s3_05_demo_gnmp": ("Invers G_nmp", "pecah 9 ms!", True),
    "s4_01_github": ("Semua kode", "reproducible.", False),
    "s4_02_streamlit_sliders": ("Geser slider,", "cek kestabilan.", False),
    "s4_03_streamlit_audio": ("Uji invers &", "putar .wav live", True),
    "s5_01_metrics": ("Galat nyaris nol", "MSE 3,12e-28", True),
    "s5_02_takeaways": ("Dua aturan emas", "filter DSP IEM.", False),
    "s5_outro_hold": ("Kelompok 9,", "terima kasih!", True),
}


# ==============================================================================
# Bagian 1: Audio & Timeline Builder (48 kHz Stereo)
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
    intro_pad_s = 1.6
    inter_gap_s = 0.28
    outro_pad_s = 2.2

    timeline: list[dict] = []
    vo_segments: list[tuple[int, np.ndarray]] = []
    demo_segments: list[tuple[int, np.ndarray]] = []
    mute_bgm_ranges: list[tuple[int, int]] = []

    cursor_n = int(intro_pad_s * SR)
    timeline.append(
        {
            "id": "s0_title_card",
            "segment": 1,
            "speaker": "anggota1",
            "speaker_label": "Ariq Yusran",
            "subtitle": "Kelompok 9 • Analisis Kestabilan & Fungsi Transfer Domain-Z pada IEM",
            "start_n": 0,
            "end_n": cursor_n,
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
        short_name = entry["speaker_label"].split(" (")[0]
        timeline.append(
            {
                "id": entry["id"],
                "segment": entry["segment"],
                "speaker": entry["speaker"],
                "speaker_label": short_name,
                "subtitle": entry["subtitle"],
                "start_n": scene_start,
                "end_n": cursor_n,
                "demo_wav": demo_meta,
            }
        )

    outro_start = cursor_n
    total_n = cursor_n + int(outro_pad_s * SR)
    timeline.append(
        {
            "id": "s5_outro_hold",
            "segment": 5,
            "speaker": "anggota1",
            "speaker_label": "Ariq Yusran",
            "subtitle": "Kelompok 9 — Ariq Yusran • Gilang Hidayat • Renaldo Agatha S.",
            "start_n": outro_start,
            "end_n": total_n,
            "demo_wav": None,
        }
    )

    bgm_src = _load_mono_48k(SAMPLE_MUSIC_PATH)
    bgm_loop = np.resize(bgm_src, total_n).astype(np.float64)
    bgm_env = np.full(total_n, 0.022, dtype=np.float64)
    bgm_env[: int(intro_pad_s * SR)] = 0.042
    bgm_env[outro_start:] = np.linspace(0.038, 0.0, total_n - outro_start)
    for m0, m1 in mute_bgm_ranges:
        bgm_env[max(0, m0) : min(total_n, m1)] = 0.0
    win = int(0.12 * SR)
    if win > 1:
        bgm_env = np.convolve(bgm_env, np.ones(win) / win, mode="same")
    bgm_track = bgm_loop * bgm_env

    mix_full = bgm_track.copy()
    for pos, seg in vo_segments:
        mix_full[pos : pos + len(seg)] += seg
    for pos, seg in demo_segments:
        mix_full[pos : pos + len(seg)] += seg

    mix_back = bgm_track.copy()
    for pos, seg in demo_segments:
        mix_back[pos : pos + len(seg)] += seg

    mix_full = np.clip(mix_full, -0.96, 0.96)
    mix_back = np.clip(mix_back, -0.96, 0.96)

    for sc in timeline:
        sc["f0"] = int(round(sc["start_n"] / SR * FPS))
        sc["f1"] = int(round(sc["end_n"] / SR * FPS))
        if sc["demo_wav"]:
            sc["demo_wav"]["f0"] = int(round(sc["demo_wav"]["start_n"] / SR * FPS))
            sc["demo_wav"]["f1"] = int(round(sc["demo_wav"]["end_n"] / SR * FPS))
    timeline[-1]["f1"] = int(math.ceil(total_n / SR * FPS))

    return (
        np.column_stack([mix_full, mix_full]).astype(np.float32),
        np.column_stack([mix_back, mix_back]).astype(np.float32),
        timeline,
    )


# ==============================================================================
# Bagian 2: Primitif UI Gaya Referensi Floorplan
# ==============================================================================


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _draw_shadow_card(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    fill: tuple[int, int, int] = C_WHITE,
    outline: tuple[int, int, int] = C_BORDER,
    width: int = 2,
    radius: int = 26,
) -> None:
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle((x0 + 4, y0 + 12, x1 + 4, y1 + 12), radius=radius, fill=C_SHADOW2)
    draw.rounded_rectangle((x0 + 2, y0 + 6, x1 + 2, y1 + 6), radius=radius, fill=C_SHADOW1)
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] | None,
    txt_col: tuple[int, int, int],
    pad_x: int = 18,
    pad_y: int = 8,
    radius: int = 20,
) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x1 = x + tw + 2 * pad_x
    y1 = y + th + 2 * pad_y
    draw.rounded_rectangle((x, y, x1, y1), radius=radius, fill=fill, outline=outline, width=2 if outline else 0)
    draw.text((x + pad_x, y + pad_y - 2), text, font=font, fill=txt_col)
    return x1


def _draw_cursor(draw: ImageDraw.ImageDraw, x: int, y: int, clicking: bool = False) -> None:
    """Gambar kursor panah vektor ala macOS seperti di referensi Floorplan."""
    if clicking:
        draw.ellipse((x - 18, y - 18, x + 18, y + 18), outline=C_BLUE, width=3)
    pts = [
        (x, y),
        (x, y + 38),
        (x + 10, y + 29),
        (x + 18, y + 44),
        (x + 25, y + 40),
        (x + 17, y + 25),
        (x + 29, y + 25),
    ]
    draw.polygon(pts, fill=C_INK, outline=C_WHITE)


def _draw_dashed_flow(
    draw: ImageDraw.ImageDraw,
    p1: tuple[int, int],
    p2: tuple[int, int],
    color: tuple[int, int, int],
    phase: float,
    width: int = 4,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    if dist < 2:
        return
    dx, dy = (x2 - x1) / dist, (y2 - y1) / dist
    dash, gap = 14.0, 10.0
    step = dash + gap
    offset = (phase * step * 2.0) % step
    d = -offset
    while d < dist:
        a = max(0.0, d)
        b = min(dist, d + dash)
        if b > a:
            draw.line((x1 + dx * a, y1 + dy * a, x1 + dx * b, y1 + dy * b), fill=color, width=width)
        d += step
    # Titik mengalir di sepanjang konektor
    dot_pos = (phase % 1.0) * dist
    px, py = int(x1 + dx * dot_pos), int(y1 + dy * dot_pos)
    draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill=color, outline=C_WHITE, width=2)


def _draw_wrapped(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    max_chars: int,
    line_h: int,
) -> int:
    cur_y = y
    for raw in text.split("\n"):
        for ln in (textwrap.wrap(raw, width=max_chars) or [""]):
            draw.text((x, cur_y), ln, font=font, fill=fill)
            cur_y += line_h
    return cur_y


def _make_blueprint_window_template(
    app_tabs: list[str],
    active_tab: int,
    badge_text: str = "Kelompok 9",
    dotted: bool = True,
) -> Image.Image:
    """Bangun base frame 1080x1920 dengan kartu jendela mengambang + dot grid blueprint."""
    im = Image.new("RGB", (W, H), C_BG)
    draw = ImageDraw.Draw(im)

    # Kartu jendela utama mengambang (x=68..1012, y=520..1600)
    wx0, wy0, wx1, wy1 = 68, 520, 1012, 1600
    _draw_shadow_card(draw, (wx0, wy0, wx1, wy1), fill=C_WHITE, outline=C_BORDER, width=2, radius=28)

    # Header bar jendela (y=520..594)
    draw.rounded_rectangle((wx0, wy0, wx1, wy0 + 74), radius=26, fill=(247, 249, 252))
    draw.rectangle((wx0, wy0 + 46, wx1, wy0 + 74), fill=(247, 249, 252))
    draw.line((wx0, wy0 + 74, wx1, wy0 + 74), fill=C_HAIRLINE, width=2)

    # 3 dot macOS di kiri header
    draw.ellipse((wx0 + 26, wy0 + 29, wx0 + 42, wy0 + 45), fill=(239, 68, 68))
    draw.ellipse((wx0 + 52, wy0 + 29, wx0 + 68, wy0 + 45), fill=(245, 158, 11))
    draw.ellipse((wx0 + 78, wy0 + 29, wx0 + 94, wy0 + 45), fill=(34, 197, 94))

    # Tabs di header jendela
    tx = wx0 + 122
    for idx, t_name in enumerate(app_tabs):
        is_act = idx == active_tab
        tx = (
            _draw_pill(
                draw,
                tx,
                wy0 + 18,
                t_name,
                F_SM_B if is_act else F_SM,
                fill=C_BLUE_BG if is_act else (247, 249, 252),
                outline=C_BLUE_BRD if is_act else None,
                txt_col=C_BLUE if is_act else C_SLATE,
                pad_x=14,
                pad_y=7,
                radius=14,
            )
            + 8
        )

    # Badge kuning di kanan header (persis "example" di referensi)
    bbox = draw.textbbox((0, 0), badge_text, font=F_MONO_SM)
    bw = bbox[2] - bbox[0] + 28
    _draw_pill(
        draw,
        wx1 - 24 - bw,
        wy0 + 19,
        badge_text,
        F_MONO_SM,
        fill=C_YELLOW_BG,
        outline=C_YELLOW_BRD,
        txt_col=C_YELLOW_TXT,
        pad_x=14,
        pad_y=7,
        radius=16,
    )

    # Dot-grid blueprint background di dalam isi jendela
    if dotted:
        for gx in range(wx0 + 28, wx1 - 18, 28):
            for gy in range(wy0 + 100, wy1 - 18, 28):
                draw.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=C_DOT)

    return im


def _overlay_floorplan_header_and_subtitle(
    im: Image.Image,
    segment: int,
    seg_progress: float,
    speaker_label: str,
    headline: tuple[str, str, bool],
    intro_anim_p: float,
    subtitle: str,
    demo_active: bool = False,
) -> Image.Image:
    """Tambahkan top 5-segment bar, pill $ 0X/05, headline kinetik, hairline, dan subtitle bawah."""
    draw = ImageDraw.Draw(im)

    # 1. Segmented Progress Bar (5 segmen di y=86..98)
    bar_x0, bar_x1 = 76, 1004
    gap = 14
    n_seg = 5
    seg_w = (bar_x1 - bar_x0 - gap * (n_seg - 1)) / n_seg
    for i in range(1, n_seg + 1):
        sx0 = int(round(bar_x0 + (i - 1) * (seg_w + gap)))
        sx1 = int(round(sx0 + seg_w))
        draw.rounded_rectangle((sx0, 86, sx1, 98), radius=6, fill=C_TRACK)
        if i < segment:
            draw.rounded_rectangle((sx0, 86, sx1, 98), radius=6, fill=C_BLUE)
        elif i == segment:
            fw = max(12, int(round((sx1 - sx0) * max(0.05, min(1.0, seg_progress)))))
            draw.rounded_rectangle((sx0, 86, sx0 + fw, 98), radius=6, fill=C_BLUE)

    # 2. Monospace Meta Row (y=138..194)
    _draw_pill(
        draw,
        76,
        138,
        f"$ 0{segment}/05",
        F_MONO_B,
        fill=C_BLUE_BG,
        outline=C_BLUE_BRD,
        txt_col=C_BLUE,
        pad_x=22,
        pad_y=10,
        radius=24,
    )

    meta_left = "Kelompok 9 · "
    meta_right = speaker_label
    b_r = draw.textbbox((0, 0), meta_right, font=F_MONO_B)
    b_l = draw.textbbox((0, 0), meta_left, font=F_MONO_B)
    w_r = b_r[2] - b_r[0]
    w_l = b_l[2] - b_l[0]
    draw.text((1004 - w_r, 148), meta_right, font=F_MONO_B, fill=C_BLUE)
    draw.text((1004 - w_r - w_l, 148), meta_left, font=F_MONO_B, fill=C_SLATE)

    # 3. Kinetic Editorial Headline (slide-up ease-out di 0.45 detik pertama)
    l1, l2, use_box = headline
    slide_dy = int(round((1.0 - _ease_out(intro_anim_p)) * 24))
    y_h1 = 228 + slide_dy
    y_h2 = 312 + slide_dy

    font_h = F_HEAD if max(len(l1), len(l2)) <= 18 else F_HEAD_SM
    draw.text((76, y_h1), l1, font=font_h, fill=C_INK)

    if use_box:
        bb2 = draw.textbbox((0, 0), l2, font=font_h)
        tw2 = bb2[2] - bb2[0]
        draw.rounded_rectangle(
            (70, y_h2 + bb2[1] - 10, 70 + tw2 + 36, y_h2 + bb2[3] + 14),
            radius=14,
            fill=C_BLUE,
        )
        draw.text((88 - bb2[0], y_h2), l2, font=font_h, fill=C_WHITE)
    else:
        draw.text((76, y_h2), l2, font=font_h, fill=C_BLUE)

    # 4. Minimalist Hairline Divider (y=466)
    draw.line((76, 466, 1004, 466), fill=C_HAIRLINE, width=2)

    if demo_active:
        bx0 = 678
        _draw_pill(draw, bx0, 442, "   DEMO AUDIO .WAV", F_MONO_SM, fill=C_GREEN, outline=C_WHITE, txt_col=C_WHITE, pad_x=16, pad_y=8, radius=16)
        draw.polygon([(bx0 + 18, 452), (bx0 + 18, 468), (bx0 + 30, 460)], fill=C_WHITE)

    # 5. Clean Subtitle Pill di Bawah (y=1646..1824)
    _draw_shadow_card(draw, (68, 1646, 1012, 1824), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    lines = textwrap.wrap(subtitle, width=60)[:3]
    lh = 33
    total_h = len(lines) * lh
    sy = 1646 + (178 - total_h) // 2 - 2
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=F_SUB)
        tw = bb[2] - bb[0]
        draw.text(((W - tw) // 2, sy), ln, font=F_SUB, fill=C_INK)
        sy += lh

    return im


# ==============================================================================
# Bagian 3: Preload Aset & Renderer Stage per Scene
# ==============================================================================


def _load_fit(path: Path, max_w: int, max_h: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    r = min(max_w / im.width, max_h / im.height)
    return im.resize((int(round(im.width * r)), int(round(im.height * r))), Image.Resampling.LANCZOS)


def _decode_mp4_frames(path: Path, size: tuple[int, int]) -> list[Image.Image]:
    reader = iio.get_reader(str(path))
    out = [Image.fromarray(f).convert("RGB").resize(size, Image.Resampling.BILINEAR) for f in reader]
    reader.close()
    return out


def _compute_wave(wav_file: str, start_sec: float, duration: float, width_px: int) -> tuple[np.ndarray, np.ndarray]:
    x = _load_mono_48k(AUDIO_DIR / wav_file)
    i0 = int(start_sec * SR)
    n = int(duration * SR)
    seg = x[i0 : i0 + n]
    if len(seg) < n:
        seg = np.pad(seg, (0, n - len(seg)))
    seg = np.clip(seg, -1.0, 1.0)
    bins = np.array_split(seg, width_px)
    return (
        np.array([float(b.min()) if len(b) else 0.0 for b in bins]),
        np.array([float(b.max()) if len(b) else 0.0 for b in bins]),
    )


class FloorplanAssets:
    def __init__(self) -> None:
        self.fig1 = _load_fit(FIG_DIR / "fig1_iem_fr_and_pole_zero.png", 880, 560)
        self.fig2 = _load_fit(FIG_DIR / "fig2_kz_saga_peq_stability.png", 880, 560)
        self.fig3 = _load_fit(FIG_DIR / "fig3_cai_wenji_inverse_stability.png", 880, 560)
        self.fig4 = _load_fit(FIG_DIR / "fig4_audio_simulation_comparison.png", 880, 560)

        print("  Mendekode frame anim1 & anim2 untuk kartu vertikal ...")
        self.anim1 = _decode_mp4_frames(ANIM_DIR / "anim1_iem_pole_stability.mp4", (880, 586))
        self.anim2 = _decode_mp4_frames(ANIM_DIR / "anim2_iem_spectrum_comparison.mp4", (880, 586))

        # Pre-render template jendela mengambang agar per-frame sangat cepat
        self.tpl_map = _make_blueprint_window_template(["Map", "PEQ", "Invers", "Audio"], 0, "PSD 2026", dotted=True)
        self.tpl_peq = _make_blueprint_window_template(["Map", "PEQ", "Invers", "Audio"], 1, "KZ Saga", dotted=True)
        self.tpl_inv = _make_blueprint_window_template(["Map", "PEQ", "Invers", "Audio"], 2, "Cai Wenji", dotted=True)
        self.tpl_aud = _make_blueprint_window_template(["Map", "PEQ", "Invers", "Audio"], 3, "48 kHz", dotted=False)
        self.tpl_git = _make_blueprint_window_template(["Repo", "App", "Tests"], 0, "GitHub", dotted=True)
        self.tpl_app = _make_blueprint_window_template(["Tab 1", "Tab 2", "Tab 3", "Tab 4"], 1, "Streamlit", dotted=True)

        self.wave_w = 780
        self.waves_s2 = [
            ("01_original.wav — Referensi Asli", C_BLUE, _compute_wave("01_original.wav", 1.0, 3.0, self.wave_w)),
            ("04_extreme_q_ringing.wav — Ringing 30x", C_PURPLE, _compute_wave("04_kz_saga_extreme_q_ringing.wav", 1.0, 3.0, self.wave_w)),
            ("05_directform_unstable.wav — Overflow!", C_RED, _compute_wave("05_kz_saga_directform_unstable.wav", 0.0, 2.0, self.wave_w)),
        ]
        self.waves_s3 = [
            ("06_cai_wenji_analog.wav — Cai Wenji", C_ORANGE, _compute_wave("06_cai_wenji_analog.wav", 1.0, 2.5, self.wave_w)),
            ("07_inverse_stable.wav — Pulih G_min", C_GREEN, _compute_wave("07_cai_wenji_inverse_stable.wav", 1.0, 2.5, self.wave_w)),
            ("08_inverse_nmp_unstable.wav — Pecah!", C_RED, _compute_wave("08_cai_wenji_inverse_nmp_unstable.wav", 0.0, 2.0, self.wave_w)),
        ]


def _stage_hero_iem_shop(assets: FloorplanAssets, local_p: float) -> Image.Image:
    """Scene 1.1: Gaya ref_01 — 2 kartu IEM + tombol klik kursor + kartu Kelompok 9."""
    im = assets.tpl_map.copy()
    draw = ImageDraw.Draw(im)

    draw.text((108, 626), "Pilih dua IEM untuk uji kestabilan H(z)", font=F_H2, fill=C_INK)

    # 2 Kartu IEM berdampingan (ala kartu tanaman ref_01)
    cards = [
        (108, "KZ Saga Balanced", "Single Dynamic Driver", "Uji PEQ 10-Band AutoEq", C_BLUE, C_BLUE_BG, C_BLUE_BRD),
        (556, "Cai Wenji", "Harmonic Empire IEM", "Uji Invers G(z) = 1/H(z)", C_ORANGE, C_ORANGE_BG, C_ORANGE_BRD),
    ]
    for cx0, name, sub, tag, col, bg, brd in cards:
        cx1 = cx0 + 416
        draw.rounded_rectangle((cx0, 692, cx1, 1170), radius=22, fill=bg, outline=brd, width=2)
        # Ikon IEM/gelombang lingkaran sederhana
        icx, icy = (cx0 + cx1) // 2, 822
        draw.ellipse((icx - 76, icy - 76, icx + 76, icy + 76), fill=C_WHITE, outline=col, width=4)
        # Gelombang sinusoidal mini di dalam lingkaran
        pts = [(icx - 48 + k * 6, int(icy - 26 * math.sin(k * 0.65 + local_p * 6.0))) for k in range(17)]
        draw.line(pts, fill=col, width=5)

        bb = draw.textbbox((0, 0), name, font=F_H2)
        draw.text((icx - (bb[2] - bb[0]) // 2, 926), name, font=F_H2, fill=C_INK)
        bb2 = draw.textbbox((0, 0), sub, font=F_SM)
        draw.text((icx - (bb2[2] - bb2[0]) // 2, 974), sub, font=F_SM, fill=C_SLATE)

        # Tombol pil besar ala "Add to cart"
        draw.rounded_rectangle((cx0 + 36, 1044, cx1 - 36, 1114), radius=34, fill=col)
        bb3 = draw.textbbox((0, 0), tag, font=F_SM_B)
        draw.text((icx - (bb3[2] - bb3[0]) // 2, 1066), tag, font=F_SM_B, fill=C_WHITE)

    # Kartu Identitas Kelompok 9 di bawah dalam jendela
    draw.rounded_rectangle((108, 1212, 972, 1540), radius=20, fill=C_WHITE, outline=C_BORDER, width=2)
    _draw_pill(draw, 136, 1238, "KELOMPOK 9  ·  PSD 2026", F_MONO_SM, fill=C_BLUE_BG, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=16, pad_y=6, radius=14)
    members = [
        ("1. Ariq Yusran", "25031554070", "Signal & Data + Writer", C_BLUE),
        ("2. Gilang Hidayat", "25031554123", "DSP Algorithm Developer", C_ORANGE),
        ("3. Renaldo Agatha S.", "25031554211", "Visualizer & Streamlit", C_GREEN),
    ]
    my = 1300
    for nm, nim, role, col in members:
        draw.ellipse((142, my + 8, 156, my + 22), fill=col)
        draw.text((174, my), nm, font=F_BODY_B, fill=C_INK)
        draw.text((466, my + 2), nim, font=F_MONO, fill=C_BLUE)
        draw.text((666, my + 2), role, font=F_SM, fill=C_SLATE)
        my += 72

    # Kursor vektor meluncur menuju tombol KZ Saga lalu Cai Wenji
    cur_x = int(316 + 448 * _ease_out(max(0.0, min(1.0, (local_p - 0.35) / 0.45))))
    cur_y = int(1082 - 14 * math.sin(local_p * math.pi))
    _draw_cursor(draw, cur_x, cur_y, clicking=(0.25 < local_p < 0.34 or 0.78 < local_p < 0.88))
    return im


def _stage_blueprint_flow(assets: FloorplanAssets, local_p: float) -> Image.Image:
    """Scene 1.2: Gaya ref_05/ref_06 — 4 modul blueprint terhubung dengan garis putus-putus & nomor 1-4."""
    im = assets.tpl_map.copy()
    draw = ImageDraw.Draw(im)

    _draw_pill(draw, 108, 622, "Alur Kerja 4 Tahap", F_MONO_SM, fill=C_WHITE, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=16, pad_y=8, radius=16)

    nodes = [
        (1, 108, 694, 412, 320, "Data Riil", "FR Squiglink & AutoEq", "download_data.py", C_BLUE, C_BLUE_BG, C_BLUE_BRD),
        (2, 560, 694, 412, 320, "Model H(z)", "7-Band Biquad RBJ", "iem_dsp.py", C_ORANGE, C_ORANGE_BG, C_ORANGE_BRD),
        (3, 108, 1082, 412, 320, "Uji Bidang-Z", "PEQ SOS vs Invers", "run_experiments.py", C_PURPLE, C_PURPLE_BG, C_PURPLE_BRD),
        (4, 560, 1082, 412, 320, "Audio 48 kHz", "8 Klip .wav & MSE/SNR", "streamlit_app.py", C_GREEN, C_GREEN_BG, C_GREEN_BRD),
    ]

    # Konektor animasi antar modul
    _draw_dashed_flow(draw, (520, 854), (560, 854), C_BLUE, local_p * 3.0)
    _draw_dashed_flow(draw, (766, 1014), (314, 1082), C_BLUE, local_p * 3.0 + 0.3)
    _draw_dashed_flow(draw, (520, 1242), (560, 1242), C_BLUE, local_p * 3.0 + 0.6)

    active_step = min(4, 1 + int(local_p * 4))
    for num, x0, y0, nw, nh, title, desc, fname, col, bg, brd in nodes:
        is_hi = num == active_step
        draw.rounded_rectangle((x0, y0, x0 + nw, y0 + nh), radius=22, fill=bg, outline=col if is_hi else brd, width=4 if is_hi else 2)
        draw.ellipse((x0 + 22, y0 + 24, x0 + 36, y0 + 38), fill=col)
        draw.text((x0 + 50, y0 + 18), title, font=F_H3, fill=C_INK)

        # Kartu putih di dalam modul (persis ref_05)
        draw.rounded_rectangle((x0 + 20, y0 + 74, x0 + nw - 20, y0 + 204), radius=14, fill=C_WHITE, outline=C_BLUE if is_hi else C_BORDER, width=3 if is_hi else 1)
        draw.rectangle((x0 + 20, y0 + 84, x0 + 28, y0 + 194), fill=col)
        draw.text((x0 + 44, y0 + 96), desc, font=F_BODY_B, fill=C_INK)
        draw.text((x0 + 44, y0 + 144), fname, font=F_MONO_SM, fill=C_MUTED)

        # Badge angka biru di tepi modul (persis ref_06)
        draw.ellipse((x0 - 16, y0 + 116, x0 + 28, y0 + 160), fill=C_BLUE, outline=C_WHITE, width=3)
        draw.text((x0 - 1, y0 + 123), str(num), font=F_BODY_B, fill=C_WHITE)

        # Pill syarat di bawah
        pill_txt = "Stabil: |p| < 1" if num == 3 else ("688–689 titik" if num == 1 else ("RMSE ≤ 0,43 dB" if num == 2 else "48.000 Hz"))
        _draw_pill(draw, x0 + 24, y0 + 234, pill_txt, F_MONO_SM, fill=C_WHITE, outline=brd, txt_col=col, pad_x=14, pad_y=7, radius=14)

    # Bottom step strip ala ref_06: (1) Data  (2) H(z)  (3) Bidang-Z  (4) Audio
    bx = 108
    for num, lbl in [(1, "Data"), (2, "H(z)"), (3, "Bidang-Z"), (4, "Audio")]:
        act = num <= active_step
        bx = _draw_pill(
            draw,
            bx,
            1480,
            f"{num}  {lbl}",
            F_SM_B,
            fill=C_BLUE_BG if act else C_WHITE,
            outline=C_BLUE if act else C_BORDER,
            txt_col=C_BLUE if act else C_MUTED,
            pad_x=22,
            pad_y=12,
            radius=24,
        ) + 18

    return im


def _stage_data_kpi_cards(assets: FloorplanAssets, local_p: float) -> Image.Image:
    """Scene 1.3: Gaya ref_03 — Kartu KPI bertumpuk + bar grafik biru animasi."""
    im = assets.tpl_map.copy()
    draw = ImageDraw.Draw(im)

    # Card 1: Squiglink FR + animasi bar biru
    _draw_shadow_card(draw, (108, 636, 972, 964), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    _draw_pill(draw, 140, 666, "fernandagunsan.squig.link", F_MONO_SM, fill=C_BLUE_BG, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=14, pad_y=6, radius=14)
    _draw_pill(draw, 480, 666, "REW V5.31.3", F_MONO_SM, fill=C_GREEN_BG, outline=C_GREEN_BRD, txt_col=C_GREEN, pad_x=14, pad_y=6, radius=14)
    cnt = int(round(689 * _ease_out(min(1.0, local_p * 2.2))))
    draw.text((140, 720), f"{cnt}", font=F_NUM_BIG, fill=C_INK)
    draw.text((320, 748), "titik FR riil (1 Hz – 20 kHz)", font=F_H3, fill=C_SLATE)

    # Bar vertikal biru gaya ref_03!
    n_bars = 22
    lit = int(round(n_bars * _ease_out(min(1.0, local_p * 1.8))))
    for bi in range(n_bars):
        bx = 140 + bi * 36
        bh = 62 if bi != 17 else 74
        col = C_BLUE if bi < lit else (226, 232, 240)
        draw.rounded_rectangle((bx, 916 - bh, bx + 26, 916), radius=6, fill=col)

    # Card 2: AutoEq PEQ
    _draw_shadow_card(draw, (108, 998, 972, 1264), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    draw.text((140, 1024), "jaakkopasanen / AutoEq", font=F_MONO, fill=C_SLATE)
    draw.text((140, 1064), "10-Band Parametric EQ", font=F_H2, fill=C_BLUE)
    _draw_pill(draw, 140, 1126, "LSC · PK · HSC", F_MONO_SM, fill=C_ORANGE_BG, outline=C_ORANGE_BRD, txt_col=C_ORANGE, pad_x=14, pad_y=6, radius=14)
    _draw_pill(draw, 344, 1126, "Preamp -3,6 dB", F_MONO_SM, fill=C_YELLOW_BG, outline=C_YELLOW_BRD, txt_col=C_YELLOW_TXT, pad_x=14, pad_y=6, radius=14)
    draw.text((140, 1192), "Profil resmi KZ Saga untuk uji Q-factor & kuantisasi 16-bit.", font=F_SM, fill=C_SLATE)

    # Card 3: Audio 48 kHz
    _draw_shadow_card(draw, (108, 1298, 972, 1546), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    draw.text((140, 1326), "librosa / data  →  sample_music_48k.wav", font=F_MONO, fill=C_SLATE)
    draw.text((140, 1368), "48.000 Hz  ·  8,0 Detik  ·  -3 dBFS", font=F_H2, fill=C_GREEN)
    draw.text((140, 1432), "Audio musik riil mono untuk simulasi konvolusi y[n] = x[n] * h[n].", font=F_SM, fill=C_SLATE)
    return im


def _stage_fig_with_kpi_footer(
    tpl: Image.Image,
    fig_img: Image.Image,
    kpis: list[tuple[str, str, tuple[int, int, int], tuple[int, int, int]]],
    banner_txt: str,
) -> Image.Image:
    """Tampilkan grafik asli 300 DPI besar di dalam kartu jendela + 3 KPI pill di bawah."""
    im = tpl.copy()
    draw = ImageDraw.Draw(im)

    _draw_pill(draw, 100, 622, banner_txt, F_MONO_SM, fill=C_WHITE, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=16, pad_y=8, radius=14)

    fx = (W - fig_img.width) // 2
    fy = 682
    draw.rounded_rectangle((fx - 8, fy - 8, fx + fig_img.width + 8, fy + fig_img.height + 8), radius=16, fill=C_WHITE, outline=C_BORDER, width=2)
    im.paste(fig_img, (fx, fy))

    # 3 kartu KPI horizontal di bawah grafik (y=1274..1554)
    kw = 278
    gap = 20
    kx0 = (W - (3 * kw + 2 * gap)) // 2
    for idx, (k_title, k_val, col, bg) in enumerate(kpis):
        x0 = kx0 + idx * (kw + gap)
        draw.rounded_rectangle((x0, 1286, x0 + kw, 1554), radius=20, fill=bg, outline=col, width=2)
        draw.text((x0 + 22, 1316), k_title, font=F_SM_B, fill=C_SLATE)
        _draw_wrapped(draw, x0 + 22, 1366, k_val, F_H2, col, max_chars=14, line_h=40)
    return im


def _stage_live_anim_window(
    tpl: Image.Image,
    anim_frame: Image.Image,
    tag_txt: str,
    kpis: list[tuple[str, str, tuple[int, int, int], tuple[int, int, int]]],
) -> Image.Image:
    im = tpl.copy()
    draw = ImageDraw.Draw(im)

    _draw_pill(draw, 100, 620, tag_txt, F_MONO_SM, fill=C_BLUE_BG, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=16, pad_y=8, radius=14)

    ax = (W - anim_frame.width) // 2
    ay = 678
    draw.rounded_rectangle((ax - 8, ay - 8, ax + anim_frame.width + 8, ay + anim_frame.height + 8), radius=16, fill=C_WHITE, outline=C_BLUE, width=3)
    im.paste(anim_frame, (ax, ay))

    kw = 278
    gap = 20
    kx0 = (W - (3 * kw + 2 * gap)) // 2
    for idx, (k_title, k_val, col, bg) in enumerate(kpis):
        x0 = kx0 + idx * (kw + gap)
        draw.rounded_rectangle((x0, 1300, x0 + kw, 1554), radius=20, fill=bg, outline=col, width=2)
        draw.text((x0 + 22, 1326), k_title, font=F_SM_B, fill=C_SLATE)
        _draw_wrapped(draw, x0 + 22, 1372, k_val, F_H2, col, max_chars=14, line_h=38)
    return im


def _stage_waveform_player(
    assets: FloorplanAssets,
    header_txt: str,
    tracks: list[tuple[str, tuple[int, int, int], tuple[np.ndarray, np.ndarray]]],
    active_idx: int,
    play_frac: float,
    footer_note: str,
) -> Image.Image:
    im = assets.tpl_aud.copy()
    draw = ImageDraw.Draw(im)

    draw.text((104, 622), header_txt, font=F_H2, fill=C_INK)

    y_top = 684
    th = 248
    gap = 20
    wx0 = 150
    for idx, (lbl, col, (mins, maxs)) in enumerate(tracks):
        is_act = idx == active_idx
        y0 = y_top + idx * (th + gap)
        y1 = y0 + th
        bg = C_WHITE if is_act else (244, 247, 251)
        brd = col if is_act else C_BORDER
        _draw_shadow_card(draw, (104, y0, 976, y1), fill=bg, outline=brd, width=3 if is_act else 1, radius=20)

        draw.text((134, y0 + 20), lbl, font=F_BODY_B, fill=col if is_act else C_MUTED)
        st_lbl = "PLAYING" if is_act else ("DONE" if idx < active_idx else "NEXT")
        _draw_pill(draw, 842, y0 + 16, st_lbl, F_MONO_SM, fill=col if is_act else C_HAIRLINE, outline=None, txt_col=C_WHITE if is_act else C_SLATE, pad_x=14, pad_y=6, radius=12)

        ymid = y0 + 150
        draw.line((wx0, ymid, wx0 + len(mins), ymid), fill=C_HAIRLINE, width=2)
        for px_i in range(len(mins)):
            x_px = wx0 + px_i
            ya = int(ymid - maxs[px_i] * 72.0)
            yb = int(ymid - mins[px_i] * 72.0)
            draw.line((x_px, ya, x_px, yb), fill=col if is_act else (180, 190, 205), width=1)

        if is_act:
            ph = wx0 + int(round(max(0.0, min(1.0, play_frac)) * (len(mins) - 1)))
            draw.line((ph, y0 + 68, ph, y1 - 18), fill=C_INK, width=4)
            draw.polygon([(ph - 8, y0 + 64), (ph + 8, y0 + 64), (ph, y0 + 76)], fill=C_INK)

    _draw_pill(draw, 104, 1504, footer_note, F_SM_B, fill=C_YELLOW_BG, outline=C_YELLOW_BRD, txt_col=C_YELLOW_TXT, pad_x=18, pad_y=12, radius=16)
    return im


def _stage_github_map(assets: FloorplanAssets, local_p: float) -> Image.Image:
    """Scene 4.1: Gaya ref_07 — Peta file repo + panel Recent work + klik kursor."""
    im = assets.tpl_git.copy()
    draw = ImageDraw.Draw(im)

    draw.text((108, 622), "Struktur Reproducible: psd-iem-stability", font=F_H2, fill=C_INK)

    files = [
        (108, 692, "src/download_data.py", "FR Squiglink + AutoEq + 48 kHz", C_BLUE, C_BLUE_BG),
        (556, 692, "src/iem_dsp.py", "7-Band RBJ Biquad & Invers G(z)", C_ORANGE, C_ORANGE_BG),
        (108, 910, "src/run_experiments.py", "4 Tabel CSV + 8 Klip Audio .wav", C_PURPLE, C_PURPLE_BG),
        (556, 910, "app/streamlit_app.py", "Dashboard Web Interaktif 4 Tab", C_GREEN, C_GREEN_BG),
    ]
    _draw_dashed_flow(draw, (520, 780), (556, 780), C_BLUE, local_p * 3.0)
    _draw_dashed_flow(draw, (760, 868), (312, 910), C_BLUE, local_p * 3.0 + 0.4)
    _draw_dashed_flow(draw, (520, 998), (556, 998), C_GREEN, local_p * 3.0 + 0.7)

    for fx0, fy0, fname, fdesc, col, bg in files:
        draw.rounded_rectangle((fx0, fy0, fx0 + 416, fy0 + 176), radius=20, fill=C_WHITE, outline=col, width=3 if "streamlit" in fname and local_p > 0.55 else 2)
        draw.rectangle((fx0, fy0 + 16, fx0 + 10, fy0 + 160), fill=col)
        _draw_pill(draw, fx0 + 24, fy0 + 20, fname, F_MONO_SM, fill=bg, outline=None, txt_col=col, pad_x=12, pad_y=6, radius=10)
        _draw_wrapped(draw, fx0 + 26, fy0 + 78, fdesc, F_SM, C_SLATE, max_chars=30, line_h=28)

    # Panel "Recent work" ala ref_07 di bawah
    _draw_shadow_card(draw, (108, 1142, 972, 1546), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    draw.text((138, 1172), "Quick Start Command (.venv)", font=F_H3, fill=C_INK)
    _draw_pill(draw, 766, 1168, "100% tested", F_MONO_SM, fill=C_GREEN_BG, outline=C_GREEN_BRD, txt_col=C_GREEN, pad_x=14, pad_y=6, radius=14)

    cmds = [
        "$ python src/download_data.py",
        "$ python src/run_experiments.py",
        "$ streamlit run app/streamlit_app.py",
    ]
    cy = 1236
    for i, c in enumerate(cmds):
        vis = local_p >= i * 0.28
        if vis:
            draw.rounded_rectangle((138, cy, 940, cy + 68), radius=12, fill=(241, 245, 249), outline=C_BLUE_BRD if i == 2 else C_BORDER, width=2 if i == 2 else 1)
            draw.text((160, cy + 20), c, font=F_MONO, fill=C_BLUE if i == 2 else C_INK)
        cy += 84

    # Kursor mengarah ke streamlit_app.py
    cx = int(310 + 440 * _ease_out(min(1.0, local_p * 1.4)))
    cy_cur = int(780 + 230 * _ease_out(min(1.0, local_p * 1.4)))
    _draw_cursor(draw, cx, cy_cur, clicking=(local_p > 0.72))
    return im


def _stage_streamlit_sliders(assets: FloorplanAssets, local_p: float) -> Image.Image:
    """Scene 4.2: Animasi kursor menyeret slider Q-factor 1x->30x lalu klik Direct Form 16-bit."""
    im = assets.tpl_app.copy()
    draw = ImageDraw.Draw(im)

    in_df = local_p >= 0.60
    q_val = 1.0 + 29.0 * min(1.0, local_p / 0.52) if not in_df else 1.0
    frac_q = (q_val - 1.0) / 29.0

    # Kartu kontrol atas (y=620..970)
    _draw_shadow_card(draw, (104, 620, 976, 976), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    draw.text((136, 646), f"Skala Q-Factor: {q_val:.1f}x   |   Gain: 2.5x", font=F_H3, fill=C_INK)

    # Slider bar
    sx0, sx1, sy = 136, 940, 712
    draw.rounded_rectangle((sx0, sy, sx1, sy + 16), radius=8, fill=C_TRACK)
    hx = sx0 + int(round(frac_q * (sx1 - sx0)))
    draw.rounded_rectangle((sx0, sy, max(sx0 + 16, hx), sy + 16), radius=8, fill=C_BLUE)
    draw.ellipse((hx - 16, sy - 8, hx + 16, sy + 24), fill=C_WHITE, outline=C_BLUE, width=4)

    # 2 Tombol Arsitektur berdampingan
    draw.rounded_rectangle((136, 772, 524, 846), radius=14, fill=C_BLUE_BG if not in_df else C_WHITE, outline=C_BLUE if not in_df else C_BORDER, width=3 if not in_df else 1)
    draw.text((160, 796), "SOS (float64 / 16-bit)", font=F_BODY_B, fill=C_BLUE if not in_df else C_SLATE)

    draw.rounded_rectangle((552, 772, 940, 846), radius=14, fill=C_RED_BG if in_df else C_WHITE, outline=C_RED if in_df else C_BORDER, width=3 if in_df else 1)
    draw.text((576, 796), "Direct Form 16-bit Q14", font=F_BODY_B, fill=C_RED if in_df else C_SLATE)

    # Status Banner
    if in_df:
        sbg, scol, stxt = C_RED_BG, C_RED, "TIDAK STABIL  •  max|p| = 1,4261 > 1 (Overflow)"
    elif q_val > 14:
        sbg, scol, stxt = C_ORANGE_BG, C_ORANGE, f"RINGING EKSTREM  •  max|p| = {0.9976 + 0.0021*frac_q:.4f} (GD 70,3 ms)"
    else:
        sbg, scol, stxt = C_GREEN_BG, C_GREEN, f"STABIL (BIBO)  •  max|p| = {0.9976 + 0.0021*frac_q:.4f} < 1"
    draw.rounded_rectangle((136, 874, 940, 946), radius=14, fill=sbg, outline=scol, width=2)
    draw.text((162, 896), stxt, font=F_BODY_B, fill=scol)

    # Peta Bidang-Z Real-Time di bawah (y=1010..1558)
    _draw_shadow_card(draw, (104, 1008, 976, 1558), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    cx, cy, rad = 540, 1284, 186
    draw.line((cx - 290, cy, cx + 290, cy), fill=C_HAIRLINE, width=2)
    draw.line((cx, cy - 230, cx, cy + 230), fill=C_HAIRLINE, width=2)
    draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(240, 253, 244), outline=C_INK, width=3)

    for ang in (0.20, 0.45, 0.82, 1.18):
        r_p = (1.4261 if ang == 0.45 else 1.18) if in_df else (0.86 + 0.135 * frac_q)
        pcol = C_RED if (in_df and r_p > 1.0) else C_BLUE
        for sign in (1, -1):
            px = int(cx + r_p * rad * math.cos(ang))
            py = int(cy + sign * r_p * rad * math.sin(ang))
            draw.line((px - 10, py - 10, px + 10, py + 10), fill=pcol, width=4)
            draw.line((px - 10, py + 10, px + 10, py - 10), fill=pcol, width=4)

    # Kursor menyeret slider lalu pindah klik Direct Form
    if not in_df:
        _draw_cursor(draw, hx, sy + 12, clicking=True)
    else:
        _draw_cursor(draw, 746, 812, clicking=(local_p < 0.72))
    return im


def _stage_streamlit_audio(assets: FloorplanAssets, local_p: float) -> Image.Image:
    im = assets.tpl_app.copy()
    draw = ImageDraw.Draw(im)

    nmp_on = local_p >= 0.45
    _draw_shadow_card(draw, (104, 622, 976, 1010), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    draw.text((136, 650), "Tab 3 — Mode Invers Cai Wenji G(z) = 1/H(z)", font=F_H3, fill=C_INK)
    draw.rounded_rectangle((136, 706, 944, 782), radius=14, fill=C_RED_BG if nmp_on else C_GREEN_BG, outline=C_RED if nmp_on else C_GREEN, width=2)
    draw.text(
        (160, 730),
        "[ON] Non-Minimum-Phase (Pita 7007 Hz → |p| = 1,1134)" if nmp_on else "[ON] Minimum-Phase Stabil (G_min → max|p| = 0,9913)",
        font=F_BODY_B,
        fill=C_RED if nmp_on else C_GREEN,
    )

    kpis = [
        ("MSE G_min", "3,12e-28", C_GREEN, C_GREEN_BG),
        ("Flat RMSE", "0,00 dB", C_BLUE, C_BLUE_BG),
        ("G_nmp", "Overflow!" if nmp_on else "Siap", C_RED if nmp_on else C_SLATE, C_RED_BG if nmp_on else C_BG),
    ]
    kx = 136
    for t, v, c, bg in kpis:
        draw.rounded_rectangle((kx, 812, kx + 252, 976), radius=16, fill=bg, outline=c, width=2)
        draw.text((kx + 20, 834), t, font=F_SM_B, fill=C_SLATE)
        draw.text((kx + 20, 882), v, font=F_H2, fill=c)
        kx += 276

    # Kartu Tab 4 Upload & Audio Player
    _draw_shadow_card(draw, (104, 1044, 976, 1554), fill=C_WHITE, outline=C_BORDER, width=2, radius=22)
    draw.text((136, 1072), "Tab 4 — Unggah .wav Kustom & Putar Audio", font=F_H3, fill=C_INK)
    draw.rounded_rectangle((136, 1126, 944, 1236), radius=16, fill=C_BLUE_BG, outline=C_BLUE_BRD, width=2)
    draw.text((164, 1148), "sample_music_48k.wav  (48 kHz · 8,0 detik)", font=F_BODY_B, fill=C_BLUE)
    draw.text((164, 1188), "Drag & drop berkas .wav lain untuk uji langsung", font=F_SM, fill=C_SLATE)

    tracks = [
        ("07_cai_wenji_inverse_stable.wav — Pulih G_min", C_GREEN, not nmp_on),
        ("08_cai_wenji_inverse_nmp_unstable.wav — Pecah", C_RED, nmp_on),
    ]
    py = 1268
    for txt, col, playing in tracks:
        draw.rounded_rectangle((136, py, 944, py + 116), radius=16, fill=C_BG if not playing else C_WHITE, outline=col if playing else C_BORDER, width=3 if playing else 1)
        draw.polygon([(164, py + 24), (164, py + 44), (180, py + 34)], fill=col)
        draw.text((196, py + 20), txt, font=F_BODY_B, fill=col if playing else C_INK)
        draw.rounded_rectangle((164, py + 72, 916, py + 86), radius=7, fill=C_TRACK)
        bw = int(round((local_p if playing else 0.30) * (916 - 164)))
        draw.rounded_rectangle((164, py + 72, 164 + max(18, bw), py + 86), radius=7, fill=col)
        py += 136

    return im


def _stage_takeaways_outro(assets: FloorplanAssets, local_p: float) -> Image.Image:
    """Scene 5.2–5.3: 2 aturan rekayasa + kartu penutup Kelompok 9 ala ref_08."""
    im = assets.tpl_map.copy()
    draw = ImageDraw.Draw(im)

    # 2 Kartu Kesimpulan
    _draw_shadow_card(draw, (104, 626, 976, 876), fill=C_WHITE, outline=C_BLUE, width=3, radius=22)
    _draw_pill(draw, 136, 654, "01 · WAJIB STRUKTUR SOS", F_MONO_SM, fill=C_BLUE_BG, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=14, pad_y=6, radius=12)
    _draw_wrapped(
        draw,
        136,
        708,
        "Filter EQ berantai harus dipecah menjadi Second-Order Sections agar aman pada kuantisasi 16-bit Q14 (max|p| = 0,9978) dan menghindari ledakan Direct Form (1,4261).",
        F_BODY,
        C_INK,
        max_chars=52,
        line_h=34,
    )

    _draw_shadow_card(draw, (104, 906, 976, 1156), fill=C_WHITE, outline=C_ORANGE, width=3, radius=22)
    _draw_pill(draw, 136, 934, "02 · INVERS MINIMUM-PHASE", F_MONO_SM, fill=C_ORANGE_BG, outline=C_ORANGE_BRD, txt_col=C_ORANGE, pad_x=14, pad_y=6, radius=12)
    _draw_wrapped(
        draw,
        136,
        988,
        "Zero non-minimum-phase (|z| > 1) meledak menjadi pole tak stabil saat dibalik (G_nmp = 1,1134). Gunakan G_min (MSE 3,12e-28) atau regularisasi G_reg (0,36 dB).",
        F_BODY,
        C_INK,
        max_chars=52,
        line_h=34,
    )

    # Kartu Penutup Kelompok 9 gaya ref_08 (clean pill + repo tag)
    _draw_shadow_card(draw, (104, 1194, 976, 1554), fill=C_WHITE, outline=C_GREEN, width=3, radius=24)
    _draw_pill(draw, 136, 1226, "KELOMPOK 9  ·  SELESAI", F_MONO_SM, fill=C_GREEN_BG, outline=C_GREEN_BRD, txt_col=C_GREEN, pad_x=16, pad_y=7, radius=16)
    draw.text((136, 1282), "Terima Kasih Telah Menonton!", font=F_H2, fill=C_INK)
    draw.text((136, 1338), "Ariq Yusran (25031554070) — Ketua", font=F_BODY_B, fill=C_BLUE)
    draw.text((136, 1378), "Gilang Hidayat (25031554123) — DSP Developer", font=F_BODY_B, fill=C_ORANGE)
    draw.text((136, 1418), "Renaldo Agatha S. (25031554211) — Visualizer & App", font=F_BODY_B, fill=C_GREEN)
    _draw_pill(draw, 136, 1474, "psd-iem-stability  ·  KZ Saga Balanced vs Cai Wenji", F_MONO_SM, fill=C_BLUE_BG, outline=C_BLUE_BRD, txt_col=C_BLUE, pad_x=18, pad_y=8, radius=18)
    return im


def render_frame(
    sc: dict,
    frame_idx: int,
    seg_ranges: dict[int, tuple[int, int]],
    assets: FloorplanAssets,
    static_cache: dict[str, Image.Image],
) -> Image.Image:
    sc_id = sc["id"]
    f0, f1 = sc["f0"], max(sc["f0"] + 1, sc["f1"])
    local_p = max(0.0, min(1.0, (frame_idx - f0) / (f1 - f0)))
    intro_anim_p = min(1.0, (frame_idx - f0) / max(1, int(0.45 * FPS)))

    seg = sc["segment"]
    sf0, sf1 = seg_ranges[seg]
    seg_progress = (frame_idx - sf0) / max(1, sf1 - sf0)

    demo = sc.get("demo_wav")
    demo_active = False
    demo_frac = 0.0
    if demo and frame_idx >= demo["f0"]:
        demo_active = True
        demo_frac = max(0.0, min(1.0, (frame_idx - demo["f0"]) / max(1, demo["f1"] - demo["f0"])))

    if sc_id in static_cache:
        base = static_cache[sc_id].copy()
    elif sc_id in ("s0_title_card", "s1_01_intro"):
        base = _stage_hero_iem_shop(assets, local_p)
    elif sc_id == "s1_02_flow":
        base = _stage_blueprint_flow(assets, local_p)
    elif sc_id == "s1_03_data":
        base = _stage_data_kpi_cards(assets, local_p)
    elif sc_id == "s2_02_anim1_peq":
        a_idx = int(local_p * (len(assets.anim1) - 1))
        base = _stage_live_anim_window(
            assets.tpl_peq,
            assets.anim1[a_idx],
            "LIVE ANIMATION · anim1_iem_pole_stability.mp4",
            [
                ("Extreme-Q 30x", "max|p|\n0,9997", C_PURPLE, C_PURPLE_BG),
                ("Group Delay", "70,32\nms", C_BLUE, C_BLUE_BG),
                ("Norm L1", "9,75\n(Ringing)", C_ORANGE, C_ORANGE_BG),
            ],
        )
    elif sc_id in ("s2_04_demo_ori", "s2_05_demo_ringing", "s2_06_demo_df_explode"):
        act_i = {"s2_04_demo_ori": 0, "s2_05_demo_ringing": 1, "s2_06_demo_df_explode": 2}[sc_id]
        base = _stage_waveform_player(
            assets,
            "Demo Audio 48 kHz — PEQ KZ Saga",
            assets.waves_s2,
            active_idx=act_i,
            play_frac=demo_frac if demo_active else 0.0,
            footer_note="Klip overflow diredam aman -14 dB agar nyaman di telinga",
        )
    elif sc_id == "s3_03_anim2_demo_cw":
        if not demo_active:
            vo_frac = max(0.0, min(1.0, (frame_idx - f0) / max(1, demo["f0"] - f0)))
            a_idx = int(vo_frac * (len(assets.anim2) - 1))
            base = _stage_live_anim_window(
                assets.tpl_inv,
                assets.anim2[a_idx],
                "LIVE SPECTRUM · anim2_iem_spectrum_comparison.mp4",
                [
                    ("Konvolusi LTI", "RMSE\n4,19e-14", C_BLUE, C_BLUE_BG),
                    ("Cai Wenji", "SNR\n9,89 dB", C_ORANGE, C_ORANGE_BG),
                    ("Pulih G_min", "Flat\n0,00 dB", C_GREEN, C_GREEN_BG),
                ],
            )
        else:
            base = _stage_waveform_player(
                assets,
                "Demo Audio 48 kHz — Invers Cai Wenji",
                assets.waves_s3,
                active_idx=0,
                play_frac=demo_frac,
                footer_note="Konvolusi langsung y[n] = x[n] * h[n] tervalidasi vs sosfilt",
            )
    elif sc_id in ("s3_04_demo_gmin", "s3_05_demo_gnmp"):
        act_i = 1 if sc_id == "s3_04_demo_gmin" else 2
        base = _stage_waveform_player(
            assets,
            "Demo Audio 48 kHz — Invers Cai Wenji",
            assets.waves_s3,
            active_idx=act_i,
            play_frac=demo_frac if demo_active else 0.0,
            footer_note="G_min pulih MSE 3,12e-28  •  G_nmp pecah (-14 dB aman)",
        )
    elif sc_id == "s4_01_github":
        base = _stage_github_map(assets, local_p)
    elif sc_id == "s4_02_streamlit_sliders":
        base = _stage_streamlit_sliders(assets, local_p)
    elif sc_id == "s4_03_streamlit_audio":
        base = _stage_streamlit_audio(assets, local_p)
    elif sc_id in ("s5_02_takeaways", "s5_outro_hold"):
        base = _stage_takeaways_outro(assets, local_p)
    else:
        base = assets.tpl_map.copy()

    return _overlay_floorplan_header_and_subtitle(
        base,
        segment=seg,
        seg_progress=seg_progress,
        speaker_label=sc["speaker_label"],
        headline=HEADLINES[sc_id],
        intro_anim_p=intro_anim_p,
        subtitle=sc["subtitle"],
        demo_active=demo_active,
    )


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest TTS belum ada: {MANIFEST_PATH}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    KEYFRAME_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/4] Menyusun master audio 48 kHz (Kelompok 9)...")
    stereo_full, stereo_back, timeline = build_audio_and_timeline(manifest)
    wav_full_tmp = VIDEO_DIR / "_tmp_fp_full.wav"
    wav_back_tmp = VIDEO_DIR / "_tmp_fp_back.wav"
    sf.write(str(wav_full_tmp), stereo_full, SR, subtype="PCM_16")
    sf.write(str(wav_back_tmp), stereo_back, SR, subtype="PCM_16")

    total_frames = timeline[-1]["f1"]
    print(f"      Total durasi: {total_frames / FPS:.2f} detik ({total_frames} frame @ {FPS} fps, {W}x{H})")

    # Hitung rentang frame tiap segmen (1..5) untuk progress bar tersegmentasi
    seg_ranges: dict[int, tuple[int, int]] = {}
    for s in range(1, 6):
        scs = [sc for sc in timeline if sc["segment"] == s]
        seg_ranges[s] = (scs[0]["f0"], scs[-1]["f1"])

    print("[2/4] Memuat aset gambar, animasi, & template blueprint...")
    assets = FloorplanAssets()

    # Pre-cache scene berbasis figur statis agar super cepat
    static_cache = {
        "s2_01_hz_fit": _stage_fig_with_kpi_footer(
            assets.tpl_map,
            assets.fig1,
            [
                ("KZ Saga", "0,15 dB\n|p| 0,9937", C_BLUE, C_BLUE_BG),
                ("Cai Wenji", "0,43 dB\n|p| 0,9944", C_ORANGE, C_ORANGE_BG),
                ("Status Awal", "Stabil\nMin-Phase", C_GREEN, C_GREEN_BG),
            ],
            "Eksperimen 1 · Fitting 7-Band Biquad RBJ (Orde 14)",
        ),
        "s2_03_directform": _stage_fig_with_kpi_footer(
            assets.tpl_peq,
            assets.fig2,
            [
                ("SOS 16-bit", "0,9978\nAMAN", C_GREEN, C_GREEN_BG),
                ("DF Q 3x", "1,0220\nPECAH", C_ORANGE, C_ORANGE_BG),
                ("DF 16-bit", "1,4261\nMELEDAK", C_RED, C_RED_BG),
            ],
            "Eksperimen 2 · SOS vs Direct Form Orde 20 (16-bit Q14)",
        ),
        "s3_01_inverse_theory": _stage_fig_with_kpi_footer(
            assets.tpl_inv,
            assets.fig3,
            [
                ("Konsep", "Zero <->\nPole", C_BLUE, C_BLUE_BG),
                ("G_min", "0,9913\n0,00 dB", C_GREEN, C_GREEN_BG),
                ("Syarat", "Semua |z|\n< 1", C_PURPLE, C_PURPLE_BG),
            ],
            "Eksperimen 3 · Pembalikan Fungsi Transfer G(z) = 1/H(z)",
        ),
        "s3_02_nmp_reg": _stage_fig_with_kpi_footer(
            assets.tpl_inv,
            assets.fig3,
            [
                ("G_min", "0,9913\nStabil", C_GREEN, C_GREEN_BG),
                ("G_nmp 7kHz", "1,1134\nOverflow!", C_RED, C_RED_BG),
                ("G_reg", "0,36 dB\nPulih", C_BLUE, C_BLUE_BG),
            ],
            "Refleksi All-Pass 7007 Hz (Δ|H| = 1,63e-14 dB) → Pole Liar",
        ),
        "s5_01_metrics": _stage_fig_with_kpi_footer(
            assets.tpl_aud,
            assets.fig4,
            [
                ("Pulih G_min", "MSE\n3,12e-28", C_GREEN, C_GREEN_BG),
                ("Extreme-Q", "Distorsi\n8,82 dB", C_PURPLE, C_PURPLE_BG),
                ("|p| > 1", "100%\nOverflow", C_RED, C_RED_BG),
            ],
            "Eksperimen 4 · Evaluasi Metrik Audio 48 kHz (8 Klip .wav)",
        ),
    }

    kf_targets = {
        "fp1_hero.png": next(sc["f0"] + 25 for sc in timeline if sc["id"] == "s1_01_intro"),
        "fp2_blueprint.png": next(int(0.6 * sc["f1"] + 0.4 * sc["f0"]) for sc in timeline if sc["id"] == "s1_02_flow"),
        "fp3_demo_wave.png": next(sc["demo_wav"]["f0"] + 16 for sc in timeline if sc["id"] == "s2_05_demo_ringing"),
        "fp4_streamlit.png": next(int(0.75 * sc["f1"] + 0.25 * sc["f0"]) for sc in timeline if sc["id"] == "s4_02_streamlit_sliders"),
        "fp5_outro.png": next(sc["f0"] + 12 for sc in timeline if sc["id"] == "s5_outro_hold"),
    }
    kf_map = {v: k for k, v in kf_targets.items()}

    print(f"[3/4] Merender {OUT_FULL_MP4.name} via FFmpeg pipe...")
    proc = subprocess.Popen(
        [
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
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None

    sc_idx = 0
    prev_arr: np.ndarray | None = None
    xfade = 4

    for f_idx in range(total_frames):
        while sc_idx + 1 < len(timeline) and f_idx >= timeline[sc_idx]["f1"]:
            sc_idx += 1
        sc = timeline[sc_idx]

        img = render_frame(sc, f_idx, seg_ranges, assets, static_cache)
        arr = np.asarray(img, dtype=np.uint8)

        into = f_idx - sc["f0"]
        if into < xfade and prev_arr is not None and sc_idx > 0:
            alpha = (into + 1) / (xfade + 1)
            out_arr = ((1.0 - alpha) * prev_arr + alpha * arr).astype(np.uint8)
        else:
            out_arr = arr

        if f_idx in kf_map:
            Image.fromarray(out_arr).save(KEYFRAME_DIR / kf_map[f_idx])

        prev_arr = arr
        proc.stdin.write(out_arr.tobytes())

        if f_idx % (FPS * 45) == 0 and f_idx > 0:
            print(f"      Progress render: {f_idx}/{total_frames} frame ({100.0 * f_idx / total_frames:.0f}%)")

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg encode gagal.")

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

    print(f"\nSelesai! Full Narasi : {OUT_FULL_MP4} ({OUT_FULL_MP4.stat().st_size} bytes)")
    print(f"Selesai! Tanpa VO    : {OUT_BACKING_MP4} ({OUT_BACKING_MP4.stat().st_size} bytes)")
    print(f"Keyframes            : {KEYFRAME_DIR}")


if __name__ == "__main__":
    main()
