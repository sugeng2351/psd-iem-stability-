"""Aplikasi Web Interaktif Streamlit untuk Proyek PSD:
Perbandingan Kestabilan Pemrosesan Suara Domain-Z pada IEM KZ Saga Balanced vs Cai Wenji.
"""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy import signal
import soundfile as sf
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.download_data import load_rew_fr, load_sample_audio, parse_autoeq_peq
from src.iem_dsp import (
    analyze_transfer_function,
    build_inverse_system,
    build_peq_cascade,
    compute_audio_metrics,
    fit_iem_biquad_model,
    process_audio_safe,
    select_complex_reflect_band,
)

st.set_page_config(
    page_title="Lab PSD IEM: KZ Saga Balanced vs Cai Wenji",
    page_icon="🎧",
    layout="wide",
)


@st.cache_data(show_spinner="Memuat data FR IEM dari lokal/Squiglink...")
def cached_fr(stem: str):
    return load_rew_fr(stem)


@st.cache_data(show_spinner="Memuat parameter AutoEq KZ Saga...")
def cached_peq():
    return parse_autoeq_peq()


@st.cache_data(show_spinner="Memuat audio musik sampel 48 kHz...")
def cached_audio():
    return load_sample_audio()


@st.cache_data(show_spinner="Menghitung model fungsi transfer H(z) IEM...")
def cached_fit_model(stem: str, fs: float = 48000.0):
    fr = load_rew_fr(stem)
    return fit_iem_biquad_model(fr["freqs"], fr["spl_norm"], fs=fs, n_bands=7)


def _draw_unit_circle(ax: plt.Axes) -> None:
    theta = np.linspace(0.0, 2.0 * np.pi, 400)
    ax.plot(np.cos(theta), np.sin(theta), "k--", linewidth=1.1, label="Unit Circle |z|=1")
    ax.fill(np.cos(theta), np.sin(theta), color="#e8f5e9", alpha=0.35)
    ax.axhline(0, color="gray", linewidth=0.6)
    ax.axvline(0, color="gray", linewidth=0.6)
    ax.set_aspect("equal", adjustable="box")


def _format_log_freq(ax: plt.Axes) -> None:
    ax.set_xscale("log")
    ax.set_xlim(20, 20000)
    ax.set_xticks([20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000])
    ax.set_xticklabels(["20", "50", "100", "200", "500", "1k", "2k", "5k", "10k", "20k"])


def _audio_to_wav_bytes(y: np.ndarray, fs: int) -> tuple[bytes, float, bool]:
    arr = np.asarray(y, dtype=np.float64)
    finite_mask = np.isfinite(arr)
    raw_peak = float(np.max(np.abs(arr[finite_mask]))) if np.any(finite_mask) else float("inf")
    limited = (not np.all(finite_mask)) or (raw_peak > 0.99)
    y_safe = np.nan_to_num(arr, nan=1.0, posinf=1.0, neginf=-1.0)
    if limited:
        y_safe = 0.92 * np.tanh(y_safe)
    buf = io.BytesIO()
    sf.write(buf, np.clip(y_safe, -0.99, 0.99), int(fs), format="WAV", subtype="PCM_16")
    return buf.getvalue(), raw_peak, limited


st.title("🎧 Laboratorium PSD Domain-Z: KZ Saga Balanced vs Cai Wenji")
st.caption(
    "Data Pengukuran Riil `fernandagunsan.squig.link`, Preset `jaakkopasanen/AutoEq` (KZ Saga), & Audio Musik `48 kHz` — "
    "Eksplorasi Pergeseran Pole, Kuantisasi DSP, Invers Sistem G(z)=1/H(z), dan Simulasi Audio"
)

tab1, tab2, tab3, tab4 = st.tabs([
    "1️⃣ Perbandingan FR & Peta Pole-Zero",
    "2️⃣ Lab PEQ KZ Saga (10-Band AutoEq)",
    "3️⃣ Lab Invers Cai Wenji G(z)=1/H(z)",
    "4️⃣ Uji Lagu Sendiri (.wav) & Metrik",
])

# ==============================================================================
# TAB 1: Squiglink FR View & Pole-Zero H(z)
# ==============================================================================
with tab1:
    st.subheader("Overlay Frequency Response Riil & Model Fungsi Transfer $H(z)$")
    col_c1, col_v1 = st.columns([1, 2.7])

    with col_c1:
        presets = st.multiselect(
            "Pilih Profil Pengukuran (Fernanda Gunsan Squiglink)",
            [
                "KZ Saga Balanced",
                "KZ Saga Bass",
                "Harmonic Empire Cai Wenji",
            ],
            default=["KZ Saga Balanced", "KZ Saga Bass", "Harmonic Empire Cai Wenji"],
        )
        pz_target = st.radio(
            "Tampilkan Peta Pole-Zero Model $H(z)$:",
            ["KZ Saga Balanced", "Harmonic Empire Cai Wenji"],
        )
        mdl_pz = cached_fit_model(pz_target)
        ana_pz = analyze_transfer_function(sos=mdl_pz["sos"], fs=48000.0)
        st.metric("Fit RMSE vs Pengukuran", f"{mdl_pz['fit_rmse_db']:.2f} dB")
        st.metric("max(|pole|)", f"{ana_pz['max_pole_mag']:.4f}")
        st.metric("max(|zero|)", f"{ana_pz['max_zero_mag']:.4f}")
        if ana_pz["is_minimum_phase"] and ana_pz["is_stable"]:
            st.success("Model Stabil (BIBO) & Minimum-Phase")

    with col_v1:
        fig1, axes1 = plt.subplots(1, 2, figsize=(12.0, 4.8))
        ax = axes1[0]
        pal = {
            "KZ Saga Balanced": "#1f77b4",
            "KZ Saga Bass": "#17becf",
            "Harmonic Empire Cai Wenji": "#d62728",
        }
        for p_name in presets:
            fr = cached_fr(p_name)
            ax.plot(fr["freqs"], fr["spl_norm"], color=pal.get(p_name, "black"), linewidth=1.8, label=p_name)
        ax.plot(mdl_pz["freqs_eval"], mdl_pz["mag_fit_db"], "k--", linewidth=1.3, label=f"Fit H(z): {pz_target}")
        _format_log_freq(ax)
        ax.set_ylim(-18, 16)
        ax.set_title("Kurva Frequency Response (Norm. 0 dB @ 1 kHz)")
        ax.set_xlabel("Frekuensi (Hz)")
        ax.set_ylabel("SPL Relatif (dB)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower left", fontsize=8)

        ax = axes1[1]
        _draw_unit_circle(ax)
        ax.scatter(np.real(ana_pz["zeros"]), np.imag(ana_pz["zeros"]), s=55, facecolors="none", edgecolors="#2ca02c", linewidths=1.5, label="Zeros")
        ax.scatter(np.real(ana_pz["poles"]), np.imag(ana_pz["poles"]), marker="x", s=65, color="#1f77b4", linewidths=1.8, label="Poles")
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-1.2, 1.2)
        ax.set_title(f"Peta Pole-Zero Model H(z)\n({pz_target})")
        ax.set_xlabel("Re(z)")
        ax.set_ylabel("Im(z)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower left", fontsize=8)

        fig1.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)

# ==============================================================================
# TAB 2: Lab PEQ KZ Saga
# ==============================================================================
with tab2:
    st.subheader("Uji Kestabilan PEQ 10-Band KZ Saga (Gain, Q-Factor, Kuantisasi, Direct Form vs SOS)")
    col_c2, col_v2 = st.columns([1, 2.7])

    with col_c2:
        g_scale = st.slider("Pengali Gain PEQ (×)", 0.5, 3.5, 1.0, 0.25)
        q_scale = st.slider("Pengali Q-Factor PEQ (×)", 0.5, 35.0, 1.0, 0.5)
        struct_mode = st.radio(
            "Arsitektur Implementasi DSP",
            [
                "SOS (float64 — Presisi Penuh)",
                "SOS (24-bit Q22 Fixed-Point)",
                "SOS (16-bit Q14 Fixed-Point)",
                "Direct Form (b, a Orde 20 — float64)",
                "Direct Form (b, a Orde 20 — 16-bit Q14)",
            ],
        )

        peq = cached_peq()
        audio_full, fs = cached_audio()
        audio_clip = audio_full[: int(4.0 * fs)]

        fbits = 22 if "24-bit" in struct_mode else (14 if "16-bit" in struct_mode else None)
        rep = "ba" if "Direct Form" in struct_mode else "sos"

        if rep == "sos":
            sos_t2 = build_peq_cascade(peq["filters"], fs=float(fs), preamp_db=peq["preamp_db"], gain_scale=g_scale, q_scale=q_scale, output="sos", frac_bits=fbits)
            ana_t2 = analyze_transfer_function(sos=sos_t2, fs=float(fs), n_imp=1024)
            y_t2 = process_audio_safe(audio_clip, sos=sos_t2, method="sosfilt")
        else:
            b_t2, a_t2 = build_peq_cascade(peq["filters"], fs=float(fs), preamp_db=peq["preamp_db"], gain_scale=g_scale, q_scale=q_scale, output="ba", frac_bits=fbits)
            ana_t2 = analyze_transfer_function(b=b_t2, a=a_t2, fs=float(fs), n_imp=1024)
            y_t2 = process_audio_safe(audio_clip, b=b_t2, a=a_t2, method="lfilter")

        if ana_t2["is_stable"]:
            st.success(f"Status: **{ana_t2['stability_status']}**")
        elif "Marginal" in ana_t2["stability_status"]:
            st.warning(f"Status: **{ana_t2['stability_status']}**")
        else:
            st.error(f"Status: **{ana_t2['stability_status']}** — Pole keluar unit circle!")

        m1, m2 = st.columns(2)
        m1.metric("max(|pole|)", f"{ana_t2['max_pole_mag']:.5f}")
        m2.metric("||h||₁ (Ringing)", f"{ana_t2['l1_norm']:.2f}" if np.isfinite(ana_t2["l1_norm"]) else "∞")
        st.metric("Group Delay Puncak", f"{ana_t2['max_abs_gd_ms']:.2f} ms")

        wav_bytes_2, peak2, lim2 = _audio_to_wav_bytes(y_t2, fs)
        st.markdown("**Dengarkan Output Audio (4 detik pertama):**")
        if lim2:
            st.warning(f"Amplitudo asli meledak / clipping ({peak2:.2e}); WAV di-soft-limit agar aman di speaker.")
        st.audio(wav_bytes_2, format="audio/wav")

    with col_v2:
        fig2, axes2 = plt.subplots(2, 2, figsize=(11.5, 7.6))
        p_col = "#1f77b4" if ana_t2["is_stable"] else "#d62728"

        ax = axes2[0, 0]
        _draw_unit_circle(ax)
        ax.scatter(np.real(ana_t2["zeros"]), np.imag(ana_t2["zeros"]), s=40, facecolors="none", edgecolors="#2ca02c", label="Zeros")
        ax.scatter(np.real(ana_t2["poles"]), np.imag(ana_t2["poles"]), marker="x", s=60, color=p_col, label="Poles")
        lim = min(1.8, max(1.25, ana_t2["max_pole_mag"] * 1.15)) if np.isfinite(ana_t2["max_pole_mag"]) else 1.5
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_title("Bidang-Z & Lokasi Pole-Zero")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower left", fontsize=8)

        ax = axes2[0, 1]
        n_imp_p = 400
        t_imp = np.arange(n_imp_p) * (1000.0 / fs)
        h_p = np.clip(np.nan_to_num(ana_t2["h_imp"][:n_imp_p], nan=2.0, posinf=2.0, neginf=-2.0), -2.0, 2.0)
        ax.plot(t_imp, h_p, color=p_col, linewidth=1.3)
        ax.set_title("Respon Impuls h[n] (diklip ±2)")
        ax.set_xlabel("Waktu (ms)")
        ax.grid(True, alpha=0.3)

        ax = axes2[1, 0]
        ax.plot(ana_t2["freqs_hz"], np.clip(ana_t2["mag_db"], -35, 35), color=p_col, linewidth=1.6)
        _format_log_freq(ax)
        ax.set_ylim(-35, 35)
        ax.set_title("Respon Frekuensi |H(f)|")
        ax.set_xlabel("Frekuensi (Hz)")
        ax.set_ylabel("Magnitudo (dB)")
        ax.grid(True, alpha=0.3)

        ax = axes2[1, 1]
        n1s = int(1.0 * fs)
        t1s = np.arange(n1s) / fs
        y_p = np.clip(np.nan_to_num(y_t2[:n1s], nan=2.5, posinf=2.5, neginf=-2.5), -2.5, 2.5)
        ax.plot(t1s, audio_clip[:n1s], color="lightgray", linewidth=0.9, label="Original")
        ax.plot(t1s, y_p, color=p_col, alpha=0.85, linewidth=1.0, label="Output Filter")
        ax.set_ylim(-2.6, 2.6)
        ax.set_title("Gelombang Audio 1 Detik (diklip ±2.5)")
        ax.set_xlabel("Waktu (detik)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=8)

        fig2.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

# ==============================================================================
# TAB 3: Lab Invers Cai Wenji G(z) = 1/H(z)
# ==============================================================================
with tab3:
    st.subheader("Uji Pembalikan Fungsi Alih Cai Wenji: $G(z) = 1 / H_{\\text{CW}}(z)$")
    col_c3, col_v3 = st.columns([1, 2.7])

    with col_c3:
        inv_mode = st.radio(
            "Mode Sistem Invers G(z)",
            [
                "minimum_phase (Stabil — Semua Zero di Dalam)",
                "non_minimum_phase (Tak Stabil — Zero Dipantulkan Keluar)",
                "regularized (Penstabilan Pole ≤ r_max)",
            ],
        )
        mode_key = inv_mode.split()[0]
        r_override = None
        r_reg = 0.95
        if mode_key == "non_minimum_phase":
            use_custom_r = st.checkbox("Atur radius zero non-minimum-phase manual", value=False)
            if use_custom_r:
                r_override = st.slider("Radius Zero |z₀| (Menjadi Pole Invers)", 0.90, 1.08, 1.02, 0.005, format="%.3f")
        elif mode_key == "regularized":
            r_reg = st.slider("Batas Radius Pole Mid/High (r_max)", 0.85, 0.99, 0.95, 0.01)

        mdl_cw = cached_fit_model("Harmonic Empire Cai Wenji")
        ref_idx = select_complex_reflect_band(mdl_cw["sos"], mdl_cw["filters"])

        inv_res = build_inverse_system(
            mdl_cw["sos"],
            mode=mode_key,
            reflect_band_idx=ref_idx,
            r_reg_max=r_reg,
            nmp_r_override=r_override,
        )
        ana_inv = analyze_transfer_function(sos=inv_res["sos_inverse"], fs=48000.0, n_imp=1024)

        audio_full_3, fs_3 = cached_audio()
        audio_clip_3 = audio_full_3[: int(4.0 * fs_3)]
        y_cw_sim = process_audio_safe(audio_clip_3, sos=inv_res["sos_forward"], method="sosfilt")
        y_cw_corr = process_audio_safe(y_cw_sim, sos=inv_res["sos_inverse"], method="sosfilt")

        if ana_inv["is_stable"]:
            st.success(f"Status G(z): **{ana_inv['stability_status']}**")
        else:
            st.error(f"Status G(z): **{ana_inv['stability_status']}**")

        st.metric("max(|pole|) pada G(z)", f"{ana_inv['max_pole_mag']:.5f}")
        wav_bytes_3, peak3, lim3 = _audio_to_wav_bytes(y_cw_corr, fs_3)
        st.markdown("**Dengarkan Audio Setelah Koreksi Invers $G(z)$:**")
        if lim3:
            st.warning(f"Audio meledak hingga puncak {peak3:.2e} (di-soft-limit untuk pemutaran aman).")
        st.audio(wav_bytes_3, format="audio/wav")

    with col_v3:
        fig3, axes3 = plt.subplots(1, 3, figsize=(12.8, 4.4))
        p_col3 = "#1f77b4" if ana_inv["is_stable"] else "#d62728"

        ax = axes3[0]
        _draw_unit_circle(ax)
        ax.scatter(np.real(ana_inv["poles"]), np.imag(ana_inv["poles"]), marker="x", s=80, color=p_col3, linewidths=2.0, label="Pole G(z)")
        lim3_ax = min(1.8, max(1.25, ana_inv["max_pole_mag"] * 1.15)) if np.isfinite(ana_inv["max_pole_mag"]) else 1.5
        ax.set_xlim(-lim3_ax, lim3_ax)
        ax.set_ylim(-lim3_ax, lim3_ax)
        ax.set_title("Peta Pole Invers G(z)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower left", fontsize=8)

        ax = axes3[1]
        n_g = 300
        g_plot = np.clip(np.nan_to_num(ana_inv["h_imp"][:n_g], nan=4.0, posinf=4.0, neginf=-4.0), -4.0, 4.0)
        ax.plot(np.arange(n_g) * (1000.0 / fs_3), g_plot, color=p_col3, linewidth=1.4)
        ax.set_title("Respon Impuls Invers g[n]")
        ax.set_xlabel("Waktu (ms)")
        ax.grid(True, alpha=0.3)

        ax = axes3[2]
        n1s = int(1.0 * fs_3)
        t1s = np.arange(n1s) / fs_3
        yc_plot = np.clip(np.nan_to_num(y_cw_corr[:n1s], nan=2.5, posinf=2.5, neginf=-2.5), -2.5, 2.5)
        ax.plot(t1s, audio_clip_3[:n1s], color="black", alpha=0.55, linewidth=1.0, label="Original")
        ax.plot(t1s, yc_plot, color=p_col3, alpha=0.85, linewidth=1.0, label="Cai Wenji + G(z)")
        ax.set_ylim(-2.6, 2.6)
        ax.set_title("Gelombang Audio Hasil Koreksi")
        ax.set_xlabel("Waktu (detik)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=8)

        fig3.tight_layout()
        st.pyplot(fig3)
        plt.close(fig3)

# ==============================================================================
# TAB 4: Uji Lagu Sendiri (.wav) & Metrik
# ==============================================================================
with tab4:
    st.subheader("Simulasi Konvolusi / Pemfilteran pada File Audio Anda Sendiri")
    col_c4, col_v4 = st.columns([1, 2.7])

    with col_c4:
        uploaded = st.file_uploader("Unggah file audio (.wav / .ogg / .flac, opsional)", type=["wav", "ogg", "flac"])
        if uploaded is not None:
            raw_up, sr_up = sf.read(uploaded, dtype="float64")
            if raw_up.ndim > 1:
                raw_up = np.mean(raw_up, axis=1)
            if int(sr_up) != 48000:
                g = math.gcd(48000, int(sr_up))
                raw_up = signal.resample_poly(raw_up, 48000 // g, int(sr_up) // g)
            x_user = raw_up[: int(8.0 * 48000)]
            fs_4 = 48000
            pk = float(np.max(np.abs(x_user)))
            if pk > 0:
                x_user = x_user * (0.707 / pk)
        else:
            x_user, fs_4 = cached_audio()

        scenario_4 = st.selectbox(
            "Pilih Skenario Sistem",
            [
                "KZ Saga Balanced (H_KZ)",
                "KZ Saga + AutoEq SOS (Stabil)",
                "KZ Saga PEQ Extreme-Q 30x (Ringing)",
                "KZ Saga Direct Form Orde 20 (16-bit Tak Stabil)",
                "Cai Wenji Analog (H_CW)",
                "Cai Wenji + Invers G_min (Pulih ke Original)",
                "Cai Wenji + Invers G_nmp (Tak Stabil)",
            ],
        )

        mdl_kz_4 = cached_fit_model("KZ Saga Balanced", fs=float(fs_4))
        mdl_cw_4 = cached_fit_model("Harmonic Empire Cai Wenji", fs=float(fs_4))
        peq_4 = cached_peq()

        if scenario_4 == "KZ Saga Balanced (H_KZ)":
            y_4 = process_audio_safe(x_user, sos=mdl_kz_4["sos"], method="sosfilt")
        elif scenario_4 == "KZ Saga + AutoEq SOS (Stabil)":
            sos_eq = build_peq_cascade(peq_4["filters"], fs=float(fs_4), preamp_db=peq_4["preamp_db"], output="sos")
            y_4 = process_audio_safe(process_audio_safe(x_user, sos=mdl_kz_4["sos"], method="sosfilt"), sos=sos_eq, method="sosfilt")
        elif scenario_4 == "KZ Saga PEQ Extreme-Q 30x (Ringing)":
            sos_ext = build_peq_cascade(peq_4["filters"], fs=float(fs_4), preamp_db=peq_4["preamp_db"], gain_scale=2.5, q_scale=30.0, output="sos")
            y_4 = process_audio_safe(x_user, sos=sos_ext, method="sosfilt")
        elif scenario_4 == "KZ Saga Direct Form Orde 20 (16-bit Tak Stabil)":
            b_df, a_df = build_peq_cascade(peq_4["filters"], fs=float(fs_4), preamp_db=peq_4["preamp_db"], output="ba", frac_bits=14)
            y_4 = process_audio_safe(x_user, b=b_df, a=a_df, method="lfilter")
        elif scenario_4 == "Cai Wenji Analog (H_CW)":
            y_4 = process_audio_safe(x_user, sos=mdl_cw_4["sos"], method="sosfilt")
        elif scenario_4 == "Cai Wenji + Invers G_min (Pulih ke Original)":
            inv_m = build_inverse_system(mdl_cw_4["sos"], mode="minimum_phase")
            y_4 = process_audio_safe(process_audio_safe(x_user, sos=mdl_cw_4["sos"], method="sosfilt"), sos=inv_m["sos_inverse"], method="sosfilt")
        else:
            ref4 = select_complex_reflect_band(mdl_cw_4["sos"], mdl_cw_4["filters"])
            inv_n = build_inverse_system(mdl_cw_4["sos"], mode="non_minimum_phase", reflect_band_idx=ref4)
            y_4 = process_audio_safe(process_audio_safe(x_user, sos=inv_n["sos_forward"], method="sosfilt"), sos=inv_n["sos_inverse"], method="sosfilt")

        met4 = compute_audio_metrics(x_user, y_4, fs=fs_4)
        k1, k2 = st.columns(2)
        k1.metric("SNR vs Original", f"{met4['snr_db']:.2f} dB" if np.isfinite(met4["snr_db"]) else "-∞")
        k2.metric("Spectral RMSE", f"{met4['spectral_rmse_db']:.2f} dB" if np.isfinite(met4["spectral_rmse_db"]) else "∞")
        k3, k4 = st.columns(2)
        k3.metric("Peak Absolut", f"{met4['peak_abs']:.3e}" if np.isfinite(met4["peak_abs"]) else "∞")
        k4.metric("MSE", f"{met4['mse']:.3e}" if np.isfinite(met4["mse"]) else "∞")

        wb_in, _, _ = _audio_to_wav_bytes(x_user, fs_4)
        wb_out, pk4, lim4 = _audio_to_wav_bytes(y_4, fs_4)
        st.markdown("**Audio Original:**")
        st.audio(wb_in, format="audio/wav")
        st.markdown(f"**Audio Hasil (`{scenario_4}`):**")
        if lim4:
            st.warning(f"Sinyal hasil mengalami ledakan/clipping ({pk4:.2e}); WAV di-soft-limit untuk keamanan.")
        st.audio(wb_out, format="audio/wav")

    with col_v4:
        fig4, axes4 = plt.subplots(2, 1, figsize=(11.5, 7.0))
        n1s = min(int(1.5 * fs_4), len(x_user))
        t4 = np.arange(n1s) / fs_4
        col4 = "#d62728" if met4["exploded"] else "#1f77b4"

        ax = axes4[0]
        ax.plot(t4, x_user[:n1s], color="black", alpha=0.55, linewidth=1.0, label="Original")
        ax.plot(t4, np.clip(np.nan_to_num(y_4[:n1s], nan=2.5, posinf=2.5, neginf=-2.5), -2.5, 2.5), color=col4, alpha=0.85, linewidth=1.0, label=scenario_4)
        ax.set_ylim(-2.6, 2.6)
        ax.set_title("Perbandingan Gelombang Audio (1.5 Detik Pertama)")
        ax.set_xlabel("Waktu (detik)")
        ax.set_ylabel("Amplitudo")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=8.5)

        ax = axes4[1]
        fw_in, pw_in = signal.welch(x_user, fs=fs_4, nperseg=min(4096, len(x_user)))
        mf = (fw_in >= 20.0) & (fw_in <= 18000.0)
        ax.plot(fw_in[mf], 10.0 * np.log10(np.maximum(pw_in[mf], 1e-20)), color="black", linewidth=1.3, label="Original PSD")
        if met4["is_finite"]:
            fw_out, pw_out = signal.welch(np.clip(y_4, -1e6, 1e6), fs=fs_4, nperseg=min(4096, len(y_4)))
            ax.plot(fw_out[mf], 10.0 * np.log10(np.maximum(pw_out[mf], 1e-20)), color=col4, linewidth=1.4, label=f"Output PSD ({scenario_4})")
        _format_log_freq(ax)
        ax.set_title("Spektrum Daya PSD Welch (20 Hz – 18 kHz)")
        ax.set_xlabel("Frekuensi (Hz)")
        ax.set_ylabel("PSD (dB/Hz)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="lower left", fontsize=8.5)

        fig4.tight_layout()
        st.pyplot(fig4)
        plt.close(fig4)
