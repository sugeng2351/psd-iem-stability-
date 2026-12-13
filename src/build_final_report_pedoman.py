"""Generator Laporan Akhir UAS PSD sesuai Pedoman Tugas Proyek UAS (Format 5 Bab + Implementasi Program & Listing Code).

Struktur mengikuti persis ketentuan Pedoman UAS PSD:
  - Halaman Cover (UNESA S1 Sains Data, Kelompok 9)
  - Abstrak
  - 1. Pendahuluan (Latar Belakang, Rumusan Masalah, Tujuan, Pembagian Peran Tim)
  - 2. Metode (Data Riil, Landasan Matematis Domain-Z, Rancangan 4 Eksperimen, Diagram Alir)
  - 3. Implementasi Program & Listing Code (Alur Program, Reproducibility GitHub, Listing 1-4 dari src/iem_dsp.py)
  - 4. Hasil dan Diskusi (Eksperimen 1-4 dengan Tabel 3-6 & Gambar 2-5, Diskusi & Keterbatasan)
  - 5. Kesimpulan (serta Tautan Luaran GitHub & Video Edukasi)
  - 6. Referensi ([1]-[7])

Menghasilkan:
  - docs/laporan_akhir_psd_pedoman_kelompok_09_Ariq.docx
  - (dikonversi ke PDF via Microsoft Word COM)
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"
TAB_DIR = PROJECT_ROOT / "outputs" / "tables"
DOC_DIR = PROJECT_ROOT / "docs"
DSP_PY = PROJECT_ROOT / "src" / "iem_dsp.py"

OUT_DOCX = DOC_DIR / "laporan_akhir_psd_pedoman_kelompok_09_Ariq.docx"

FONT_NAME = "Times New Roman"
CODE_FONT = "Consolas"
COL_NAVY = RGBColor(15, 41, 66)      # #0F2942
COL_ACCENT = RGBColor(22, 104, 227)  # #1668E3
COL_MUTED = RGBColor(71, 85, 105)
HEX_TBL_HEAD = "DCE6F2"
HEX_ZEBRA = "F8FAFC"
HEX_CODE_BG = "F4F6F9"
HEX_CODE_BORDER = "CBD5E1"
HEX_CALLOUT_BG = "EFF6FF"
HEX_CALLOUT_BORDER = "2563EB"

VIDEO_DRIVE_URL = "https://drive.google.com/file/d/15PZQQ0Ce1JYsdlmeWkwa5WHSOJCw1WW4/view?usp=drivesdk"


# ---------------------------------------------------------------------------
# XML Helpers
# ---------------------------------------------------------------------------
def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("shd"):
            tcPr.remove(child)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def _set_cell_margins(cell, top: int = 65, bottom: int = 65, left: int = 100, right: int = 100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("tcMar"):
            tcPr.remove(child)
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_table_booktabs(table, color: str = "1E293B") -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="10" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'  <w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_table_box_border(table, color: str = HEX_CODE_BORDER, sz: str = "6", left_color: str | None = None, left_sz: str = "18") -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblBorders"):
            tblPr.remove(child)
    lcol = left_color or color
    lsz = left_sz if left_color else sz
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{lsz}" w:space="0" w:color="{lcol}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_table_borderless(table) -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="none"/><w:bottom w:val="none"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/>'
        f'  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_table_width_cm(table, width_cm: float) -> None:
    table.autofit = False
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblW"):
            tblPr.remove(child)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(round(width_cm * 567))))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)


def _set_row_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _set_row_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    run.font.name = FONT_NAME
    run.font.size = Pt(10.5)
    for ftype in ("begin", "separate", "end"):
        if ftype == "separate":
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = " PAGE "
            run._r.append(instr)
        fld = OxmlElement("w:fldChar")
        fld.set(qn("w:fldCharType"), ftype)
        run._r.append(fld)


def _set_section_page_start(section, start_num: int = 1) -> None:
    sectPr = section._sectPr
    for child in list(sectPr):
        if child.tag.endswith("pgNumType"):
            sectPr.remove(child)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:start"), str(start_num))
    sectPr.append(pgNum)


def _set_para_bottom_border(paragraph, color: str = "0F2942", sz: str = "10") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="3" w:color="{color}"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)


# ---------------------------------------------------------------------------
# Typography Primitives
# ---------------------------------------------------------------------------
def _fmt_run(run, size: float = 11.0, bold: bool = False, italic: bool = False, color: RGBColor | None = None, font_name: str = FONT_NAME) -> None:
    run.font.name = font_name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_para(
    container,
    text: str = "",
    *,
    size: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor | None = None,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before: float = 0.0,
    space_after: float = 5.0,
    line_spacing: float = 1.15,
    left_indent_cm: float = 0.0,
    first_line_cm: float = 0.0,
    keep_with_next: bool = False,
    font_name: str = FONT_NAME,
):
    p = container.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if left_indent_cm:
        pf.left_indent = Cm(left_indent_cm)
    if first_line_cm:
        pf.first_line_indent = Cm(first_line_cm)
    pf.keep_with_next = keep_with_next
    if text:
        _fmt_run(p.add_run(text), size=size, bold=bold, italic=italic, color=color, font_name=font_name)
    return p


def add_h1(doc: Document, text: str) -> None:
    p = add_para(doc, text, size=13.0, bold=True, color=COL_NAVY, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=12.0, space_after=6.0, keep_with_next=True)
    _set_para_bottom_border(p, color="0F2942", sz="8")


def add_h2(doc: Document, text: str) -> None:
    add_para(doc, text, size=11.5, bold=True, color=COL_NAVY, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=8.0, space_after=4.0, keep_with_next=True)


def add_bullet(container, lead_bold: str, body: str, size: float = 10.5, space_after: float = 3.0, align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = container.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.left_indent = Cm(0.65)
    pf.first_line_indent = Cm(-0.35)
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.15
    _fmt_run(p.add_run("\u2022  "), size=size, bold=True)
    if lead_bold:
        _fmt_run(p.add_run(lead_bold), size=size, bold=True)
    _fmt_run(p.add_run(body), size=size)
    return p


def add_numbered_item(container, num: int, lead_bold: str, body: str, size: float = 10.5, space_after: float = 3.0):
    p = container.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.left_indent = Cm(0.70)
    pf.first_line_indent = Cm(-0.45)
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.15
    _fmt_run(p.add_run(f"{num}. "), size=size, bold=True)
    if lead_bold:
        _fmt_run(p.add_run(lead_bold), size=size, bold=True)
    _fmt_run(p.add_run(body), size=size)
    return p


def add_equation_line(container, eq_text: str, eq_num: str, width_cm: float = 15.92) -> None:
    tbl = container.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borderless(tbl)
    _set_table_width_cm(tbl, width_cm)
    c0, c1 = tbl.rows[0].cells
    c0.width = Cm(width_cm - 1.5)
    c1.width = Cm(1.5)
    _set_cell_margins(c0, top=35, bottom=35, left=40, right=40)
    _set_cell_margins(c1, top=35, bottom=35, left=20, right=20)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_after = Pt(0)
    _fmt_run(p0.add_run(eq_text), size=10.5, font_name="Cambria Math")
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_after = Pt(0)
    _fmt_run(p1.add_run(f"({eq_num})"), size=10.5)
    _set_row_cant_split(tbl.rows[0])


def add_callout_box(doc: Document, title: str, lines: list[str], width_cm: float = 15.92) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_box_border(tbl, color=HEX_CODE_BORDER, sz="4", left_color=HEX_CALLOUT_BORDER, left_sz="24")
    _set_table_width_cm(tbl, width_cm)
    c = tbl.cell(0, 0)
    c.width = Cm(width_cm)
    _set_cell_shading(c, HEX_CALLOUT_BG)
    _set_cell_margins(c, top=80, bottom=80, left=140, right=120)
    p0 = c.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(3)
    _fmt_run(p0.add_run(title), size=10.5, bold=True, color=COL_NAVY)
    for idx, ln in enumerate(lines):
        p = c.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2 if idx < len(lines) - 1 else 0)
        p.paragraph_format.line_spacing = 1.12
        _fmt_run(p.add_run(ln), size=9.5, font_name=CODE_FONT if ln.startswith("$ ") or ln.startswith("  ") else FONT_NAME)
    _set_row_cant_split(tbl.rows[0])
    add_para(doc, "", space_before=0, space_after=4)


def add_code_listing(doc: Document, title: str, code_text: str, width_cm: float = 15.92) -> None:
    add_para(doc, title, size=9.8, bold=True, color=COL_NAVY, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=6.0, space_after=3.0, keep_with_next=True)
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_box_border(tbl, color=HEX_CODE_BORDER, sz="5", left_color="0F2942", left_sz="18")
    _set_table_width_cm(tbl, width_cm)
    c = tbl.cell(0, 0)
    c.width = Cm(width_cm)
    _set_cell_shading(c, HEX_CODE_BG)
    _set_cell_margins(c, top=75, bottom=75, left=110, right=100)

    code_lines = code_text.strip("\n").splitlines()
    for idx, ln in enumerate(code_lines):
        p = c.paragraphs[0] if idx == 0 else c.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        _fmt_run(p.add_run(ln if ln else " "), size=8.0, font_name=CODE_FONT)
    add_para(doc, "", space_before=0, space_after=4)


def add_data_table(
    container,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    col_aligns: list[WD_ALIGN_PARAGRAPH] | None = None,
    font_size: float = 8.6,
) -> None:
    add_para(container, caption, size=9.8, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=5.0, space_after=3.5, keep_with_next=True)
    tbl = container.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_booktabs(tbl)
    _set_table_width_cm(tbl, sum(col_widths_cm))

    hdr_row = tbl.rows[0]
    _set_row_header(hdr_row)
    _set_row_cant_split(hdr_row)
    for j, htxt in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, HEX_TBL_HEAD)
        _set_cell_margins(cell, top=55, bottom=55, left=60, right=60)
        p = cell.paragraphs[0]
        p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        _fmt_run(p.add_run(htxt), size=font_size, bold=True, color=COL_NAVY)

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        _set_row_cant_split(row)
        for j, val in enumerate(rdata):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if i % 2 == 1:
                _set_cell_shading(cell, HEX_ZEBRA)
            _set_cell_margins(cell, top=42, bottom=42, left=60, right=60)
            p = cell.paragraphs[0]
            p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            _fmt_run(p.add_run(str(val)), size=font_size)

    add_para(container, "", space_before=0, space_after=4)


def add_figure_block(container, img_path: Path, caption: str, width_cm: float = 15.2) -> None:
    p_img = container.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))
    add_para(container, caption, size=9.6, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0.0, space_after=6.0)


def _fmt_num(x: float, nd: int = 4) -> str:
    if pd.isna(x):
        return "-"
    if x == float("inf"):
        return "\u221e"
    if x == float("-inf"):
        return "-\u221e"
    if abs(x) >= 1e6 or (0 < abs(x) < 1e-4):
        return f"{x:.2e}".replace(".", ",")
    return f"{x:.{nd}f}".replace(".", ",")


def _extract_lines(path: Path, start_line: int, end_line: int) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[start_line - 1 : end_line])


# ---------------------------------------------------------------------------
# Main Builder
# ---------------------------------------------------------------------------
def build_report() -> Path:
    df1 = pd.read_csv(TAB_DIR / "table1_iem_models.csv")
    df2 = pd.read_csv(TAB_DIR / "table2_kz_saga_stability.csv")
    df3 = pd.read_csv(TAB_DIR / "table3_cai_wenji_inverse.csv")
    df4 = pd.read_csv(TAB_DIR / "table4_audio_metrics.csv")

    doc = Document()
    doc.styles["Normal"].font.name = FONT_NAME
    doc.styles["Normal"].font.size = Pt(11)

    # -----------------------------------------------------------------------
    # SECTION 1: COVER PAGE
    # -----------------------------------------------------------------------
    sec1 = doc.sections[0]
    sec1.page_width = Cm(21.0)
    sec1.page_height = Cm(29.7)
    sec1.top_margin = Cm(2.54)
    sec1.bottom_margin = Cm(2.54)
    sec1.left_margin = Cm(2.54)
    sec1.right_margin = Cm(2.54)
    sec1.different_first_page_header_footer = True

    add_para(doc, "", space_before=18, space_after=6)
    add_para(doc, "LAPORAN AKHIR PROYEK & IMPLEMENTASI PROGRAM", size=15, bold=True, color=COL_NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    add_para(doc, "Mata Kuliah: Pengolahan Sinyal Digital (PSD)", size=12.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36)
    add_para(
        doc,
        "ANALISIS KESTABILAN DAN FUNGSI TRANSFER DOMAIN-Z\n"
        "PADA PEMROSESAN SUARA DIGITAL IN-EAR MONITOR\n"
        "(KZ SAGA BALANCED VS HARMONIC EMPIRE CAI WENJI)",
        size=13,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.35,
        space_after=72,
    )

    add_para(doc, "Disusun oleh — Kelompok 9:", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    cov_tbl = doc.add_table(rows=3, cols=2)
    cov_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borderless(cov_tbl)
    _set_table_width_cm(cov_tbl, 9.0)
    for i, (nm, nim) in enumerate([
        ("Ariq Yusran", "25031554070"),
        ("Gilang Hidayat", "25031554123"),
        ("Renaldo Agatha S.", "25031554211"),
    ]):
        c0, c1 = cov_tbl.rows[i].cells
        c0.width, c1.width = Cm(5.5), Cm(3.5)
        _set_cell_margins(c0, top=25, bottom=25, left=40, right=40)
        _set_cell_margins(c1, top=25, bottom=25, left=40, right=40)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        _fmt_run(p0.add_run(nm), size=11)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        _fmt_run(p1.add_run(nim), size=11)

    add_para(doc, "", space_before=36, space_after=0)
    add_para(doc, "Dosen Pengampu:", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    add_para(doc, "[Nama Dosen Pengampu]", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=110)

    add_para(
        doc,
        "Program Studi S1 Sains Data\n"
        "Fakultas Matematika dan Ilmu Pengetahuan Alam\n"
        "Universitas Negeri Surabaya\n"
        "2026",
        size=12,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.25,
        space_after=0,
    )

    # -----------------------------------------------------------------------
    # SECTION 2: CONTENT PAGES (Page 1..N)
    # -----------------------------------------------------------------------
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.page_width = Cm(21.0)
    sec2.page_height = Cm(29.7)
    sec2.top_margin = Cm(2.54)
    sec2.bottom_margin = Cm(2.54)
    sec2.left_margin = Cm(2.54)
    sec2.right_margin = Cm(2.54)
    sec2.different_first_page_header_footer = False
    sec2.footer.is_linked_to_previous = False
    _set_section_page_start(sec2, 1)

    p_ftr = sec2.footer.paragraphs[0]
    p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ftr.paragraph_format.space_after = Pt(0)
    _add_page_number_field(p_ftr)

    # Abstrak
    add_para(doc, "ABSTRAK", size=12, bold=True, color=COL_NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=5)
    add_para(
        doc,
        "Pemrosesan suara digital pada In-Ear Monitor (IEM)—baik melalui Parametric Equalizer (PEQ) berantai maupun koreksi sistem invers—wajib memenuhi syarat kestabilan Bounded-Input Bounded-Output (BIBO) di domain-Z agar keluaran audio tidak berdering panjang (ringing) atau meledak secara eksponensial. Proyek ini memodelkan kurva Frequency Response (FR) terukur dua IEM single dynamic driver nyata (KZ Saga Balanced dan Harmonic Empire Cai Wenji dari rig Fernanda Gunsan Squiglink) menjadi fungsi transfer rasional H(z) 7-band biquad orde 14, menguji ketahanan PEQ 10-band AutoEq KZ Saga pada struktur Second-Order Sections (SOS) melawan Direct Form orde 20 serta kuantisasi 16-bit Q14, menganalisis kestabilan sistem invers G(z) = 1/H(z) pada kondisi minimum-phase, non-minimum-phase (pantulan all-pass pita 7007 Hz), dan regularisasi G_reg(z), serta memverifikasi konvolusi langsung pada klip musik riil 48 kHz. Hasil membuktikan kedua model IEM presisi (RMSE 0,15 dB dan 0,43 dB), stabil BIBO (max|p| = 0,9937 dan 0,9944), dan minimum-phase. Arsitektur SOS tetap stabil pada kuantisasi 16-bit Q14 (max|p| = 0,9978) maupun Extreme-Q 30× (max|p| = 0,9997, group delay 70,32 ms), sedangkan Direct Form orde 20 kolaps pada Q×3 (max|p| = 1,0220, peak 8,52×10¹³⁷) dan 16-bit Q14 (max|p| = 1,4261, peak = \u221e). Pada sistem invers, G_min memulihkan audio secara eksak (MSE 3,12×10⁻²⁸, Spectral RMSE 0,00 dB), pantulan zero ke |z| = 1,1134 membuat G_nmp meledak, dan G_reg memulihkan kestabilan (max|p| = 0,9913, galat datar 0,36 dB). Seluruh kode Python, notebook (.ipynb), dan dashboard Streamlit disusun secara modular agar sepenuhnya reproducible.",
        size=10.2,
        italic=False,
        space_after=4,
    )
    add_para(
        doc,
        "Kata kunci: Pengolahan Sinyal Digital, Transformasi-Z, Fungsi Transfer H(z), Kestabilan BIBO, Pole-Zero, Second-Order Sections (SOS), Sistem Invers G(z) = 1/H(z), In-Ear Monitor.",
        size=9.8,
        italic=True,
        space_after=8,
    )

    # =======================================================================
    # 1. PENDAHULUAN
    # =======================================================================
    add_h1(doc, "1. Pendahuluan")
    add_para(
        doc,
        "In-Ear Monitor (IEM) merupakan perangkat transduser audio yang karakteristik bunyinya ditentukan oleh desain driver, ruang akustik, saluran suara (nozzle), dan tuning respons frekuensi (Frequency Response/FR). Meskipun dua IEM sama-sama menggunakan arsitektur single dynamic driver—seperti KZ Saga Balanced dan Harmonic Empire Cai Wenji—profil FR keduanya tetap berbeda signifikan. Untuk menyesuaikan karakter suara atau meratakan respons frekuensi IEM, sistem pemrosesan audio digital memanfaatkan filter Infinite Impulse Response (IIR) berupa Parametric Equalizer (PEQ) berantai dan filter invers [1], [5].",
        size=10.5,
    )
    add_para(
        doc,
        "Dalam Pengolahan Sinyal Digital (PSD), filter digital adalah sistem Linear Time-Invariant (LTI) diskrit yang direpresentasikan oleh fungsi transfer rasional domain-Z, H(z) [1], [2]. Agar keluaran audio tetap terkendali untuk setiap masukan terbatas, sistem wajib memenuhi syarat kestabilan Bounded-Input Bounded-Output (BIBO), yaitu seluruh pole berada di dalam lingkaran satuan (|p\u2096| < 1) untuk sistem kausal. Pada praktiknya, dua jebakan utama sering memicu kegagalan filter: (1) realisasi PEQ orde tinggi dalam bentuk satu polinomial Direct Form (b, a) yang sangat rentan terhadap Q-factor tinggi maupun galat kuantisasi 16-bit fixed-point; dan (2) pembalikan sistem G(z) = 1/H(z) yang menukar zero milik H(z) menjadi pole milik G(z), sehingga keberadaan zero di luar lingkaran satuan (non-minimum-phase) pasti membuat invers kausal meledak [1], [4].",
        size=10.5,
    )
    add_para(doc, "Berdasarkan latar belakang tersebut, proyek ini bertujuan untuk:", size=10.5, space_after=3)
    add_numbered_item(doc, 1, "Pemodelan H(z): ", "Memodelkan data FR riil KZ Saga Balanced dan Harmonic Empire Cai Wenji sebagai cascade 7 biquad orde 14 (RMSE < 0,5 dB) serta memetakan pole-zero terhadap lingkaran satuan |z| = 1.")
    add_numbered_item(doc, 2, "Uji Kestabilan PEQ 10-Band: ", "Membandingkan ketahanan struktur Second-Order Sections (SOS) melawan Direct Form orde 20 pada variasi Gain/Q ekstrem dan kuantisasi 16-bit Q14.")
    add_numbered_item(doc, 3, "Analisis Sistem Invers G(z) = 1/H(z): ", "Membuktikan perbedaan nasib invers minimum-phase (G_min) vs non-minimum-phase (G_nmp) serta menguji stabilisasi refleksi-regularisasi (G_reg).")
    add_numbered_item(doc, 4, "Verifikasi Audio & Reproducibility: ", "Memverifikasi ekuivalensi konvolusi langsung terhadap sosfilt pada audio musik riil 48 kHz serta menyediakan paket kode program yang dapat dijalankan ulang secara mandiri di GitHub.")

    add_data_table(
        doc,
        "Tabel 1. Pembagian peran anggota Kelompok 9",
        ["No.", "Nama Lengkap", "NIM", "Peran & Tanggung Jawab"],
        [
            ["1", "Ariq Yusran", "25031554070", "Ketua & Signal/Data Engineer: perumusan masalah, akuisisi/normalisasi data FR Squiglink & AutoEq, koordinasi proyek."],
            ["2", "Gilang Hidayat", "25031554123", "DSP Developer & Presenter: pemodelan H(z), uji PEQ SOS vs Direct Form, sistem invers G(z), simulasi audio, narasi video."],
            ["3", "Renaldo Agatha S.", "25031554211", "Visualizer & Technical Writer: grafik 300 DPI, animasi bidang-Z, dashboard Streamlit, editing video, dan laporan akhir."],
        ],
        col_widths_cm=[1.0, 3.6, 2.7, 8.62],
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=9.0,
    )

    # =======================================================================
    # 2. METODE
    # =======================================================================
    add_h1(doc, "2. Metode")

    add_h2(doc, "2.1 Sumber Data Riil dan Persiapan Data")
    add_para(
        doc,
        "Seluruh eksperimen menggunakan data sinyal dan pengukuran akustik publik (open-access) dari satu rig pengukuran yang identik agar perbandingan antar-IEM bebas bias perangkat ukur. Modul src/download_data.py mengunduh seluruh berkas secara otomatis, meratakan kanal L/R, menormalisasi seluruh kurva FR pada 0 dB @ 1 kHz, dan menyeragamkan klip audio musik riil ke fs = 48.000 Hz mono (−3 dBFS). Spesifikasi dataset dirangkum pada Tabel 2.",
        size=10.5,
    )
    add_data_table(
        doc,
        "Tabel 2. Spesifikasi dataset riil proyek",
        ["Jenis Data", "Sumber Publik", "Ukuran / Variabel", "Keterangan"],
        [
            ["FR KZ Saga Balanced", "fernandagunsan.squig.link [6]", "688 titik (L & R), 20 Hz–20 kHz", "Target utama IEM 1 (single DD)."],
            ["FR KZ Saga Bass", "fernandagunsan.squig.link [6]", "688 titik (L & R), 20 Hz–20 kHz", "Varian pembanding Eksperimen 1."],
            ["FR Cai Wenji", "fernandagunsan.squig.link [6]", "689 titik (L & R), 20 Hz–20 kHz", "Target utama IEM 2 (single DD)."],
            ["PEQ 10-Band KZ Saga", "github.com/jaakkopasanen/AutoEq [5]", "10 biquad (LSC/PK/HSC), −3,6 dB", "Parameter fc, gain, Q resmi."],
            ["Audio Musik Riil", "github.com/librosa/data [7]", "384.000 sampel (8 dtk @ 48 kHz)", "Uji konvolusi & pemfilteran."],
        ],
        col_widths_cm=[3.3, 4.4, 4.1, 4.12],
        font_size=8.6,
    )

    add_h2(doc, "2.2 Formulasi Matematis Domain-Z")
    add_para(
        doc,
        "Transformasi-Z bilateral memetakan sinyal diskrit x[n] ke bidang kompleks z (Persamaan (1)), sementara fungsi transfer rasional H(z) sistem LTI dinyatakan pada Persamaan (2) [1], [2]. Syarat kestabilan BIBO umum dan khusus sistem kausal dinyatakan pada Persamaan (3) dan (4). Implementasi cascade biquad SOS [3] ditulis pada Persamaan (5), sedangkan pembalikan fungsi alih sistem invers G(z) = 1/H(z) pada Persamaan (6) memperlihatkan pertukaran langsung antara zero milik H(z) dan pole milik G(z) [1], [4].",
        size=10.5,
        space_after=4,
    )
    add_equation_line(doc, "X(z) = \u03a3 x[n] z\u207b\u207f    (n = \u2212\u221e \u2026 +\u221e)", "1")
    add_equation_line(doc, "H(z) = Y(z) / X(z) = (\u03a3 b\u2096 z\u207b\u1d4f) / (1 + \u03a3 a\u2096 z\u207b\u1d4f) = K \u00b7 \u03a0(z \u2212 z\u2096) / \u03a0(z \u2212 p\u2096)", "2")
    add_equation_line(doc, "Stabil BIBO  \u21d4  \u03a3 |h[n]| < \u221e  \u21d4  |z| = 1 \u2282 ROC", "3")
    add_equation_line(doc, "Kausal & Stabil BIBO  \u21d4  max |p\u2096| < 1", "4")
    add_equation_line(doc, "H_SOS(z) = \u03a0 [(b\u2080,\u1d62 + b\u2081,\u1d62 z\u207b\u00b9 + b\u2082,\u1d62 z\u207b\u00b2) / (1 + a\u2081,\u1d62 z\u207b\u00b9 + a\u2082,\u1d62 z\u207b\u00b2)]", "5")
    add_equation_line(doc, "G(z) = 1 / H(z) = (1 / K) \u00b7 \u03a0(z \u2212 p\u2096) / \u03a0(z \u2212 z\u2096)   \u21d2   Pole G(z) = Zero H(z)", "6")

    add_h2(doc, "2.3 Rancangan Empat Eksperimen dan Metrik Evaluasi")
    add_numbered_item(doc, 1, "Eksperimen 1 (Fitting H(z) & Pole-Zero): ", "Optimasi scipy.optimize.least_squares untuk 7 biquad RBJ (1 LSC + 5 PK + 1 HSC, orde 14) pada grid logaritmik 30 Hz–16 kHz (160 titik), diikuti ekstraksi pole-zero via signal.sos2zpk.")
    add_numbered_item(doc, 2, "Eksperimen 2 (PEQ 10-Band SOS vs Direct Form): ", "Evaluasi 11 skenario AutoEq KZ Saga meliputi float64, Gain×2,5, Q×5/15/30 (SOS), Q×3 (Direct Form), serta kuantisasi fixed-point 24-bit Q22 dan 16-bit Q14.")
    add_numbered_item(doc, 3, "Eksperimen 3 (Sistem Invers G(z) = 1/H(z)): ", "Perbandingan G_min Cai Wenji, G_nmp Cai Wenji (pantulan all-pass sepasang zero pita kompleks 7007 Hz ke luar lingkaran |z| = 1,1134 tanpa mengubah magnitudo FR), G_reg (refleksi pole balik + batas r_max = 0,95), dan G_min KZ Saga.")
    add_numbered_item(doc, 4, "Eksperimen 4 (Konvolusi LTI & Simulasi Audio 48 kHz): ", "Verifikasi konvolusi langsung 4096 tap (signal.oaconvolve) vs sosfilt, ekspor 8 file .wav (soft-limited untuk klip tak stabil), serta evaluasi Fit RMSE (dB), max|p|, ||h||1, Group Delay (ms), MSE, SNR (dB), dan Spectral RMSE (dB).")

    add_h2(doc, "2.4 Diagram Alir Pengerjaan")
    add_para(doc, "Keseluruhan alur pengerjaan mulai dari akuisisi data riil hingga simulasi audio dan pelaporan ditunjukkan pada Gambar 1.", size=10.5, space_after=3)
    add_figure_block(doc, FIG_DIR / "fig0_diagram_alur_pengerjaan.png", "Gambar 1: Diagram alir pengerjaan proyek analisis kestabilan filter IEM domain-Z.", width_cm=15.0)

    # =======================================================================
    # 3. IMPLEMENTASI PROGRAM & LISTING CODE
    # =======================================================================
    add_h1(doc, "3. Implementasi Program dan Listing Code")

    add_h2(doc, "3.1 Arsitektur Repositori GitHub & Panduan Reproduksi Mandiri")
    add_para(
        doc,
        "Seluruh program diorganisasi secara modular pada repositori GitHub psd-iem-stability ([Tautan GitHub Kelompok 9]) dengan pemisahan yang jelas antara modul akuisisi data (src/download_data.py), pustaka algoritma DSP (src/iem_dsp.py), orkestrator eksperimen (src/run_experiments.py), notebook interaktif (notebooks/analisis_kestabilan_iem_domain_z.ipynb), dan aplikasi web Streamlit (app/streamlit_app.py). Ketika repositori diunduh pada perangkat lain, seluruh dataset, tabel CSV, grafik 300 DPI, dan 8 klip audio .wav dapat direproduksi secara otomatis tanpa intervensi manual melalui perintah berikut:",
        size=10.5,
        space_after=4,
    )
    add_callout_box(
        doc,
        "Perintah Reproduksi Mandiri (Python 3.11+ / 3.13)",
        [
            "$ git clone <URL_REPOSITORI_GITHUB_KELOMPOK_9>",
            "$ cd psd-iem-stability",
            "$ python -m venv .venv && .venv\\Scripts\\activate",
            "$ pip install -r requirements.txt",
            "$ python src/run_experiments.py          # unduh data riil + jalankan Eksperimen 1-4",
            "$ jupyter notebook notebooks/analisis_kestabilan_iem_domain_z.ipynb",
            "$ streamlit run app/streamlit_app.py     # jalankan dashboard interaktif",
        ],
    )

    add_h2(doc, "3.2 Penjelasan Alur Program per Modul")
    add_bullet(doc, "1) src/download_data.py: ", "Mengunduh otomatis data REW V5.31.3 dari Squiglink, mem-parsing profil AutoEq 10-band (preamp + daftar biquad), dan memuat sampel audio musik publik 48 kHz ke folder data/.")
    add_bullet(doc, "2) src/iem_dsp.py: ", "Menyediakan fungsi inti DSP: perancangan biquad RBJ (design_biquad_peq), kuantisasi fixed-point (quantize_coeffs), penyusunan cascade SOS & Direct Form (build_peq_cascade), fitting 7-band H(z) (fit_iem_biquad_model), pantulan all-pass & sistem invers (build_inverse_system), analisis pole-zero/group delay (analyze_transfer_function), serta konvolusi audio & metrik MSE/SNR/Spectral RMSE (process_audio_safe, compute_audio_metrics).")
    add_bullet(doc, "3) src/run_experiments.py & notebooks/analisis_kestabilan_iem_domain_z.ipynb: ", "Menjalankan Eksperimen 1–4 secara berurutan, mengekspor tabel outputs/tables/table1..table4.csv, menghasilkan grafik 300 DPI outputs/figures/fig1..fig4.png, dan menyimpan 8 klip outputs/audio/01..08.wav.")
    add_bullet(doc, "4) app/streamlit_app.py: ", "Antarmuka web interaktif untuk menguji perubahan Gain, Q-factor, kuantisasi bit, serta mode invers secara waktu nyata beserta pemutar audio langsung.")

    add_h2(doc, "3.3 Listing Code Inti Program (src/iem_dsp.py)")
    add_para(
        doc,
        "Berikut disajikan potongan kode inti (listing code) yang langsung menjalankan algoritma pemodelan filter biquad, kuantisasi SOS vs Direct Form, pembalikan sistem invers, dan analisis kestabilan domain-Z dari modul src/iem_dsp.py.",
        size=10.5,
        space_after=4,
    )

    # Listing 1: design_biquad_peq (lines 24-72)
    add_code_listing(
        doc,
        "Listing 1. Perancangan satu seksi biquad RBJ (PK, LSC, HSC) — src/iem_dsp.py (baris 24–72)",
        _extract_lines(DSP_PY, 24, 72),
    )

    # Listing 2: quantize_coeffs & build_peq_cascade (lines 75-127)
    add_code_listing(
        doc,
        "Listing 2. Kuantisasi fixed-point & penyusunan rantai PEQ SOS vs Direct Form — src/iem_dsp.py (baris 75–127)",
        _extract_lines(DSP_PY, 75, 127),
    )

    # Listing 3: _reflect_biquad_zeros_outside & build_inverse_system core (lines 216-244 + 321-385)
    listing3 = (
        _extract_lines(DSP_PY, 216, 244)
        + "\n\n# --- Inti build_inverse_system() (baris 321-385) ---\n"
        + _extract_lines(DSP_PY, 321, 385)
    )
    add_code_listing(
        doc,
        "Listing 3. Pantulan all-pass non-minimum-phase & stabilisasi sistem invers G(z) = 1/H(z) — src/iem_dsp.py",
        listing3,
    )

    # Listing 4: analyze_transfer_function & process_audio_safe (lines 413-520)
    add_code_listing(
        doc,
        "Listing 4. Analisis pole-zero/BIBO/group delay & simulasi konvolusi audio 48 kHz — src/iem_dsp.py (baris 413–520)",
        _extract_lines(DSP_PY, 413, 520),
    )

    # =======================================================================
    # 4. HASIL DAN DISKUSI
    # =======================================================================
    add_h1(doc, "4. Hasil dan Diskusi")

    add_h2(doc, "4.1 Eksperimen 1: Pemodelan Fungsi Transfer H(z) dan Peta Pole-Zero")
    add_para(
        doc,
        "Kurva FR terukur yang dinormalisasi pada 0 dB @ 1 kHz (Gambar 2a) menunjukkan KZ Saga Balanced memiliki penguatan sub-bass lebih besar (+10,1 dB di 20–50 Hz) dan puncak 3 kHz (+8,8 dB), sedangkan Harmonic Empire Cai Wenji memiliki bass lebih moderat (+6,8 dB di 40 Hz), puncak vokal ~2,2 kHz (+7,7 dB), dan dip tajam di ~10 kHz (−7,5 dB). Hasil fitting 7-band biquad orde 14 (Tabel 3 dan Gambar 2) mencapai RMSE 0,15 dB (KZ Saga Balanced) dan 0,43 dB (Cai Wenji), dengan seluruh pole dan zero berada di dalam lingkaran satuan (Stabil BIBO & minimum-phase).",
        size=10.5,
    )
    rows_t3 = [
        [
            str(r["model_iem"]),
            f"{int(r['jumlah_biquad'])} ({int(r['jumlah_pole'])}/{int(r['jumlah_zero'])})",
            _fmt_num(float(r["fit_rmse_db"]), 2),
            _fmt_num(float(r["max_pole_mag"]), 4),
            _fmt_num(float(r["max_zero_mag"]), 4),
            _fmt_num(float(r["l1_norm_h"]), 2),
            str(r["status_kestabilan"]),
        ]
        for _, r in df1.iterrows()
    ]
    add_data_table(
        doc,
        "Tabel 3. Ringkasan hasil pemodelan H(z) 7-band biquad (Eksperimen 1)",
        ["Model IEM", "Biquad (P/Z)", "Fit RMSE (dB)", "max|p|", "max|z|", "||h||1", "Status"],
        rows_t3,
        col_widths_cm=[4.4, 2.1, 1.9, 1.7, 1.7, 1.4, 2.72],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER],
    )
    add_figure_block(doc, FIG_DIR / "fig1_iem_fr_and_pole_zero.png", "Gambar 2: Hasil Eksperimen 1 — (a) FR terukur Squiglink, (b) validasi fitting 7-band biquad, (c) peta pole-zero H_KZ(z), dan (d) peta pole-zero H_CW(z).", width_cm=15.0)

    add_h2(doc, "4.2 Eksperimen 2: Kestabilan PEQ 10-Band KZ Saga (SOS vs Direct Form)")
    add_para(
        doc,
        "Sebelas skenario pengujian PEQ 10-band KZ Saga dirangkum pada Tabel 4 dan Gambar 3. Struktur SOS mempertahankan kestabilan BIBO pada seluruh skenario, termasuk kuantisasi 16-bit Q14 (max|p| = 0,99783) dan Extreme-Q 30× + Gain 2,5× (max|p| = 0,99970, memicu ringing panjang dengan ||h||1 = 9,75 dan group delay 70,32 ms). Sebaliknya, Direct Form orde 20 gagal pada Q×3 (max|p| = 1,02198, peak 8,52×10¹³⁷) dan kuantisasi 16-bit Q14 (max|p| = 1,42613, peak = \u221e sejak t \u2248 0,6 ms).",
        size=10.5,
    )
    rows_t4 = [
        [
            str(r["skenario"]),
            str(r["kuantisasi_bits"]),
            _fmt_num(float(r["max_pole_mag"]), 5),
            _fmt_num(float(r["l1_norm_h"]), 2),
            _fmt_num(float(r["max_gd_ms"]), 2),
            _fmt_num(float(r["peak_audio_out"]), 3),
            "Stabil" if bool(r["audio_stabil"]) else "Tak Stabil",
        ]
        for _, r in df2.iterrows()
    ]
    add_data_table(
        doc,
        "Tabel 4. Perbandingan kestabilan PEQ 10-band KZ Saga pada SOS vs Direct Form (Eksperimen 2)",
        ["Skenario PEQ", "Presisi", "max|p|", "||h||1", "GD Maks (ms)", "Peak Audio", "Status"],
        rows_t4,
        col_widths_cm=[5.5, 2.0, 1.75, 1.5, 1.7, 1.75, 1.72],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=8.2,
    )
    add_figure_block(doc, FIG_DIR / "fig2_kz_saga_peq_stability.png", "Gambar 3: Hasil Eksperimen 2 — (a) respons frekuensi PEQ, (b) pergeseran pole SOS vs Direct Form 16-bit, (c) respons impuls h[n], dan (d) perbandingan max|p|.", width_cm=15.0)

    add_h2(doc, "4.3 Eksperimen 3: Sistem Invers G(z) = 1/H(z) Cai Wenji vs KZ Saga")
    add_para(
        doc,
        "Hasil uji pembalikan fungsi transfer disajikan pada Tabel 5 dan Gambar 4. Karena model awal minimum-phase, G_min Cai Wenji (max|p| = 0,99132) dan G_min KZ Saga (max|p| = 0,99351) stabil BIBO dan meratakan kurva FR hingga galat 0,00 dB. Ketika sepasang zero kompleks pada pita 7007 Hz dipantulkan keluar lingkaran via all-pass (|z| = 0,89818 \u2192 1,11336), selisih magnitudo FR hanya ~1,63×10⁻¹⁴ dB, tetapi G_nmp(z) memiliki pole di 1,11336 > 1 sehingga meledak. Stabilisasi G_reg(z) memulihkan kestabilan (max|p| = 0,99132) dengan galat target datar hanya 0,36 dB.",
        size=10.5,
    )
    rows_t5 = [
        [
            str(r["sistem"]),
            _fmt_num(float(r["max_pole_mag"]), 5),
            _fmt_num(float(r["max_zero_mag"]), 5),
            _fmt_num(float(r["flat_target_rmse_db"]), 2),
            _fmt_num(float(r["peak_audio_out"]), 3),
            str(r["status_kestabilan"]),
        ]
        for _, r in df3.iterrows()
    ]
    add_data_table(
        doc,
        "Tabel 5. Analisis kestabilan sistem invers G(z) = 1/H(z) Cai Wenji vs KZ Saga (Eksperimen 3)",
        ["Sistem", "max|p|", "max|z|", "Flat RMSE (dB)", "Peak Audio", "Status Kestabilan"],
        rows_t5,
        col_widths_cm=[5.4, 1.8, 1.8, 2.0, 1.8, 3.12],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=8.4,
    )
    add_figure_block(doc, FIG_DIR / "fig3_cai_wenji_inverse_stability.png", "Gambar 4: Hasil Eksperimen 3 — (a) FR awal vs koreksi invers, (b) peta pole sistem invers di bidang-Z, (c) respons impuls g[n], dan (d) perbandingan max|p| invers.", width_cm=15.0)

    add_h2(doc, "4.4 Eksperimen 4: Verifikasi Konvolusi dan Simulasi Audio 48 kHz")
    add_para(
        doc,
        "Pengujian pada klip musik riil 48 kHz (Tabel 6 dan Gambar 5) membuktikan konvolusi langsung y[n] = x[n] * h[n] (4096 tap) identik dengan sosfilt dengan RMSE 4,19×10⁻¹⁴. Pemulihan Cai Wenji dengan G_min mencapai MSE 3,12×10⁻²⁸ dan Spectral RMSE 0,00 dB. Extreme-Q 30× menghasilkan deviasi spektral 8,82 dB dengan ringing terdengar jelas, sedangkan Direct Form 16-bit Q14 dan G_nmp menghasilkan nilai \u221e (hanya dapat diperdengarkan secara aman melalui soft-limiter tanh).",
        size=10.5,
    )
    rows_t6 = [
        [
            str(r["skenario"]),
            _fmt_num(float(r["peak_abs"]), 3),
            _fmt_num(float(r["mse_vs_original"]), 4),
            _fmt_num(float(r["snr_db_vs_original"]), 2),
            _fmt_num(float(r["spectral_rmse_db"]), 2),
            str(r["status_sistem"]),
        ]
        for _, r in df4.iterrows()
    ]
    add_data_table(
        doc,
        "Tabel 6. Metrik kuantitatif simulasi pemfilteran audio musik 48 kHz (Eksperimen 4)",
        ["Skenario Audio", "Peak", "MSE vs Ori", "SNR (dB)", "Spec. RMSE (dB)", "Status"],
        rows_t6,
        col_widths_cm=[5.6, 1.45, 2.15, 1.65, 2.05, 3.02],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER],
        font_size=8.2,
    )
    add_figure_block(doc, FIG_DIR / "fig4_audio_simulation_comparison.png", "Gambar 5: Hasil Eksperimen 4 — (a) gelombang audio KZ Saga, (b) gelombang audio invers Cai Wenji, (c) spektrum PSD Welch, dan (d) Spectral RMSE (dB).", width_cm=15.0)

    add_h2(doc, "4.5 Diskusi, Implikasi Desain DSP, dan Keterbatasan")
    add_para(
        doc,
        "Secara teoretis, hasil Eksperimen 2 menegaskan temuan Oppenheim & Schafer [1] serta Proakis & Manolakis [2] bahwa akar polinomial orde tinggi pada Direct Form sangat peka terhadap galat pembulatan koefisien. Pada struktur SOS, setiap pasangan pole hanya bergantung pada dua koefisien biquad (a\u2081, a\u2082) sehingga kebal terhadap kuantisasi 16-bit Q14 maupun Q-factor ekstrem. Di sisi lain, Eksperimen 3 membuktikan bahwa dua sistem dengan kurva magnitudo identik dapat memiliki nasib invers yang bertolak belakang karena perbedaan fase (letak zero terhadap |z| = 1): ROC kausal |z| > 1,1134 gagal memuat lingkaran satuan, sedangkan refleksi pole + regularisasi G_reg(z) menjadi solusi praktis agar filter tetap kausal, stabil, dan akurat [4].",
        size=10.5,
    )
    add_para(
        doc,
        "Keterbatasan yang dicatat meliputi: (1) data publik Squiglink hanya menyediakan magnitudo FR tanpa informasi fase riil sehingga kasus non-minimum-phase dikonstruksi lewat pantulan all-pass terkontrol; (2) kuantisasi 16-bit Q14 disimulasikan di Python dan belum diuji langsung pada perangkat keras mikrokontroler DSP; serta (3) penanda awal divergensi pada area merah Gambar 5a–5b (t = 0,6 ms dan t = 9 ms) menandai titik ketika amplitudo melewati |y[n]| > 10 atau tidak finite sebelum terus membesar hingga melampaui batas float64.",
        size=10.5,
    )

    # =======================================================================
    # 5. KESIMPULAN
    # =======================================================================
    add_h1(doc, "5. Kesimpulan")
    add_numbered_item(doc, 1, "Pemodelan H(z) Presisi & Stabil: ", "Model 7-band biquad orde 14 mereproduksi FR riil KZ Saga Balanced (RMSE 0,15 dB, max|p| = 0,9937, max|z| = 0,9935) dan Cai Wenji (RMSE 0,43 dB, max|p| = 0,9944, max|z| = 0,9913) dengan status stabil BIBO dan minimum-phase.")
    add_numbered_item(doc, 2, "Wajib Menggunakan Arsitektur SOS: ", "Pada PEQ 10-band KZ Saga, SOS tetap stabil pada kuantisasi 16-bit Q14 (max|p| = 0,9978) maupun Extreme-Q 30× (max|p| = 0,9997, group delay 70,32 ms), sedangkan Direct Form orde 20 gagal total pada Q×3 (max|p| = 1,0220, peak 8,52×10¹³⁷) dan 16-bit Q14 (max|p| = 1,4261, peak = \u221e).")
    add_numbered_item(doc, 3, "Syarat Kestabilan Sistem Invers: ", "Invers G(z) = 1/H(z) hanya stabil jika sistem asal minimum-phase (G_min: max|p| = 0,9913, galat 0,00 dB). Zero di luar lingkaran (|z| = 1,1134) membuat G_nmp meledak, namun dapat distabilkan kembali lewat refleksi pole dan regularisasi G_reg (max|p| = 0,9913, galat 0,36 dB).")
    add_numbered_item(doc, 4, "Validasi Audio & Luaran Reproducible: ", "Konvolusi langsung 4096 tap terbukti identik dengan sosfilt (RMSE 4,19×10⁻¹⁴) dan pemulihan G_min menghasilkan MSE 3,12×10⁻²⁸ (0,00 dB). Seluruh kode program, notebook, dashboard Streamlit, serta video edukasi UAS tersedia secara terbuka:")
    add_bullet(doc, "Repositori GitHub & Notebook: ", "psd-iem-stability — [Tautan GitHub Kelompok 9]", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_bullet(doc, "Video Edukasi Beranimasi UAS (Google Drive): ", VIDEO_DRIVE_URL, align=WD_ALIGN_PARAGRAPH.LEFT)

    # =======================================================================
    # 6. REFERENSI
    # =======================================================================
    add_h1(doc, "6. Referensi")
    refs = [
        "[1] A. V. Oppenheim dan R. W. Schafer, Discrete-Time Signal Processing, Edisi ke-3. Upper Saddle River, NJ: Prentice Hall, 2010.",
        "[2] J. G. Proakis dan D. G. Manolakis, Digital Signal Processing: Principles, Algorithms, and Applications, Edisi ke-4. Upper Saddle River, NJ: Pearson Prentice Hall, 2007.",
        "[3] R. Bristow-Johnson, \"Cookbook Formulae for Audio Equalizer Biquad Filter Coefficients,\" Audio EQ Cookbook, W3C Audio Working Group / Music-DSP, 2005. Tersedia: https://webaudio.github.io/Audio-EQ-Cookbook/audio-eq-cookbook.html",
        "[4] J. O. Smith, Introduction to Digital Filters with Audio Applications. Stanford, CA: Center for Computer Research in Music and Acoustics (CCRMA), Stanford University, 2007. Tersedia: https://ccrma.stanford.edu/~jos/filters/",
        "[5] J. Pasanen, \"AutoEq: Automatic Headphone Equalization from Frequency Responses (Preset KZ Saga ParametricEQ),\" GitHub Repository, 2024. Tersedia: https://github.com/jaakkopasanen/AutoEq",
        "[6] Fernanda Gunsan, \"IEM Frequency Response Measurement Database (KZ Saga Balanced, KZ Saga Bass, & Harmonic Empire Cai Wenji — REW V5.31.3),\" Squiglink Database. Tersedia: https://fernandagunsan.squig.link/",
        "[7] B. McFee et al., \"librosa: Audio and Music Signal Analysis in Python (Sample Audio Dataset),\" Proceedings of the 14th Python in Science Conference (SciPy), hlm. 18–25, 2015. Tersedia: https://github.com/librosa/data",
    ]
    for ref in refs:
        add_para(doc, ref, size=10.0, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=3.5, left_indent_cm=0.85, first_line_cm=-0.85)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Saved Pedoman DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")
    return OUT_DOCX


if __name__ == "__main__":
    build_report()
