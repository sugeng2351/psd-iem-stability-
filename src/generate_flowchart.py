"""Generate a 300 DPI project workflow diagram (PNG) for the PSD IEM stability project."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = PROJECT_ROOT / "outputs" / "figures" / "fig0_diagram_alur_pengerjaan.png"

NAVY = "#0F172A"
SLATE = "#334155"
MUTED = "#64748B"
BORDER = "#CBD5E1"
CYAN = "#0284C7"
CYAN_BG = "#F0F9FF"
CYAN_BRIGHT = "#38BDF8"
AMBER = "#D97706"
AMBER_BG = "#FFFBEB"
EMERALD = "#059669"
EMERALD_BG = "#ECFDF5"
LIGHT_BG = "#F8FAFC"
WHITE = "#FFFFFF"


def _draw_stage_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    header_color: str,
    bg_color: str,
    border_color: str,
    title: str,
    lines: list[str],
) -> None:
    """Draw a rounded card with colored top header strip and clean bullet lines."""
    outer = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.0,rounding_size=0.10",
        facecolor=bg_color,
        edgecolor=border_color,
        linewidth=1.6,
        zorder=2,
    )
    ax.add_patch(outer)

    hdr_h = 0.40
    header = FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.0,rounding_size=0.08",
        facecolor=header_color,
        edgecolor=header_color,
        linewidth=1.0,
        zorder=3,
    )
    ax.add_patch(header)
    # Square off bottom corners of header strip for crisp card union
    ax.add_patch(
        FancyBboxPatch(
            (x, y + h - hdr_h),
            w,
            hdr_h * 0.45,
            boxstyle="square,pad=0.0",
            facecolor=header_color,
            edgecolor="none",
            zorder=3,
        )
    )

    ax.text(
        x + 0.16,
        y + h - hdr_h / 2.0,
        title,
        color=WHITE,
        fontsize=9.6,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=4,
    )

    body_text = "\n".join(lines)
    ax.text(
        x + 0.16,
        y + h - hdr_h - 0.14,
        body_text,
        color=NAVY,
        fontsize=9.0,
        va="top",
        ha="left",
        linespacing=1.42,
        zorder=4,
    )


def _draw_arrow(
    ax: plt.Axes,
    p1: tuple[float, float],
    p2: tuple[float, float],
    color: str = SLATE,
    lw: float = 1.9,
) -> None:
    arr = FancyArrowPatch(
        p1,
        p2,
        arrowstyle="-|>,head_length=6.5,head_width=4.2",
        color=color,
        linewidth=lw,
        zorder=5,
    )
    ax.add_patch(arr)


def _draw_bus_label(ax: plt.Axes, x: float, y: float, text: str, edge: str) -> None:
    ax.text(
        x,
        y,
        text,
        color=NAVY,
        fontsize=8.6,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=6,
        bbox=dict(
            boxstyle="round,pad=0.28,rounding_size=0.14",
            facecolor=WHITE,
            edgecolor=edge,
            linewidth=1.2,
        ),
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(13.5, 8.1), dpi=300)
    fig.patch.set_facecolor(WHITE)
    ax.set_facecolor(WHITE)
    ax.set_xlim(0.0, 13.5)
    ax.set_ylim(0.0, 8.1)
    ax.axis("off")

    # Header banner
    banner = FancyBboxPatch(
        (0.45, 7.28),
        12.60,
        0.64,
        boxstyle="round,pad=0.0,rounding_size=0.10",
        facecolor=NAVY,
        edgecolor=NAVY,
        zorder=2,
    )
    ax.add_patch(banner)
    ax.text(
        6.75,
        7.69,
        "DIAGRAM ALUR PENGERJAAN PROYEK PENGOLAHAN SINYAL DIGITAL (PSD)",
        color=WHITE,
        fontsize=13.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=3,
    )
    ax.text(
        6.75,
        7.43,
        "Analisis Kestabilan & Fungsi Transfer Domain-Z — KZ Saga Balanced vs Harmonic Empire Cai Wenji",
        color=CYAN_BRIGHT,
        fontsize=9.8,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=3,
    )

    # Row 1: Tahap 1 & Tahap 2
    box_w = 5.75
    box_h = 1.72
    y_r1 = 5.26

    _draw_stage_box(
        ax,
        0.45,
        y_r1,
        box_w,
        box_h,
        CYAN,
        CYAN_BG,
        CYAN,
        "TAHAP 1 · Akuisisi Data Riil  (src/download_data.py)",
        [
            "• Kurva FR REW V5.31.3 satu rig (fernandagunsan.squig.link): 688–689 titik L & R",
            "  untuk KZ Saga Balanced & Harmonic Empire Cai Wenji.",
            "• Profil resmi PEQ 10-band KZ Saga (jaakkopasanen/AutoEq, Preamp -3,6 dB).",
            "• Klip audio musik riil publik (librosa/data), fs = 48.000 Hz, 8 dtk, -3 dBFS.",
        ],
    )

    _draw_stage_box(
        ax,
        7.30,
        y_r1,
        box_w,
        box_h,
        NAVY,
        LIGHT_BG,
        SLATE,
        "TAHAP 2 · Pemodelan H(z) & Pole-Zero  (src/iem_dsp.py)",
        [
            "• Rancang 7-band biquad RBJ & optimasi scipy.optimize.least_squares.",
            "• Model awal akurat: H_KZ (RMSE 0,15 dB) & H_CW (RMSE 0,43 dB).",
            "• Petakan titik pole & zero awal terhadap Lingkaran Satuan |z| = 1:",
            "  seluruh pole/zero berada di dalam lingkaran (max|p| ≤ 0,9944 < 1).",
        ],
    )

    _draw_arrow(ax, (6.22, y_r1 + box_h / 2.0), (7.28, y_r1 + box_h / 2.0), color=CYAN, lw=2.2)
    ax.text(6.75, y_r1 + box_h / 2.0 + 0.16, "Data Siap", color=CYAN, fontsize=8.4, fontweight="bold", ha="center")

    # Orthogonal split bus: Tahap 2 -> Tahap 3A & 3B
    x_c_left = 0.45 + box_w / 2.0
    x_c_right = 7.30 + box_w / 2.0
    y_split = 4.92
    y_r2 = 2.88

    ax.plot([x_c_right, x_c_right], [y_r1, y_split], color=SLATE, lw=1.9, zorder=4)
    ax.plot([x_c_left, x_c_right], [y_split, y_split], color=SLATE, lw=1.9, zorder=4)
    _draw_arrow(ax, (x_c_left, y_split), (x_c_left, y_r2 + box_h + 0.02), color=CYAN, lw=1.9)
    _draw_arrow(ax, (x_c_right, y_split), (x_c_right, y_r2 + box_h + 0.02), color=AMBER, lw=1.9)
    _draw_bus_label(ax, 6.75, y_split, "Uji Kestabilan Bidang-Z (|z| = 1) — 2 Trek Eksperimen", SLATE)

    # Row 2: Tahap 3A & Tahap 3B
    _draw_stage_box(
        ax,
        0.45,
        y_r2,
        box_w,
        box_h,
        CYAN,
        CYAN_BG,
        CYAN,
        "TAHAP 3A · Uji PEQ Berantai KZ Saga  (src/run_experiments.py)",
        [
            "• Naikkan Q (1×–30×) & Gain (1×–2,5×): pole mendekati |z| = 1 memicu ringing",
            "  panjang (Σ|h[n]| = 9,75; group delay puncak 70,32 ms).",
            "• Bandingkan SOS (sosfilt) vs Direct Form orde 20 (b, a) & kuantisasi:",
            "  SOS 16-bit Q14 stabil (0,9978); Direct Form 16-bit pecah (1,4261 > 1).",
        ],
    )

    _draw_stage_box(
        ax,
        7.30,
        y_r2,
        box_w,
        box_h,
        AMBER,
        AMBER_BG,
        AMBER,
        "TAHAP 3B · Invers Cai Wenji G(z) = 1/H(z) (src/run_experiments.py)",
        [
            "• G_min (minimum-phase): stabil (max|p| = 0,9913) & flat RMSE = 0,00 dB.",
            "• G_nmp (pantulan all-pass pita 7007 Hz ke |z| > 1): membalik zero menjadi",
            "  pole tak stabil (max|p| = 1,1134 > 1), respon g[n] meledak eksponensial.",
            "• G_reg (stabilized) memulihkan kestabilan (0,36 dB), vs invers KZ Saga (0,9935).",
        ],
    )

    # Orthogonal merge bus: Tahap 3A & 3B -> Tahap 4
    y_merge = 2.54
    y_r3 = 0.50

    ax.plot([x_c_left, x_c_left], [y_r2, y_merge], color=CYAN, lw=1.9, zorder=4)
    ax.plot([x_c_right, x_c_right], [y_r2, y_merge], color=AMBER, lw=1.9, zorder=4)
    ax.plot([x_c_left, x_c_right], [y_merge, y_merge], color=SLATE, lw=1.9, zorder=4)
    _draw_arrow(ax, (x_c_left, y_merge), (x_c_left, y_r3 + box_h + 0.02), color=SLATE, lw=2.0)
    _draw_bus_label(ax, 6.75, y_merge, "Model Filter Stabil vs Tak Stabil (h[n] / SOS)", SLATE)

    # Row 3: Tahap 4 & Tahap 5
    _draw_stage_box(
        ax,
        0.45,
        y_r3,
        box_w,
        box_h,
        SLATE,
        LIGHT_BG,
        SLATE,
        "TAHAP 4 · Simulasi Konvolusi Audio & Metrik Kuantitatif",
        [
            "• Konvolusi langsung y[n] = x[n] * h[n] (verifikasi vs sosfilt, RMSE = 4,19 × 10⁻¹⁴).",
            "• Ekspor 8 klip audio .wav (48 kHz) untuk uji dengar before–after (bersih,",
            "  ringing Extreme-Q 30×, pulih sempurna G_min, hingga meledak peak = inf).",
            "• Rekam tabel CSV lengkap: MSE, SNR (dB), Spectral RMSE (dB), & Σ|h[n]|.",
        ],
    )

    _draw_stage_box(
        ax,
        7.30,
        y_r3,
        box_w,
        box_h,
        EMERALD,
        EMERALD_BG,
        EMERALD,
        "TAHAP 5 · Visualisasi, Dashboard Streamlit, & Luaran SIDIA",
        [
            "• 4 grafik 300 DPI (fig1–fig4) + 2 animasi pergerakan pole/spektrum (MP4/GIF).",
            "• Repo GitHub reproducible (.ipynb + skrip Python) & Web App Streamlit interaktif.",
            "• Paket Luaran Wajib SIDIA (≤ 13 Des 2026): Laporan Akhir PDF (a–e),",
            "  Video Beranimasi (YouTube), & Slide Presentasi UAS.",
        ],
    )

    _draw_arrow(ax, (6.22, y_r3 + box_h / 2.0), (7.28, y_r3 + box_h / 2.0), color=EMERALD, lw=2.2)
    ax.text(6.75, y_r3 + box_h / 2.0 + 0.16, "CSV & .wav", color=EMERALD, fontsize=8.4, fontweight="bold", ha="center")

    # Footer
    ax.text(
        6.75,
        0.19,
        "Stack Reproducible: Python 3.13 (.venv)  •  NumPy & SciPy  •  Matplotlib (300 DPI & Animasi)  •  SoundFile  •  Jupyter Notebook  •  Streamlit",
        color=MUTED,
        fontsize=8.6,
        fontweight="bold",
        ha="center",
        va="center",
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    plt.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.0)
    fig.savefig(OUT_PATH, dpi=300, facecolor=WHITE)
    plt.close(fig)
    print(f"Saved flowchart: {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
