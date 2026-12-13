"""Full HD (1920x1080, 24 fps) Parallel Scene Renderer for PSD UAS Video.

Reads timeline_map.json & master_audio.wav from outputs/video/_uas_stage/,
renders Parts 1..9 in parallel via ProcessPoolExecutor into part_01.mp4 .. part_09.mp4,
concatenates them, and muxes with master_audio.wav into:
  outputs/video/video_uas_visualisasi_psd_iem.mp4
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

import uas_visual_assets as va  # noqa: E402

STAGE_DIR = PROJECT_ROOT / "outputs" / "video" / "_uas_stage"
AUDIO_OUT_DIR = PROJECT_ROOT / "outputs" / "audio"
OUT_MP4 = PROJECT_ROOT / "outputs" / "video" / "video_uas_visualisasi_psd_iem.mp4"
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

W, H = va.W, va.H
FPS = 24
CAM_W, CAM_H = 640, 360


class SequentialClipReader:
    """Memory-light sequential 640x360 RGB24 reader from a staged CFR clip."""

    def __init__(self, clip_id: int, start_src_sec: float = 0.0) -> None:
        self.clip_id = clip_id
        self.path = STAGE_DIR / f"clip{clip_id}_raw.mp4"
        self.frame_bytes = CAM_W * CAM_H * 3
        self.cur_idx = max(0, int(round(start_src_sec * FPS)))
        seek_t = self.cur_idx / FPS
        self.proc = subprocess.Popen(
            [
                FFMPEG_EXE,
                "-ss", f"{seek_t:.4f}",
                "-i", str(self.path),
                "-f", "rawvideo",
                "-pix_fmt", "rgb24",
                "-",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.last_frame: np.ndarray | None = None

    def get_frame(self, target_src_sec: float) -> np.ndarray | None:
        target_idx = max(self.cur_idx, int(round(target_src_sec * FPS)))
        if self.last_frame is not None and target_idx == self.cur_idx - 1:
            return self.last_frame
        while self.cur_idx <= target_idx:
            raw = self.proc.stdout.read(self.frame_bytes) if self.proc.stdout else b""
            if len(raw) < self.frame_bytes:
                return self.last_frame
            self.last_frame = np.frombuffer(raw, dtype=np.uint8).reshape((CAM_H, CAM_W, 3)).copy()
            self.cur_idx += 1
        return self.last_frame

    def close(self) -> None:
        if self.proc.stdout:
            self.proc.stdout.close()
        self.proc.wait()


def draw_bullet_list(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    items: list[tuple[str, tuple[int, int, int]]],
    font_size: int = 28,
    line_gap: int = 50,
    max_w: int = 740,
) -> None:
    f = va.get_font("bold", font_size)
    cy = y
    for txt, col in items:
        lines = va.wrap_text(draw, txt, f, max_w)
        for j, ln in enumerate(lines):
            prefix = "• " if j == 0 else "  "
            draw.text((x, cy), prefix + ln, font=f, fill=col)
            cy += int(font_size * 1.25)
        cy += max(6, line_gap - int(font_size * 1.25))


# ---------------------------------------------------------------------------
# Per-Part Visual Compositors
# ---------------------------------------------------------------------------
def render_part_1(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p1_slam_explode"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 1, "Pembuka & Pengenalan Masalah", t, total_dur, "yellow")
        p = va.clamp01(local_t / 0.55)
        box = va.draw_framed_card(img, 84, 150, 960, 650, header_color=va.COL_NAVY, header_text="PENGOLAHAN SINYAL DIGITAL · KELOMPOK 9")
        d = ImageDraw.Draw(img)
        va.draw_kinetic_headline(img, "ANALISIS KESTABILAN\nFILTER DOMAIN-Z", 564, 340, size=76, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5, progress=p, max_w=900)
        d.text((box[0] + 16, 480), "KZ Saga Balanced vs Harmonic Empire Cai Wenji", font=va.get_font("bold", 34), fill=va.COL_INK)
        d.line((box[0] + 16, 534, box[2] - 16, 534), fill=(203, 213, 225), width=3)
        d.text((box[0] + 16, 560), "S1 Sains Data · Universitas Negeri Surabaya", font=va.get_font("bold", 28), fill=va.COL_SLATE)
        d.text((box[0] + 16, 614), "Ariq Yusran  |  Gilang Hidayat  |  Renaldo Agatha S.", font=va.get_font("monob", 25), fill=va.COL_BLUE)
        va.draw_iem_illustration(d, 930, 680, scale=0.85, accent=va.COL_BLUE)
        va.draw_presenter_pip(img, cam, mode="split_right", border_color=va.COL_NAVY, label="Gilang Hidayat · Pembicara")
        va.draw_subtitle_pill(img, "Mahasiswa S1 Sains Data UNESA — Mata Kuliah Pengolahan Sinyal Digital", "yellow")
        return img

    if t < cues["p1_two_iems"]:
        img = va.get_ground("crimson", v)
        p = va.clamp01((t - cues["p1_slam_explode"]) / 0.35)
        d = ImageDraw.Draw(img)
        va.draw_badge_explosion(d, 340, 320, 145, phase=t * 2.5, label="BOOM!")
        va.draw_badge_explosion(d, 1580, 320, 130, phase=-t * 2.5, label="CLIP!")
        va.draw_kinetic_headline(img, "FILTER AUDIO\nTIBA-TIBA MELEDAK?!", W // 2, 470, size=112, fill=va.COL_HIGHLIGHT, stroke=(15, 10, 10), stroke_w=9, progress=p)
        va.draw_navy_banner(img, "KENAPA BISA TERJADI DI DOMAIN-Z?", cy=760, progress=va.clamp01((t - cues["p1_slam_explode"] - 0.5) / 0.4))
        va.draw_subtitle_pill(img, "Pernah dengar filter audio yang tiba-tiba menghasilkan suara meledak?", "crimson")
        return img

    if t < cues["p1_roadmap"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 1, "Pembuka & Pengenalan Masalah", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "DUA DATA IEM SUNGGUHAN", 760, 155, size=72, fill=va.COL_WHITE, progress=va.clamp01((t - cues["p1_two_iems"]) / 0.4))
        b1 = va.draw_framed_card(img, 96, 260, 660, 560, header_color=va.COL_BLUE, header_text="IEM 1 · KZ SAGA BALANCED")
        b2 = va.draw_framed_card(img, 810, 260, 660, 560, header_color=va.COL_RED, header_text="IEM 2 · HARMONIC EMPIRE CAI WENJI")
        d = ImageDraw.Draw(img)
        va.draw_iem_illustration(d, 426, 445, scale=1.55, accent=va.COL_BLUE)
        va.draw_iem_illustration(d, 1140, 445, scale=1.55, accent=va.COL_RED)
        d.text((b1[0] + 10, 580), "• Uji Equalizer 10-Band AutoEq", font=va.get_font("bold", 28), fill=va.COL_INK)
        d.text((b1[0] + 10, 630), "• SOS vs Direct Form Orde 20", font=va.get_font("bold", 28), fill=va.COL_INK)
        d.text((b1[0] + 10, 680), "• 688 Titik FR Terukur", font=va.get_font("monob", 25), fill=va.COL_BLUE)
        d.text((b2[0] + 10, 580), "• Uji Sistem Invers G(z) = 1/H(z)", font=va.get_font("bold", 28), fill=va.COL_INK)
        d.text((b2[0] + 10, 630), "• Minimum vs Non-Min Phase", font=va.get_font("bold", 28), fill=va.COL_INK)
        d.text((b2[0] + 10, 680), "• 689 Titik FR Terukur", font=va.get_font("monob", 25), fill=va.COL_RED)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Data asli 2 IEM: KZ Saga Balanced & Harmonic Empire Cai Wenji", "yellow")
        return img

    # Roadmap
    img = va.get_ground("white", v)
    va.draw_top_chrome(img, 1, "Alur Pembahasan Video", t, total_dur, "white")
    va.draw_kinetic_headline(img, "PETA JALAN ANALISIS", 740, 155, size=74, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
    cards = [
        ("1. TEORI DOMAIN-Z", "Transformasi Z, Pole, Zero,\nROC & Kestabilan BIBO", va.COL_NAVY),
        ("2. EMPAT EKSPERIMEN", "Model H(z), PEQ SOS vs DF,\nInvers G=1/H, Konvolusi LTI", va.COL_BLUE),
        ("3. DENGAR HASILNYA", "5 Klip Audio .WAV Nyata\nStabil, Ringing & Meledak", va.COL_RED),
    ]
    for i, (ttl, desc, col) in enumerate(cards):
        cx0 = 92 + i * 580
        box = va.draw_framed_card(img, cx0, 290, 540, 480, header_color=col, header_text=ttl)
        d = ImageDraw.Draw(img)
        for j, ln in enumerate(desc.split("\n")):
            d.text((box[0] + 12, box[1] + 50 + j * 52), ln, font=va.get_font("bold", 30), fill=va.COL_INK)
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
    va.draw_subtitle_pill(img, "Mulai dari teori, lalu empat eksperimen, lalu dengarkan hasilnya.", "white")
    return img


def render_part_2(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p2_example_an"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 2, "Transformasi Z, Pole, Zero, & ROC", t, total_dur, "white")
        va.draw_kinetic_headline(img, "APA ITU TRANSFORMASI Z?", 730, 150, size=74, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        box1 = va.draw_framed_card(img, 84, 245, 680, 620, header_color=va.COL_BLUE, header_text="SINYAL WAKTU DISKRIT x(n)")
        va.draw_impulse_stem_plot(img, box1[0], box1[1] + 20, 640, 420, 0.86, n_max=18, reveal=va.clamp01(local_t / 2.2), title="Deretan Sampel x(n)")
        box2 = va.draw_framed_card(img, 810, 245, 1020, 620, header_color=va.COL_NAVY, header_text="PERSAMAAN TRANSFORMASI Z")
        d = ImageDraw.Draw(img)
        d.text((box2[0] + 20, box2[1] + 70), "X(z) = \u03a3 x(n) \u00b7 z\u207b\u207f", font=va.get_font("monob", 54), fill=va.COL_INK)
        d.text((box2[0] + 20, box2[1] + 160), "untuk n = \u2212\u221e sampai +\u221e", font=va.get_font("bold", 34), fill=va.COL_SLATE)
        va.draw_highlighter_sweep(img, box2[0] + 15, box2[1] + 250, 820, 90, progress=va.clamp01((local_t - 2.0) / 1.2))
        d = ImageDraw.Draw(img)
        d.text((box2[0] + 28, box2[1] + 272), "Mengubah sinyal waktu diskrit -> polinomial z", font=va.get_font("bold", 31), fill=va.COL_INK)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Sinyal digital x(n) diubah menjadi X(z) = \u03a3 x(n) z\u207b\u207f", "white")
        return img

    if t < cues["p2_roc_pz"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 2, "Transformasi Z, Pole, Zero, & ROC", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "CONTOH: x(n) = a\u207f u(n)", 720, 150, size=74, fill=va.COL_WHITE)
        box = va.draw_framed_card(img, 96, 245, 1380, 620, header_color=va.COL_NAVY, header_text="PENJABARAN DERET GEOMETRI & WILAYAH KONVERGENSI")
        d = ImageDraw.Draw(img)
        dt = t - cues["p2_example_an"]
        d.text((box[0] + 24, box[1] + 24), "x(n) = a\u207f u(n)", font=va.get_font("monob", 44), fill=va.COL_INK)
        d.text((box[0] + 24, box[1] + 115), "\u2192  X(z) = 1 / (1 \u2212 a z\u207b\u00b9)  =  z / (z \u2212 a)", font=va.get_font("monob", 44), fill=va.COL_BLUE)
        va.draw_highlighter_sweep(img, box[0] + 18, box[1] + 235, 760, 96, progress=va.clamp01((dt - 4.0) / 1.0))
        d = ImageDraw.Draw(img)
        d.text((box[0] + 32, box[1] + 258), "ROC (Region of Convergence):  |z| > |a|", font=va.get_font("monob", 38), fill=(120, 12, 12))
        d.text((box[0] + 24, box[1] + 390), "Nilai |z| harus lebih besar dari |a| agar deret konvergen!", font=va.get_font("bold", 32), fill=va.COL_SLATE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "X(z) = z / (z \u2212 a) berlaku untuk wilayah konvergensi |z| > |a|", "yellow")
        return img

    if t < cues["p2_lti_conv"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 2, "Transformasi Z, Pole, Zero, & ROC", t, total_dur, "white")
        va.draw_kinetic_headline(img, "ZERO (o), POLE (x), & ROC", 710, 150, size=72, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b_map = va.draw_framed_card(img, 84, 235, 780, 660, header_color=va.COL_NAVY, header_text="BIDANG-Z (X(z) = z / (z \u2212 a))")
        va.draw_unit_circle_plane(img, 474, 585, radius=200, poles=[(0.72, 0.0)], zeros=[(0.0, 0.0)], roc_mode="outside", roc_r1=0.72, max_coord=1.35)
        b_txt = va.draw_framed_card(img, 900, 235, 930, 660, header_color=va.COL_BLUE, header_text="ARTI TITIK PENTING")
        d = ImageDraw.Draw(img)
        d.ellipse((b_txt[0] + 24, b_txt[1] + 50, b_txt[0] + 58, b_txt[1] + 84), fill=va.COL_WHITE, outline=va.COL_BLUE, width=5)
        d.text((b_txt[0] + 82, b_txt[1] + 38), "ZERO (o) di z = 0", font=va.get_font("bold", 34), fill=va.COL_BLUE)
        d.text((b_txt[0] + 82, b_txt[1] + 86), "Titik pembilang = 0  (X(z) = 0)", font=va.get_font("bold", 28), fill=va.COL_SLATE)
        px0, py0 = b_txt[0] + 41, b_txt[1] + 235
        d.line((px0 - 15, py0 - 15, px0 + 15, py0 + 15), fill=va.COL_RED, width=6)
        d.line((px0 - 15, py0 + 15, px0 + 15, py0 - 15), fill=va.COL_RED, width=6)
        d.text((b_txt[0] + 82, b_txt[1] + 208), "POLE (x) di z = a", font=va.get_font("bold", 34), fill=va.COL_RED)
        d.text((b_txt[0] + 82, b_txt[1] + 256), "Titik penyebut = 0  (X(z) = \u221e)", font=va.get_font("bold", 28), fill=va.COL_SLATE)
        d.rounded_rectangle((b_txt[0] + 20, b_txt[1] + 365, b_txt[2] - 20, b_txt[1] + 510), radius=10, fill=(230, 242, 255), outline=va.COL_BLUE, width=2)
        d.text((b_txt[0] + 40, b_txt[1] + 390), "Wilayah biru: ROC |z| > |a|", font=va.get_font("monob", 30), fill=va.COL_NAVY)
        d.text((b_txt[0] + 40, b_txt[1] + 440), "Letak pole menentukan kestabilan!", font=va.get_font("bold", 28), fill=va.COL_INK)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Zero (o) membuat X(z) nol; Pole (x) membuat X(z) tak hingga", "white")
        return img

    # LTI Convolution -> Multiplication
    img = va.get_ground("yellow", v)
    va.draw_top_chrome(img, 2, "Transformasi Z, Pole, Zero, & ROC", t, total_dur, "yellow")
    va.draw_kinetic_headline(img, "FILTER / IEM = SISTEM LTI", 730, 150, size=74, fill=va.COL_WHITE)
    b1 = va.draw_framed_card(img, 84, 245, 790, 460, header_color=va.COL_SLATE, header_text="DOMAIN WAKTU (KONVOLUSI)")
    b2 = va.draw_framed_card(img, 960, 245, 870, 460, header_color=va.COL_BLUE, header_text="DOMAIN-Z (PERKALIAN)")
    d = ImageDraw.Draw(img)
    d.text((b1[0] + 20, b1[1] + 70), "y(n) = x(n) * h(n)", font=va.get_font("monob", 48), fill=va.COL_INK)
    d.text((b1[0] + 20, b1[1] + 150), "Konvolusi input & respons impuls", font=va.get_font("bold", 29), fill=va.COL_SLATE)
    d.text((b2[0] + 20, b2[1] + 70), "Y(z) = X(z) \u00b7 H(z)", font=va.get_font("monob", 48), fill=va.COL_BLUE)
    d.text((b2[0] + 20, b2[1] + 150), "Fungsi Alih:  H(z) = Y(z) / X(z)", font=va.get_font("monob", 34), fill=va.COL_NAVY)
    va.draw_navy_banner(img, "LETAK POLE & ZERO H(z) MENENTUKAN NASIB FILTER!", cy=820, progress=va.clamp01((t - cues["p2_lti_conv"] - 1.5) / 0.5))
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
    va.draw_subtitle_pill(img, "Di domain-Z konvolusi menjadi perkalian: Y(z) = X(z) \u00b7 H(z)", "yellow")
    return img


def render_part_3(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p3_unit_circle"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 3, "Syarat Kestabilan BIBO & Kausalitas", t, total_dur, "yellow")
        va.draw_badge_thinking(img, 270, 380, r=105)
        va.draw_kinetic_headline(img, "KAPAN FILTER STABIL?", 920, 220, size=86, fill=va.COL_WHITE)
        box = va.draw_framed_card(img, 450, 340, 1060, 470, header_color=va.COL_NAVY, header_text="DEFINISI KESTABILAN BIBO (BOUNDED-INPUT BOUNDED-OUTPUT)")
        d = ImageDraw.Draw(img)
        d.text((box[0] + 20, box[1] + 40), "Input terbatas  \u2192  Output wajib terbatas!", font=va.get_font("bold", 38), fill=va.COL_INK)
        d.text((box[0] + 20, box[1] + 135), "Stabil BIBO  \u2194  \u03a3 |h(n)| < \u221e", font=va.get_font("monob", 42), fill=va.COL_BLUE)
        d.text((box[0] + 20, box[1] + 225), "Di Bidang-Z:  ROC memuat Lingkaran Satuan |z| = 1", font=va.get_font("bold", 34), fill=va.COL_RED)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Stabil BIBO \u2194 jumlah mutlak h(n) berhingga \u2194 ROC memuat |z| = 1", "yellow")
        return img

    if t < cues["p3_decay_explode"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 3, "Syarat Kestabilan BIBO & Kausalitas", t, total_dur, "white")
        va.draw_kinetic_headline(img, "LINGKARAN SATUAN |z| = 1", 720, 145, size=74, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        va.draw_framed_card(img, 96, 225, 780, 670, header_color=va.COL_NAVY, header_text="PETA KESTABILAN SISTEM KAUSAL")
        va.draw_unit_circle_plane(img, 486, 585, radius=215, poles=[(0.62, 0.45), (0.62, -0.45), (-0.45, 0.0)], zeros=[(0.0, 0.0)])
        b2 = va.draw_framed_card(img, 920, 225, 910, 670, header_color=va.COL_GREEN, header_text="ATURAN SISTEM KAUSAL & STABIL")
        d = ImageDraw.Draw(img)
        d.text((b2[0] + 20, b2[1] + 55), "Kausal & Stabil  \u2194  Semua Pole |p| < 1", font=va.get_font("monob", 36), fill=va.COL_INK)
        va.draw_badge_check(d, b2[0] + 50, b2[1] + 190, 28)
        d.text((b2[0] + 100, b2[1] + 168), "Semua pole (x) di DALAM lingkaran |z|=1", font=va.get_font("bold", 32), fill=va.COL_GREEN)
        va.draw_badge_cross(d, b2[0] + 50, b2[1] + 310, 28)
        d.text((b2[0] + 100, b2[1] + 288), "Ada pole di tepi / luar (|p| \u2265 1) -> GAGAL!", font=va.get_font("bold", 32), fill=va.COL_RED)
        d.text((b2[0] + 20, b2[1] + 420), "Setiap pole p menghasilkan respons h(n) = p\u207f u(n)", font=va.get_font("bold", 30), fill=va.COL_SLATE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Untuk sistem kausal, semua pole wajib di dalam lingkaran satuan |p| < 1", "white")
        return img

    if t < cues["p3_contoh1"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 3, "Syarat Kestabilan BIBO & Kausalitas", t, total_dur, "white")
        va.draw_kinetic_headline(img, "MELURUH VS MELEDAK: h(n) = p\u207f u(n)", 730, 145, size=66, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        dt = t - cues["p3_decay_explode"]
        rev = va.clamp01(dt / 3.5)
        b1 = va.draw_framed_card(img, 84, 230, 840, 660, header_color=va.COL_GREEN, header_text="|p| = 0,85 < 1  ->  MELURUH (STABIL)")
        va.draw_impulse_stem_plot(img, b1[0], b1[1] + 20, 800, 490, 0.85, n_max=22, reveal=rev, title="h(n) = (0,85)\u207f u(n)  ->  Menuju 0")
        b2 = va.draw_framed_card(img, 960, 230, 870, 660, header_color=va.COL_RED, header_text="|p| = 1,18 > 1  ->  MELEDAK (DIVERGEN)")
        va.draw_impulse_stem_plot(img, b2[0], b2[1] + 20, 830, 490, 1.18, n_max=16, reveal=rev, title="h(n) = (1,18)\u207f u(n)  ->  Meledak Eksponensial!")
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "|p| < 1 respons meluruh; |p| > 1 respons membesar eksponensial (meledak)", "white")
        return img

    if t < cues["p3_contoh2"]:
        img = va.get_ground("crimson", v)
        va.draw_top_chrome(img, 3, "Contoh 1: Pole Tepat di |z| = 1", t, total_dur, "crimson")
        va.draw_kinetic_headline(img, "CONTOH 1: POLE DI z = 1", 720, 145, size=76, fill=va.COL_HIGHLIGHT)
        dt = t - cues["p3_contoh1"]
        b1 = va.draw_framed_card(img, 84, 230, 880, 655, header_color=va.COL_NAVY, header_text="PERSAMAAN AKUMULATOR")
        d = ImageDraw.Draw(img)
        d.text((b1[0] + 18, b1[1] + 35), "y(n) = y(n\u22121) + x(n)", font=va.get_font("monob", 40), fill=va.COL_INK)
        d.text((b1[0] + 18, b1[1] + 115), "H(z) = 1 / (1 \u2212 z\u207b\u00b9)", font=va.get_font("monob", 40), fill=va.COL_BLUE)
        d.text((b1[0] + 18, b1[1] + 205), "Pole tepat di z = 1 (di garis batas!)", font=va.get_font("bold", 32), fill=va.COL_RED)
        d.text((b1[0] + 18, b1[1] + 280), "Input step u(n) -> Output ramp (n+1)u(n)", font=va.get_font("bold", 30), fill=va.COL_INK)
        va.draw_badge_cross(d, b1[0] + 45, b1[1] + 400, 30)
        d.text((b1[0] + 95, b1[1] + 378), "NAIK TANPA BATAS -> TIDAK STABIL!", font=va.get_font("impact", 40), fill=va.COL_RED)
        b2 = va.draw_framed_card(img, 1000, 230, 830, 655, header_color=va.COL_RED, header_text="OUTPUT RAMP (n+1)u(n)")
        va.draw_impulse_stem_plot(img, b2[0], b2[1] + 20, 790, 490, 1.0, n_max=18, reveal=va.clamp01(dt / 3.0), is_ramp=True, title="Output naik tak terbatas (Divergen)")
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
        va.draw_subtitle_pill(img, "Pole di z = 1 dengan input step menghasilkan ramp tak terbatas -> Tidak stabil", "crimson")
        return img

    # Contoh 2: pole 1/2 dan 3 -> trade-off kausalitas vs stabilitas
    img = va.get_ground("white", v)
    va.draw_top_chrome(img, 3, "Contoh 2: Trade-off Kausalitas & Kestabilan", t, total_dur, "white")
    va.draw_kinetic_headline(img, "CONTOH 2: POLE DI 0,5 DAN 3", 710, 145, size=70, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
    b1 = va.draw_framed_card(img, 84, 225, 760, 505, header_color=va.COL_GREEN, header_text="ROC CINCIN: 0,5 < |z| < 3")
    va.draw_unit_circle_plane(img, 464, 480, radius=105, poles=[(0.5, 0.0), (1.7, 0.0)], zeros=[], roc_mode="annulus", roc_r1=0.5, roc_r2=1.7, max_coord=1.95)
    d = ImageDraw.Draw(img)
    d.text((b1[0] + 16, b1[1] + 382), "Memuat |z|=1 -> STABIL, tapi TIDAK KAUSAL", font=va.get_font("bold", 27), fill=va.COL_INK)
    b2 = va.draw_framed_card(img, 880, 225, 950, 505, header_color=va.COL_RED, header_text="ROC KAUSAL: |z| > 3")
    d.text((b2[0] + 24, b2[1] + 35), "Sistem kausal wajib memilih ROC |z| > 3", font=va.get_font("bold", 32), fill=va.COL_INK)
    d.text((b2[0] + 24, b2[1] + 95), "Apakah memuat |z| = 1?  TIDAK!", font=va.get_font("bold", 34), fill=va.COL_RED)
    d.text((b2[0] + 24, b2[1] + 175), "Trade-off:", font=va.get_font("impact", 40), fill=va.COL_NAVY)
    d.text((b2[0] + 24, b2[1] + 238), "• Stabil <-> Tidak Kausal (Two-sided)", font=va.get_font("bold", 30), fill=va.COL_GREEN)
    d.text((b2[0] + 24, b2[1] + 295), "• Kausal <-> Tidak Stabil (Meledak!)", font=va.get_font("bold", 30), fill=va.COL_RED)
    va.draw_navy_banner(img, "TRADE-OFF INI MUNCUL LAGI DI EKSPERIMEN 3!", cy=820)
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
    va.draw_subtitle_pill(img, "Pole 1/2 dan 3: ROC stabil tidak kausal; ROC kausal tidak stabil", "white")
    return img


def render_part_4(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p4_model_peq"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 4, "Gambaran Proyek & Data IEM", t, total_dur, "white")
        va.draw_kinetic_headline(img, "DATA PENGUKURAN FR RIIL", 710, 145, size=72, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 960, 645, header_color=va.COL_BLUE, header_text="GAMBAR 2a · KURVA FREQUENCY RESPONSE ASLI")
        fig_a = va.get_figure_panel("fig1_iem_fr_and_pole_zero.png", "a", 910, 545)
        va.paste_centered(img, fig_a, b1)
        b2 = va.draw_framed_card(img, 1080, 235, 750, 645, header_color=va.COL_NAVY, header_text="SPESIFIKASI DATASET")
        d = ImageDraw.Draw(img)
        draw_bullet_list(d, b2[0] + 10, b2[1] + 30, [
            ("Rig sama: fernandagunsan.squig.link", va.COL_INK),
            ("KZ Saga Balanced: 688 titik FR", va.COL_BLUE),
            ("Harmonic Empire Cai Wenji: 689 titik FR", va.COL_RED),
            ("Normalisasi: 0 dB @ 1 kHz", va.COL_INK),
            ("Audio uji: 48 kHz musik riil (4 dtk)", va.COL_SLATE),
        ], font_size=28, line_gap=70, max_w=680)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Kurva FR KZ Saga (688 titik) & Cai Wenji (689 titik), 0 dB di 1 kHz", "white")
        return img

    if t < cues["p4_questions"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 4, "Gambaran Proyek & Data IEM", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "MODEL H(z) & PRESET AUTOEQ", 710, 145, size=70, fill=va.COL_WHITE)
        b1 = va.draw_framed_card(img, 84, 245, 840, 610, header_color=va.COL_BLUE, header_text="FITTING H(z) DI PYTHON")
        d = ImageDraw.Draw(img)
        draw_bullet_list(d, b1[0] + 14, b1[1] + 35, [
            ("7 biquad berantai = orde 14", va.COL_INK),
            ("Metode: Least Squares fitting di Python", va.COL_BLUE),
            ("Menghasilkan 14 pole & 14 zero eksak", va.COL_INK),
            ("Bisa dibaca & dianalisis di bidang-Z", va.COL_SLATE),
        ], font_size=30, line_gap=75, max_w=770)
        b2 = va.draw_framed_card(img, 960, 245, 870, 610, header_color=va.COL_NAVY, header_text="PRESET EQUALIZER KZ SAGA")
        d = ImageDraw.Draw(img)
        draw_bullet_list(d, b2[0] + 14, b2[1] + 35, [
            ("Sumber resmi: jaakkopasanen/AutoEq", va.COL_INK),
            ("Parametric EQ 10-band (10 biquad)", va.COL_BLUE),
            ("Preamp: \u22123,6 dB", va.COL_RED),
            ("Diimplementasikan via SOS & Direct Form", va.COL_INK),
        ], font_size=30, line_gap=75, max_w=790)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Dimodelkan 7 biquad orde 14 via least squares + AutoEq 10-band", "yellow")
        return img

    # Two questions + KEY banner
    img = va.get_ground("yellow", v)
    va.draw_top_chrome(img, 4, "Gambaran Proyek & Data IEM", t, total_dur, "yellow")
    va.draw_kinetic_headline(img, "DUA PERTANYAAN UTAMA", 710, 145, size=76, fill=va.COL_WHITE)
    b1 = va.draw_framed_card(img, 84, 245, 840, 460, header_color=va.COL_BLUE, header_text="PERTANYAAN 1 · EQUALIZER BERANTAI")
    b2 = va.draw_framed_card(img, 960, 245, 870, 460, header_color=va.COL_RED, header_text="PERTANYAAN 2 · SISTEM INVERS G = 1/H")
    d = ImageDraw.Draw(img)
    d.text((b1[0] + 20, b1[1] + 60), "Pada PEQ 10-band berantai,", font=va.get_font("bold", 34), fill=va.COL_INK)
    d.text((b1[0] + 20, b1[1] + 120), "apa yang mendorong POLE", font=va.get_font("bold", 38), fill=va.COL_BLUE)
    d.text((b1[0] + 20, b1[1] + 180), "keluar lingkaran satuan?", font=va.get_font("bold", 38), fill=va.COL_BLUE)
    d.text((b2[0] + 20, b2[1] + 60), "Kalau karakter IEM dihapus", font=va.get_font("bold", 34), fill=va.COL_INK)
    d.text((b2[0] + 20, b2[1] + 120), "dengan invers G(z) = 1 / H(z),", font=va.get_font("bold", 36), fill=va.COL_RED)
    d.text((b2[0] + 20, b2[1] + 180), "KAPAN HASILNYA MELEDAK?", font=va.get_font("impact", 44), fill=va.COL_RED)
    va.draw_navy_banner(img, "KUNCI: ZERO MILIK H(z)  \u2192  MENJADI POLE MILIK G(z)!", cy=815)
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
    va.draw_subtitle_pill(img, "Ingat: zero milik H(z) menjadi pole milik G(z) = 1/H(z)!", "yellow")
    return img


def render_part_5(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p5_pole_zero"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 5, "Eksperimen 1: Pemodelan H(z) Kedua IEM", t, total_dur, "white")
        va.draw_kinetic_headline(img, "SEBERAPA AKURAT MODEL H(z)?", 700, 145, size=70, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 970, 645, header_color=va.COL_BLUE, header_text="GAMBAR 2b · VALIDASI FITTING 7-BAND BIQUAD")
        fig_b = va.get_figure_panel("fig1_iem_fr_and_pole_zero.png", "b", 920, 545)
        va.paste_centered(img, fig_b, b1)
        b2 = va.draw_framed_card(img, 1090, 235, 740, 645, header_color=va.COL_NAVY, header_text="GALAT FITTING (RMSE)")
        va.draw_highlighter_sweep(img, b2[0] + 16, b2[1] + 70, 670, 105, progress=va.clamp01(local_t / 1.5))
        va.draw_highlighter_sweep(img, b2[0] + 16, b2[1] + 245, 670, 105, progress=va.clamp01((local_t - 1.5) / 1.5))
        d = ImageDraw.Draw(img)
        d.text((b2[0] + 28, b2[1] + 82), "KZ Saga Balanced", font=va.get_font("bold", 34), fill=va.COL_BLUE)
        d.text((b2[0] + 28, b2[1] + 130), "Galat Fitting = 0,15 dB", font=va.get_font("monob", 38), fill=va.COL_INK)
        d.text((b2[0] + 28, b2[1] + 257), "Harmonic Empire Cai Wenji", font=va.get_font("bold", 34), fill=va.COL_RED)
        d.text((b2[0] + 28, b2[1] + 305), "Galat Fitting = 0,43 dB", font=va.get_font("monob", 38), fill=va.COL_INK)
        va.draw_badge_check(d, b2[0] + 55, b2[1] + 440, 28)
        d.text((b2[0] + 100, b2[1] + 418), "Fitting sangat presisi (< 0,5 dB)", font=va.get_font("bold", 30), fill=va.COL_GREEN)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Galat fitting 0,15 dB untuk KZ Saga dan 0,43 dB untuk Cai Wenji", "white")
        return img

    if t < cues["p5_min_phase"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 5, "Eksperimen 1: Pemodelan H(z) Kedua IEM", t, total_dur, "white")
        va.draw_kinetic_headline(img, "POLE TERJAUH < 1 -> STABIL BIBO", 700, 145, size=68, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 850, 645, header_color=va.COL_BLUE, header_text="GAMBAR 2c · POLE-ZERO H_KZ(z) (max|p| = 0,9937)")
        b2 = va.draw_framed_card(img, 974, 235, 850, 645, header_color=va.COL_RED, header_text="GAMBAR 2d · POLE-ZERO H_CW(z) (max|p| = 0,9944)")
        fig_c = va.get_figure_panel("fig1_iem_fr_and_pole_zero.png", "c", 790, 545)
        fig_d = va.get_figure_panel("fig1_iem_fr_and_pole_zero.png", "d", 790, 545)
        va.paste_centered(img, fig_c, b1)
        va.paste_centered(img, fig_d, b2)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Pole terjauh 0,9937 dan 0,9944 — semuanya di dalam lingkaran -> Stabil BIBO", "white")
        return img

    img = va.get_ground("yellow", v)
    va.draw_top_chrome(img, 5, "Eksperimen 1: Pemodelan H(z) Kedua IEM", t, total_dur, "yellow")
    va.draw_kinetic_headline(img, "SEMUA ZERO |z| < 1 -> MINIMUM-PHASE", 700, 145, size=66, fill=va.COL_WHITE)
    box = va.draw_framed_card(img, 96, 245, 1340, 455, header_color=va.COL_GREEN, header_text="SIFAT MINIMUM-PHASE KEDUA MODEL IEM")
    d = ImageDraw.Draw(img)
    d.text((box[0] + 24, box[1] + 45), "KZ Saga Balanced:   max|z| = 0,9935 < 1", font=va.get_font("monob", 40), fill=va.COL_BLUE)
    d.text((box[0] + 24, box[1] + 125), "Cai Wenji Analog:   max|z| = 0,9913 < 1", font=va.get_font("monob", 40), fill=va.COL_RED)
    va.draw_badge_check(d, box[0] + 55, box[1] + 245, 30)
    d.text((box[0] + 108, box[1] + 220), "Semua pole DAN zero di dalam lingkaran satuan!", font=va.get_font("bold", 34), fill=va.COL_INK)
    va.draw_navy_banner(img, "CATAT SIFAT MINIMUM-PHASE INI -> MENENTUKAN EKSPERIMEN 3!", cy=815)
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
    va.draw_subtitle_pill(img, "Zero terjauh 0,9935 & 0,9913 di dalam -> sistem minimum-phase", "yellow")
    return img


def render_part_6(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p6_sos_metrics"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 6, "Eksperimen 2: Equalizer 10-Band SOS vs Direct Form", t, total_dur, "white")
        va.draw_kinetic_headline(img, "DUA ARSITEKTUR EQUALIZER 10-BAND", 710, 145, size=66, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 240, 840, 470, header_color=va.COL_BLUE, header_text="1. SECOND-ORDER SECTIONS (SOS)")
        b2 = va.draw_framed_card(img, 960, 240, 870, 470, header_color=va.COL_RED, header_text="2. DIRECT FORM (b, a)")
        d = ImageDraw.Draw(img)
        # Draw 10 small biquad blocks chained
        for k in range(5):
            bx = b1[0] + 24 + k * 154
            d.rounded_rectangle((bx, b1[1] + 55, bx + 126, b1[1] + 125), radius=8, fill=(230, 242, 255), outline=va.COL_BLUE, width=3)
            d.text((bx + 26, b1[1] + 74), f"BQ {k+1}", font=va.get_font("monob", 24), fill=va.COL_NAVY)
            bx2 = b1[0] + 24 + k * 154
            d.rounded_rectangle((bx2, b1[1] + 150, bx2 + 126, b1[1] + 220), radius=8, fill=(230, 242, 255), outline=va.COL_BLUE, width=3)
            d.text((bx2 + 22, b1[1] + 169), f"BQ {k+6}", font=va.get_font("monob", 24), fill=va.COL_NAVY)
        d.text((b1[0] + 20, b1[1] + 270), "10 Biquad Orde-2 Berantai", font=va.get_font("bold", 34), fill=va.COL_BLUE)
        d.text((b1[0] + 20, b1[1] + 322), "Tiap pole hanya bergantung 2 koefisien", font=va.get_font("bold", 28), fill=va.COL_SLATE)
        # Draw 1 giant order-20 polynomial block
        d.rounded_rectangle((b2[0] + 40, b2[1] + 65, b2[2] - 40, b2[1] + 215), radius=12, fill=(254, 242, 242), outline=va.COL_RED, width=4)
        d.text((b2[0] + 155, b2[1] + 115), "1 POLINOMIAL ORDE 20", font=va.get_font("monob", 38), fill=va.COL_RED)
        d.text((b2[0] + 20, b2[1] + 270), "Kesepuluh band dikalikan jadi 1 polinomial", font=va.get_font("bold", 32), fill=va.COL_RED)
        d.text((b2[0] + 20, b2[1] + 322), "Akar polinomial tinggi amat sensitif!", font=va.get_font("bold", 28), fill=va.COL_SLATE)
        va.draw_navy_banner(img, "MATEMATIKANYA SAMA — HASILNYA BEDA JAUH!", cy=815)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "SOS (10 biquad orde 2) vs Direct Form (1 polinomial orde 20)", "white")
        return img

    if t < cues["p6_sos_ringing"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 6, "Eksperimen 2: Equalizer 10-Band SOS vs Direct Form", t, total_dur, "white")
        va.draw_kinetic_headline(img, "KETANGGUHAN ARSITEKTUR SOS", 700, 145, size=70, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 940, 645, header_color=va.COL_BLUE, header_text="GAMBAR 3a · RESPON FREKUENSI PEQ KZ SAGA")
        fig_a = va.get_figure_panel("fig2_kz_saga_peq_stability.png", "a", 890, 540)
        va.paste_centered(img, fig_a, b1)
        b2 = va.draw_framed_card(img, 1060, 235, 770, 645, header_color=va.COL_NAVY, header_text="METRIK KESTABILAN ARSITEKTUR SOS")
        d = ImageDraw.Draw(img)
        rows = [
            ("SOS Normal (float64)", "max|p| = 0,9976", "STABIL BIBO", va.COL_BLUE),
            ("SOS Kuantisasi 16-bit Q14", "max|p| = 0,9978", "TETAP STABIL", va.COL_GREEN),
            ("SOS Ekstrem (Q\u00d730, Gain\u00d72,5)", "max|p| = 0,9997", "STABIL (RINGING)", va.COL_ORANGE),
        ]
        for i, (lbl, val, st, col) in enumerate(rows):
            ry = b2[1] + 18 + i * 178
            d.rounded_rectangle((b2[0] + 10, ry, b2[2] - 10, ry + 154), radius=12, fill=(248, 250, 252), outline=col, width=3)
            d.text((b2[0] + 28, ry + 20), lbl, font=va.get_font("bold", 29), fill=va.COL_INK)
            d.text((b2[0] + 28, ry + 78), val, font=va.get_font("monob", 31), fill=col)
            va.draw_badge_check(d, b2[0] + 410, ry + 95, 20, fill=col)
            d.text((b2[0] + 442, ry + 80), st, font=va.get_font("monob", 24), fill=col)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "SOS tetap stabil di float64 (0,9976), 16-bit Q14 (0,9978), bahkan Q\u00d730 (0,9997)", "white")
        return img

    if t < cues["p6_df_collapse"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 6, "Eksperimen 2: Ringing pada SOS Ekstrem", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "STABIL, TAPI BERDERING (RINGING)!", 690, 145, size=66, fill=va.COL_WHITE)
        b1 = va.draw_framed_card(img, 84, 235, 930, 645, header_color=va.COL_ORANGE, header_text="GAMBAR 3c · RESPON IMPULS h[n] MELURUH LAMBAT")
        fig_c = va.get_figure_panel("fig2_kz_saga_peq_stability.png", "c", 880, 540)
        va.paste_centered(img, fig_c, b1)
        b2 = va.draw_framed_card(img, 1050, 235, 780, 645, header_color=va.COL_NAVY, header_text="METRIK RINGING (Q\u00d730, GAIN\u00d72,5)")
        d = ImageDraw.Draw(img)
        d.text((b2[0] + 18, b2[1] + 40), "max|p| = 0,9997  (|p|\u207f meluruh lambat)", font=va.get_font("monob", 30), fill=va.COL_ORANGE)
        d.text((b2[0] + 18, b2[1] + 130), "1 / (1 \u2212 0,9997) \u2248 3.300 sampel", font=va.get_font("monob", 34), fill=va.COL_INK)
        d.text((b2[0] + 18, b2[1] + 195), "Waktu peluruhan \u2248 70 milidetik!", font=va.get_font("bold", 34), fill=va.COL_RED)
        d.line((b2[0] + 18, b2[1] + 275, b2[2] - 18, b2[1] + 275), fill=(203, 213, 225), width=3)
        d.text((b2[0] + 18, b2[1] + 315), "Group Delay Maks:", font=va.get_font("bold", 32), fill=va.COL_SLATE)
        d.text((b2[0] + 18, b2[1] + 375), "0,52 ms  \u2192  70,32 ms", font=va.get_font("impact", 52), fill=va.COL_RED)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Ringing: meluruh ~3.300 sampel (70 ms), group delay 0,52 -> 70,32 ms", "yellow")
        return img

    if t < cues["p6_df_q14"]:
        img = va.get_ground("crimson", v)
        va.draw_top_chrome(img, 6, "Eksperimen 2: Kegagalan Direct Form", t, total_dur, "crimson")
        va.draw_kinetic_headline(img, "DIRECT FORM: MELEDAK SAAT Q\u00d73!", 690, 145, size=66, fill=va.COL_HIGHLIGHT)
        b1 = va.draw_framed_card(img, 84, 235, 860, 645, header_color=va.COL_RED, header_text="GAMBAR 3b · PERGESERAN POLE: SOS VS DIRECT FORM")
        fig_b = va.get_figure_panel("fig2_kz_saga_peq_stability.png", "b", 780, 545)
        va.paste_centered(img, fig_b, b1)
        b2 = va.draw_framed_card(img, 980, 235, 850, 645, header_color=va.COL_NAVY, header_text="HASIL DIRECT FORM ORDE 20")
        d = ImageDraw.Draw(img)
        d.text((b2[0] + 18, b2[1] + 40), "Normal float64:  max|p| = 0,9977", font=va.get_font("monob", 32), fill=va.COL_SLATE)
        d.text((b2[0] + 18, b2[1] + 95), "(hanya selamat tipis!)", font=va.get_font("bold", 28), fill=va.COL_ORANGE)
        va.draw_badge_cross(d, b2[0] + 45, b2[1] + 220, 28)
        d.text((b2[0] + 95, b2[1] + 195), "Q dinaikkan 3\u00d7:  max|p| = 1,0220", font=va.get_font("monob", 34), fill=va.COL_RED)
        d.text((b2[0] + 95, b2[1] + 255), "Pole keluar lingkaran!", font=va.get_font("bold", 32), fill=va.COL_INK)
        d.text((b2[0] + 25, b2[1] + 350), "Amplitudo meledak:", font=va.get_font("bold", 32), fill=va.COL_SLATE)
        d.text((b2[0] + 25, b2[1] + 405), "8,52 \u00d7 10\u00b9\u00b3\u2077 !", font=va.get_font("impact", 64), fill=va.COL_RED)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
        va.draw_subtitle_pill(img, "Direct Form Q\u00d73: pole 1,0220 keluar lingkaran, amplitudo meledak 10\u00b9\u00b3\u2077", "crimson")
        return img

    if t < cues["p6_lesson_sos"]:
        img = va.get_ground("crimson", v)
        va.draw_top_chrome(img, 6, "Eksperimen 2: Kegagalan Kuantisasi 16-bit Q14", t, total_dur, "crimson")
        va.draw_kinetic_headline(img, "KUANTISASI 16-BIT Q14: DIVERGEN!", 690, 145, size=66, fill=va.COL_HIGHLIGHT)
        b1 = va.draw_framed_card(img, 84, 235, 940, 645, header_color=va.COL_RED, header_text="GAMBAR 3d · PERBANDINGAN max(|pole|)")
        fig_d = va.get_figure_panel("fig2_kz_saga_peq_stability.png", "d", 890, 540)
        va.paste_centered(img, fig_d, b1)
        b2 = va.draw_framed_card(img, 1060, 235, 770, 645, header_color=va.COL_NAVY, header_text="DIRECT FORM 16-BIT Q14")
        d = ImageDraw.Draw(img)
        va.draw_badge_explosion(d, 1445, 420, 95, phase=t * 3.0, label="INF!")
        d.text((b2[0] + 20, b2[1] + 290), "max|p| = 1,4261  (> 1)", font=va.get_font("monob", 42), fill=va.COL_RED)
        d.text((b2[0] + 20, b2[1] + 365), "Langsung divergen sejak t \u2248 0,6 ms!", font=va.get_font("bold", 32), fill=va.COL_INK)
        d.text((b2[0] + 20, b2[1] + 430), "File audio tidak bisa disimpan (inf)", font=va.get_font("bold", 28), fill=va.COL_SLATE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
        va.draw_subtitle_pill(img, "Direct Form 16-bit Q14: pole melonjak ke 1,4261 dan langsung divergen", "crimson")
        return img

    # Lesson: GUNAKAN SOS!
    img = va.get_ground("dark", v)
    va.draw_top_chrome(img, 6, "Pelajaran Eksperimen 2", t, total_dur, "dark")
    p = va.clamp01((t - cues["p6_lesson_sos"]) / 0.45)
    va.draw_kinetic_headline(img, "PELAJARANNYA:\nGUNAKAN SOS!", W // 2, 340, size=114, fill=va.COL_HIGHLIGHT, progress=p)
    b = va.draw_framed_card(img, 240, 550, 1440, 250, bg=(28, 32, 44), border=va.COL_BLUE)
    d = ImageDraw.Draw(img)
    d.text((b[0] + 30, b[1] + 30), "• Direct Form: akar polinomial orde 20 amat sensitif terhadap pembulatan kecil.", font=va.get_font("bold", 31), fill=va.COL_WHITE)
    d.text((b[0] + 30, b[1] + 100), "• SOS: tiap pole hanya bergantung pada 2 koefisien biquad -> kebal Q tinggi & 16-bit!", font=va.get_font("bold", 31), fill=(134, 239, 172))
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
    va.draw_subtitle_pill(img, "Di SOS tiap pole hanya bergantung pada 2 koefisien. Gunakan SOS!", "dark")
    return img


def render_part_7(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p7_gmin_cw"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 7, "Eksperimen 3: Sistem Invers G(z) = 1/H(z)", t, total_dur, "white")
        va.draw_kinetic_headline(img, "SISTEM INVERS G(z) = 1 / H(z)", 700, 145, size=72, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 96, 245, 1360, 440, header_color=va.COL_NAVY, header_text="PRINSIP KOREKSI INVERS")
        d = ImageDraw.Draw(img)
        d.text((b1[0] + 30, b1[1] + 45), "G(z) = 1 / H(z)   \u2192   H(z) \u00b7 G(z) = 1   \u2192   Y(z) = X(z)", font=va.get_font("monob", 38), fill=va.COL_INK)
        d.text((b1[0] + 30, b1[1] + 140), "TETAPI MEMBALIK PECAHAN MENUKAR POSISI:", font=va.get_font("bold", 34), fill=va.COL_RED)
        d.text((b1[0] + 30, b1[1] + 215), "ZERO milik H(z)  \u2192  menjadi POLE milik G(z)", font=va.get_font("monob", 40), fill=va.COL_BLUE)
        va.draw_navy_banner(img, "ZERO DI LUAR LINGKARAN  \u2192  POLE G(z) MELEDAK!", cy=790)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Membalik pecahan menukar posisi: zero milik H(z) menjadi pole milik G(z)", "white")
        return img

    if t < cues["p7_gnmp_reflect"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 7, "Eksperimen 3: Sistem Invers G(z) = 1/H(z)", t, total_dur, "white")
        va.draw_kinetic_headline(img, "G_min CAI WENJI: MINIMUM-PHASE & STABIL", 680, 145, size=62, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 950, 645, header_color=va.COL_BLUE, header_text="GAMBAR 4a · RESPON FREKUENSI AWAL VS KOREKSI INVERS")
        fig_a = va.get_figure_panel("fig3_cai_wenji_inverse_stability.png", "a", 900, 540)
        va.paste_centered(img, fig_a, b1)
        b2 = va.draw_framed_card(img, 1070, 235, 760, 645, header_color=va.COL_GREEN, header_text="HASIL INVERS MINIMUM-PHASE")
        d = ImageDraw.Draw(img)
        va.draw_badge_check(d, b2[0] + 46, b2[1] + 75, 26)
        d.text((b2[0] + 92, b2[1] + 50), "G_min Cai Wenji:", font=va.get_font("bold", 34), fill=va.COL_INK)
        d.text((b2[0] + 92, b2[1] + 100), "max|p| = 0,9913  (galat 0,00 dB)", font=va.get_font("monob", 30), fill=va.COL_GREEN)
        va.draw_badge_check(d, b2[0] + 46, b2[1] + 240, 26)
        d.text((b2[0] + 92, b2[1] + 215), "G_min KZ Saga:", font=va.get_font("bold", 34), fill=va.COL_INK)
        d.text((b2[0] + 92, b2[1] + 265), "max|p| = 0,9935  (Stabil BIBO)", font=va.get_font("monob", 30), fill=va.COL_BLUE)
        d.text((b2[0] + 20, b2[1] + 385), "Semua zero di dalam -> semua pole G di dalam!", font=va.get_font("bold", 29), fill=va.COL_SLATE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Cai Wenji minimum-phase: pole G_min = 0,9913, koreksi rata 0,00 dB", "white")
        return img

    if t < cues["p7_gnmp_explode"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 7, "Eksperimen 3: Kasus Non-Minimum-Phase", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "KASUS SULIT: PANTULAN ZERO \u00b17 kHz", 690, 145, size=64, fill=va.COL_WHITE)
        b1 = va.draw_framed_card(img, 84, 235, 760, 645, header_color=va.COL_NAVY, header_text="H_CW_nmp(z) · PANTULAN ZERO 7007 Hz (|z| = 1,1134)")
        va.draw_unit_circle_plane(
            img,
            464,
            575,
            radius=185,
            poles=[(0.8284, 0.2814), (0.8284, -0.2814), (0.4859, 0.6017), (0.4859, -0.6017), (0.3847, 0.8160), (0.3847, -0.8160), (0.985, 0.0)],
            zeros=[(0.7551, 0.3649), (0.7551, -0.3649), (0.2246, 0.8670), (0.2246, -0.8670), (0.975, 0.0)],
            highlight_zeros=[(0.6809, 0.8809), (0.6809, -0.8809)],
            reflect_arrows=[((0.5493, 0.7106), (0.6809, 0.8809)), ((0.5493, -0.7106), (0.6809, -0.8809))],
            max_coord=1.45,
        )
        b2 = va.draw_framed_card(img, 880, 235, 950, 645, header_color=va.COL_ORANGE, header_text="MAGNITUDO FR IDENTIK!")
        d = ImageDraw.Draw(img)
        draw_bullet_list(d, b2[0] + 18, b2[1] + 45, [
            ("Sepasang zero di \u00b17 kHz dipantulkan ke luar |z|=1", va.COL_INK),
            ("Lewat filter all-pass: |z| = 0,898 -> 1,1134", va.COL_RED),
            ("Selisih magnitudo FR hanya ~10\u207b\u00b9\u2074 dB!", va.COL_BLUE),
            ("Kurva Frequency Response tampak TIDAK berubah!", va.COL_INK),
        ], font_size=30, line_gap=80, max_w=880)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Zero \u00b17 kHz dipantulkan keluar via all-pass; magnitudo identik (selisih 10\u207b\u00b9\u2074 dB)", "yellow")
        return img

    if t < cues["p7_greg_fix"]:
        img = va.get_ground("crimson", v)
        va.draw_top_chrome(img, 7, "Eksperimen 3: Ledakan G_nmp", t, total_dur, "crimson")
        va.draw_kinetic_headline(img, "BEGITU DIBALIK: POLE 1,1134 > 1!", 690, 145, size=68, fill=va.COL_HIGHLIGHT)
        b1 = va.draw_framed_card(img, 84, 235, 860, 645, header_color=va.COL_RED, header_text="GAMBAR 4b · PETA POLE SISTEM INVERS G(z)")
        fig_b = va.get_figure_panel("fig3_cai_wenji_inverse_stability.png", "b", 780, 545)
        va.paste_centered(img, fig_b, b1)
        b2 = va.draw_framed_card(img, 980, 235, 850, 645, header_color=va.COL_RED, header_text="GAMBAR 4c · RESPON IMPULS INVERS g[n]")
        fig_c = va.get_figure_panel("fig3_cai_wenji_inverse_stability.png", "c", 800, 495)
        va.paste_centered(img, fig_c, b2, bottom_reserve=56)
        d = ImageDraw.Draw(img)
        d.text((b2[0] + 16, b2[3] - 42), "ROC kausal |z| > 1,1134 tidak memuat |z|=1 -> MELEDAK!", font=va.get_font("bold", 25), fill=va.COL_RED)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
        va.draw_subtitle_pill(img, "Begitu dibalik, pole G_nmp di 1,1134 (luar lingkaran) -> meledak eksponensial", "crimson")
        return img

    if t < cues["p7_conclusion"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 7, "Eksperimen 3: Solusi Stabilisasi G_reg", t, total_dur, "white")
        va.draw_kinetic_headline(img, "SOLUSI: REFLEKSI & REGULARISASI G_reg", 680, 145, size=62, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 950, 645, header_color=va.COL_GREEN, header_text="GAMBAR 4d · PERBANDINGAN max(|pole|) INVERS")
        fig_d = va.get_figure_panel("fig3_cai_wenji_inverse_stability.png", "d", 900, 540)
        va.paste_centered(img, fig_d, b1)
        b2 = va.draw_framed_card(img, 1070, 235, 760, 645, header_color=va.COL_NAVY, header_text="SOLUSI STABILISASI G_reg(z)")
        d = ImageDraw.Draw(img)
        d.text((b2[0] + 20, b2[1] + 50), "1. Pantulkan pole ke dalam:", font=va.get_font("bold", 32), fill=va.COL_INK)
        d.text((b2[0] + 40, b2[1] + 105), "1,1134  \u2192  1 / 1,1134 \u2248 0,898", font=va.get_font("monob", 36), fill=va.COL_BLUE)
        d.text((b2[0] + 20, b2[1] + 205), "2. Tambahkan regularisasi + SOS", font=va.get_font("bold", 32), fill=va.COL_INK)
        va.draw_badge_check(d, b2[0] + 48, b2[1] + 345, 28)
        d.text((b2[0] + 95, b2[1] + 320), "G_reg STABIL: max|p| = 0,9913", font=va.get_font("monob", 34), fill=va.COL_GREEN)
        d.text((b2[0] + 95, b2[1] + 378), "Harga galat hanya 0,36 dB!", font=va.get_font("bold", 34), fill=va.COL_INK)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Pantulkan pole 1,1134 -> ~0,898 + regularisasi: G_reg stabil (galat 0,36 dB)", "white")
        return img

    img = va.get_ground("dark", v)
    va.draw_top_chrome(img, 7, "Kesimpulan Eksperimen 3", t, total_dur, "dark")
    va.draw_kinetic_headline(img, "DUA SISTEM DENGAN\nMAGNITUDO IDENTIK", W // 2, 310, size=92, fill=va.COL_WHITE)
    va.draw_navy_banner(img, "BISA PUNYA NASIB INVERS YANG BERBEDA TOTAL!", cy=570, bg=va.COL_RED, font_size=52)
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
    va.draw_subtitle_pill(img, "Dua sistem bermagnitudo identik bisa punya nasib invers berbeda total", "dark")
    return img


def render_part_8(
    t: float,
    local_t: float,
    cues: dict[str, float],
    cam: np.ndarray | None,
    total_dur: float,
    demo_windows: list[dict[str, Any]],
    wav_cache: dict[str, np.ndarray],
) -> Image.Image:
    # Check if we are currently inside one of the 5 [PUTAR] WAV demo windows!
    for dw in demo_windows:
        if dw["out_start"] <= t < dw["out_end"]:
            img = va.get_ground("dark", int(t * 4) % 2)
            va.draw_top_chrome(img, 8, f"Demo Audio {dw['demo_id']}/5", t, total_dur, "dark")
            samples = wav_cache[dw["wav_file"]]
            va.draw_wav_visualizer(img, samples, 48000, t - dw["out_start"], dw["dur"], dw)
            va.draw_subtitle_pill(img, f"[PUTAR {dw['demo_id']}/5]  {dw['title']}", "dark")
            return img

    v = int(t * 3) % 2
    d1, d2, d3, d4, d5 = demo_windows

    if t < cues["p8_intro_d1"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 8, "Eksperimen 4: Verifikasi Konvolusi & Audio", t, total_dur, "white")
        va.draw_kinetic_headline(img, "VERIFIKASI KONVOLUSI LTI", 700, 145, size=74, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 96, 250, 1340, 410, header_color=va.COL_BLUE, header_text="KONVOLUSI LANGSUNG VS SOSFILT")
        d = ImageDraw.Draw(img)
        d.text((b1[0] + 24, b1[1] + 55), "y[n] = x[n] * h[n]  (4096 tap)   \u2248   sosfilt(sos, x)", font=va.get_font("monob", 38), fill=va.COL_INK)
        d.text((b1[0] + 24, b1[1] + 150), "Selisih numerik (RMSE) = 4,19 \u00d7 10\u207b\u00b9\u2074", font=va.get_font("monob", 40), fill=va.COL_GREEN)
        d.text((b1[0] + 24, b1[1] + 235), "Terbukti: keluaran sistem LTI adalah konvolusi!", font=va.get_font("bold", 32), fill=va.COL_SLATE)
        va.draw_navy_banner(img, "URUTAN DEMO: 1 ORIGINAL -> 2 KZ -> 3 EXT-Q -> 4 G_min -> 5 G_nmp", cy=785, font_size=40)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Konvolusi 4096 tap = sosfilt (selisih 4,19\u00d710\u207b\u00b9\u2074) -> bukti sistem LTI", "white")
        return img

    if t < d1["out_start"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 8, "Eksperimen 4: Persiapan Demo Audio 1/5", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "CLIP 1: AUDIO ORIGINAL (48 kHz)", 690, 180, size=70, fill=va.COL_WHITE)
        box = va.draw_framed_card(img, 180, 320, 1180, 420, header_color=va.COL_BLUE, header_text="1. audio_original.wav (4 DETIK)")
        d = ImageDraw.Draw(img)
        d.text((box[0] + 30, box[1] + 70), "• Klip musik riil 48 kHz mono (referensi 0,00 dB)", font=va.get_font("bold", 34), fill=va.COL_INK)
        d.text((box[0] + 30, box[1] + 150), "• Belum melewati filter IEM maupun equalizer", font=va.get_font("bold", 34), fill=va.COL_SLATE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Audio uji klip musik 48 kHz sepanjang 4 detik — ini aslinya!", "yellow")
        return img

    if t < d2["out_start"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 8, "Eksperimen 4: Persiapan Demo Audio 2/5", t, total_dur, "white")
        va.draw_kinetic_headline(img, "CLIP 2: KZ SAGA BALANCED", 700, 145, size=72, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        b1 = va.draw_framed_card(img, 84, 235, 950, 645, header_color=va.COL_BLUE, header_text="GAMBAR 5c · SPEKTRUM PSD AUDIO KELUARAN")
        fig_c = va.get_figure_panel("fig4_audio_simulation_comparison.png", "c", 900, 540)
        va.paste_centered(img, fig_c, b1)
        box = va.draw_framed_card(img, 1070, 235, 760, 645, header_color=va.COL_NAVY, header_text="2. KZ_Saga_Balanced.wav (4 DETIK)")
        d = ImageDraw.Draw(img)
        draw_bullet_list(d, box[0] + 14, box[1] + 35, [
            ("Melewati model fungsi transfer H_KZ(z)", va.COL_INK),
            ("Karakter suara bergeser mengikuti kurva FR", va.COL_SLATE),
        ], font_size=30, line_gap=75, max_w=700)
        d.text((box[0] + 18, box[1] + 290), "Deviasi Spektral vs Original:", font=va.get_font("bold", 30), fill=va.COL_SLATE)
        d.text((box[0] + 18, box[1] + 345), "5,73 dB", font=va.get_font("impact", 64), fill=va.COL_BLUE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Setelah melewati KZ Saga Balanced: deviasi spektral 5,73 dB", "white")
        return img

    if t < d3["out_start"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 8, "Eksperimen 4: Persiapan Demo Audio 3/5", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "CLIP 3: EXTREME-Q 30\u00d7 (RINGING)", 690, 145, size=68, fill=va.COL_WHITE)
        b1 = va.draw_framed_card(img, 84, 235, 950, 645, header_color=va.COL_ORANGE, header_text="GAMBAR 5a · GELOMBANG AUDIO KZ SAGA (1 DETIK)")
        fig_a = va.get_figure_panel("fig4_audio_simulation_comparison.png", "a", 900, 540)
        va.paste_centered(img, fig_a, b1)
        box = va.draw_framed_card(img, 1070, 235, 760, 645, header_color=va.COL_NAVY, header_text="3. KZ_Saga_Extreme-Q_30x__Ringing_.wav")
        d = ImageDraw.Draw(img)
        draw_bullet_list(d, box[0] + 14, box[1] + 35, [
            ("PEQ SOS Q\u00d730, Gain\u00d72,5 (max|p| = 0,9997)", va.COL_INK),
            ("Filter stabil, tetapi terdengar BERDERING!", va.COL_ORANGE),
        ], font_size=29, line_gap=75, max_w=700)
        d.text((box[0] + 18, box[1] + 290), "Deviasi Spektral vs Original:", font=va.get_font("bold", 30), fill=va.COL_SLATE)
        d.text((box[0] + 18, box[1] + 345), "8,82 dB", font=va.get_font("impact", 64), fill=va.COL_RED)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Extreme-Q 30\u00d7: stabil tapi berdering, deviasi spektral 8,82 dB", "yellow")
        return img

    if t < d4["out_start"]:
        img = va.get_ground("white", v)
        va.draw_top_chrome(img, 8, "Eksperimen 4: Persiapan Demo Audio 4/5", t, total_dur, "white")
        va.draw_kinetic_headline(img, "CLIP 4: CAI WENJI + INVERS G_min", 690, 165, size=66, fill=va.COL_NAVY, stroke=va.COL_WHITE, stroke_w=5)
        box = va.draw_framed_card(img, 140, 290, 1260, 460, header_color=va.COL_GREEN, header_text="4. Cai_Wenji___Invers_G_min__Pulih_Identik_.wav (4 DETIK)")
        d = ImageDraw.Draw(img)
        d.text((box[0] + 30, box[1] + 55), "• Dikoreksi oleh invers minimum-phase G_min(z)", font=va.get_font("bold", 34), fill=va.COL_INK)
        d.text((box[0] + 30, box[1] + 135), "MSE Pemulihan = 3,12 \u00d7 10\u207b\u00b2\u2078", font=va.get_font("monob", 40), fill=va.COL_GREEN)
        d.text((box[0] + 30, box[1] + 220), "Deviasi Spektral = 0,00 dB (PULIH IDENTIK!)", font=va.get_font("monob", 38), fill=va.COL_BLUE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
        va.draw_subtitle_pill(img, "Cai Wenji + G_min: MSE 3,12\u00d710\u207b\u00b2\u2078, deviasi spektral 0,00 dB", "white")
        return img

    if t < d5["out_start"]:
        img = va.get_ground("crimson", v)
        va.draw_top_chrome(img, 8, "Eksperimen 4: Peringatan Demo Audio 5/5", t, total_dur, "crimson")
        va.draw_kinetic_headline(img, "CLIP 5: INVERS TAK STABIL (LEDAKAN)", 690, 165, size=64, fill=va.COL_HIGHLIGHT)
        box = va.draw_framed_card(img, 140, 290, 1260, 460, header_color=va.COL_RED, header_text="5. Cai_Wenji___Invers_G_nmp_Tak_Stabil__Soft-Limited_.wav (2 DETIK)")
        d = ImageDraw.Draw(img)
        va.draw_badge_warning(d, box[0] + 55, box[1] + 95, 36)
        d.text((box[0] + 115, box[1] + 68), "VOLUME DITURUNKAN & DIBERI SOFT LIMITER", font=va.get_font("impact", 42), fill=va.COL_RED)
        d.text((box[0] + 30, box[1] + 175), "• Aman untuk speaker, namun terdengar keras/kasar", font=va.get_font("bold", 32), fill=va.COL_INK)
        d.text((box[0] + 30, box[1] + 245), "• RMS asli ~3\u00d7 lipat klip lain (0,73 vs 0,18)", font=va.get_font("monob", 32), fill=va.COL_SLATE)
        va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_HIGHLIGHT)
        va.draw_subtitle_pill(img, "Invers G_nmp tak stabil: diberi soft limiter & volume diturunkan", "crimson")
        return img

    # Post-demo overflow summary + fig4 panels b & d
    img = va.get_ground("white", v)
    va.draw_top_chrome(img, 8, "Eksperimen 4: Ringkasan Simulasi Audio", t, total_dur, "white")
    va.draw_kinetic_headline(img, "TANPA LIMITER -> OVERFLOW & TAK HINGGA!", 690, 145, size=64, fill=va.COL_RED, stroke=va.COL_WHITE, stroke_w=5)
    b1 = va.draw_framed_card(img, 84, 235, 860, 645, header_color=va.COL_GREEN, header_text="GAMBAR 5b · GELOMBANG CAI WENJI INVERS (PULIH VS MELEDAK)")
    fig_b = va.get_figure_panel("fig4_audio_simulation_comparison.png", "b", 810, 495)
    va.paste_centered(img, fig_b, b1, bottom_reserve=56)
    d = ImageDraw.Draw(img)
    d.text((b1[0] + 12, b1[3] - 42), "Tanpa limiter, amplitudo membesar sampai overflow!", font=va.get_font("bold", 25), fill=va.COL_RED)
    b2 = va.draw_framed_card(img, 980, 235, 850, 645, header_color=va.COL_NAVY, header_text="GAMBAR 5d · DEVIASI SPEKTRAL AUDIO VS ORIGINAL (RMSE dB)")
    fig_d = va.get_figure_panel("fig4_audio_simulation_comparison.png", "d", 800, 495)
    va.paste_centered(img, fig_d, b2, bottom_reserve=56)
    d.text((b2[0] + 12, b2[3] - 42), "Direct Form 16-bit bernilai inf -> tak bisa disimpan .wav", font=va.get_font("bold", 25), fill=va.COL_INK)
    va.draw_presenter_pip(img, cam, mode="corner_tr", border_color=va.COL_NAVY)
    va.draw_subtitle_pill(img, "Direct Form 16-bit menghasilkan inf sehingga tidak bisa disimpan sebagai audio", "white")
    return img


def render_part_9(t: float, local_t: float, cues: dict[str, float], cam: np.ndarray | None, total_dur: float) -> Image.Image:
    v = int(t * 3) % 2
    if t < cues["p9_outro"]:
        img = va.get_ground("yellow", v)
        va.draw_top_chrome(img, 9, "Kesimpulan & Penutup", t, total_dur, "yellow")
        va.draw_kinetic_headline(img, "3 KESIMPULAN UTAMA", 1290, 150, size=76, fill=va.COL_WHITE)
        va.draw_presenter_pip(img, cam, mode="split_left", border_color=va.COL_NAVY, label="Gilang Hidayat · Kesimpulan")
        pts = [
            ("1. KESTABILAN KAUSAL", "Sistem kausal stabil  \u2194  semua pole |p| < 1", va.COL_BLUE),
            ("2. EQUALIZER DIGITAL", "Wajib pakai SOS, bukan Direct Form (kebal Q & 16-bit)", va.COL_GREEN),
            ("3. SISTEM INVERS", "Aman jika minimum-phase, atau refleksi + regularisasi", va.COL_RED),
        ]
        for i, (ttl, sub, col) in enumerate(pts):
            by = 235 + i * 205
            box = va.draw_framed_card(img, 845, by, 985, 175, header_color=col, header_text=ttl)
            d = ImageDraw.Draw(img)
            d.text((box[0] + 16, by + 85), sub, font=va.get_font("bold", 29), fill=va.COL_INK)
        va.draw_subtitle_pill(img, "1) Semua pole |p| < 1  ·  2) Pakai SOS  ·  3) Invers harus minimum-phase/stabil", "yellow")
        return img

    # Closing card
    img = va.get_ground("dark", v)
    va.draw_top_chrome(img, 9, "Terima Kasih", t, total_dur, "dark")
    va.draw_presenter_pip(img, cam, mode="split_left", border_color=va.COL_HIGHLIGHT, label="Terima Kasih!")
    box = va.draw_framed_card(img, 845, 220, 985, 590, bg=(24, 28, 38), border=va.COL_HIGHLIGHT, header_color=va.COL_NAVY, header_text="REPOSITORI & DASHBOARD STREAMLIT")
    d = ImageDraw.Draw(img)
    va.draw_kinetic_headline(img, "TERIMA KASIH!", 1337, 370, size=86, fill=va.COL_HIGHLIGHT)
    d.text((box[0] + 24, 465), "Kode lengkap, notebook, & dashboard Streamlit:", font=va.get_font("bold", 30), fill=va.COL_WHITE)
    d.rounded_rectangle((box[0] + 24, 520, box[2] - 24, 590), radius=10, fill=(16, 47, 120), outline=va.COL_HIGHLIGHT, width=2)
    d.text((box[0] + 44, 538), "Repositori GitHub: psd-iem-stability", font=va.get_font("monob", 31), fill=va.COL_HIGHLIGHT)
    d.text((box[0] + 24, 635), "Tim Penyusun (Kelompok 9):", font=va.get_font("bold", 28), fill=(148, 163, 184))
    d.text((box[0] + 24, 685), "Ariq Yusran  \u00b7  Gilang Hidayat  \u00b7  Renaldo Agatha S.", font=va.get_font("bold", 29), fill=va.COL_WHITE)
    d.text((box[0] + 24, 738), "S1 Sains Data · Universitas Negeri Surabaya · 2026", font=va.get_font("bold", 26), fill=(148, 163, 184))
    va.draw_subtitle_pill(img, "Kode lengkap & dashboard Streamlit tersedia di repositori GitHub kami", "dark")
    return img


# ---------------------------------------------------------------------------
# Worker: Render One Part to part_XX.mp4
# ---------------------------------------------------------------------------
def render_part_worker(part_num: int) -> tuple[int, str, float]:
    t0 = time.time()
    tmap = json.loads((STAGE_DIR / "timeline_map.json").read_text(encoding="utf-8"))
    part_info = next(p for p in tmap["parts"] if p["part"] == part_num)
    cues: dict[str, float] = tmap["cues"]
    total_dur: float = tmap["total_duration"]
    frame_map: list[list[Any]] = tmap["frame_map"]
    demo_windows: list[dict[str, Any]] = tmap["demo_windows"]

    f_start: int = part_info["frame_start"]
    f_end: int = part_info["frame_end"]
    clip_id: int = part_info["clip_id"]

    # Determine initial source timestamp for sequential reader
    first_src = 0.0
    for f_idx in range(f_start, f_end):
        cid, ssec, _ = frame_map[f_idx]
        if cid == clip_id:
            first_src = ssec
            break

    reader = SequentialClipReader(clip_id, start_src_sec=first_src)

    # Pre-load WAVs needed by Part 8
    wav_cache: dict[str, np.ndarray] = {}
    if part_num == 8:
        for dw in demo_windows:
            data, _ = sf.read(AUDIO_OUT_DIR / dw["wav_file"], dtype="float32")
            wav_cache[dw["wav_file"]] = data

    part_mp4 = STAGE_DIR / f"part_{part_num:02d}.mp4"
    enc = subprocess.Popen(
        [
            FFMPEG_EXE, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19",
            "-pix_fmt", "yuv420p",
            str(part_mp4),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    render_fns = {
        1: render_part_1,
        2: render_part_2,
        3: render_part_3,
        4: render_part_4,
        5: render_part_5,
        6: render_part_6,
        7: render_part_7,
        9: render_part_9,
    }

    p_out_start = part_info["out_start"]
    try:
        for f_idx in range(f_start, f_end):
            t_global = f_idx / FPS
            local_t = t_global - p_out_start
            cid, ssec, _ = frame_map[f_idx]
            cam = reader.get_frame(ssec) if cid == clip_id else None

            if part_num == 8:
                img = render_part_8(t_global, local_t, cues, cam, total_dur, demo_windows, wav_cache)
            else:
                img = render_fns[part_num](t_global, local_t, cues, cam, total_dur)

            if img.size != (W, H):
                img = img.resize((W, H), Image.Resampling.BILINEAR)
            if enc.stdin:
                enc.stdin.write(img.tobytes())
    finally:
        reader.close()
        if enc.stdin:
            enc.stdin.close()
        rc = enc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg encode failed for part {part_num} (rc={rc})")

    elapsed = time.time() - t0
    return part_num, str(part_mp4), elapsed


def concat_and_mux() -> None:
    concat_txt = STAGE_DIR / "concat_parts.txt"
    lines = [f"file '{(STAGE_DIR / f'part_{p:02d}.mp4').as_posix()}'" for p in range(1, 10)]
    concat_txt.write_text("\n".join(lines), encoding="utf-8")

    master_wav = STAGE_DIR / "master_audio.wav"
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    print("Concatenating parts 1..9 and muxing master_audio.wav ->", OUT_MP4)
    subprocess.run(
        [
            FFMPEG_EXE, "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(master_wav),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            "-shortest",
            str(OUT_MP4),
        ],
        check=True,
    )
    print(f"Final video ready: {OUT_MP4} ({OUT_MP4.stat().st_size / 1e6:.2f} MB)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--parts", type=str, default="1,2,3,4,5,6,7,8,9", help="Comma-separated parts to render")
    parser.add_argument("--workers", type=int, default=4, help="Parallel worker processes")
    parser.add_argument("--skip-mux", action="store_true", help="Only render parts without concat/mux")
    args = parser.parse_args()

    # Pre-warm paper cache before spawning workers so there is zero race
    for k in ("yellow", "crimson", "white", "dark"):
        for v in (0, 1):
            va.get_ground(k, v)

    part_nums = [int(x.strip()) for x in args.parts.split(",") if x.strip()]
    t_all = time.time()
    print(f"Rendering parts {part_nums} with {args.workers} workers...")

    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(render_part_worker, p) for p in part_nums]
        for fut in concurrent.futures.as_completed(futs):
            pnum, path, secs = fut.result()
            print(f"  [DONE] Part {pnum:02d} -> {Path(path).name} in {secs:.1f}s")

    print(f"Render stage finished in {time.time() - t_all:.1f}s")
    if not args.skip_mux:
        concat_and_mux()


if __name__ == "__main__":
    main()
