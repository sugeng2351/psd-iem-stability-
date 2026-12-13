"""Skrip 4 eksperimen utama proyek PSD IEM: KZ Saga Balanced vs Harmonic Empire Cai Wenji.

Menjalankan seluruh eksperimen pada data FR riil `fernandagunsan.squig.link`,
parameter PEQ resmi `jaakkopasanen/AutoEq` (KZ Saga), dan audio musik riil `librosa/data`
(48 kHz), lalu menyimpan tabel CSV (`outputs/tables/`), grafik 300 DPI (`outputs/figures/`),
dan 8 file audio simulasi (`outputs/audio/`).
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import signal

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.download_data import (
    download_all_data,
    load_rew_fr,
    load_sample_audio,
    parse_autoeq_peq,
)
from src.iem_dsp import (
    analyze_transfer_function,
    build_inverse_system,
    build_peq_cascade,
    compute_audio_metrics,
    fit_iem_biquad_model,
    process_audio_safe,
    save_wav_safe,
    select_complex_reflect_band,
)

FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
AUDIO_OUT_DIR = PROJECT_ROOT / "outputs" / "audio"

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.grid": True,
    "grid.alpha": 0.3,
    "figure.dpi": 150,
})


def _draw_unit_circle(ax: plt.Axes) -> None:
    theta = np.linspace(0.0, 2.0 * np.pi, 400)
    ax.plot(np.cos(theta), np.sin(theta), "k--", linewidth=1.1, label="Unit Circle |z|=1")
    ax.fill(np.cos(theta), np.sin(theta), color="#e8f5e9", alpha=0.35)
    ax.axhline(0, color="gray", linewidth=0.6)
    ax.axvline(0, color="gray", linewidth=0.6)
    ax.set_aspect("equal", adjustable="box")


def _format_log_freq_axis(ax: plt.Axes) -> None:
    ax.set_xscale("log")
    ax.set_xlim(20, 20000)
    ax.set_xticks([20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000])
    ax.set_xticklabels(["20", "50", "100", "200", "500", "1k", "2k", "5k", "10k", "20k"])


def run_experiment_1(fs: float = 48000.0) -> tuple[pd.DataFrame, dict]:
    """Eksperimen 1: Kurva FR riil, fitting fungsi transfer H(z), dan peta pole-zero awal."""
    print("\n[Eksperimen 1] Memuat FR Riil & Fitting Model H(z) KZ Saga Balanced vs Cai Wenji...")
    fr_kz_bal = load_rew_fr("KZ Saga Balanced")
    fr_kz_bass = load_rew_fr("KZ Saga Bass")
    fr_cw = load_rew_fr("Harmonic Empire Cai Wenji")

    models_to_fit = [
        ("KZ Saga Balanced", fr_kz_bal),
        ("KZ Saga Bass (Pembanding)", fr_kz_bass),
        ("Harmonic Empire Cai Wenji", fr_cw),
    ]

    fitted: dict[str, dict] = {}
    rows: list[dict] = []
    for label, fr_data in models_to_fit:
        mdl = fit_iem_biquad_model(fr_data["freqs"], fr_data["spl_norm"], fs=fs, n_bands=7)
        ana = analyze_transfer_function(sos=mdl["sos"], fs=fs, n_imp=1024)
        mdl["analysis"] = ana
        mdl["fr_data"] = fr_data
        fitted[label] = mdl

        rows.append({
            "model_iem": label,
            "jumlah_biquad": len(mdl["filters"]),
            "jumlah_pole": len(ana["poles"]),
            "jumlah_zero": len(ana["zeros"]),
            "fit_rmse_db": mdl["fit_rmse_db"],
            "max_pole_mag": ana["max_pole_mag"],
            "max_zero_mag": ana["max_zero_mag"],
            "is_minimum_phase": ana["is_minimum_phase"],
            "status_kestabilan": ana["stability_status"],
            "l1_norm_h": ana["l1_norm"],
            "max_gd_ms": ana["max_abs_gd_ms"],
        })
        print(
            f"  - {label:28s}: fit RMSE={mdl['fit_rmse_db']:.2f} dB, "
            f"max|p|={ana['max_pole_mag']:.4f}, max|z|={ana['max_zero_mag']:.4f}"
        )

    df1 = pd.DataFrame(rows)
    csv_path = TABLES_DIR / "table1_iem_models.csv"
    df1.to_csv(csv_path, index=False)
    print(f"  -> Tersimpan: {csv_path}")

    # Plot Fig 1 (2x2)
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.2))

    # (a) Overlay FR Fernanda Gunsan Squiglink
    ax = axes[0, 0]
    ax.plot(fr_kz_bal["freqs"], fr_kz_bal["spl_norm"], color="#1f77b4", linewidth=2.1, label="KZ Saga Balanced")
    ax.plot(fr_kz_bass["freqs"], fr_kz_bass["spl_norm"], color="#17becf", linestyle="--", linewidth=1.4, label="KZ Saga Bass (Pembanding)")
    ax.plot(fr_cw["freqs"], fr_cw["spl_norm"], color="#d62728", linewidth=2.1, label="Harmonic Empire Cai Wenji")
    _format_log_freq_axis(ax)
    ax.set_ylim(-18, 16)
    ax.set_title("(a) Pengukuran FR Riil Fernanda Gunsan Squiglink (Norm. 0 dB @ 1 kHz)")
    ax.set_xlabel("Frekuensi (Hz)")
    ax.set_ylabel("SPL Relatif (dB)")
    ax.legend(loc="lower left", fontsize=8.5)

    # (b) Validasi Fitting H(z) vs FR Riil
    ax = axes[0, 1]
    m_kz = fitted["KZ Saga Balanced"]
    m_cw = fitted["Harmonic Empire Cai Wenji"]
    ax.plot(fr_kz_bal["freqs"], fr_kz_bal["spl_norm"], color="#1f77b4", alpha=0.45, linewidth=2.4, label="KZ Saga Balanced (Ukur)")
    ax.plot(m_kz["freqs_eval"], m_kz["mag_fit_db"], color="#0b3d91", linestyle="--", linewidth=1.6, label=f"Fit H_KZ(z) (RMSE={m_kz['fit_rmse_db']:.2f} dB)")
    ax.plot(fr_cw["freqs"], fr_cw["spl_norm"], color="#d62728", alpha=0.45, linewidth=2.4, label="Cai Wenji (Ukur)")
    ax.plot(m_cw["freqs_eval"], m_cw["mag_fit_db"], color="#8b0000", linestyle="--", linewidth=1.6, label=f"Fit H_CW(z) (RMSE={m_cw['fit_rmse_db']:.2f} dB)")
    _format_log_freq_axis(ax)
    ax.set_ylim(-18, 16)
    ax.set_title("(b) Validasi Fitting Fungsi Transfer H(z) (7-Band Biquad)")
    ax.set_xlabel("Frekuensi (Hz)")
    ax.set_ylabel("Magnitudo (dB)")
    ax.legend(loc="lower left", fontsize=8)

    # (c) Pole-zero KZ Saga Balanced
    ax = axes[1, 0]
    _draw_unit_circle(ax)
    ana_kz = m_kz["analysis"]
    ax.scatter(np.real(ana_kz["zeros"]), np.imag(ana_kz["zeros"]), s=55, facecolors="none", edgecolors="#2ca02c", linewidths=1.5, label=f"Zeros (max|z|={ana_kz['max_zero_mag']:.4f})")
    ax.scatter(np.real(ana_kz["poles"]), np.imag(ana_kz["poles"]), marker="x", s=65, color="#1f77b4", linewidths=1.8, label=f"Poles (max|p|={ana_kz['max_pole_mag']:.4f})")
    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-1.2, 1.2)
    ax.set_title("(c) Peta Pole-Zero Model H_KZ(z) — Stabil & Minimum-Phase")
    ax.set_xlabel("Re(z)")
    ax.set_ylabel("Im(z)")
    ax.legend(loc="lower left", fontsize=8)

    # (d) Pole-zero Cai Wenji
    ax = axes[1, 1]
    _draw_unit_circle(ax)
    ana_cw = m_cw["analysis"]
    ax.scatter(np.real(ana_cw["zeros"]), np.imag(ana_cw["zeros"]), s=55, facecolors="none", edgecolors="#ff7f0e", linewidths=1.5, label=f"Zeros (max|z|={ana_cw['max_zero_mag']:.4f})")
    ax.scatter(np.real(ana_cw["poles"]), np.imag(ana_cw["poles"]), marker="x", s=65, color="#d62728", linewidths=1.8, label=f"Poles (max|p|={ana_cw['max_pole_mag']:.4f})")
    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-1.2, 1.2)
    ax.set_title("(d) Peta Pole-Zero Model H_CW(z) — Stabil & Minimum-Phase")
    ax.set_xlabel("Re(z)")
    ax.set_ylabel("Im(z)")
    ax.legend(loc="lower left", fontsize=8)

    fig.suptitle("Eksperimen 1: Karakteristik FR Riil & Pemodelan Fungsi Transfer H(z) Kedua IEM", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig_path = FIGURES_DIR / "fig1_iem_fr_and_pole_zero.png"
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    print(f"  -> Tersimpan: {fig_path}")

    return df1, {"fitted": fitted, "fr_kz_bal": fr_kz_bal, "fr_cw": fr_cw}


def run_experiment_2(audio_2s: np.ndarray, fs: float = 48000.0) -> tuple[pd.DataFrame, dict]:
    """Eksperimen 2: Uji kestabilan PEQ 10-band KZ Saga (Gain/Q, Direct Form vs SOS, Kuantisasi)."""
    print("\n[Eksperimen 2] Uji Kestabilan Filter PEQ Berantai KZ Saga (AutoEq 10-Band)...")
    peq = parse_autoeq_peq()
    filters = peq["filters"]
    preamp_db = peq["preamp_db"]

    scenarios = [
        ("AutoEq Normal (SOS float64)", "sos", 1.0, 1.0, None),
        ("Boost Gain 2.5x (SOS float64)", "sos", 2.5, 1.0, None),
        ("High-Q 5x + Gain 1.5x (SOS float64)", "sos", 1.5, 5.0, None),
        ("Extreme-Q 15x + Gain 2.0x (SOS float64)", "sos", 2.0, 15.0, None),
        ("Extreme-Q 30x + Gain 2.5x (SOS float64)", "sos", 2.5, 30.0, None),
        ("AutoEq Normal (SOS 24-bit Q22)", "sos", 1.0, 1.0, 22),
        ("AutoEq Normal (SOS 16-bit Q14)", "sos", 1.0, 1.0, 14),
        ("High-Q 15x (SOS 16-bit Q14)", "sos", 2.0, 15.0, 14),
        ("AutoEq Normal (Direct Form b,a Orde 20)", "ba", 1.0, 1.0, None),
        ("High-Q 3x (Direct Form b,a float64)", "ba", 1.0, 3.0, None),
        ("AutoEq Normal (Direct Form 16-bit Q14)", "ba", 1.0, 1.0, 14),
    ]

    rows: list[dict] = []
    cache: dict[str, dict] = {}
    for label, rep, g_sc, q_sc, fbits in scenarios:
        if rep == "sos":
            sos = build_peq_cascade(filters, fs=fs, preamp_db=preamp_db, gain_scale=g_sc, q_scale=q_sc, output="sos", frac_bits=fbits)
            ana = analyze_transfer_function(sos=sos, fs=fs, n_imp=2048)
            y = process_audio_safe(audio_2s, sos=sos, method="sosfilt")
            obj = {"sos": sos, "b": None, "a": None}
        else:
            b, a = build_peq_cascade(filters, fs=fs, preamp_db=preamp_db, gain_scale=g_sc, q_scale=q_sc, output="ba", frac_bits=fbits)
            ana = analyze_transfer_function(b=b, a=a, fs=fs, n_imp=2048)
            y = process_audio_safe(audio_2s, b=b, a=a, method="lfilter")
            obj = {"sos": None, "b": b, "a": a}

        is_fin = bool(np.all(np.isfinite(y)) and np.max(np.abs(y)) < 100.0)
        peak_y = float(np.max(np.abs(y))) if np.all(np.isfinite(y)) else float("inf")
        rows.append({
            "skenario": label,
            "representasi": rep,
            "gain_scale": g_sc,
            "q_scale": q_sc,
            "kuantisasi_bits": f"{fbits+2}-bit (Q{fbits})" if fbits is not None else "float64",
            "max_pole_mag": ana["max_pole_mag"],
            "status_kestabilan": ana["stability_status"],
            "l1_norm_h": ana["l1_norm"],
            "max_gd_ms": ana["max_abs_gd_ms"],
            "peak_audio_out": peak_y,
            "audio_stabil": is_fin,
        })
        cache[label] = {"ana": ana, "y": y, **obj}
        print(
            f"  - {label:42s}: max|p|={ana['max_pole_mag']:.5f}, "
            f"{ana['stability_status']:20s}, ||h||1={ana['l1_norm']:.2f}, peak_y={peak_y:.2e}"
        )

    df2 = pd.DataFrame(rows)
    csv_path = TABLES_DIR / "table2_kz_saga_stability.csv"
    df2.to_csv(csv_path, index=False)
    print(f"  -> Tersimpan: {csv_path}")

    # Plot Fig 2 (2x2)
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.2))

    # (a) Magnitudo |H(f)|
    ax = axes[0, 0]
    for lbl, col, ls in [
        ("AutoEq Normal (SOS float64)", "#1f77b4", "-"),
        ("Boost Gain 2.5x (SOS float64)", "#ff7f0e", "--"),
        ("Extreme-Q 15x + Gain 2.0x (SOS float64)", "#9467bd", "-"),
        ("Extreme-Q 30x + Gain 2.5x (SOS float64)", "#d62728", ":"),
    ]:
        ana = cache[lbl]["ana"]
        ax.plot(ana["freqs_hz"], ana["mag_db"], color=col, linestyle=ls, linewidth=1.6, label=lbl.replace(" (SOS float64)", ""))
    _format_log_freq_axis(ax)
    ax.set_ylim(-28, 32)
    ax.set_title("(a) Respon Frekuensi PEQ KZ Saga (Normal vs Gain/Q Ekstrem)")
    ax.set_xlabel("Frekuensi (Hz)")
    ax.set_ylabel("Magnitudo (dB)")
    ax.legend(loc="lower left", fontsize=8)

    # (b) Pole-Zero: SOS float64 vs SOS 16-bit vs Direct Form 16-bit Q14
    ax = axes[0, 1]
    _draw_unit_circle(ax)
    p_sos = cache["AutoEq Normal (SOS 16-bit Q14)"]["ana"]["poles"]
    p_q16 = cache["High-Q 15x (SOS 16-bit Q14)"]["ana"]["poles"]
    p_df16 = cache["AutoEq Normal (Direct Form 16-bit Q14)"]["ana"]["poles"]
    ax.scatter(np.real(p_df16), np.imag(p_df16), marker="x", s=85, color="#d62728", linewidths=1.8, label=f"Direct Form 16-bit (max|p|={np.max(np.abs(p_df16)):.4f})")
    ax.scatter(np.real(p_q16), np.imag(p_q16), marker="^", s=55, color="#ff7f0e", label=f"High-Q 15x SOS 16-bit (max|p|={np.max(np.abs(p_q16)):.4f})")
    ax.scatter(np.real(p_sos), np.imag(p_sos), marker="o", s=38, facecolors="none", edgecolors="#1f77b4", linewidths=1.5, label=f"SOS 16-bit (max|p|={np.max(np.abs(p_sos)):.4f})")
    lim_p = min(1.8, max(1.55, float(np.max(np.abs(p_df16))) * 1.1))
    ax.set_xlim(-lim_p, lim_p)
    ax.set_ylim(-lim_p, lim_p)
    ax.set_title("(b) Pergeseran Pole: SOS 16-bit vs Direct Form 16-bit")
    ax.set_xlabel("Re(z)")
    ax.set_ylabel("Im(z)")
    ax.legend(loc="lower left", fontsize=7.8)

    # (c) Respon Impuls h[n]
    ax = axes[1, 0]
    n_show = 400
    t_ms = np.arange(n_show) * (1000.0 / fs)
    h_norm = cache["AutoEq Normal (SOS 16-bit Q14)"]["ana"]["h_imp"][:n_show]
    h_extq = cache["Extreme-Q 30x + Gain 2.5x (SOS float64)"]["ana"]["h_imp"][:n_show]
    h_df = np.nan_to_num(cache["AutoEq Normal (Direct Form 16-bit Q14)"]["ana"]["h_imp"][:n_show], nan=2.0, posinf=2.0, neginf=-2.0)
    ax.plot(t_ms, h_norm, color="#1f77b4", linewidth=1.5, label="AutoEq SOS 16-bit (Cepat Meluruh)")
    ax.plot(t_ms, np.clip(h_extq, -1.8, 1.8), color="#9467bd", alpha=0.85, linewidth=1.2, label="Extreme-Q 30x SOS (Ringing Panjang)")
    ax.plot(t_ms, np.clip(h_df, -1.8, 1.8), color="#d62728", alpha=0.8, linestyle="--", linewidth=1.2, label="Direct Form 16-bit (Divergen, diklip ±1.8)")
    ax.set_ylim(-1.95, 1.95)
    ax.set_title("(c) Respon Impuls h[n]: Cepat Meluruh vs Ringing vs Divergen")
    ax.set_xlabel("Waktu (ms)")
    ax.set_ylabel("Amplitudo h[n]")
    ax.legend(loc="upper right", fontsize=8)

    # (d) Bar chart max(|pole|) per struktur
    ax = axes[1, 1]
    bar_labels = [
        "SOS\nfloat64",
        "SOS\n16-bit",
        "High-Q\nSOS 16b",
        "DirectForm\nfloat64",
        "DirectForm\nQ3x f64",
        "DirectForm\n16-bit",
    ]
    bar_keys = [
        "AutoEq Normal (SOS float64)",
        "AutoEq Normal (SOS 16-bit Q14)",
        "High-Q 15x (SOS 16-bit Q14)",
        "AutoEq Normal (Direct Form b,a Orde 20)",
        "High-Q 3x (Direct Form b,a float64)",
        "AutoEq Normal (Direct Form 16-bit Q14)",
    ]
    vals = [min(cache[k]["ana"]["max_pole_mag"], 2.0) for k in bar_keys]
    bar_cols = ["#1f77b4" if v < 1.0 - 1e-6 else ("#ef6c00" if abs(v - 1.0) <= 1e-6 else "#d62728") for v in vals]
    bars = ax.bar(bar_labels, vals, color=bar_cols, width=0.58)
    ax.axhline(1.0, color="red", linestyle="--", linewidth=1.4, label="Batas Kestabilan |p| = 1.0")
    for bar, k in zip(bars, bar_keys):
        true_v = cache[k]["ana"]["max_pole_mag"]
        txt = f"{true_v:.4f}" if true_v < 2.0 else f"{true_v:.2f}!"
        ax.text(bar.get_x() + bar.get_width() / 2.0, bar.get_height() + 0.025, txt, ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_ylim(0.85, max(1.22, max(vals) * 1.15))
    ax.set_title("(d) Perbandingan max(|pole|) Antar Struktur & Kuantisasi")
    ax.set_ylabel("max(|pole|)")
    ax.legend(loc="upper left", fontsize=8)

    fig.suptitle("Eksperimen 2: Analisis Kestabilan Filter PEQ Berantai KZ Saga (AutoEq 10-Band)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig_path = FIGURES_DIR / "fig2_kz_saga_peq_stability.png"
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    print(f"  -> Tersimpan: {fig_path}")

    return df2, cache


def run_experiment_3(m_kz: dict, m_cw: dict, audio_2s: np.ndarray, fs: float = 48000.0) -> tuple[pd.DataFrame, dict]:
    """Eksperimen 3: Uji sistem invers G(z) = 1/H(z) pada Cai Wenji & perbandingan dengan Invers KZ Saga."""
    print("\n[Eksperimen 3] Analisis Sistem Invers G(z) = 1/H(z) pada Cai Wenji vs KZ Saga Balanced...")
    sos_cw = m_cw["sos"]
    sos_kz = m_kz["sos"]
    f_eval = m_cw["freqs_eval"]
    w_eval = 2.0 * np.pi * f_eval / fs

    reflect_idx = select_complex_reflect_band(sos_cw, m_cw["filters"])

    inv_cw_min = build_inverse_system(sos_cw, mode="minimum_phase", reflect_band_idx=reflect_idx)
    inv_cw_nmp = build_inverse_system(sos_cw, mode="non_minimum_phase", reflect_band_idx=reflect_idx)
    inv_cw_reg = build_inverse_system(inv_cw_nmp["sos_forward"], mode="regularized", reflect_band_idx=reflect_idx, r_reg_max=0.95)
    inv_kz_min = build_inverse_system(sos_kz, mode="minimum_phase")

    _, h_cw_f = signal.freqz_sos(sos_cw, worN=w_eval)
    _, h_nmp_f = signal.freqz_sos(inv_cw_nmp["sos_forward"], worN=w_eval)
    mag_diff_nmp = float(np.max(np.abs(20 * np.log10(np.abs(h_cw_f)) - 20 * np.log10(np.abs(h_nmp_f)))))
    print(f"  Verifikasi All-Pass Reflection band #{reflect_idx+1} (fc={m_cw['filters'][reflect_idx]['fc']:.0f} Hz): max|Δ|H|| = {mag_diff_nmp:.2e} dB")

    entries = [
        ("Model Awal H_CW(z) [Min-Phase]", sos_cw, sos_cw),
        ("Model H_CW_nmp(z) [Non-Min-Phase]", inv_cw_nmp["sos_forward"], inv_cw_nmp["sos_forward"]),
        ("Invers G_min Cai Wenji (1/H_CW)", inv_cw_min["sos_inverse"], np.vstack([sos_cw, inv_cw_min["sos_inverse"]])),
        ("Invers G_nmp Cai Wenji (1/H_CW_nmp)", inv_cw_nmp["sos_inverse"], np.vstack([inv_cw_nmp["sos_forward"], inv_cw_nmp["sos_inverse"]])),
        ("Invers Stabilized G_reg Cai Wenji", inv_cw_reg["sos_inverse"], np.vstack([sos_cw, inv_cw_reg["sos_inverse"]])),
        ("Invers G_min KZ Saga (1/H_KZ)", inv_kz_min["sos_inverse"], np.vstack([sos_kz, inv_kz_min["sos_inverse"]])),
    ]

    rows: list[dict] = []
    cache: dict[str, dict] = {}
    for label, sos_sys, sos_total in entries:
        ana = analyze_transfer_function(sos=sos_sys, fs=fs, n_imp=1024)
        _, h_tot = signal.freqz_sos(sos_total, worN=w_eval)
        tot_db = 20.0 * np.log10(np.maximum(np.abs(h_tot), 1e-12))
        flat_rmse = float(np.sqrt(np.mean(tot_db ** 2)))

        y_test = process_audio_safe(audio_2s, sos=sos_sys, method="sosfilt")
        peak_y = float(np.max(np.abs(y_test))) if np.all(np.isfinite(y_test)) else float("inf")
        is_fin = bool(np.all(np.isfinite(y_test)) and peak_y < 100.0)

        rows.append({
            "sistem": label,
            "max_pole_mag": ana["max_pole_mag"],
            "max_zero_mag": ana["max_zero_mag"],
            "is_minimum_phase": ana["is_minimum_phase"],
            "status_kestabilan": ana["stability_status"],
            "l1_norm_h": ana["l1_norm"],
            "flat_target_rmse_db": flat_rmse,
            "peak_audio_out": peak_y,
            "audio_stabil": is_fin,
        })
        cache[label] = {"ana": ana, "tot_db": tot_db, "sos": sos_sys, "sos_total": sos_total}
        print(
            f"  - {label:36s}: max|p|={ana['max_pole_mag']:.5f}, max|z|={ana['max_zero_mag']:.5f}, "
            f"{ana['stability_status']:20s}, flat_RMSE={flat_rmse:.2f} dB, peak_y={peak_y:.2e}"
        )

    df3 = pd.DataFrame(rows)
    csv_path = TABLES_DIR / "table3_cai_wenji_inverse.csv"
    df3.to_csv(csv_path, index=False)
    print(f"  -> Tersimpan: {csv_path}")

    # Plot Fig 3 (2x2)
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.2))

    # (a) Kurva FR Awal vs Hasil Koreksi Total
    ax = axes[0, 0]
    ax.plot(f_eval, m_cw["target_eval_db"], color="gray", alpha=0.55, linewidth=2.2, label="FR Terukur Cai Wenji")
    ax.plot(f_eval, cache["Model Awal H_CW(z) [Min-Phase]"]["tot_db"], color="#d62728", linestyle="--", linewidth=1.6, label="Model H_CW(z) & H_CW_nmp(z) (Identik)")
    ax.plot(f_eval, cache["Invers G_min Cai Wenji (1/H_CW)"]["tot_db"], color="#1f77b4", linewidth=2.0, label="Koreksi H_CW · G_min (Flat 0 dB)")
    ax.plot(f_eval, cache["Invers Stabilized G_reg Cai Wenji"]["tot_db"], color="#2ca02c", linestyle="-.", linewidth=1.8, label="Koreksi H_CW · G_reg (Stabilized)")
    _format_log_freq_axis(ax)
    ax.set_ylim(-16, 14)
    ax.set_title("(a) Respons Frekuensi Awal vs Hasil Koreksi Sistem Invers")
    ax.set_xlabel("Frekuensi (Hz)")
    ax.set_ylabel("Magnitudo (dB)")
    ax.legend(loc="lower left", fontsize=8)

    # (b) Pole-zero invers G_min vs G_nmp vs G_reg
    ax = axes[0, 1]
    _draw_unit_circle(ax)
    p_min = cache["Invers G_min Cai Wenji (1/H_CW)"]["ana"]["poles"]
    p_nmp = cache["Invers G_nmp Cai Wenji (1/H_CW_nmp)"]["ana"]["poles"]
    p_reg = cache["Invers Stabilized G_reg Cai Wenji"]["ana"]["poles"]
    ax.scatter(np.real(p_nmp), np.imag(p_nmp), marker="x", s=95, color="#d62728", linewidths=2.2, label=f"Poles G_nmp (max|p|={np.max(np.abs(p_nmp)):.4f} > 1!)")
    ax.scatter(np.real(p_min), np.imag(p_min), marker="o", s=45, facecolors="none", edgecolors="#1f77b4", linewidths=1.6, label=f"Poles G_min CW (max|p|={np.max(np.abs(p_min)):.4f})")
    ax.scatter(np.real(p_reg), np.imag(p_reg), marker="^", s=42, color="#2ca02c", label=f"Poles G_reg CW (max|p|={np.max(np.abs(p_reg)):.4f})")
    lim = min(1.8, max(1.25, float(np.max(np.abs(p_nmp))) * 1.15))
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_title("(b) Peta Pole Sistem Invers G(z) = 1/H(z) di Bidang-Z")
    ax.set_xlabel("Re(z)")
    ax.set_ylabel("Im(z)")
    ax.legend(loc="lower left", fontsize=7.8)

    # (c) Respon Impuls g[n]
    ax = axes[1, 0]
    n_imp_plot = 300
    t_ms = np.arange(n_imp_plot) * (1000.0 / fs)
    g_min = cache["Invers G_min Cai Wenji (1/H_CW)"]["ana"]["h_imp"][:n_imp_plot]
    g_reg = cache["Invers Stabilized G_reg Cai Wenji"]["ana"]["h_imp"][:n_imp_plot]
    g_nmp = np.nan_to_num(cache["Invers G_nmp Cai Wenji (1/H_CW_nmp)"]["ana"]["h_imp"][:n_imp_plot], nan=6.0, posinf=6.0, neginf=-6.0)
    ax.plot(t_ms, g_min, color="#1f77b4", linewidth=1.6, label="g_min[n] (Stabil)")
    ax.plot(t_ms, g_reg, color="#2ca02c", linestyle="--", linewidth=1.4, label="g_reg[n] (Stabilized)")
    ax.plot(t_ms, np.clip(g_nmp, -4.5, 4.5), color="#d62728", alpha=0.85, linewidth=1.2, label="g_nmp[n] (Tak Stabil -> Divergen, diklip ±4.5)")
    ax.set_ylim(-4.8, 4.8)
    ax.set_title("(c) Respon Impuls Invers g[n]: Stabil vs Divergen Eksponensial")
    ax.set_xlabel("Waktu (ms)")
    ax.set_ylabel("Amplitudo g[n]")
    ax.legend(loc="upper right", fontsize=8)

    # (d) Bar chart max(|pole|) sistem invers (CW vs KZ Saga)
    ax = axes[1, 1]
    lbls = ["H_CW\n(Awal)", "G_min CW\n(Min-Phase)", "G_nmp CW\n(Non-Min)", "G_reg CW\n(Stabilized)", "G_min KZ\n(Pembanding)"]
    keys = [
        "Model Awal H_CW(z) [Min-Phase]",
        "Invers G_min Cai Wenji (1/H_CW)",
        "Invers G_nmp Cai Wenji (1/H_CW_nmp)",
        "Invers Stabilized G_reg Cai Wenji",
        "Invers G_min KZ Saga (1/H_KZ)",
    ]
    vals = [min(cache[k]["ana"]["max_pole_mag"], 2.0) for k in keys]
    cols = ["#7f7f7f", "#1f77b4", "#d62728", "#2ca02c", "#17becf"]
    bars = ax.bar(lbls, vals, color=cols, width=0.52)
    ax.axhline(1.0, color="red", linestyle="--", linewidth=1.4, label="Batas Kestabilan |p| = 1.0")
    for b_bar, k in zip(bars, keys):
        true_v = cache[k]["ana"]["max_pole_mag"]
        ax.text(b_bar.get_x() + b_bar.get_width() / 2.0, b_bar.get_height() + 0.015, f"{true_v:.4f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_ylim(0.85, max(vals) * 1.15)
    ax.set_title("(d) Perbandingan max(|pole|) Invers Cai Wenji vs KZ Saga")
    ax.set_ylabel("max(|pole|)")
    ax.legend(loc="upper left", fontsize=8)

    fig.suptitle("Eksperimen 3: Analisis Kestabilan Sistem Invers G(z) = 1/H(z) pada Cai Wenji vs KZ Saga", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig_path = FIGURES_DIR / "fig3_cai_wenji_inverse_stability.png"
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    print(f"  -> Tersimpan: {fig_path}")

    return df3, {"inv_min": inv_cw_min, "inv_nmp": inv_cw_nmp, "inv_reg": inv_cw_reg, "inv_kz_min": inv_kz_min, "reflect_idx": reflect_idx}


def run_experiment_4(
    audio: np.ndarray,
    fs: int,
    exp1_out: dict,
    exp2_cache: dict,
    exp3_out: dict,
) -> pd.DataFrame:
    """Eksperimen 4: Simulasi konvolusi/filtering pada audio musik riil (.wav) & metrik SNR/MSE."""
    print("\n[Eksperimen 4] Simulasi Konvolusi & Filtering Audio Musik Riil (48 kHz)...")
    sos_kz = exp1_out["fitted"]["KZ Saga Balanced"]["sos"]
    sos_cw = exp1_out["fitted"]["Harmonic Empire Cai Wenji"]["sos"]
    sos_autoeq_ok = exp2_cache["AutoEq Normal (SOS float64)"]["sos"]
    sos_extq = exp2_cache["Extreme-Q 30x + Gain 2.5x (SOS float64)"]["sos"]
    b_df = exp2_cache["AutoEq Normal (Direct Form 16-bit Q14)"]["b"]
    a_df = exp2_cache["AutoEq Normal (Direct Form 16-bit Q14)"]["a"]

    inv_min_sos = exp3_out["inv_min"]["sos_inverse"]
    inv_nmp_fwd = exp3_out["inv_nmp"]["sos_forward"]
    inv_nmp_sos = exp3_out["inv_nmp"]["sos_inverse"]

    y_orig = audio.copy()
    y_kz_bal = process_audio_safe(audio, sos=sos_kz, method="sosfilt")
    y_kz_conv = process_audio_safe(audio, sos=sos_kz, method="convolve", n_conv_taps=4096)
    conv_equiv_err = float(np.sqrt(np.mean((y_kz_bal - y_kz_conv) ** 2)))
    print(f"  Verifikasi ekuivalensi konvolusi y = x * h vs sosfilt (KZ Saga Balanced): RMSE = {conv_equiv_err:.3e}")

    y_kz_autoeq = process_audio_safe(y_kz_bal, sos=sos_autoeq_ok, method="sosfilt")
    y_kz_extq = process_audio_safe(audio, sos=sos_extq, method="sosfilt")
    y_kz_df_bad = process_audio_safe(audio, b=b_df, a=a_df, method="lfilter")

    y_cw_analog = process_audio_safe(audio, sos=sos_cw, method="sosfilt")
    y_cw_inv_ok = process_audio_safe(y_cw_analog, sos=inv_min_sos, method="sosfilt")
    y_cw_nmp_in = process_audio_safe(audio, sos=inv_nmp_fwd, method="sosfilt")
    y_cw_inv_bad = process_audio_safe(y_cw_nmp_in, sos=inv_nmp_sos, method="sosfilt")

    audio_scenarios = [
        ("01_original.wav", "Original Audio (Referensi)", y_orig, "Referensi"),
        ("02_kz_saga_balanced.wav", "KZ Saga Balanced (H_KZ)", y_kz_bal, "Stabil (BIBO)"),
        ("03_kz_saga_autoeq_sos_stable.wav", "KZ Saga + AutoEq SOS (Stabil)", y_kz_autoeq, "Stabil (BIBO)"),
        ("04_kz_saga_extreme_q_ringing.wav", "KZ Saga PEQ Extreme-Q 30x (Ringing)", y_kz_extq, "Stabil (Ringing)"),
        ("05_kz_saga_directform_unstable.wav", "KZ Saga Direct Form 16-bit Q14 (Tak Stabil)", y_kz_df_bad, "Tidak Stabil (|p|>1)"),
        ("06_cai_wenji_analog.wav", "Cai Wenji Analog (H_CW)", y_cw_analog, "Stabil (BIBO)"),
        ("07_cai_wenji_inverse_stable.wav", "Cai Wenji + Invers G_min (Pulih ke Original)", y_cw_inv_ok, "Stabil (BIBO)"),
        ("08_cai_wenji_inverse_nmp_unstable.wav", "Cai Wenji + Invers G_nmp (Tak Stabil)", y_cw_inv_bad, "Tidak Stabil (|p|>1)"),
    ]

    rows: list[dict] = []
    for fname, label, y_sig, status in audio_scenarios:
        save_wav_safe(AUDIO_OUT_DIR / fname, y_sig, fs=fs)
        m = compute_audio_metrics(y_orig, y_sig, fs=fs)
        rows.append({
            "file_wav": fname,
            "skenario": label,
            "status_sistem": status,
            "is_finite": m["is_finite"],
            "peak_abs": m["peak_abs"],
            "clipping_pct": m["clipping_pct"],
            "mse_vs_original": m["mse"],
            "rmse_vs_original": m["rmse"],
            "snr_db_vs_original": m["snr_db"],
            "spectral_rmse_db": m["spectral_rmse_db"],
        })
        print(
            f"  - {fname:42s}: peak={m['peak_abs']:9.3e}, SNR={m['snr_db']:7.2f} dB, "
            f"MSE={m['mse']:.3e}, SpecRMSE={m['spectral_rmse_db']:.2f} dB"
        )

    m_conv = compute_audio_metrics(y_kz_bal, y_kz_conv, fs=fs)
    rows.append({
        "file_wav": "(verifikasi_konvolusi)",
        "skenario": "Verifikasi Konvolusi x*h vs sosfilt (KZ Saga)",
        "status_sistem": "Ekuivalensi LTI",
        "is_finite": m_conv["is_finite"],
        "peak_abs": m_conv["peak_abs"],
        "clipping_pct": m_conv["clipping_pct"],
        "mse_vs_original": m_conv["mse"],
        "rmse_vs_original": m_conv["rmse"],
        "snr_db_vs_original": m_conv["snr_db"],
        "spectral_rmse_db": m_conv["spectral_rmse_db"],
    })

    df4 = pd.DataFrame(rows)
    csv_path = TABLES_DIR / "table4_audio_metrics.csv"
    df4.to_csv(csv_path, index=False)
    print(f"  -> Tersimpan: {csv_path}")

    # Plot Fig 4 (2x2)
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.2))
    n1s = int(1.0 * fs)
    t1 = np.arange(n1s) / fs

    # (a) Gelombang KZ Saga Balanced
    ax = axes[0, 0]
    y_df_seg = y_kz_df_bad[:n1s]
    fin_df = np.isfinite(y_df_seg) & (np.abs(y_df_seg) <= 10.0)
    if np.any(fin_df):
        ax.plot(t1[fin_df], np.clip(y_df_seg[fin_df], -2.5, 2.5), color="#d62728", alpha=0.55, linewidth=0.9, label="Direct Form 16-bit Q14 (Meledak)")
    if not np.all(fin_df):
        t_ovf = float(t1[np.argmax(~fin_df)])
        ax.axvspan(t_ovf, 1.0, color="#d62728", alpha=0.10, label=f"Overflow float64 (>10³⁰⁸) sejak t={t_ovf*1000:.1f} ms")
    ax.plot(t1, np.clip(y_kz_extq[:n1s], -2.5, 2.5), color="#9467bd", alpha=0.75, linewidth=0.9, label="PEQ Extreme-Q 30x (Ringing)")
    ax.plot(t1, y_orig[:n1s], color="black", alpha=0.65, linewidth=0.9, label="Audio Original")
    ax.plot(t1, y_kz_autoeq[:n1s], color="#1f77b4", alpha=0.85, linewidth=1.0, label="KZ Saga + AutoEq SOS (Stabil)")
    ax.set_ylim(-2.6, 2.6)
    ax.set_title("(a) Gelombang Audio 1 Detik — KZ Saga Balanced (Stabil vs Ringing vs Meledak)")
    ax.set_xlabel("Waktu (detik)")
    ax.set_ylabel("Amplitudo")
    ax.legend(loc="upper right", fontsize=7.6)

    # (b) Gelombang Cai Wenji
    ax = axes[0, 1]
    y_nmp_seg = y_cw_inv_bad[:n1s]
    fin_nmp = np.isfinite(y_nmp_seg) & (np.abs(y_nmp_seg) <= 10.0)
    if np.any(fin_nmp):
        ax.plot(t1[fin_nmp], np.clip(y_nmp_seg[fin_nmp], -2.5, 2.5), color="#d62728", alpha=0.50, linewidth=0.9, label="Invers G_nmp Tak Stabil (Meledak)")
    if not np.all(fin_nmp):
        t_ovf_nmp = float(t1[np.argmax(~fin_nmp)])
        ax.axvspan(t_ovf_nmp, 1.0, color="#d62728", alpha=0.10, label=f"Overflow float64 (>10³⁰⁸) sejak t={t_ovf_nmp*1000:.0f} ms")
    ax.plot(t1, y_orig[:n1s], color="black", linewidth=1.2, label="Audio Original")
    ax.plot(t1, y_cw_inv_ok[:n1s], color="#2ca02c", linestyle="--", linewidth=1.0, label="Cai Wenji + G_min (Pulih Identik!)")
    ax.set_ylim(-2.6, 2.6)
    ax.set_title("(b) Gelombang Audio 1 Detik — Cai Wenji Invers (Pulih vs Meledak)")
    ax.set_xlabel("Waktu (detik)")
    ax.set_ylabel("Amplitudo")
    ax.legend(loc="upper right", fontsize=7.6)

    # (c) Spektrum PSD Audio (Welch)
    ax = axes[1, 0]
    for lbl, sig_w, col, ls in [
        ("Audio Original", y_orig, "black", "-"),
        ("KZ Saga Balanced", y_kz_bal, "#1f77b4", "-"),
        ("Cai Wenji Analog", y_cw_analog, "#d62728", "--"),
        ("Cai Wenji + Invers G_min", y_cw_inv_ok, "#2ca02c", ":"),
        ("KZ Saga Extreme-Q 30x (Ringing)", y_kz_extq, "#9467bd", "-."),
    ]:
        fw, pw = signal.welch(sig_w, fs=fs, nperseg=4096)
        m_f = (fw >= 20.0) & (fw <= 18000.0)
        ax.plot(fw[m_f], 10.0 * np.log10(np.maximum(pw[m_f], 1e-20)), color=col, linestyle=ls, linewidth=1.4, label=lbl)
    _format_log_freq_axis(ax)
    ax.set_title("(c) Perbandingan Spektrum PSD Audio Keluaran (20 Hz–18 kHz)")
    ax.set_xlabel("Frekuensi (Hz)")
    ax.set_ylabel("PSD (dB/Hz)")
    ax.legend(loc="lower left", fontsize=7.8)

    # (d) Spectral RMSE (dB) untuk skenario stabil
    ax = axes[1, 1]
    stab_rows = [
        ("KZ Saga Bal", df4[df4["file_wav"] == "02_kz_saga_balanced.wav"].iloc[0]["spectral_rmse_db"], "#1f77b4"),
        ("KZ+AutoEq", df4[df4["file_wav"] == "03_kz_saga_autoeq_sos_stable.wav"].iloc[0]["spectral_rmse_db"], "#17becf"),
        ("KZ Ext-Q", df4[df4["file_wav"] == "04_kz_saga_extreme_q_ringing.wav"].iloc[0]["spectral_rmse_db"], "#9467bd"),
        ("Cai Wenji", df4[df4["file_wav"] == "06_cai_wenji_analog.wav"].iloc[0]["spectral_rmse_db"], "#ff7f0e"),
        ("CW+G_min", df4[df4["file_wav"] == "07_cai_wenji_inverse_stable.wav"].iloc[0]["spectral_rmse_db"], "#2ca02c"),
    ]
    x_l = [r[0] for r in stab_rows]
    y_v = [r[1] for r in stab_rows]
    c_v = [r[2] for r in stab_rows]
    bars = ax.bar(x_l, y_v, color=c_v, width=0.55)
    for b_bar, v in zip(bars, y_v):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2.0, v + 0.15, f"{v:.2f} dB", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_ylim(0, max(y_v) * 1.22)
    ax.set_title("(d) Deviasi Spektral Audio vs Original (Spectral RMSE dB)")
    ax.set_ylabel("Spectral RMSE (dB)")

    fig.suptitle("Eksperimen 4: Simulasi Konvolusi & Pemfilteran Audio Musik Riil (fs = 48 kHz)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig_path = FIGURES_DIR / "fig4_audio_simulation_comparison.png"
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    print(f"  -> Tersimpan: {fig_path}")

    return df4


def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

    download_all_data()
    audio, fs = load_sample_audio()
    audio_2s = audio[: int(2.0 * fs)]

    df1, exp1_out = run_experiment_1(fs=float(fs))
    df2, exp2_cache = run_experiment_2(audio_2s, fs=float(fs))
    df3, exp3_out = run_experiment_3(
        exp1_out["fitted"]["KZ Saga Balanced"],
        exp1_out["fitted"]["Harmonic Empire Cai Wenji"],
        audio_2s=audio_2s,
        fs=float(fs),
    )
    df4 = run_experiment_4(audio, fs=fs, exp1_out=exp1_out, exp2_cache=exp2_cache, exp3_out=exp3_out)

    print("\n=== Ringkasan Seluruh Eksperimen KZ Saga vs Cai Wenji Selesai ===")
    print(f"Tabel 1: {len(df1)} baris | Tabel 2: {len(df2)} baris | Tabel 3: {len(df3)} baris | Tabel 4: {len(df4)} baris")


if __name__ == "__main__":
    main()
