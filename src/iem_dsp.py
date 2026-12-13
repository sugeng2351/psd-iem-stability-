"""Modul inti Pengolahan Sinyal Digital (PSD) untuk pemodelan IEM, filter PEQ, dan kestabilan domain-Z.

Menyediakan:
1. Perancangan biquad Parametric EQ (PK, LSC, HSC) berbasis RBJ Audio EQ Cookbook.
2. Pembuatan cascade SOS maupun Direct Form (b, a) serta simulasi kuantisasi fixed-point.
3. Fitting kurva Frequency Response (FR) IEM terukur ke fungsi transfer rasional H(z).
4. Perancangan sistem invers G(z) = 1/H(z) pada mode minimum-phase, non-minimum-phase,
   dan regularized (penstabilan pole).
5. Analisis pole-zero, kestabilan BIBO, respon impuls h[n], group delay, simulasi
   konvolusi/pemfilteran audio, serta perhitungan metrik MSE, SNR, dan spectral RMSE.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import numpy as np
from scipy import optimize, signal
import soundfile as sf


def design_biquad_peq(
    ftype: str,
    fc: float,
    gain_db: float,
    q: float,
    fs: float = 48000.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Rancang satu section biquad IIR orde-2 berdasarkan RBJ Audio EQ Cookbook."""
    fc_safe = float(np.clip(fc, 5.0, fs * 0.495))
    q_safe = float(max(q, 0.05))
    w0 = 2.0 * np.pi * fc_safe / fs
    cos_w0 = np.cos(w0)
    sin_w0 = np.sin(w0)
    A = 10.0 ** (float(gain_db) / 40.0)
    alpha = sin_w0 / (2.0 * q_safe)
    ft = ftype.upper().strip()

    if abs(gain_db) < 1e-9:
        return np.array([1.0, 0.0, 0.0], dtype=np.float64), np.array([1.0, 0.0, 0.0], dtype=np.float64)

    if ft == "PK":
        b0 = 1.0 + alpha * A
        b1 = -2.0 * cos_w0
        b2 = 1.0 - alpha * A
        a0 = 1.0 + alpha / A
        a1 = -2.0 * cos_w0
        a2 = 1.0 - alpha / A
    elif ft == "LSC":
        two_sqrt_a_alpha = 2.0 * np.sqrt(A) * alpha
        b0 = A * ((A + 1.0) - (A - 1.0) * cos_w0 + two_sqrt_a_alpha)
        b1 = 2.0 * A * ((A - 1.0) - (A + 1.0) * cos_w0)
        b2 = A * ((A + 1.0) - (A - 1.0) * cos_w0 - two_sqrt_a_alpha)
        a0 = (A + 1.0) + (A - 1.0) * cos_w0 + two_sqrt_a_alpha
        a1 = -2.0 * ((A - 1.0) + (A + 1.0) * cos_w0)
        a2 = (A + 1.0) + (A - 1.0) * cos_w0 - two_sqrt_a_alpha
    elif ft == "HSC":
        two_sqrt_a_alpha = 2.0 * np.sqrt(A) * alpha
        b0 = A * ((A + 1.0) + (A - 1.0) * cos_w0 + two_sqrt_a_alpha)
        b1 = -2.0 * A * ((A - 1.0) + (A + 1.0) * cos_w0)
        b2 = A * ((A + 1.0) + (A - 1.0) * cos_w0 - two_sqrt_a_alpha)
        a0 = (A + 1.0) - (A - 1.0) * cos_w0 + two_sqrt_a_alpha
        a1 = 2.0 * ((A - 1.0) - (A + 1.0) * cos_w0)
        a2 = (A + 1.0) - (A - 1.0) * cos_w0 - two_sqrt_a_alpha
    else:
        raise ValueError(f"Tipe filter PEQ tidak dikenal: {ftype}")

    b = np.array([b0, b1, b2], dtype=np.float64) / a0
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return b, a


def quantize_coeffs(arr: np.ndarray, frac_bits: int) -> np.ndarray:
    """Simulasikan kuantisasi koefisien fixed-point (mis. 16-bit Q14 atau 24-bit Q22)."""
    scale = float(2 ** int(frac_bits))
    return np.round(np.asarray(arr, dtype=np.float64) * scale) / scale


def build_peq_cascade(
    filters: list[dict[str, Any]],
    fs: float = 48000.0,
    preamp_db: float = 0.0,
    gain_scale: float = 1.0,
    q_scale: float = 1.0,
    output: str = "sos",
    frac_bits: int | None = None,
) -> Any:
    """Susun daftar biquad PEQ berantai menjadi matriks SOS `(K, 6)` atau Direct Form `(b, a)`."""
    if not filters:
        sos_id = np.array([[1.0, 0.0, 0.0, 1.0, 0.0, 0.0]], dtype=np.float64)
        return sos_id if output == "sos" else (sos_id[0, :3].copy(), sos_id[0, 3:].copy())

    sections = []
    for idx, flt in enumerate(filters):
        b, a = design_biquad_peq(
            flt["type"],
            fc=float(flt["fc"]),
            gain_db=float(flt["gain_db"]) * float(gain_scale),
            q=float(flt["q"]) * float(q_scale),
            fs=fs,
        )
        if idx == 0 and abs(preamp_db) > 1e-12:
            b = b * (10.0 ** (float(preamp_db) / 20.0))
        if frac_bits is not None and output == "sos":
            b = quantize_coeffs(b, frac_bits)
            a_tail = quantize_coeffs(a[1:], frac_bits)
            a = np.array([1.0, a_tail[0], a_tail[1]], dtype=np.float64)
        sections.append(np.concatenate([b, a]))

    sos = np.asarray(sections, dtype=np.float64)
    if output == "sos":
        return sos

    if output == "ba":
        b_tot = np.array([1.0], dtype=np.float64)
        a_tot = np.array([1.0], dtype=np.float64)
        for sec in sos:
            b_tot = np.convolve(b_tot, sec[:3])
            a_tot = np.convolve(a_tot, sec[3:])
        if frac_bits is not None:
            b_tot = quantize_coeffs(b_tot, frac_bits)
            a_tot = np.concatenate([[1.0], quantize_coeffs(a_tot[1:], frac_bits)])
        return b_tot, a_tot

    raise ValueError(f"Format output tidak dikenal: {output}")


def fit_iem_biquad_model(
    freqs: np.ndarray,
    spl_norm_db: np.ndarray,
    fs: float = 48000.0,
    n_bands: int = 7,
) -> dict[str, Any]:
    """Fit kurva FR IEM terukur (dB) menjadi fungsi transfer IIR cascade biquad H(z).

    Model menggunakan 1 Low-Shelf + beberapa Peaking + 1 High-Shelf sehingga
    seluruh pole dan zero berada di dalam lingkaran satuan (stabil & minimum-phase).
    """
    freqs_arr = np.asarray(freqs, dtype=np.float64)
    spl_arr = np.asarray(spl_norm_db, dtype=np.float64)

    # Grid evaluasi logaritmik 30 Hz - 16 kHz agar bobot merata per oktaf
    f_grid = np.geomspace(30.0, 16000.0, 160)
    target_grid = np.interp(f_grid, freqs_arr, spl_arr)
    w_grid = 2.0 * np.pi * f_grid / fs

    # Pita frekuensi karakteristik IEM (sub-bass, mid-bass, lower-mid, pinna, presence, treble)
    default_fcs = [70.0, 160.0, 480.0, 1300.0, 2800.0, 5600.0, 8800.0, 13200.0]
    if n_bands == 7:
        band_types = ["LSC", "PK", "PK", "PK", "PK", "PK", "HSC"]
        fcs_init = np.array([75.0, 170.0, 520.0, 2600.0, 5400.0, 8600.0, 12800.0])
    else:
        band_types = ["LSC"] + ["PK"] * max(1, n_bands - 2) + ["HSC"]
        fcs_init = np.geomspace(70.0, 13000.0, len(band_types))
        if len(fcs_init) == len(default_fcs):
            fcs_init = np.asarray(default_fcs)

    k = len(band_types)
    gains_init = np.array([float(np.interp(fc, f_grid, target_grid)) * 0.45 for fc in fcs_init])
    qs_init = np.array([0.75 if bt in ("LSC", "HSC") else 1.4 for bt in band_types])

    # Vektor parameter: [offset_db, log_fc..., gain_db..., q...]
    x0 = np.concatenate([[0.0], np.log(fcs_init), gains_init, qs_init])

    lb_fc = np.log(np.maximum(20.0, fcs_init * 0.55))
    ub_fc = np.log(np.minimum(18000.0, fcs_init * 1.8))
    lb = np.concatenate([[-15.0], lb_fc, np.full(k, -20.0), np.full(k, 0.40)])
    ub = np.concatenate([[15.0], ub_fc, np.full(k, 20.0), np.full(k, 7.0)])

    def _unpack(theta: np.ndarray) -> tuple[float, list[dict[str, Any]]]:
        offset_db = float(theta[0])
        log_fcs = theta[1 : 1 + k]
        gains = theta[1 + k : 1 + 2 * k]
        qs = theta[1 + 2 * k : 1 + 3 * k]
        flts = []
        for idx, bt in enumerate(band_types):
            flts.append({
                "type": bt,
                "fc": float(np.exp(log_fcs[idx])),
                "gain_db": float(gains[idx]),
                "q": float(qs[idx]),
            })
        return offset_db, flts

    def _residual(theta: np.ndarray) -> np.ndarray:
        offset_db, flts = _unpack(theta)
        sos = build_peq_cascade(flts, fs=fs, preamp_db=offset_db, output="sos")
        _, h = signal.freqz_sos(sos, worN=w_grid)
        mag_db = 20.0 * np.log10(np.maximum(np.abs(h), 1e-12))
        return mag_db - target_grid

    res = optimize.least_squares(_residual, x0, bounds=(lb, ub), max_nfev=250)
    preamp_db, flts = _unpack(res.x)
    sos = build_peq_cascade(flts, fs=fs, preamp_db=preamp_db, output="sos")
    b, a = build_peq_cascade(flts, fs=fs, preamp_db=preamp_db, output="ba")

    _, h_eval = signal.freqz_sos(sos, worN=w_grid)
    mag_fit_db = 20.0 * np.log10(np.maximum(np.abs(h_eval), 1e-12))
    fit_rmse_db = float(np.sqrt(np.mean((mag_fit_db - target_grid) ** 2)))

    return {
        "sos": sos,
        "b": b,
        "a": a,
        "filters": flts,
        "preamp_db": preamp_db,
        "fit_rmse_db": fit_rmse_db,
        "freqs_eval": f_grid,
        "target_eval_db": target_grid,
        "mag_fit_db": mag_fit_db,
    }


def _reflect_biquad_zeros_outside(sec: np.ndarray, r_override: float | None = None) -> np.ndarray:
    """Ubah biquad minimum-phase menjadi non-minimum-phase dengan magnitudo frekuensi identik.

    Setiap zero z0 = r * exp(j*theta) di dalam unit circle dipindahkan ke 1 / conj(z0)
    di luar unit circle sambil menjaga |B_new(e^jw)| == |B_old(e^jw)| (all-pass reflection).
    Jika `r_override` > 1 diberikan, radius baru langsung ditetapkan (mempertahankan sudut zero)
    untuk studi parametrik kestabilan.
    """
    b = sec[:3].copy()
    a = sec[3:].copy()
    z_roots = np.roots(b)
    if len(z_roots) == 0:
        return sec.copy()

    # Refleksikan zero di dalam unit circle keluar: z' = 1 / conj(z)
    if r_override is None:
        z_new = np.array([1.0 / np.conj(z) if abs(z) > 1e-9 else z for z in z_roots], dtype=np.complex128)
        b_poly = np.real(np.poly(z_new))
        # Faktor skala agar |B_new(e^jw)| == |B_old(e^jw)|: b0_new = b0_old * prod(|z_i|)
        scale = float(b[0] * np.prod(np.abs(z_roots)))
        b_new = scale * b_poly
    else:
        angles = np.angle(z_roots)
        z_new = float(r_override) * np.exp(1j * angles)
        b_poly = np.real(np.poly(z_new))
        # Normalisasi agar gain pada f=1 kHz mendekati asli
        b_new = b_poly * (np.sum(b) / np.sum(b_poly) if abs(np.sum(b_poly)) > 1e-9 else 1.0)

    return np.concatenate([b_new, a])


def select_complex_reflect_band(
    sos_model: np.ndarray,
    filters: list[dict[str, Any]],
    min_fc: float = 1500.0,
    r_bounds: tuple[float, float] = (0.75, 0.96),
) -> int:
    """Pilih indeks biquad yang memiliki pasangan zero kompleks konjugat bersih di rentang radius aman.

    Menghindari biquad ber-zero riil sangat kecil (mis. |z| < 0.2) yang refleksinya
    melompat terlalu jauh dari unit circle, sehingga peta pole-zero invers tetap jelas.
    """
    sos_arr = np.asarray(sos_model, dtype=np.float64)
    best_idx = -1
    best_r = -1.0
    for idx, flt in enumerate(filters):
        if float(flt.get("fc", 0.0)) < min_fc:
            continue
        z = np.roots(sos_arr[idx, :3])
        if len(z) >= 2 and np.all(np.abs(np.imag(z)) > 1e-3):
            r_max = float(np.max(np.abs(z)))
            if r_bounds[0] <= r_max <= r_bounds[1] and r_max > best_r:
                best_r = r_max
                best_idx = idx
    if best_idx >= 0:
        return best_idx

    # Fallback: band dengan fc >= min_fc yang semua akarnya memiliki |z| > 0.5
    fallback_idx = 0
    best_fb = -1.0
    for idx, flt in enumerate(filters):
        if float(flt.get("fc", 0.0)) < min_fc:
            continue
        z = np.roots(sos_arr[idx, :3])
        if len(z) > 0 and float(np.min(np.abs(z))) > 0.5:
            r_max = float(np.max(np.abs(z)))
            if r_max > best_fb:
                best_fb = r_max
                fallback_idx = idx
    return fallback_idx


def build_inverse_system(
    sos_model: np.ndarray,
    mode: str = "minimum_phase",
    reflect_band_idx: int | None = None,
    r_reg_max: float = 0.96,
    nmp_r_override: float | None = None,
) -> dict[str, Any]:
    """Bangun sistem invers G(z) = 1/H(z) untuk koreksi kurva FR IEM analog.

    Args:
        sos_model: Matriks SOS model awal H(z).
        mode:
            - 'minimum_phase': Invers langsung G(z) = 1/H(z) dari model minimum-phase.
            - 'non_minimum_phase': Mencerminkan zero terkuat keluar lingkaran satuan pada H(z)
              (magnitudo FR awal identik), lalu membaliknya -> pole keluar unit circle (tak stabil).
            - 'regularized': Membalik sistem dan menstabilkan seluruh pole dengan batas radius <= r_reg_max.
    """
    sos = np.asarray(sos_model, dtype=np.float64).copy()
    m = mode.lower().strip()

    # Pilih band dengan zero terdalam / paling berpotensi bermasalah jika tidak ditentukan
    if reflect_band_idx is None:
        best_idx = 0
        best_score = -1.0
        for idx, sec in enumerate(sos):
            z = np.roots(sec[:3])
            if len(z) > 0:
                score = float(np.max(np.abs(z)))
                if score > best_score:
                    best_score = score
                    best_idx = idx
        reflect_band_idx = best_idx

    sos_forward = sos.copy()
    if m == "non_minimum_phase":
        sos_forward[reflect_band_idx] = _reflect_biquad_zeros_outside(
            sos_forward[reflect_band_idx], r_override=nmp_r_override
        )
    elif m not in ("minimum_phase", "regularized"):
        raise ValueError(f"Mode invers tidak dikenal: {mode}")

    # Invers aljabar G(z) = 1/H(z): tukar pembilang dan penyebut tiap biquad, lalu normalisasi a0 = 1
    sos_inv = np.zeros_like(sos_forward)
    for idx, sec in enumerate(sos_forward):
        b_orig = sec[:3]
        a_orig = sec[3:]
        b_inv = a_orig.copy()
        a_inv = b_orig.copy()
        a0 = a_inv[0]
        if abs(a0) < 1e-12:
            a0 = 1e-12
        sos_inv[idx, :3] = b_inv / a0
        sos_inv[idx, 3:] = a_inv / a0

    if m == "regularized":
        # Stabilkan & regularisasi pole: pantulkan pole |p|>1 ke dalam (all-pass exact),
        # lalu batasi radius maksimum <= r_reg_max sambil menjaga gain pita jauhnya.
        for idx, sec in enumerate(sos_inv):
            b_sec = sec[:3].copy()
            a_sec = sec[3:].copy()
            poles = np.roots(a_sec)
            if len(poles) == 0:
                continue

            # 1. Refleksi eksak jika ada pole di luar unit circle (|p| > 1)
            outside_mags = [abs(p) for p in poles if abs(p) > 1.0]
            if outside_mags:
                p_reflected = np.array(
                    [1.0 / np.conj(p) if abs(p) > 1.0 else p for p in poles],
                    dtype=np.complex128,
                )
                a_reflected = np.real(np.poly(p_reflected))
                scale_ap = float(np.prod(outside_mags))
                a_sec = a_reflected
                b_sec = b_sec / scale_ap  # karena pole datang dari penyebut -> bagi dengan prod(|z|)
                poles = np.roots(a_sec)

            # 2. Batasi radius maksimum pole <= r_reg_max pada band mid/high (|angle(p)| >= 0.12 rad)
            # agar filter shelf frekuensi rendah (< ~900 Hz) tidak kehilangan kestabilan bandwidth DC/bass.
            mean_ang = float(np.mean(np.abs(np.angle(poles))))
            if mean_ang >= 0.12 and np.max(np.abs(poles)) > r_reg_max:
                new_poles = []
                for p in poles:
                    mag = abs(p)
                    if mag > r_reg_max:
                        new_poles.append(r_reg_max * np.exp(1j * np.angle(p)))
                    else:
                        new_poles.append(p)
                a_new = np.real(np.poly(new_poles))
                _, h_old = signal.freqz(b_sec, a_sec, worN=[0.0])
                _, h_new = signal.freqz(b_sec, a_new, worN=[0.0])
                ratio = float(np.abs(h_old[0]) / max(np.abs(h_new[0]), 1e-12))
                sos_inv[idx, :3] = b_sec * ratio
                sos_inv[idx, 3:] = a_new
            else:
                sos_inv[idx, :3] = b_sec
                sos_inv[idx, 3:] = a_sec

        # Kalibrasi offset di 1 kHz agar H(z)*G_reg(z) tetap bernilai 0 dB di 1 kHz
        w_1k = np.array([2.0 * np.pi * 1000.0 / 48000.0])
        _, h_fwd_1k = signal.freqz_sos(sos, worN=w_1k)
        _, h_inv_1k = signal.freqz_sos(sos_inv, worN=w_1k)
        tot_1k = float(np.abs(h_fwd_1k[0] * h_inv_1k[0]))
        if tot_1k > 1e-9:
            sos_inv[0, :3] = sos_inv[0, :3] / tot_1k

    return {
        "mode": m,
        "reflect_band_idx": reflect_band_idx,
        "sos_forward": sos_forward,
        "sos_inverse": sos_inv,
    }


def classify_stability(max_pole_mag: float, tol: float = 1e-6) -> str:
    """Klasifikasikan kestabilan BIBO berdasarkan magnitudo pole terbesar."""
    if not np.isfinite(max_pole_mag):
        return "Tidak Stabil (NaN/Inf)"
    if max_pole_mag < 1.0 - tol:
        return "Stabil (BIBO)"
    if abs(max_pole_mag - 1.0) <= tol:
        return "Marginal (|p| = 1)"
    return "Tidak Stabil (|p| > 1)"


def analyze_transfer_function(
    b: np.ndarray | None = None,
    a: np.ndarray | None = None,
    sos: np.ndarray | None = None,
    fs: float = 48000.0,
    n_imp: int = 1024,
    worN: int = 4096,
) -> dict[str, Any]:
    """Analisis pole-zero, status kestabilan BIBO, respon impuls, |H(f)|, fase, & group delay."""
    impulse = np.zeros(n_imp, dtype=np.float64)
    impulse[0] = 1.0
    freqs_hz = np.geomspace(20.0, 20000.0, worN)
    w_rad = 2.0 * np.pi * freqs_hz / fs

    if sos is not None:
        sos_arr = np.asarray(sos, dtype=np.float64)
        zeros, poles, gain = signal.sos2zpk(sos_arr)
        _, h_freq = signal.freqz_sos(sos_arr, worN=w_rad)
        with np.errstate(over="ignore", invalid="ignore"):
            h_imp = signal.sosfilt(sos_arr, impulse)

        gd_samples = np.zeros_like(w_rad)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for sec in sos_arr:
                _, gd_sec = signal.group_delay((sec[:3], sec[3:]), w=w_rad)
                gd_samples += np.nan_to_num(gd_sec, nan=0.0, posinf=0.0, neginf=0.0)
    elif b is not None and a is not None:
        b_arr = np.asarray(b, dtype=np.float64)
        a_arr = np.asarray(a, dtype=np.float64)
        zeros, poles, gain = signal.tf2zpk(b_arr, a_arr)
        _, h_freq = signal.freqz(b_arr, a_arr, worN=w_rad)
        with np.errstate(over="ignore", invalid="ignore"):
            h_imp = signal.lfilter(b_arr, a_arr, impulse)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _, gd_raw = signal.group_delay((b_arr, a_arr), w=w_rad)
        gd_samples = np.nan_to_num(gd_raw, nan=0.0, posinf=0.0, neginf=0.0)
    else:
        raise ValueError("Harus menyediakan pasangan `(b, a)` atau matriks `sos`.")

    max_pole_mag = float(np.max(np.abs(poles))) if len(poles) > 0 else 0.0
    max_zero_mag = float(np.max(np.abs(zeros))) if len(zeros) > 0 else 0.0
    stability_status = classify_stability(max_pole_mag)
    is_stable = bool(np.isfinite(max_pole_mag) and max_pole_mag < 1.0 - 1e-6)
    is_minimum_phase = bool(np.isfinite(max_zero_mag) and max_zero_mag < 1.0 - 1e-6)

    is_imp_finite = bool(np.all(np.isfinite(h_imp)) and np.max(np.abs(h_imp)) < 1e12)
    l1_norm = float(np.sum(np.abs(h_imp))) if is_imp_finite else float("inf")

    mag = np.abs(h_freq)
    mag_db = 20.0 * np.log10(np.maximum(mag, 1e-12))
    phase_rad = np.unwrap(np.angle(h_freq))
    group_delay_ms = gd_samples * (1000.0 / fs)

    return {
        "zeros": zeros,
        "poles": poles,
        "gain": float(gain) if np.isfinite(gain) else float("nan"),
        "max_pole_mag": max_pole_mag,
        "max_zero_mag": max_zero_mag,
        "is_stable": is_stable,
        "is_minimum_phase": is_minimum_phase,
        "stability_status": stability_status,
        "h_imp": h_imp,
        "is_imp_finite": is_imp_finite,
        "l1_norm": l1_norm,
        "freqs_hz": freqs_hz,
        "h_freq": h_freq,
        "mag": mag,
        "mag_db": mag_db,
        "phase_rad": phase_rad,
        "group_delay_ms": group_delay_ms,
        "max_abs_gd_ms": float(np.max(np.abs(group_delay_ms))),
    }


def process_audio_safe(
    x: np.ndarray,
    b: np.ndarray | None = None,
    a: np.ndarray | None = None,
    sos: np.ndarray | None = None,
    method: str = "sosfilt",
    n_conv_taps: int = 4096,
) -> np.ndarray:
    """Proses sinyal audio 1D melalui `sosfilt`, `lfilter`, atau konvolusi langsung `x * h`."""
    x_arr = np.asarray(x, dtype=np.float64)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        if method == "sosfilt" and sos is not None:
            return signal.sosfilt(sos, x_arr)
        if method == "lfilter":
            if b is not None and a is not None:
                return signal.lfilter(b, a, x_arr)
            if sos is not None:
                b_c, a_c = signal.sos2tf(sos)
                return signal.lfilter(b_c, a_c, x_arr)
        if method == "convolve":
            imp = np.zeros(n_conv_taps, dtype=np.float64)
            imp[0] = 1.0
            if sos is not None:
                h = signal.sosfilt(sos, imp)
            elif b is not None and a is not None:
                h = signal.lfilter(b, a, imp)
            else:
                raise ValueError("Butuh `sos` atau `(b, a)` untuk konvolusi.")
            return signal.oaconvolve(x_arr, h, mode="full")[: len(x_arr)]
    raise ValueError(f"Kombinasi method='{method}' dan argumen filter tidak valid.")


def compute_audio_metrics(reference: np.ndarray, estimate: np.ndarray, fs: int = 48000) -> dict[str, Any]:
    """Hitung MSE, RMSE, SNR (dB), rasio clipping, peak absolut, dan spectral RMSE (dB)."""
    ref = np.asarray(reference, dtype=np.float64)
    est = np.asarray(estimate, dtype=np.float64)

    is_finite = bool(np.all(np.isfinite(est)))
    peak_abs = float(np.max(np.abs(est))) if is_finite else float("inf")
    exploded = (not is_finite) or (peak_abs > 100.0)

    if not is_finite:
        return {
            "is_finite": False,
            "exploded": True,
            "peak_abs": float("inf"),
            "clipping_pct": 100.0,
            "mse": float("inf"),
            "rmse": float("inf"),
            "snr_db": float("-inf"),
            "pearson_r": float("nan"),
            "spectral_rmse_db": float("inf"),
        }

    clipping_pct = float(100.0 * np.mean(np.abs(est) > 1.0))
    err = ref - est
    mse = float(np.mean(err ** 2))
    rmse = float(np.sqrt(mse))
    err_p = float(np.sum(err ** 2))
    ref_p = float(np.sum(ref ** 2))
    snr_db = float(10.0 * np.log10(ref_p / err_p)) if err_p > 1e-18 else float("inf")
    pearson_r = float(np.corrcoef(ref, est)[0, 1]) if np.std(est) > 1e-12 else float("nan")

    # Spectral RMSE pada rentang 50 Hz - 16 kHz dengan Welch PSD
    f_r, p_r = signal.welch(ref, fs=fs, nperseg=min(len(ref), 4096))
    f_e, p_e = signal.welch(est, fs=fs, nperseg=min(len(est), 4096))
    mask = (f_r >= 50.0) & (f_r <= 16000.0)
    db_r = 10.0 * np.log10(np.maximum(p_r[mask], 1e-20))
    db_e = 10.0 * np.log10(np.maximum(p_e[mask], 1e-20))
    spectral_rmse_db = float(np.sqrt(np.mean((db_e - db_r) ** 2)))

    return {
        "is_finite": True,
        "exploded": exploded,
        "peak_abs": peak_abs,
        "clipping_pct": clipping_pct,
        "mse": mse,
        "rmse": rmse,
        "snr_db": snr_db,
        "pearson_r": pearson_r,
        "spectral_rmse_db": spectral_rmse_db,
    }


def save_wav_safe(path: Path | str, y: np.ndarray, fs: int = 48000) -> dict[str, Any]:
    """Simpan sinyal ke file WAV 16-bit dengan pengaman soft-clipping jika sinyal tidak stabil."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    y_arr = np.asarray(y, dtype=np.float64)

    finite_mask = np.isfinite(y_arr)
    raw_peak = float(np.max(np.abs(y_arr[finite_mask]))) if np.any(finite_mask) else float("inf")
    clipped = (not np.all(finite_mask)) or (raw_peak > 0.99)

    y_safe = np.nan_to_num(y_arr, nan=1.0, posinf=1.0, neginf=-1.0)
    if raw_peak > 0.99 or not np.all(finite_mask):
        # Soft-limiting untuk melindungi speaker saat memutar contoh audio tak stabil
        y_safe = 0.95 * np.tanh(y_safe)
    sf.write(str(out_path), np.clip(y_safe, -0.99, 0.99), int(fs), subtype="PCM_16")
    return {"path": str(out_path), "raw_peak": raw_peak, "soft_limited": clipped}
