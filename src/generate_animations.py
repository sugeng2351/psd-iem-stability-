"""Skrip pembuatan animasi edukasi DSP IEM (GIF & MP4) menggunakan matplotlib.animation.

Menghasilkan:
1. `outputs/animations/anim1_iem_pole_stability.(gif|mp4)`
   Pergerakan pole korektor frekuensi 3.5 kHz melintasi Unit Circle (Stabil -> Ringing
   -> Marginal -> Tidak Stabil) sinkron dengan h[n], |H(f)| log, dan gelombang audio riil.
2. `outputs/animations/anim2_iem_spectrum_comparison.(gif|mp4)`
   Sliding-window real-time membandingkan Original vs KZ Saga Balanced vs Cai Wenji Analog
   vs Cai Wenji + Invers Stabil pada klip musik 48 kHz.
"""

from __future__ import annotations

import sys
from pathlib import Path

import imageio_ffmpeg
import matplotlib
matplotlib.use("Agg")
from matplotlib import animation
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.download_data import load_rew_fr, load_sample_audio
from src.iem_dsp import (
    analyze_transfer_function,
    build_inverse_system,
    fit_iem_biquad_model,
    process_audio_safe,
)

ANIM_DIR = PROJECT_ROOT / "outputs" / "animations"
plt.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()


def _save_anim(anim: animation.FuncAnimation, stem: Path, fps: int = 12) -> None:
    gif_path = stem.with_suffix(".gif")
    mp4_path = stem.with_suffix(".mp4")

    print(f"  Menulis GIF: {gif_path} ...")
    anim.save(str(gif_path), writer=animation.PillowWriter(fps=fps), dpi=110)

    print(f"  Menulis MP4: {mp4_path} ...")
    ffmpeg_writer = animation.FFMpegWriter(
        fps=fps,
        codec="libx264",
        extra_args=["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", "-crf", "22"],
    )
    anim.save(str(mp4_path), writer=ffmpeg_writer, dpi=120)


def _parametric_pole_filter(fc: float, fs: float, r_pole: float, r_zero: float = 0.85) -> tuple[np.ndarray, np.ndarray]:
    """Bangun biquad korektor orde-2 dengan zero tetap dan radius pole yang dapat digeser."""
    w0 = 2.0 * np.pi * fc / fs
    c = np.cos(w0)
    # Skalakan agar gain DC mendekati 1 saat r_pole < 1
    b_raw = np.array([1.0, -2.0 * r_zero * c, r_zero ** 2], dtype=np.float64)
    a = np.array([1.0, -2.0 * r_pole * c, r_pole ** 2], dtype=np.float64)
    gain_scale = np.sum(a) / np.sum(b_raw) if abs(np.sum(b_raw)) > 1e-9 else 1.0
    if r_pole >= 0.99:
        # Jaga agar saat r_pole -> 1 dan > 1 faktor gain tetap wajar dan tidak nol
        gain_scale = max(abs(gain_scale), 0.15)
    return gain_scale * b_raw, a


def generate_anim1_iem_pole_stability() -> None:
    """Animasi 1: Pergerakan pole korektor IEM (3.5 kHz) menyusuri Unit Circle."""
    print("\n[Animasi 1] Merender anim1_iem_pole_stability...")
    audio, fs = load_sample_audio()
    n_seg = int(0.8 * fs)
    audio_seg = audio[:n_seg]
    t_seg = np.arange(n_seg) / fs
    fc = 3500.0

    r_part1 = np.linspace(0.82, 0.96, 18, endpoint=False)
    r_part2 = np.linspace(0.96, 0.995, 16, endpoint=False)
    r_marg = np.full(8, 1.000)
    r_part3 = np.linspace(1.002, 1.015, 22)
    radii = np.concatenate([r_part1, r_part2, r_marg, r_part3])  # 64 frame

    n_imp = 250
    n_idx = np.arange(n_imp)

    fig, axes = plt.subplots(2, 2, figsize=(12.0, 8.0))
    ax_z, ax_imp = axes[0, 0], axes[0, 1]
    ax_mag, ax_out = axes[1, 0], axes[1, 1]

    theta = np.linspace(0.0, 2.0 * np.pi, 400)
    ax_z.plot(np.cos(theta), np.sin(theta), "k--", linewidth=1.2, label="Unit Circle |z|=1")
    ax_z.fill(np.cos(theta), np.sin(theta), color="#e8f5e9", alpha=0.45)
    ax_z.axhline(0, color="gray", linewidth=0.6)
    ax_z.axvline(0, color="gray", linewidth=0.6)
    ax_z.set_xlim(-1.25, 1.25)
    ax_z.set_ylim(-1.25, 1.25)
    ax_z.set_aspect("equal", adjustable="box")
    ax_z.set_title("(a) Bidang-Z & Lokasi Pole Korektor (fc = 3.5 kHz)")
    ax_z.set_xlabel("Re(z)")
    ax_z.set_ylabel("Im(z)")
    ax_z.grid(True, alpha=0.3)
    zero_scatter = ax_z.scatter([], [], s=80, facecolors="none", edgecolors="black", linewidths=1.8, label="Zero")
    pole_scatter = ax_z.scatter([], [], marker="x", s=120, linewidths=2.5, zorder=5, label="Pole")
    status_badge = ax_z.text(
        0.03, 0.91, "", transform=ax_z.transAxes, fontsize=9.5, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", alpha=0.92),
    )
    ax_z.legend(loc="lower left", fontsize=8)

    ax_imp.set_xlim(0, n_imp - 1)
    ax_imp.set_ylim(-2.2, 2.2)
    ax_imp.set_title("(b) Respon Impuls h[n] (250 Sampel / ~5.2 ms)")
    ax_imp.set_xlabel("Sampel n")
    ax_imp.set_ylabel("h[n]")
    ax_imp.grid(True, alpha=0.3)
    line_imp, = ax_imp.plot([], [], linewidth=1.5)

    ax_mag.set_xscale("log")
    ax_mag.set_xlim(20, 20000)
    ax_mag.set_xticks([20, 100, 500, 1000, 3500, 10000, 20000])
    ax_mag.set_xticklabels(["20", "100", "500", "1k", "3.5k", "10k", "20k"])
    ax_mag.set_ylim(-15, 42)
    ax_mag.axvline(fc, color="gray", linestyle=":", linewidth=1.1)
    ax_mag.set_title("(c) Respon Magnitudo |H(f)| (20 Hz–20 kHz)")
    ax_mag.set_xlabel("Frekuensi (Hz)")
    ax_mag.set_ylabel("Magnitudo (dB)")
    ax_mag.grid(True, alpha=0.3)
    line_mag, = ax_mag.plot([], [], linewidth=1.8)

    ax_out.plot(t_seg, audio_seg, color="lightgray", linewidth=0.8, label="Audio Original")
    ax_out.set_xlim(0, 0.8)
    ax_out.set_ylim(-2.2, 2.2)
    ax_out.set_title("(d) Efek pada Gelombang Musik Riil (fs = 48 kHz)")
    ax_out.set_xlabel("Waktu (detik)")
    ax_out.set_ylabel("Amplitudo")
    ax_out.grid(True, alpha=0.3)
    line_out, = ax_out.plot([], [], linewidth=1.0, label="Output Filter")
    ax_out.legend(loc="upper right", fontsize=8)

    suptitle = fig.suptitle("", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])

    def update(frame_idx: int):
        r = float(radii[frame_idx])
        b, a = _parametric_pole_filter(fc=fc, fs=float(fs), r_pole=r, r_zero=0.85)
        ana = analyze_transfer_function(b=b, a=a, fs=float(fs), n_imp=n_imp, worN=2048)
        y_out = process_audio_safe(audio_seg, b=b, a=a, method="lfilter")

        if r < 1.0 - 1e-6:
            if r < 0.98:
                col, badge_bg, status_txt = "#1f77b4", "#e3f2fd", f"STABIL (BIBO)\n|p| = {r:.3f} < 1"
            else:
                col, badge_bg, status_txt = "#6a1b9a", "#f3e5f5", f"STABIL (RINGING)\n|p| = {r:.3f} → 1"
        elif abs(r - 1.0) <= 1e-6:
            col, badge_bg, status_txt = "#ef6c00", "#fff3e0", f"MARGINAL\n|p| = {r:.3f} = 1"
        else:
            col, badge_bg, status_txt = "#d62728", "#ffebee", f"TIDAK STABIL!\n|p| = {r:.3f} > 1"

        zeros = ana["zeros"]
        poles = ana["poles"]
        zero_scatter.set_offsets(np.column_stack([np.real(zeros), np.imag(zeros)]))
        pole_scatter.set_offsets(np.column_stack([np.real(poles), np.imag(poles)]))
        pole_scatter.set_color(col)

        status_badge.set_text(status_txt)
        status_badge.set_color(col)
        status_badge.get_bbox_patch().set_facecolor(badge_bg)
        status_badge.get_bbox_patch().set_edgecolor(col)

        h_plot = np.clip(np.nan_to_num(ana["h_imp"], nan=2.5, posinf=2.5, neginf=-2.5), -2.15, 2.15)
        line_imp.set_data(n_idx, h_plot)
        line_imp.set_color(col)

        line_mag.set_data(ana["freqs_hz"], np.clip(ana["mag_db"], -14.5, 41.5))
        line_mag.set_color(col)

        y_plot = np.clip(np.nan_to_num(y_out, nan=2.5, posinf=2.5, neginf=-2.5), -2.15, 2.15)
        line_out.set_data(t_seg, y_plot)
        line_out.set_color(col)

        suptitle.set_text(f"Pergerakan Pole Filter Koreksi IEM di Bidang-Z (fc = 3.5 kHz) | r = {r:.3f}")
        return zero_scatter, pole_scatter, status_badge, line_imp, line_mag, line_out, suptitle

    anim = animation.FuncAnimation(fig, update, frames=len(radii), interval=83, blit=False)
    _save_anim(anim, ANIM_DIR / "anim1_iem_pole_stability", fps=12)
    plt.close(fig)


def generate_anim2_iem_spectrum_comparison() -> None:
    """Animasi 2: Perbandingan gelombang & spektrum musik real-time KZ Saga Balanced vs Cai Wenji."""
    print("\n[Animasi 2] Merender anim2_iem_spectrum_comparison...")
    audio, fs = load_sample_audio()
    fr_kz = load_rew_fr("KZ Saga Balanced")
    fr_cw = load_rew_fr("Harmonic Empire Cai Wenji")

    mdl_kz = fit_iem_biquad_model(fr_kz["freqs"], fr_kz["spl_norm"], fs=float(fs), n_bands=7)
    mdl_cw = fit_iem_biquad_model(fr_cw["freqs"], fr_cw["spl_norm"], fs=float(fs), n_bands=7)
    inv_min = build_inverse_system(mdl_cw["sos"], mode="minimum_phase")

    y_kz = process_audio_safe(audio, sos=mdl_kz["sos"], method="sosfilt")
    y_cw = process_audio_safe(audio, sos=mdl_cw["sos"], method="sosfilt")
    y_cw_inv = process_audio_safe(y_cw, sos=inv_min["sos_inverse"], method="sosfilt")

    win_sec = 0.4
    win_n = int(win_sec * fs)
    max_start = len(audio) - win_n
    starts = np.linspace(0, max_start, 65, dtype=int)

    freqs_fft = np.fft.rfftfreq(win_n, d=1.0 / fs)
    hann = np.hanning(win_n)
    f_mask = (freqs_fft >= 20.0) & (freqs_fft <= 18000.0)

    fig, axes = plt.subplots(2, 1, figsize=(12.0, 8.0))
    ax_wav, ax_fft = axes

    ax_wav.set_ylim(-1.1, 1.1)
    ax_wav.set_title("(a) Gelombang Audio Musik Jendela Aktif (400 ms)")
    ax_wav.set_xlabel("Waktu (detik)")
    ax_wav.set_ylabel("Amplitudo")
    ax_wav.grid(True, alpha=0.3)
    l_orig, = ax_wav.plot([], [], color="black", alpha=0.45, linewidth=1.2, label="Original")
    l_kz, = ax_wav.plot([], [], color="#1f77b4", linewidth=1.1, label="KZ Saga Balanced")
    l_cw, = ax_wav.plot([], [], color="#d62728", alpha=0.8, linewidth=1.0, label="Cai Wenji")
    ax_wav.legend(loc="upper right", ncol=3, fontsize=8.5)

    ax_fft.set_xscale("log")
    ax_fft.set_xlim(20, 18000)
    ax_fft.set_xticks([20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 18000])
    ax_fft.set_xticklabels(["20", "50", "100", "200", "500", "1k", "2k", "5k", "10k", "18k"])
    ax_fft.set_ylim(-95, -5)
    ax_fft.set_title("(b) Spektrum FFT Real-Time: Karakter IEM vs Pemulihan Invers Stabil")
    ax_fft.set_xlabel("Frekuensi (Hz)")
    ax_fft.set_ylabel("Magnitudo (dB)")
    ax_fft.grid(True, alpha=0.3)
    lf_orig, = ax_fft.plot([], [], color="black", linewidth=1.5, label="Original")
    lf_kz, = ax_fft.plot([], [], color="#1f77b4", linewidth=1.4, label="KZ Saga Balanced")
    lf_cw, = ax_fft.plot([], [], color="#d62728", linestyle="--", linewidth=1.4, label="Cai Wenji")
    lf_inv, = ax_fft.plot([], [], color="#2ca02c", linestyle=":", linewidth=1.8, label="Cai Wenji + Invers G_min (Pulih)")
    ax_fft.legend(loc="lower left", ncol=2, fontsize=8.5)

    suptitle = fig.suptitle("", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])

    def _fft_db(seg: np.ndarray) -> np.ndarray:
        sp = np.abs(np.fft.rfft(seg * hann)) / (win_n / 2.0)
        return 20.0 * np.log10(np.maximum(sp, 1e-6))

    def update(frame_idx: int):
        s = int(starts[frame_idx])
        e = s + win_n
        t_win = np.arange(s, e) / fs

        ax_wav.set_xlim(t_win[0], t_win[-1])
        l_orig.set_data(t_win, audio[s:e])
        l_kz.set_data(t_win, y_kz[s:e])
        l_cw.set_data(t_win, y_cw[s:e])

        lf_orig.set_data(freqs_fft[f_mask], _fft_db(audio[s:e])[f_mask])
        lf_kz.set_data(freqs_fft[f_mask], _fft_db(y_kz[s:e])[f_mask])
        lf_cw.set_data(freqs_fft[f_mask], _fft_db(y_cw[s:e])[f_mask])
        lf_inv.set_data(freqs_fft[f_mask], _fft_db(y_cw_inv[s:e])[f_mask])

        suptitle.set_text(
            f"Perbandingan Karakter Suara KZ Saga Balanced vs Cai Wenji (t = {t_win[0]:.2f}–{t_win[-1]:.2f} s)"
        )
        return l_orig, l_kz, l_cw, lf_orig, lf_kz, lf_cw, lf_inv, suptitle

    anim = animation.FuncAnimation(fig, update, frames=len(starts), interval=83, blit=False)
    _save_anim(anim, ANIM_DIR / "anim2_iem_spectrum_comparison", fps=12)
    plt.close(fig)


def main() -> None:
    ANIM_DIR.mkdir(parents=True, exist_ok=True)
    generate_anim1_pole_stability = generate_anim1_iem_pole_stability
    generate_anim1_pole_stability()
    generate_anim2_iem_spectrum_comparison()
    print("\n=== Seluruh Animasi IEM Selesai Dibuat ===")


if __name__ == "__main__":
    main()
