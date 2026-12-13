# Analisis Kestabilan Pemrosesan Suara Digital Domain-$Z$ pada Dua IEM: KZ Saga Balanced vs Harmonic Empire Cai Wenji

Proyek **Pengolahan Sinyal Digital (PSD)** yang memodelkan, menguji, dan membandingkan kestabilan pemrosesan suara digital di bidang-$Z$ pada dua *In-Ear Monitor* (IEM) *single dynamic driver* menggunakan data pengukuran asli dari **satu rig coupler yang sama** (`fernandagunsan.squig.link`), parameter equalizer resmi (`jaakkopasanen/AutoEq`), dan sampel audio musik riil $48\text{ kHz}$ (`librosa/data`):
- **KZ Saga (Balanced Version):** dimodelkan fungsi transfer $H_{\text{KZ}}(z)$ dan diuji kestabilan *Parametric Equalizer* (PEQ) 10-band berantai lintas skala *Gain/Q-factor*, kuantisasi *fixed-point* (`16-bit Q14` vs `24-bit Q22`), serta arsitektur **Direct Form (`b, a`)** vs **Second-Order Sections (`sos`)**.
- **Harmonic Empire (Tangzu) Cai Wenji:** dimodelkan fungsi transfer $H_{\text{CW}}(z)$ dan diuji pembalikan fungsi suaranya melalui sistem invers $G(z) = 1/H(z)$ (*minimum-phase* vs *non-minimum-phase* vs *regularized*), serta dibandingkan margin kestabilan inversnya terhadap KZ Saga Balanced.

---

## Ringkasan Temuan Eksperimen (Data Riil)

1. **Pemodelan FR Riil `fernandagunsan.squig.link` ke $H(z)$ (7-Band Biquad):**
   - **KZ Saga Balanced:** $\text{Fit RMSE} = 0{,}15\text{ dB}$, $\max|p| = 0{,}9937$, $\max|z| = 0{,}9935$ (*Stabil BIBO* & *minimum-phase*).
   - **KZ Saga Bass (Pembanding):** $\text{Fit RMSE} = 0{,}31\text{ dB}$, $\max|p| = 0{,}9940$.
   - **Harmonic Empire Cai Wenji:** $\text{Fit RMSE} = 0{,}43\text{ dB}$, $\max|p| = 0{,}9944$, $\max|z| = 0{,}9913$.

2. **Uji Kestabilan PEQ 10-Band KZ Saga (`jaakkopasanen/AutoEq`):**
   - Pada arsitektur **Second-Order Sections (`sos`)**, filter tetap stabil bahkan saat *Q-factor* dinaikkan $30\times$ ($\max|p| = 0{,}99970$), namun memicu *ringing* panjang ($\sum|h[n]|$ naik dari $1{,}57$ menjadi $9{,}75$, *group delay* naik dari $0{,}52\text{ ms}$ ke $70{,}32\text{ ms}$, dan deviasi spektral audio mencapai $8{,}82\text{ dB}$).
   - Sebaliknya, pada struktur **Direct Form (`b, a` orde 20)**, koefisien *float64* pada Q normal masih bertahan tipis ($\max|p| = 0{,}99773$), tetapi langsung pecah saat *Q-factor* dinaikkan $3\times$ ($\max|p| = 1{,}02198$, $\text{peak} = 8{,}52 \times 10^{137}$) atau saat dikuantisasi ke `16-bit Q14` ($\max|p| = 1{,}42613$, $\text{peak} = \infty$ sejak $t \approx 0{,}6\text{ ms}$).
   - Pada kuantisasi *fixed-point* `16-bit Q14` yang sama, arsitektur `SOS` tetap kokoh stabil ($\max|p| = 0{,}99783$ untuk AutoEq normal dan $0{,}99939$ untuk High-Q $15\times$).

3. **Uji Pembalikan Fungsi Alih $G(z) = 1/H(z)$ (Cai Wenji vs KZ Saga Balanced):**
   - **Invers Minimum-Phase $G_{\min}(z)$:** stabil baik untuk Cai Wenji ($\max|p| = 0{,}99132$) maupun KZ Saga Balanced ($\max|p| = 0{,}99351$), dan memulihkan audio Cai Wenji kembali identik ke sinyal asli ($\text{MSE} = 3{,}12 \times 10^{-28}$, $\text{Spectral RMSE} = 0{,}00\text{ dB}$).
   - **Invers Non-Minimum-Phase $G_{\text{nmp}}(z)$:** dengan model akustik bermagnitudo identik ($\max|\Delta|H|| = 1{,}63 \times 10^{-14}\text{ dB}$) namun memiliki sepasang *zero* kompleks di luar lingkaran satuan pada pita $7007\text{ Hz}$ ($|z| = 1{,}11336$), pembalikan $1/H(z)$ menghasilkan **pole di luar lingkaran ($\max|p| = 1{,}11336 > 1$)** sehingga keluaran audio meledak hingga *overflow float64* sejak $t \approx 9\text{ ms}$.
   - **Invers Stabilized $G_{\text{reg}}(z)$:** memantulkan *pole* tak stabil ke dalam lingkaran ($1/\bar{p} = 0{,}89818$) dan menjaga struktur `SOS`, memulihkan kestabilan ($\max|p| = 0{,}99132$) dengan kesalahan kurva datar hanya $0{,}36\text{ dB}$.

4. **Verifikasi Ekuivalensi Konvolusi LTI:**
   - Simulasi konvolusi langsung $y[n] = x[n] * h[n]$ (`4096` taps) vs `sosfilt` pada KZ Saga Balanced pada audio $48\text{ kHz}$ menghasilkan selisih numerik $\text{RMSE} = 4{,}189 \times 10^{-14}$.

---

## Struktur Repositori

```text
psd-iem-stability/
├── app/
│   └── streamlit_app.py                         # Dashboard interaktif 4 tab + st.audio & upload .wav
├── data/
│   ├── audio/                                   # Audio musik riil (48 kHz mono 8 s)
│   ├── fr/                                      # Pengukuran REW L/R dari fernandagunsan.squig.link
│   └── peq/                                     # Preset resmi AutoEq KZ Saga
├── docs/
│   ├── 01_perumusan_masalah_minggu1.md          # Dokumen target Minggu 1 & pembagian peran
│   └── 02_kerangka_laporan_slide_video.md       # Kerangka laporan (a-e), slide, storyboard, & SIDIA
├── notebooks/
│   └── analisis_kestabilan_iem_domain_z.ipynb   # Notebook analisis & pemutar audio interaktif
├── outputs/
│   ├── animations/                              # anim1_iem_pole_stability & anim2_iem_spectrum_comparison (.gif/.mp4)
│   ├── audio/                                   # 8 file .wav hasil simulasi (stabil, ringing, & meledak aman)
│   ├── figures/                                 # Grafik evaluasi 300 DPI (fig1 - fig4)
│   └── tables/                                  # Tabel metrik kuantitatif CSV (table1 - table4)
├── src/
│   ├── __init__.py
│   ├── download_data.py                         # Pengunduh & pemuat idempoten Squiglink, AutoEq, & audio
│   ├── iem_dsp.py                               # Biquad RBJ, fitting H(z), invers G(z), metrik audio
│   ├── generate_animations.py                   # Pembuat animasi matplotlib.animation (GIF & MP4)
│   └── run_experiments.py                       # Runner 4 eksperimen & generator tabel/grafik/WAV
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Panduan Instalasi & Reproduksibilitas

```powershell
# 1. Buat & aktifkan virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instal dependensi
pip install -r requirements.txt

# 3. Unduh data FR IEM, AutoEq PEQ KZ Saga, dan sampel audio musik riil
python src/download_data.py

# 4. Jalankan 4 eksperimen (menghasilkan CSV, grafik PNG, dan 8 file WAV)
python src/run_experiments.py

# 5. Render animasi GIF & MP4
python src/generate_animations.py

# 6. Jalankan aplikasi web interaktif Streamlit (bisa dengar audio langsung!)
streamlit run app/streamlit_app.py
```

Untuk membuka notebook Jupyter:
```powershell
jupyter notebook notebooks/analisis_kestabilan_iem_domain_z.ipynb
```

---

## Referensi Data & Pustaka
- **Fernanda Gunsan Squiglink (`fernandagunsan.squig.link`):** Data pengukuran *Frequency Response* REW V5.31.3 untuk *KZ Saga Balanced*, *KZ Saga Bass*, dan *Harmonic Empire Cai Wenji*.
- **AutoEq (`jaakkopasanen/AutoEq`):** Parameter equalizer `KZ Saga ParametricEQ.txt` (10 biquad filter berbasis pengukuran *Regan Cipher*).
- **Audio Sampel Publik (`librosa/data`):** Klip musik riil `147793__setuniman__sweet-waltz-0i-22mi.hq.ogg` di-*resample* ke `48 kHz` (`sample_music_48k.wav`).
- **Standar Biquad Digital:** Robert Bristow-Johnson, *Cookbook formulae for audio equalizer biquad filter coefficients*.
