"""Sintesis narasi suara Bahasa Indonesia (Edge TTS) untuk Video Edukasi Proyek PSD.

Menghasilkan 19 klip audio narasi 48 kHz WAV + file manifest JSON berisi teks
subtitle dan metadata pembicara di `outputs/video/_tts_cache/`, mengikuti skrip
5 segmen pada `docs/03_skrip_video_edukasi_minggu3.md`.
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import soundfile as sf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / "outputs" / "video" / "_tts_cache"
MANIFEST_PATH = CACHE_DIR / "manifest.json"
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

# Profil suara untuk 3 anggota tim (Kelompok 9)
VOICES = {
    "anggota1": {"voice": "id-ID-ArdiNeural", "rate": "+10%", "pitch": "+0Hz", "label": "Ariq Yusran (Ketua)"},
    "anggota2": {"voice": "id-ID-GadisNeural", "rate": "+10%", "pitch": "+0Hz", "label": "Gilang Hidayat (DSP)"},
    "anggota3": {"voice": "id-ID-ArdiNeural", "rate": "+8%", "pitch": "-4Hz", "label": "Renaldo Agatha S. (App)"},
}

# Daftar 19 beat narasi + demo audio sesuai docs/03_skrip_video_edukasi_minggu3.md
BEATS: list[dict] = [
    # --- SEGMEN 1 ---
    {
        "id": "s1_01_intro",
        "segment": 1,
        "speaker": "anggota1",
        "tts": (
            "Halo semuanya! Kami dari Kelompok sembilan, beranggotakan Ariq Yusran, Gilang Hidayat, dan Renaldo Agatha. "
            "Pada video ini kami memaparkan proyek Pengolahan Sinyal Digital bertema "
            "Analisis Kestabilan dan Fungsi Transfer Domain Z pada Pemrosesan Suara Digital In-Ear Monitor, "
            "dengan studi perbandingan antara K Z Saga Balanced melawan Harmonic Empire Cai Wenji."
        ),
        "subtitle": (
            "Kelompok 9 — Analisis Kestabilan & Fungsi Transfer Domain-Z IEM: "
            "KZ Saga Balanced vs Harmonic Empire Cai Wenji."
        ),
        "demo_wav": None,
    },
    {
        "id": "s1_02_flow",
        "segment": 1,
        "speaker": "anggota1",
        "tts": (
            "Kenapa topik ini menarik? Saat pengguna mengatur Parametric Equalizer atau mengoreksi suara I E M lewat komputer, "
            "sebenarnya ada sistem L T I berbentuk fungsi transfer H z yang bekerja di belakang layar. "
            "Syarat mutlak sistem stabil BIBO adalah seluruh titik pole-nya harus berada di dalam lingkaran satuan, nilai mutlak p kurang dari satu."
        ),
        "subtitle": (
            "Setiap filter EQ membentuk fungsi transfer H(z). Syarat mutlak stabil BIBO: "
            "seluruh titik pole wajib berada di dalam lingkaran satuan (|p| < 1)."
        ),
        "demo_wav": None,
    },
    {
        "id": "s1_03_data",
        "segment": 1,
        "speaker": "anggota1",
        "tts": (
            "Alih-alih memakai sinyal sintetis, kami memakai data Frequency Response riil dari satu rig pengukuran yang sama "
            "di Fernanda Gunsan Squiglink, profil P E Q sepuluh band resmi K Z Saga dari AutoEq, "
            "serta klip musik riil berfrekuensi cuplik empat puluh delapan kilohertz."
        ),
        "subtitle": (
            "Data riil satu rig (fernandagunsan.squig.link), PEQ 10-band resmi KZ Saga (AutoEq), "
            "dan klip musik riil fs = 48 kHz."
        ),
        "demo_wav": None,
    },
    # --- SEGMEN 2 ---
    {
        "id": "s2_01_hz_fit",
        "segment": 2,
        "speaker": "anggota2",
        "tts": (
            "Masuk ke tahap pemodelan. Kurva respon frekuensi kedua I E M kami fitting ke dalam tujuh buah filter biquad R B J "
            "menjadi fungsi transfer rasional H z orde empat belas. Hasilnya sangat akurat: galat fitting R M S E hanya "
            "nol koma lima belas desibel untuk K Z Saga Balanced, dan nol koma empat puluh tiga desibel untuk Cai Wenji, "
            "dengan seluruh pole awal aman di dalam lingkaran satuan, maksimal di nol koma sembilan sembilan empat."
        ),
        "subtitle": (
            "Model 7-band biquad RBJ H(z) orde 14: Fit RMSE = 0,15 dB (KZ Saga) & 0,43 dB (Cai Wenji); "
            "seluruh pole awal stabil (max|p| ≤ 0,9944)."
        ),
        "demo_wav": None,
    },
    {
        "id": "s2_02_anim1_peq",
        "segment": 2,
        "speaker": "anggota2",
        "tts": (
            "Sekarang, apa yang terjadi saat K Z Saga diberi sepuluh band filter P E Q secara berantai? "
            "Coba perhatikan animasi pergerakan pole ini. Saat Q factor dinaikkan hingga tiga puluh kali "
            "pada struktur Second-Order Sections atau S O S, pole bergeser sangat mepet ke tepi lingkaran satuan di nol koma sembilan sembilan sembilan tujuh. "
            "Sistem memang masih stabil, tetapi muncul efek dengung atau ringing panjang dengan group delay puncak mencapai tujuh puluh koma tiga puluh dua milidetik!"
        ),
        "subtitle": (
            "PEQ berantai Extreme-Q 30× pada SOS: pole mendekati |z| = 1 (0,9997) → memicu ringing panjang "
            "dengan group delay puncak 70,32 ms."
        ),
        "demo_wav": None,
    },
    {
        "id": "s2_03_directform",
        "segment": 2,
        "speaker": "anggota2",
        "tts": (
            "Lebih fatal lagi ketika sepuluh filter digabung menjadi satu polinomial orde dua puluh, atau disebut Direct Form b a, "
            "lalu dikuantisasi ke enam belas bit Q empat belas seperti pada perangkat D S P murah. "
            "Kesalahan pembulatan langsung melempar pole keluar lingkaran satuan hingga satu koma empat dua enam satu. "
            "Mari dengarkan langsung bedanya pada audio empat puluh delapan kilohertz."
        ),
        "subtitle": (
            "Direct Form orde 20 (b, a) dikuantisasi 16-bit Q14 langsung pecah: max|p| = 1,4261 > 1! "
            "Dengarkan langsung perbandingannya:"
        ),
        "demo_wav": None,
    },
    {
        "id": "s2_04_demo_ori",
        "segment": 2,
        "speaker": "anggota2",
        "tts": "Ini suara musik asli.",
        "subtitle": "[DEMO AUDIO 1/3] Audio Musik Referensi Asli (48 kHz, -3 dBFS)",
        "demo_wav": {
            "file": "01_original.wav",
            "duration": 3.0,
            "start_sec": 1.0,
            "gain": 1.0,
            "label": "01_original.wav — Referensi Asli",
        },
    },
    {
        "id": "s2_05_demo_ringing",
        "segment": 2,
        "speaker": "anggota2",
        "tts": "Ini saat Extreme Q tiga puluh kali yang mendengung.",
        "subtitle": "[DEMO AUDIO 2/3] KZ Saga PEQ Extreme-Q 30× — Stabil tetapi Ringing (GD 70,32 ms)",
        "demo_wav": {
            "file": "04_kz_saga_extreme_q_ringing.wav",
            "duration": 3.0,
            "start_sec": 1.0,
            "gain": 1.0,
            "label": "04_kz_saga_extreme_q_ringing.wav — Ringing",
        },
    },
    {
        "id": "s2_06_demo_df_explode",
        "segment": 2,
        "speaker": "anggota2",
        "tts": "Dan ini saat Direct Form enam belas bit pecah dan overflow.",
        "subtitle": "[DEMO AUDIO 3/3] KZ Saga Direct Form 16-bit Q14 — Tidak Stabil (|p| = 1,4261, Overflow)",
        "demo_wav": {
            "file": "05_kz_saga_directform_unstable.wav",
            "duration": 2.0,
            "start_sec": 0.0,
            "gain": 0.20,  # -14 dB demi kenyamanan pendengaran
            "label": "05_kz_saga_directform_unstable.wav — Meledak (-14 dB aman)",
        },
    },
    # --- SEGMEN 3 ---
    {
        "id": "s3_01_inverse_theory",
        "segment": 3,
        "speaker": "anggota2",
        "tts": (
            "Mekanisme kegagalan kedua kami uji pada Harmonic Empire Cai Wenji melalui pembalikan fungsi transfer, "
            "yaitu sistem invers G z sama dengan satu per H z yang biasa dipakai untuk meratakan karakter suara I E M. "
            "Saat dibalik, seluruh zero milik H z otomatis berubah menjadi pole milik G z."
        ),
        "subtitle": (
            "Sistem Invers G(z) = 1/H(z) menukar seluruh zero milik H(z) menjadi pole milik G(z)."
        ),
        "demo_wav": None,
    },
    {
        "id": "s3_02_nmp_reg",
        "segment": 3,
        "speaker": "anggota2",
        "tts": (
            "Jika H z bersifat minimum-phase, invers G min aman stabil di nol koma sembilan sembilan satu tiga dan memulihkan kurva menjadi datar sempurna. "
            "Namun, ketika sepasang zero kompleks pada pita tujuh ribu tujuh hertz dipantulkan keluar lingkaran satuan lewat filter all-pass "
            "sehingga kurva magnitudo terlihat identik dengan selisih sepuluh pangkat minus empat belas desibel, "
            "begitu dibalik ke G non-minimum-phase, pole langsung meloncat keluar lingkaran satuan di satu koma satu satu tiga empat, membuat respon impulsnya meledak eksponensial! "
            "Dengan teknik stabilisasi pantulan pole G reg, kestabilan berhasil dipulihkan kembali dengan galat hanya nol koma tiga enam desibel."
        ),
        "subtitle": (
            "G_min stabil (0,9913; 0,00 dB) vs G_nmp pita 7007 Hz pecah (max|p| = 1,1134 > 1) vs G_reg pulih (0,36 dB)."
        ),
        "demo_wav": None,
    },
    {
        "id": "s3_03_anim2_demo_cw",
        "segment": 3,
        "speaker": "anggota2",
        "tts": (
            "Pada simulasi konvolusi y n sama dengan x n dikonvolusikan dengan h n, yang tervalidasi ekuivalen dengan sosfilt "
            "hingga galat empat koma satu sembilan kali sepuluh pangkat minus empat belas, mari dengarkan pemulihan suara Cai Wenji. "
            "Ini suara karakter Cai Wenji."
        ),
        "subtitle": "[DEMO AUDIO 1/3] Karakter Suara Harmonic Empire Cai Wenji (Stabil, H_CW)",
        "demo_wav": {
            "file": "06_cai_wenji_analog.wav",
            "duration": 2.5,
            "start_sec": 1.0,
            "gain": 1.0,
            "label": "06_cai_wenji_analog.wav — Cai Wenji",
        },
    },
    {
        "id": "s3_04_demo_gmin",
        "segment": 3,
        "speaker": "anggota2",
        "tts": "Dipulihkan stabil oleh invers G min.",
        "subtitle": "[DEMO AUDIO 2/3] Cai Wenji + Invers G_min — Pulih Identik (MSE = 3,12 × 10⁻²⁸)",
        "demo_wav": {
            "file": "07_cai_wenji_inverse_stable.wav",
            "duration": 2.5,
            "start_sec": 1.0,
            "gain": 1.0,
            "label": "07_cai_wenji_inverse_stable.wav — Pulih Sempurna",
        },
    },
    {
        "id": "s3_05_demo_gnmp",
        "segment": 3,
        "speaker": "anggota2",
        "tts": "Sebaliknya, invers non-minimum-phase G n m p langsung pecah sejak sembilan milidetik.",
        "subtitle": "[DEMO AUDIO 3/3] Cai Wenji + Invers G_nmp — Tidak Stabil (|p| = 1,1134, Overflow)",
        "demo_wav": {
            "file": "08_cai_wenji_inverse_nmp_unstable.wav",
            "duration": 2.0,
            "start_sec": 0.0,
            "gain": 0.20,
            "label": "08_cai_wenji_inverse_nmp_unstable.wav — Meledak (-14 dB aman)",
        },
    },
    # --- SEGMEN 4 ---
    {
        "id": "s4_01_github",
        "segment": 4,
        "speaker": "anggota3",
        "tts": (
            "Seluruh kode, data F R asli, audio wav, dan notebook kami susun reproducible di repositori GitHub. "
            "Siapa pun cukup meng-clone repositori, mengaktifkan virtual environment, lalu menjalankan skrip eksperimen "
            "atau membuka notebook Jupyter untuk mereproduksi semua angka serta grafik tadi."
        ),
        "subtitle": (
            "Repositori GitHub Reproducible: data/, src/, notebooks/, outputs/, dan app/streamlit_app.py."
        ),
        "demo_wav": None,
    },
    {
        "id": "s4_02_streamlit_sliders",
        "segment": 4,
        "speaker": "anggota3",
        "tts": (
            "Sebagai nilai tambah, kami mengemas proyek ini ke dalam dashboard web interaktif berbasis Streamlit. "
            "Pada Tab satu terlihat perbandingan kurva F R dan pole-zero awal kedua I E M. "
            "Di Tab dua, ketika slider Q factor dan Gain digeser ke kanan, pole terlihat perlahan merayap mendekati lingkaran satuan, "
            "dan saat diubah ke Direct Form enam belas bit Q empat belas, statusnya langsung merah Tidak Stabil."
        ),
        "subtitle": (
            "Demo Dashboard Streamlit (Tab 1–2): Geser slider Gain/Q & bandingkan SOS vs Direct Form secara live."
        ),
        "demo_wav": None,
    },
    {
        "id": "s4_03_streamlit_audio",
        "segment": 4,
        "speaker": "anggota3",
        "tts": (
            "Lalu di Tab tiga dan Tab empat, pengguna dapat menguji invers minimum-phase versus non-minimum-phase, "
            "memantau metrik M S E dan S N R secara langsung, bahkan mengunggah file wav sendiri dan memutar perbandingan suaranya."
        ),
        "subtitle": (
            "Demo Dashboard Streamlit (Tab 3–4): Uji Invers G_min vs G_nmp, cek MSE/SNR, & unggah .wav kustom."
        ),
        "demo_wav": None,
    },
    # --- SEGMEN 5 ---
    {
        "id": "s5_01_metrics",
        "segment": 5,
        "speaker": "anggota1",
        "tts": (
            "Dari hasil metrik audio secara keseluruhan, invers stabil G min memulihkan sinyal Cai Wenji ke referensi asli "
            "dengan galat nyaris nol, yakni M S E tiga koma satu dua kali sepuluh pangkat minus dua puluh delapan, "
            "sementara P E Q Extreme Q merusak spektrum hingga delapan koma delapan dua desibel "
            "dan sistem dengan nilai mutlak p lebih besar dari satu langsung mengalami overflow."
        ),
        "subtitle": (
            "Ringkasan Metrik: G_min pulih sempurna (MSE = 3,12×10⁻²⁸) • Extreme-Q 30× Spectral RMSE 8,82 dB • |p| > 1 Overflow."
        ),
        "demo_wav": None,
    },
    {
        "id": "s5_02_takeaways",
        "segment": 5,
        "speaker": "anggota1",
        "tts": (
            "Dua pelajaran rekayasa terpenting dari proyek ini adalah: pertama, implementasi filter E Q berantai "
            "wajib memakai struktur bertingkat Second-Order Sections agar aman dari galat kuantisasi Direct Form; "
            "kedua, pembalikan filter harus memakai model minimum-phase atau regularisasi agar zero di luar lingkaran satuan "
            "tidak meledak menjadi pole tak stabil. Seluruh kode tersedia di GitHub kami. Terima kasih telah menonton!"
        ),
        "subtitle": (
            "Kesimpulan: (1) Wajib pakai struktur SOS pada EQ berantai; (2) Invers wajib minimum-phase / teregularisasi. Terima kasih!"
        ),
        "demo_wav": None,
    },
]


async def _synthesize_one(beat: dict) -> dict:
    prof = VOICES[beat["speaker"]]
    mp3_path = CACHE_DIR / f"{beat['id']}.mp3"
    wav_path = CACHE_DIR / f"{beat['id']}.wav"

    if not wav_path.exists() or wav_path.stat().st_size < 1000:
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(
                    text=beat["tts"],
                    voice=prof["voice"],
                    rate=prof["rate"],
                    pitch=prof["pitch"],
                )
                await comm.save(str(mp3_path))
                subprocess.run(
                    [
                        FFMPEG_EXE,
                        "-y",
                        "-loglevel",
                        "error",
                        "-i",
                        str(mp3_path),
                        "-ar",
                        "48000",
                        "-ac",
                        "1",
                        "-c:a",
                        "pcm_s16le",
                        str(wav_path),
                    ],
                    check=True,
                )
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                if attempt < 2:
                    await asyncio.sleep(1.5 * (attempt + 1))
                else:
                    raise RuntimeError(f"Gagal sintesis {beat['id']}: {last_err}") from last_err

    info = sf.info(str(wav_path))
    return {
        **beat,
        "speaker_label": prof["label"],
        "voice": prof["voice"],
        "wav_file": str(wav_path),
        "tts_duration_sec": float(info.duration),
    }


async def _run_all() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for idx, beat in enumerate(BEATS, start=1):
        entry = await _synthesize_one(beat)
        results.append(entry)
        demo_dur = entry["demo_wav"]["duration"] if entry["demo_wav"] else 0.0
        print(
            f"[{idx:02d}/{len(BEATS)}] {beat['id']} | {entry['speaker_label']} | "
            f"VO={entry['tts_duration_sec']:.2f}s + Demo={demo_dur:.1f}s"
        )

    MANIFEST_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    total_vo = sum(r["tts_duration_sec"] for r in results)
    total_demo = sum((r["demo_wav"]["duration"] if r["demo_wav"] else 0.0) for r in results)
    print(f"\nManifest tersimpan: {MANIFEST_PATH}")
    print(f"Total VO: {total_vo:.1f}s | Total Demo WAV: {total_demo:.1f}s | Estimasi Video (+jeda/intro): {total_vo + total_demo + 12:.1f}s")


def main() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(_run_all())


if __name__ == "__main__":
    main()
