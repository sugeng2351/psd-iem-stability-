"""Generator Laporan Sementara & Log Book Progress Proyek PSD (Minggu 3).

Menghasilkan dua dokumen formal berukuran A4 (.docx):
1. docs/laporan_sementara_progress_minggu3_psd_iem.docx
2. docs/logbook_progress_proyek_psd_iem.docx

Fokus studi kasus: KZ Saga Balanced vs Harmonic Empire Cai Wenji.
Seluruh metrik bersumber langsung dari outputs/tables/table1..table4.csv
dan figur 300 DPI di outputs/figures/fig0..fig4.png.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"

FIG0_PATH = FIGURES_DIR / "fig0_diagram_alur_pengerjaan.png"
FIG1_PATH = FIGURES_DIR / "fig1_iem_fr_and_pole_zero.png"
FIG2_PATH = FIGURES_DIR / "fig2_kz_saga_peq_stability.png"
FIG3_PATH = FIGURES_DIR / "fig3_cai_wenji_inverse_stability.png"
FIG4_PATH = FIGURES_DIR / "fig4_audio_simulation_comparison.png"
DOC_PHOTO_PATH = DOCS_DIR / "dokumentasi" / "diskusi_minggu3_20261203.jpg"

LAPORAN_OUT = DOCS_DIR / "laporan_sementara_progress_minggu3_psd_iem.docx"
LOGBOOK_OUT = DOCS_DIR / "logbook_progress_proyek_psd_iem.docx"

FONT_NAME = "Calibri"

# Palet warna terpadu
HEX_NAVY = "0F172A"
HEX_SLATE_BODY = "334155"
HEX_MUTED = "64748B"
HEX_LIGHT_BG = "F8FAFC"
HEX_STRIP_BG = "F1F5F9"
HEX_BORDER = "CBD5E1"
HEX_CYAN = "0284C7"
HEX_CYAN_LIGHT = "F0F9FF"
HEX_CYAN_HERO = "38BDF8"
HEX_AMBER = "D97706"
HEX_AMBER_LIGHT = "FFFBEB"
HEX_EMERALD = "059669"
HEX_EMERALD_LIGHT = "ECFDF5"
HEX_EMERALD_DARK = "065F46"


# ==============================================================================
# Utilitas Umum python-docx
# ==============================================================================


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table, color: str = HEX_BORDER, sz: str = "4") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _set_row_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _set_row_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _add_bottom_border(paragraph, color: str = HEX_CYAN, sz: str = "10") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f"</w:pBdr>"
    )
    p_pr.append(p_bdr)


def _add_page_number_field(run) -> None:
    fld_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
    fld_sep = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    fld_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def _add_run(
    paragraph,
    text: str,
    size: float = 10.5,
    color_hex: str = HEX_SLATE_BODY,
    bold: bool = False,
    italic: bool = False,
):
    r = paragraph.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color_hex)
    r.bold = bold
    r.italic = italic
    return r


def _configure_a4_page(doc: Document, footer_label: str) -> None:
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)
    section.different_first_page_header_footer = True

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _add_run(fp, f"{footer_label}   |   Halaman ", size=8.5, color_hex=HEX_MUTED, italic=True)
    f_run = _add_run(fp, "", size=8.5, color_hex=HEX_MUTED, bold=True)
    _add_page_number_field(f_run)


def _add_banner(doc: Document, title: str, subtitle: str) -> None:
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    banner.autofit = False
    cell = banner.rows[0].cells[0]
    cell.width = Inches(6.77)
    _set_cell_shading(cell, HEX_NAVY)
    _set_cell_margins(cell, top=135, bottom=135, left=155, right=155)

    p1 = cell.paragraphs[0]
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(3)
    _add_run(p1, title, size=13.5, color_hex="FFFFFF", bold=True)

    p2 = cell.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(0)
    _add_run(p2, subtitle, size=9.8, color_hex=HEX_CYAN_HERO, bold=True)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def _add_meta_grid(doc: Document, rows: list[tuple[str, str]]) -> None:
    tbl = doc.add_table(rows=len(rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_table_borders(tbl, color=HEX_BORDER, sz="4")
    for idx, (k, v) in enumerate(rows):
        row = tbl.rows[idx]
        _set_row_cant_split(row)
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(1.75)
        c1.width = Inches(5.02)
        _set_cell_shading(c0, HEX_STRIP_BG)
        _set_cell_shading(c1, "FFFFFF")
        _set_cell_margins(c0, top=55, bottom=55, left=95, right=95)
        _set_cell_margins(c1, top=55, bottom=55, left=95, right=95)
        p0, p1 = c0.paragraphs[0], c1.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        _add_run(p0, k, size=9.3, color_hex=HEX_NAVY, bold=True)
        _add_run(p1, v, size=9.3, color_hex=HEX_SLATE_BODY)


def _add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    _add_run(p, text, size=13, color_hex=HEX_NAVY, bold=True)
    _add_bottom_border(p, color=HEX_CYAN, sz="10")


def _add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    _add_run(p, text, size=11.2, color_hex=HEX_CYAN, bold=True)


def _add_body(
    doc: Document,
    segments: Iterable[tuple[str, bool, bool]],
    space_after: float = 5.5,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
    keep_with_next: bool = False,
) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = keep_with_next
    for text, bold, italic in segments:
        _add_run(p, text, size=10.3, color_hex=HEX_SLATE_BODY, bold=bold, italic=italic)


def _add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.24)
    p.paragraph_format.first_line_indent = Inches(-0.14)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.15
    _add_run(p, "•  ", size=10.3, color_hex=HEX_CYAN, bold=True)
    if lead:
        _add_run(p, lead + " ", size=10.3, color_hex=HEX_NAVY, bold=True)
    _add_run(p, text, size=10.3, color_hex=HEX_SLATE_BODY)


def _add_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float],
    bold_col0: bool = True,
) -> None:
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _set_table_borders(table, color=HEX_BORDER, sz="4")

    hdr_row = table.rows[0]
    _set_row_cant_split(hdr_row)
    _set_row_header(hdr_row)
    for c_idx, title in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.width = Inches(col_widths_in[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, HEX_NAVY)
        _set_cell_margins(cell, top=80, bottom=80, left=95, right=95)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        _add_run(p, title, size=9.2, color_hex="FFFFFF", bold=True)

    for r_idx, row_vals in enumerate(rows):
        row = table.rows[r_idx + 1]
        _set_row_cant_split(row)
        bg = HEX_LIGHT_BG if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths_in[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=70, bottom=70, left=95, right=95)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            _add_run(
                p,
                val,
                size=9.0,
                color_hex=HEX_NAVY if (bold_col0 and c_idx == 0) else HEX_SLATE_BODY,
                bold=(bold_col0 and c_idx == 0),
            )


def _add_figure(doc: Document, image_path: Path, caption: str, width_in: float = 6.15) -> None:
    if not image_path.exists():
        raise FileNotFoundError(f"Gambar tidak ditemukan: {image_path}")
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(7)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(image_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    _add_run(p_cap, caption, size=8.8, color_hex=HEX_MUTED, italic=True)


def _add_callout(doc: Document, title: str, text: str, bg_hex: str = HEX_CYAN_LIGHT, accent_hex: str = HEX_CYAN) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    _set_table_borders(tbl, color=accent_hex, sz="6")
    _set_row_cant_split(tbl.rows[0])
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.77)
    _set_cell_shading(cell, bg_hex)
    _set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.14
    _add_run(p, title + " ", size=9.5, color_hex=HEX_NAVY, bold=True)
    _add_run(p, text, size=9.5, color_hex=HEX_SLATE_BODY)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(3)


def _save_docx_safe(doc: Document, output_path: Path) -> Path:
    """Save DOCX to output_path; fall back cleanly if locked by Microsoft Word."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    candidates = [
        output_path,
        output_path.with_name(f"{output_path.stem}_dengan_dokumentasi{output_path.suffix}"),
        output_path.with_name(f"{output_path.stem}_3anggota{output_path.suffix}"),
    ]
    for candidate in candidates[:-1]:
        try:
            doc.save(str(candidate))
            return candidate
        except PermissionError:
            continue
    doc.save(str(candidates[-1]))
    return candidates[-1]


# ==============================================================================
# Dokumen A: Laporan Sementara & Progres Mingguan (Minggu 3)
# ==============================================================================


def build_laporan_sementara(output_path: Path) -> Path:
    doc = Document()
    _configure_a4_page(doc, "Laporan Sementara Minggu 3 — Proyek PSD (KZ Saga Balanced vs Cai Wenji)")

    _add_banner(
        doc,
        "LAPORAN SEMENTARA & PROGRES MINGGUAN PROYEK PSD (MINGGU 3)",
        "Analisis Kestabilan & Fungsi Transfer Domain-Z — KZ Saga Balanced vs Harmonic Empire Cai Wenji",
    )

    _add_meta_grid(
        doc,
        [
            ("Mata Kuliah / Topik", "Pengolahan Sinyal Digital (PSD) — Analisis Kestabilan & Fungsi Transfer H(z)"),
            ("Periode Progres", "Minggu 3 (2 – 8 Desember 2026)  |  Tanggal Pembaruan: 4 Desember 2026"),
            ("Kelompok", "Kelompok 9"),
            (
                "Anggota Tim (3 Orang)",
                "1. Ariq Yusran (25031554070) — Ketua\n"
                "2. Gilang Hidayat (25031554123)\n"
                "3. Renaldo Agatha S. (25031554211)",
            ),
            ("Batas Akhir Proyek", "Sebelum 13 Desember 2026 Pukul 23.59 WIB (SIDIA, GitHub, & YouTube)"),
        ],
    )

    # --------------------------------------------------------------------------
    # BAB 1
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "BAB 1. Pendahuluan & Ringkasan Progres Mingguan")
    _add_body(
        doc,
        [
            (
                "Laporan sementara ini mendokumentasikan kemajuan pengerjaan proyek kelompok hingga ",
                False,
                False,
            ),
            ("Minggu 3 (4 Desember 2026)", True, False),
            (
                ". Proyek membandingkan kestabilan pemrosesan sinyal audio digital dalam domain-Z antara dua In-Ear Monitor "
                "(IEM) single dynamic driver: ",
                False,
                False,
            ),
            ("KZ Saga Balanced", True, False),
            (" dan ", False, False),
            ("Harmonic Empire Cai Wenji", True, False),
            (
                ". Seluruh data memakai pengukuran Frequency Response (FR) riil dari satu rig coupler identik "
                "(fernandagunsan.squig.link, REW V5.31.3), profil Parametric Equalizer (PEQ) 10-band resmi KZ Saga "
                "(jaakkopasanen/AutoEq), serta klip musik publik berfrekuensi cuplik 48.000 Hz.",
                False,
                False,
            ),
        ],
    )
    _add_body(
        doc,
        [
            (
                "Hingga hari ini (4 Desember 2026), seluruh tahapan komputasi DSP, eksperimen domain-Z, pembuatan 4 grafik "
                "300 DPI, rendering 2 animasi pergerakan pole/spektrum (MP4 & GIF), diagram alur pengerjaan, dan aplikasi web "
                "interaktif Streamlit telah rampung dan terverifikasi. Pekerjaan yang tersisa pada paruh akhir Minggu 3 "
                "(5–8 Desember 2026) berfokus pada perekaman narasi, rekam layar demo program, dan penyuntingan video edukasi.",
                False,
                False,
            )
        ],
    )

    _add_body(doc, [("Tabel 1.1 Ringkasan Status Pencapaian Proyek (Minggu 1 – Minggu 4)", True, False)], space_after=3, keep_with_next=True)
    _add_table(
        doc,
        headers=["Periode", "Target Milestone Pedoman Kelas", "Progres", "Capaian Aktual Kelompok"],
        rows=[
            [
                "Minggu 1\n(18–24 Nov 2026)",
                "Pembentukan tim, pemilihan topik, pengumpulan dataset riil, & perumusan masalah.",
                "100%\nSelesai",
                "Topik H(z) & BIBO difinalisasi (KZ Saga Balanced vs Cai Wenji); dataset FR, AutoEq PEQ, & audio 48 kHz terunduh; dokumen rumusan masalah selesai.",
            ],
            [
                "Minggu 2\n(25 Nov–1 Des 2026)",
                "Implementasi algoritma inti PSD di Python/Notebook & evaluasi metrik (MSE, SNR).",
                "100%\nSelesai",
                "Model H(z) 7-band RBJ, uji PEQ SOS vs Direct Form, uji invers G(z) = 1/H(z), konvolusi y[n] = x[n]*h[n], 8 klip .wav, & 4 tabel CSV rampung.",
            ],
            [
                "Minggu 3\n(2–8 Des 2026)",
                "Grafik waktu–frekuensi, rendering animasi sinyal, serta perekaman & editing video.",
                "85%\nBerjalan",
                "Grafik 300 DPI (fig1–fig4), diagram alur (fig0), animasi MP4/GIF (anim1–anim2), & app Streamlit selesai. Sisa 5–8 Des: rekam suara, editing video, & unggah YouTube.",
            ],
            [
                "Minggu 4\n(9–13 Des 2026)",
                "Finalisasi laporan akhir PDF (a–e), slide UAS, perapian GitHub, & unggah SIDIA.",
                "15%\nPersiapan",
                "Kerangka laporan/slide (docs/02) & README.md siap. Finalisasi PDF, slide presentasi, & verifikasi penamaan SIDIA dijadwalkan 9–13 Des 2026.",
            ],
        ],
        col_widths_in=[1.15, 1.85, 0.72, 3.05],
    )

    _add_figure(
        doc,
        FIG0_PATH,
        "Gambar 1. Diagram alur pengerjaan proyek PSD dari akuisisi data riil hingga simulasi audio dan luaran SIDIA.",
        width_in=6.20,
    )

    # --------------------------------------------------------------------------
    # BAB 2
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "BAB 2. Pembagian & Capaian Tugas Masing-Masing Anggota Kelompok")
    _add_body(
        doc,
        [
            (
                "Sesuai panduan manajemen tim mata kuliah PSD untuk kelompok beranggotakan 3 orang, tim membagi tanggung jawab ke dalam "
                "3 peran teknis yang saling melengkapi. Tabel 2.1 merinci seluruh tugas yang sudah dikerjakan beserta sisa target kerja tiap anggota.",
                False,
                False,
            )
        ],
    )

    _add_body(doc, [("Tabel 2.1 Rincian Tugas yang Sudah Dikerjakan per Anggota (Update 4 Desember 2026)", True, False)], space_after=3, keep_with_next=True)
    _add_table(
        doc,
        headers=["Anggota & Peran Teknis", "Tugas yang Sudah Dikerjakan (Minggu 1 – 4 Des)", "Sisa Tugas (5 – 13 Des 2026)", "Progres"],
        rows=[
            [
                "Anggota 1 (Ketua)\nAriq Yusran (25031554070)\nSignal & Data + Writer",
                "• Mengakuisisi data FR REW V5.31.3 KZ Saga Balanced & Cai Wenji (fernandagunsan.squig.link), PEQ 10-band AutoEq, & musik 48 kHz via src/download_data.py.\n"
                "• Menyiapkan virtual environment Python 3.13 (.venv), requirements.txt, & struktur repositori.\n"
                "• Menyusun dokumen perencanaan Minggu 1 (docs/01), kerangka luaran akhir (docs/02), README.md, serta Laporan Sementara & Log Book Minggu 3.",
                "• Menulis Laporan Akhir PDF lengkap (struktur a–e).\n"
                "• Menyusun Slide Presentasi UAS, final check GitHub, & mengunggah berkas SIDIA sebelum 13 Des 2026.",
                "85%",
            ],
            [
                "Anggota 2\nGilang Hidayat (25031554123)\nDSP Developer & Notebook",
                "• Merancang & mem-fitting model H(z) 7-band biquad RBJ (src/iem_dsp.py).\n"
                "• Menjalankan eksperimen PEQ 10-band KZ Saga (SOS vs Direct Form orde 20, 16-bit Q14/24-bit Q22) & uji invers Cai Wenji G(z)=1/H(z) vs invers KZ Saga (src/run_experiments.py).\n"
                "• Mengekspor 4 tabel CSV, 8 file audio .wav, & menyusun 12 sel narasi/kode di notebooks/analisis_kestabilan_iem_domain_z.ipynb.",
                "• Mendampingi penulisan interpretasi metrik teknis (MSE, SNR, Spectral RMSE) & review lampiran kode pada Laporan Akhir.",
                "95%",
            ],
            [
                "Anggota 3\nRenaldo Agatha S. (25031554211)\nVisualizer, Animator, & App",
                "• Menghasilkan 4 grafik 300 DPI (fig1–fig4) & diagram alur kerja (fig0_diagram_alur_pengerjaan.png).\n"
                "• Merender 2 animasi pergerakan pole & spektrum audio dalam format MP4 dan GIF (src/generate_animations.py).\n"
                "• Membangun dashboard interaktif Streamlit 4 tab dengan slider Gain/Q & pemutar audio (app/streamlit_app.py).",
                "• Merekam voice-over dan screen capture demo GitHub + Streamlit bersama tim (5–6 Des).\n"
                "• Menyunting video edukasi (~5 menit) & mengunggah ke YouTube (7–8 Des).",
                "80%",
            ],
        ],
        col_widths_in=[1.55, 2.72, 1.85, 0.65],
    )

    # --------------------------------------------------------------------------
    # BAB 3
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "BAB 3. Hasil Sementara Eksperimen & Visualisasi")
    _add_body(
        doc,
        [
            (
                "Seluruh hasil kuantitatif dan visual yang telah dihasilkan hingga Minggu 3 dirangkum pada empat subbagian berikut. "
                "Semua angka merujuk langsung pada berkas CSV keluaran ",
                False,
                False,
            ),
            ("outputs/tables/table1_iem_models.csv", False, True),
            (" hingga ", False, False),
            ("table4_audio_metrics.csv", False, True),
            (".", False, False),
        ],
    )

    # 3.1
    _add_heading_2(doc, "3.1 Karakteristik Frequency Response (FR) & Pemodelan Fungsi Transfer H(z)")
    _add_body(
        doc,
        [
            (
                "Kurva FR terukur kedua IEM (688 titik untuk KZ Saga Balanced dan 689 titik untuk Harmonic Empire Cai Wenji, "
                "dinormalisasi 0 dB pada 1 kHz) berhasil dimodelkan menggunakan 7 biquad RBJ (orde 14: 14 pole & 14 zero) via "
                "scipy.optimize.least_squares. Kedua model mencapai galat fitting di bawah 0,5 dB dan seluruh pole/zero berada "
                "di dalam lingkaran satuan (|p| < 1), menandakan sistem awal stabil BIBO dan minimum-phase.",
                False,
                False,
            )
        ],
    )
    _add_table(
        doc,
        headers=["Model IEM", "Biquad / Orde", "Fit RMSE", "max|p|", "max|z|", "Norm Σ|h[n]|", "Group Delay Maks", "Status"],
        rows=[
            ["KZ Saga Balanced", "7 / Orde 14", "0,15 dB", "0,9937", "0,9935", "5,87", "1,48 ms", "Stabil & Min-Phase"],
            ["Harmonic Empire Cai Wenji", "7 / Orde 14", "0,43 dB", "0,9944", "0,9913", "4,01", "1,34 ms", "Stabil & Min-Phase"],
        ],
        col_widths_in=[1.45, 0.85, 0.68, 0.62, 0.62, 0.78, 0.87, 0.90],
    )
    _add_figure(
        doc,
        FIG1_PATH,
        "Gambar 2. Hasil Eksperimen 1 — Kurva FR terukur, validasi fitting model 7-band H(z), dan peta pole-zero awal terhadap lingkaran satuan.",
        width_in=6.10,
    )

    # 3.2
    _add_heading_2(doc, "3.2 Uji Kestabilan PEQ Berantai 10-Band pada KZ Saga Balanced")
    _add_body(
        doc,
        [
            (
                "Profil 10-band AutoEq KZ Saga (Preamp -3,6 dB) diuji lintas variasi skala Q-factor (1×–30×), skala Gain (1×–2,5×), "
                "arsitektur filter (Second-Order Sections/SOS vs Direct Form orde 20), dan presisi kuantisasi koefisien. Hasil pada "
                "Tabel 3.2 membuktikan bahwa SOS tetap stabil bahkan pada kuantisasi 16-bit Q14 (max|p| = 0,9978), sedangkan "
                "Extreme-Q 30× menyebabkan pole sangat mendekati lingkaran satuan (0,9997) sehingga memicu ringing panjang "
                "(group delay melonjak menjadi 70,32 ms). Sebaliknya, representasi Direct Form (b, a) orde 20 gagal dan meledak "
                "ketika Q dinaikkan 3× maupun saat dikuantisasi ke 16-bit Q14.",
                False,
                False,
            )
        ],
    )
    _add_table(
        doc,
        headers=["Skenario Uji PEQ KZ Saga", "Struktur", "Presisi", "max|p|", "Norm Σ|h[n]|", "GD Maks", "Puncak Audio", "Status"],
        rows=[
            ["AutoEq Normal (Q 1×, Gain 1×)", "SOS", "float64", "0,9976", "1,57", "0,52 ms", "0,419", "Stabil (BIBO)"],
            ["Extreme-Q 30× + Gain 2,5×", "SOS", "float64", "0,9997", "9,75", "70,32 ms", "0,425", "Stabil (Ringing)"],
            ["AutoEq Normal (Kuantisasi)", "SOS", "16-bit Q14", "0,9978", "1,50", "0,81 ms", "0,422", "Stabil (BIBO)"],
            ["AutoEq Normal (Orde 20)", "Direct Form", "float64", "0,9977", "1,85", "103,44 ms", "0,450", "Stabil (Tipis)"],
            ["High-Q 3× + Gain 1× (Orde 20)", "Direct Form", "float64", "1,0220", "1406,68", "1,20 ms", "8,52 × 10¹³⁷", "Tidak Stabil (|p| > 1)"],
            ["AutoEq Normal (Kuantisasi)", "Direct Form", "16-bit Q14", "1,4261", "inf", "18,33 ms", "inf (overflow)", "Tidak Stabil (|p| > 1)"],
        ],
        col_widths_in=[1.62, 0.72, 0.70, 0.58, 0.72, 0.68, 0.80, 0.95],
    )
    _add_figure(
        doc,
        FIG2_PATH,
        "Gambar 3. Hasil Eksperimen 2 — Pergeseran pole PEQ KZ Saga pada Extreme-Q dan kegagalan polinomial Direct Form 16-bit Q14.",
        width_in=6.10,
    )

    # 3.3
    _add_heading_2(doc, "3.3 Uji Kestabilan Sistem Invers Cai Wenji G(z) = 1/H(z) vs KZ Saga")
    _add_body(
        doc,
        [
            (
                "Pembalikan fungsi transfer menukar seluruh zero H(z) menjadi pole G(z). Karena model awal Cai Wenji "
                "bersifat minimum-phase, invers G_min(z) = 1/H_CW(z) stabil dan mampu meratakan kurva (flat RMSE = 0,00 dB). "
                "Namun, ketika sepasang zero kompleks pada pita 7007 Hz dipantulkan lewat filter all-pass ke luar lingkaran satuan "
                "(H_CW_nmp, kurva magnitudo identik dengan selisih 1,63 × 10⁻¹⁴ dB), invers langsung G_nmp(z) menghasilkan pole "
                "di |p| = 1,1134 > 1 yang meledak eksponensial. Dengan refleksi stabilisasi G_reg(z), kestabilan pulih kembali "
                "pada galat flat 0,36 dB.",
                False,
                False,
            )
        ],
    )
    _add_table(
        doc,
        headers=["Sistem Invers / Model", "max|p|", "max|z|", "Norm Σ|h[n]|", "Flat Target RMSE", "Puncak Audio", "Status Kestabilan"],
        rows=[
            ["Model Awal H_CW(z) [Min-Phase]", "0,9944", "0,9913", "4,01", "4,15 dB", "0,649", "Stabil (BIBO)"],
            ["Model H_CW_nmp(z) [Non-Min-Phase]", "0,9944", "1,1134", "4,77", "4,15 dB", "0,658", "Stabil (Non-Min-Phase)"],
            ["Invers G_min Cai Wenji (1/H_CW)", "0,9913", "0,9944", "4,00", "0,00 dB", "0,594", "Stabil (BIBO)"],
            ["Invers G_nmp Cai Wenji (1/H_CW_nmp)", "1,1134", "0,9944", "inf", "0,00 dB", "inf", "Tidak Stabil (|p| > 1)"],
            ["Invers Stabilized G_reg Cai Wenji", "0,9913", "0,9944", "4,02", "0,36 dB", "0,587", "Stabil (BIBO)"],
            ["Invers G_min KZ Saga (1/H_KZ)", "0,9935", "0,9937", "6,09", "0,00 dB", "0,561", "Stabil (BIBO)"],
        ],
        col_widths_in=[1.82, 0.62, 0.62, 0.72, 0.88, 0.76, 1.35],
    )
    _add_figure(
        doc,
        FIG3_PATH,
        "Gambar 4. Hasil Eksperimen 3 — Pemetaan pole-zero dan respon impuls sistem invers Cai Wenji (G_min, G_nmp tak stabil, & G_reg) dibanding invers KZ Saga.",
        width_in=6.10,
    )

    # 3.4
    _add_heading_2(doc, "3.4 Simulasi Konvolusi Audio (.wav), Animasi, & Dashboard Streamlit")
    _add_body(
        doc,
        [
            (
                "Simulasi pada klip musik riil 48 kHz menghasilkan 8 berkas audio .wav pada direktori outputs/audio/. "
                "Konvolusi langsung y[n] = x[n] * h[n] (4096 tap) terbukti ekuivalen dengan sosfilt pada KZ Saga Balanced "
                "(RMSE = 4,19 × 10⁻¹⁴). Penerapan invers G_min pada sinyal Cai Wenji memulihkan audio hampir identik ke sinyal "
                "asli (MSE = 3,12 × 10⁻²⁸; Spectral RMSE = 0,00 dB), sedangkan skenario PEQ Extreme-Q 30× mendistorsi spektrum "
                "sebesar 8,82 dB dan dua sistem tak stabil (Direct Form 16-bit & G_nmp) mengalami overflow hingga tak terhingga.",
                False,
                False,
            )
        ],
    )
    _add_table(
        doc,
        headers=["Berkas Audio / Uji", "Skenario", "Puncak Abs", "MSE vs Ori", "SNR (dB)", "Spectral RMSE", "Status"],
        rows=[
            ["01_original.wav", "Audio Musik Referensi (48 kHz)", "0,7079", "0", "inf", "0,00 dB", "Referensi"],
            ["02_kz_saga_balanced.wav", "KZ Saga Balanced (H_KZ)", "0,8166", "0,00333", "9,44", "5,73 dB", "Stabil (BIBO)"],
            ["03_kz_saga_autoeq_sos_stable.wav", "KZ Saga + AutoEq SOS Normal", "0,5888", "0,00306", "9,80", "7,19 dB", "Stabil (BIBO)"],
            ["04_kz_saga_extreme_q_ringing.wav", "KZ Saga Extreme-Q 30×", "0,5950", "0,00516", "7,53", "8,82 dB", "Stabil (Ringing)"],
            ["05_kz_saga_directform_unstable.wav", "KZ Saga Direct Form 16-bit Q14", "inf", "inf", "-inf", "inf", "Tidak Stabil (Overflow)"],
            ["06_cai_wenji_analog.wav", "Cai Wenji Analog (H_CW)", "0,7838", "0,00300", "9,89", "4,28 dB", "Stabil (BIBO)"],
            ["07_cai_wenji_inverse_stable.wav", "Cai Wenji + Invers G_min", "0,7079", "3,12 × 10⁻²⁸", "inf", "0,00 dB", "Pulih Sempurna"],
            ["08_cai_wenji_inverse_nmp_unstable.wav", "Cai Wenji + Invers G_nmp", "inf", "inf", "-inf", "inf", "Tidak Stabil (Overflow)"],
        ],
        col_widths_in=[1.62, 1.48, 0.65, 0.72, 0.55, 0.75, 1.00],
    )
    _add_figure(
        doc,
        FIG4_PATH,
        "Gambar 5. Hasil Eksperimen 4 — Perbandingan gelombang domain waktu, spektrum PSD, dan error audio antar skenario stabil, ringing, dan tak stabil.",
        width_in=6.10,
    )
    _add_callout(
        doc,
        "Aset Visual & Demo Interaktif Minggu 3:",
        "Selain grafik statis di atas, tim telah merender dua animasi di outputs/animations/ "
        "(anim1_iem_pole_stability.mp4/.gif dan anim2_iem_spectrum_comparison.mp4/.gif) serta menyelesaikan "
        "aplikasi dashboard web 4 tab di app/streamlit_app.py (penggeser Q-factor/Gain, pembanding SOS vs Direct Form, "
        "uji invers G_min vs G_nmp, unggah berkas .wav kustom, dan pemutar audio langsung).",
        bg_hex=HEX_EMERALD_LIGHT,
        accent_hex=HEX_EMERALD,
    )

    # --------------------------------------------------------------------------
    # BAB 4
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "BAB 4. Kendala, Solusi, & Rencana Tindak Lanjut")
    _add_table(
        doc,
        headers=["Kendala / Temuan Teknis", "Dampak Sebelum Diatasi", "Solusi yang Diterapkan"],
        rows=[
            [
                "Direct Form float64 Q=1× masih bertahan tipis (0,9977) & pembalikan zero riil Cai Wenji menghasilkan lonjakan terlalu ekstrem (1/|z| = 6,76).",
                "Kontras antara stabil dan tak stabil kurang terbaca jelas pada grafik bidang-Z maupun simulasi audio.",
                "Menambahkan uji High-Q 3× Direct Form (1,0220) + kuantisasi 16-bit Q14 (1,4261) serta fungsi select_complex_reflect_band() pada pita 7007 Hz untuk simulasi G_nmp (|p| = 1,1134).",
            ],
            [
                "Dimensi gambar awal ganjil saat encoding MP4 dengan codec libx264.",
                "Gagal menyimpan animasi MP4 dari Matplotlib ke FFmpeg.",
                "Menetapkan ukuran kanvas genap (12,0 × 8,0 inci; 120 DPI) dan filter padding FFmpeg agar encoding MP4/GIF mulus.",
            ],
            [
                "Perbedaan keterangan durasi video pada dokumen tugas (Ketentuan Luaran: 5–10 menit vs Tabel Minggu 3: 3–5 menit).",
                "Berpotensi membuat durasi video tidak sesuai ekspektasi saat penilaian.",
                "Mengonfirmasikan batas pasti ke dosen dan merancang storyboard berdurasi aman ~5 menit (memuat animasi, demo kode GitHub, & demo Streamlit).",
            ],
        ],
        col_widths_in=[2.10, 1.95, 2.72],
    )

    _add_heading_2(doc, "Rencana Tindak Lanjut Menuju Pengumpulan Final (5 – 13 Desember 2026)")
    _add_bullet(
        doc,
        "Sisa Minggu 3 (5 – 8 Des 2026):",
        "Merekam suara narasi dan demonstrasi layar (menjalankan repositori + slider dashboard Streamlit + putar klip .wav), "
        "menyunting video edukasi beranimasi (~5 menit), serta mengunggah ke YouTube (Public/Unlisted).",
    )
    _add_bullet(
        doc,
        "Minggu 4 (9 – 13 Des 2026):",
        "Menyusun Laporan Akhir PDF sesuai struktur baku (a) Pendahuluan hingga (e) Referensi, memfinalisasi Slide Presentasi UAS, "
        "merapikan repositori GitHub, dan mengunggah seluruh berkas ke SIDIA sebelum 13 Desember 2026 Pukul 23.59 WIB "
        "dengan format kelompok_[No]_[Ketua]_[laporan|slide|video]_[Kelas].",
    )

    # Lampiran Dokumentasi Diskusi
    _add_heading_1(doc, "Lampiran. Dokumentasi Diskusi Kelompok")
    _add_figure(
        doc,
        DOC_PHOTO_PATH,
        "Dokumentasi diskusi langsung kelompok pada 3 Desember 2026 (Surabaya) — pembahasan visualisasi grafik domain-Z, "
        "animasi, pengujian dashboard Streamlit, dan persiapan video edukasi Minggu 3.",
        width_in=4.80,
    )

    return _save_docx_safe(doc, output_path)


# ==============================================================================
# Dokumen B: Log Book Pengerjaan Proyek (Minggu 1 – Minggu 3)
# ==============================================================================


def build_logbook(output_path: Path) -> Path:
    doc = Document()
    _configure_a4_page(doc, "Log Book Proyek PSD — KZ Saga Balanced vs Cai Wenji")

    _add_banner(
        doc,
        "LOG BOOK PENGERJAAN PROYEK PENGOLAHAN SINYAL DIGITAL (PSD)",
        "Catatan Aktivitas Harian, Pembagian Tugas Anggota, & Bukti Capaian (Minggu 1 – Minggu 3)",
    )

    _add_meta_grid(
        doc,
        [
            ("Judul Proyek", "Analisis Kestabilan Sistem LTI & Fungsi Transfer Domain-Z pada Pemrosesan Suara Digital IEM: KZ Saga Balanced vs Harmonic Empire Cai Wenji"),
            ("Periode Log Book", "18 November – 8 Desember 2026   |   Pembaruan Terakhir: 4 Desember 2026 (Minggu 3)"),
            ("Kelompok", "Kelompok 9"),
            (
                "Daftar Anggota & Peran",
                "1. Ariq Yusran (25031554070) — Signal & Data Engineer + Technical Writer (Ketua)\n"
                "2. Gilang Hidayat (25031554123) — DSP Algorithm Developer & Notebook Analyst\n"
                "3. Renaldo Agatha S. (25031554211) — Visualizer, Animator, & Dashboard Developer",
            ),
        ],
    )

    # --------------------------------------------------------------------------
    # Bagian A: Log Book Minggu Ini (Minggu 3)
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "Bagian A. Log Book Aktivitas Minggu Ini (Minggu 3: 2 – 8 Desember 2026)")
    _add_body(
        doc,
        [
            (
                "Tabel A.1 mencatat aktivitas harian kelompok selama Minggu 3 beserta anggota penanggung jawab, bukti berkas "
                "yang dihasilkan di repositori, dan status penyelesaiannya hingga tanggal 4 Desember 2026.",
                False,
                False,
            )
        ],
    )
    _add_table(
        doc,
        headers=["No", "Tanggal", "Anggota / Peran", "Uraian Aktivitas yang Dikerjakan", "Bukti Output / Berkas", "Status"],
        rows=[
            [
                "1",
                "2 Des 2026",
                "Renaldo Agatha S. (25031554211)\nVisualizer, Animator, & App",
                "Membuat dan memvalidasi visualisasi perbandingan domain waktu–frekuensi dan peta bidang-Z beresolusi 300 DPI untuk ke-4 eksperimen.",
                "outputs/figures/fig1..fig4.png (4 figur 300 DPI)",
                "Selesai",
            ],
            [
                "2",
                "2 Des 2026",
                "Gilang Hidayat (25031554123)\nDSP Developer & Notebook",
                "Melakukan verifikasi ulang kesesuaian angka antara hasil eksperimen (table1–table4.csv), 8 berkas audio .wav, dan narasi pada seluruh sel Jupyter Notebook.",
                "outputs/tables/table1..table4.csv, outputs/audio/01..08.wav",
                "Selesai",
            ],
            [
                "3",
                "3 Des 2026",
                "Renaldo Agatha S. (25031554211)\nVisualizer, Animator, & App",
                "Merender 2 animasi pergerakan pole melewati lingkaran satuan dan perbandingan spektrum audio dalam format MP4 serta GIF menggunakan matplotlib.animation + FFmpeg.",
                "src/generate_animations.py, outputs/animations/anim1 & anim2 (.mp4, .gif)",
                "Selesai",
            ],
            [
                "4",
                "3 Des 2026",
                "Ariq Yusran, Gilang Hidayat, & Renaldo Agatha S.\n(Diskusi Tim)",
                "Diskusi langsung kelompok serta pengujian aplikasi web interaktif Streamlit (4 tab analisis, kontrol slider Gain/Q, uji invers G_min vs G_nmp, unggah .wav kustom, dan pemutar audio langsung).",
                "app/streamlit_app.py (uji sintaks & backend lulus), docs/dokumentasi/diskusi_minggu3_20261203.jpg",
                "Selesai",
            ],
            [
                "5",
                "4 Des 2026",
                "Ariq Yusran (Ketua) & Renaldo Agatha S.",
                "Membuat serta merevisi diagram alur pengerjaan agar berfokus pada 2 IEM utama (KZ Saga Balanced & Cai Wenji) serta menyusun Laporan Sementara dan Log Book Minggu 3.",
                "src/generate_flowchart.py, fig0_diagram_alur_pengerjaan.png, docs/laporan_sementara & logbook",
                "Selesai",
            ],
            [
                "6",
                "5–6 Des 2026",
                "Renaldo Agatha S. + Ariq Yusran & Gilang Hidayat",
                "Merekam narasi (voice-over) penjelasan materi domain-Z dan merekam layar demonstrasi repositori GitHub serta slider dashboard Streamlit.",
                "Rekaman video mentah & audio narasi (target Minggu 3)",
                "Berjalan",
            ],
            [
                "7",
                "7–8 Des 2026",
                "Renaldo Agatha S. + Ariq Yusran (Ketua)",
                "Menyunting video edukasi beranimasi (~5 menit, menggabungkan anim1–anim2 + demo suara .wav + Streamlit), review akhir tim, dan unggah ke YouTube (Public/Unlisted).",
                "Video final .mp4 & tautan YouTube (target selesai Minggu 3)",
                "Terjadwal",
            ],
        ],
        col_widths_in=[0.32, 0.78, 1.25, 2.17, 1.55, 0.70],
    )

    # --------------------------------------------------------------------------
    # Bagian B: Rekapitulasi Minggu 1 & 2
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "Bagian B. Rekapitulasi Log Book Minggu 1 & Minggu 2 (18 Nov – 1 Des 2026)")
    _add_body(
        doc,
        [
            (
                "Sebagai kesinambungan catatan proyek, Tabel B.1 merangkum seluruh aktivitas Minggu 1 dan Minggu 2 yang menjadi "
                "landasan data dan implementasi algoritma bagi luaran Minggu 3.",
                False,
                False,
            )
        ],
    )
    _add_table(
        doc,
        headers=["Periode", "Anggota / Peran", "Ringkasan Aktivitas yang Telah Diselesaikan", "Bukti Output / Berkas", "Status"],
        rows=[
            [
                "Minggu 1\n(18–24 Nov)",
                "Ariq Yusran (25031554070)\nSignal & Data + Writer",
                "Menetapkan topik studi perbandingan KZ Saga Balanced vs Cai Wenji, mengunduh data FR REW V5.31.3, PEQ 10-band AutoEq, & musik 48 kHz, serta menyusun rumusan masalah dan README awal.",
                "src/download_data.py, data/fr/, data/peq/, data/audio/, docs/01_perumusan_masalah_minggu1.md",
                "Selesai",
            ],
            [
                "Minggu 2\n(25 Nov–1 Des)",
                "Gilang Hidayat (25031554123)\nDSP Developer & Notebook",
                "Mengimplementasikan pemodelan biquad RBJ 7-band H(z) (RMSE 0,15–0,43 dB), uji kestabilan PEQ SOS vs Direct Form, uji invers G(z)=1/H(z), konvolusi y[n]=x[n]*h[n], & menyusun 12 sel Jupyter Notebook.",
                "src/iem_dsp.py, src/run_experiments.py, outputs/tables/table1..table4.csv, notebooks/*.ipynb",
                "Selesai",
            ],
            [
                "Minggu 2\n(25 Nov–1 Des)",
                "Ariq Yusran (Ketua) & Renaldo Agatha S.",
                "Menyiapkan kerangka laporan akhir (a–e), outline slide presentasi UAS, storyboard video beranimasi, serta rancangan awal visualisasi dan antarmuka Streamlit.",
                "docs/02_kerangka_laporan_slide_video.md, README.md, app/streamlit_app.py",
                "Selesai",
            ],
        ],
        col_widths_in=[0.90, 1.30, 2.32, 1.55, 0.70],
    )

    # --------------------------------------------------------------------------
    # Bagian C: Rekapitulasi Per Anggota & Lembar Pengesahan
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "Bagian C. Rekapitulasi Capaian per Anggota & Pengesahan Mingguan")
    _add_table(
        doc,
        headers=["Peran & Nama Anggota", "Ringkasan Kontribusi Terverifikasi (s.d. 4 Des 2026)", "Target Lanjutan", "Capaian"],
        rows=[
            [
                "Anggota 1 (Ketua)\nAriq Yusran (25031554070)\nSignal & Data + Writer",
                "Akuisisi data riil satu rig (Squiglink, AutoEq, audio 48 kHz), setup .venv & requirements.txt, docs/01, docs/02, README.md, Laporan Sementara & Log Book.",
                "Finalisasi Laporan Akhir PDF (a–e), Slide UAS, final check GitHub, & unggah SIDIA (Minggu 4).",
                "85%",
            ],
            [
                "Anggota 2\nGilang Hidayat (25031554123)\nDSP Developer & Notebook",
                "Implementasi seluruh model H(z), uji kestabilan SOS vs Direct Form & invers G(z)=1/H(z), simulasi konvolusi, ekspor CSV & .wav, & 12 sel Jupyter Notebook.",
                "Review lampiran kode & interpretasi metrik pada Laporan Akhir.",
                "95%",
            ],
            [
                "Anggota 3\nRenaldo Agatha S. (25031554211)\nVisualizer, Animator, & App",
                "Pembuatan 4 figur 300 DPI, diagram alur fig0, rendering anim1 & anim2 (MP4/GIF), serta pembangunan dashboard Streamlit 4 tab.",
                "Rekam suara, screen capture demo, editing video (~5 mnt), & unggah YouTube.",
                "80%",
            ],
        ],
        col_widths_in=[1.60, 2.70, 1.82, 0.65],
    )

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(8)
    p_sp.paragraph_format.space_after = Pt(3)
    p_sp.paragraph_format.keep_with_next = True
    _add_run(p_sp, "Lembar Pemantauan & Pengesahan Progres Minggu 3", size=10.5, color_hex=HEX_NAVY, bold=True)

    _add_table(
        doc,
        headers=["Pihak Pemeriksa", "Tanggal", "Catatan Evaluasi / Masukan", "Tanda Tangan / Paraf"],
        rows=[
            [
                "Ketua Kelompok 9\nAriq Yusran (25031554070)",
                "4 Des 2026",
                "Seluruh simulasi, grafik, animasi, & Streamlit sudah berjalan; fokus Minggu 3 tersisa pada produksi video beranimasi.",
                "\n\n( _______________________ )",
            ],
            [
                "Dosen Pengampu / Asisten PSD\n[Isi Nama Dosen]",
                "__ Des 2026",
                "Catatan / persetujuan progres Minggu 3 & konfirmasi durasi video (3–5 menit vs 5–10 menit):\n",
                "\n\n( _______________________ )",
            ],
        ],
        col_widths_in=[1.65, 0.85, 2.72, 1.55],
    )

    # --------------------------------------------------------------------------
    # Bagian D: Lampiran Dokumentasi Diskusi Kelompok
    # --------------------------------------------------------------------------
    _add_heading_1(doc, "Bagian D. Lampiran Dokumentasi Diskusi Kelompok")
    _add_body(
        doc,
        [
            (
                "Berikut adalah bukti dokumentasi kegiatan diskusi langsung kelompok dalam pengerjaan proyek PSD pada Minggu 3.",
                False,
                False,
            )
        ],
    )

    if not DOC_PHOTO_PATH.exists():
        raise FileNotFoundError(f"Foto dokumentasi tidak ditemukan: {DOC_PHOTO_PATH}")

    doc_frame = doc.add_table(rows=2, cols=1)
    doc_frame.alignment = WD_TABLE_ALIGNMENT.CENTER
    doc_frame.autofit = False
    _set_table_borders(doc_frame, color=HEX_BORDER, sz="6")

    row_info = doc_frame.rows[0]
    _set_row_cant_split(row_info)
    c_info = row_info.cells[0]
    c_info.width = Inches(6.77)
    _set_cell_shading(c_info, HEX_LIGHT_BG)
    _set_cell_margins(c_info, top=75, bottom=75, left=110, right=110)
    p_info = c_info.paragraphs[0]
    p_info.paragraph_format.space_after = Pt(0)
    p_info.paragraph_format.line_spacing = 1.15
    _add_run(p_info, "Dokumentasi Diskusi Minggu 3  •  ", size=9.8, color_hex=HEX_NAVY, bold=True)
    _add_run(p_info, "Tanggal: 3 Desember 2026  |  Lokasi: Surabaya\n", size=9.5, color_hex=HEX_CYAN, bold=True)
    _add_run(
        p_info,
        "Agenda: Pembahasan visualisasi grafik domain-Z, animasi pergerakan pole, pengujian dashboard interaktif Streamlit, "
        "serta persiapan perekaman video edukasi Minggu 3.",
        size=9.3,
        color_hex=HEX_SLATE_BODY,
    )

    row_pic = doc_frame.rows[1]
    _set_row_cant_split(row_pic)
    c_pic = row_pic.cells[0]
    c_pic.width = Inches(6.77)
    _set_cell_shading(c_pic, "FFFFFF")
    _set_cell_margins(c_pic, top=110, bottom=110, left=110, right=110)
    p_pic = c_pic.paragraphs[0]
    p_pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_pic.paragraph_format.space_before = Pt(0)
    p_pic.paragraph_format.space_after = Pt(0)
    p_pic.add_run().add_picture(str(DOC_PHOTO_PATH), width=Inches(4.80))

    return _save_docx_safe(doc, output_path)


def main() -> None:
    saved_laporan = build_laporan_sementara(LAPORAN_OUT)
    saved_logbook = build_logbook(LOGBOOK_OUT)
    print(f"Laporan Sementara : {saved_laporan} ({saved_laporan.stat().st_size} bytes)")
    print(f"Log Book          : {saved_logbook} ({saved_logbook.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
