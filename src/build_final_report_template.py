"""Generator Laporan Akhir UAS PSD sesuai Template Resmi S1 Sains Data UNESA.

Menghasilkan:
  - docs/laporan_akhir_psd_kelompok_09_Ariq.docx
  - (dikonversi ke PDF via Microsoft Word COM untuk konsistensi 100%)

Mematuhi seluruh struktur & aturan template 7 halaman:
  - Cover Page (tanpa nomor halaman)
  - PETUNJUK PENGISIAN (dipertahankan utuh)
  - A. JUDUL PROJECT
  - B. IDENTITAS TIM DAN PEMBAGIAN TUGAS (Tabel 1)
  - C. RINGKASAN
  - D. PENDAHULUAN (D.1, D.2, D.3)
  - E. LANDASAN TEORI DAN STUDI LITERATUR (E.1, E.2)
  - F. DATA DAN METODOLOGI (F.1, F.2, F.3, F.4, F.5 + Gambar 1)
  - G. HASIL DAN PEMBAHASAN (G.1, G.2, G.3, G.4 + Tabel 3-6 + Gambar 2-5)
  - H. KESIMPULAN DAN SARAN (H.1, H.2)
  - I. DAFTAR PUSTAKA
  - J. LAMPIRAN (tautan, struktur kode, daftar audio, dokumentasi diskusi Gambar 6)
  - K. PERNYATAAN PEMANFAATAN AI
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
PHOTO_PATH = DOC_DIR / "dokumentasi" / "diskusi_minggu3_20261203.jpg"

OUT_DOCX = DOC_DIR / "laporan_akhir_psd_kelompok_09_Ariq.docx"

# Exact template palette
HEX_BLUE_HDR = "D0DBE8"   # Header utama (PETUNJUK, A..K)
HEX_GREEN_HDR = "C5E0B4"  # Sub-header (D.1..H.2)
HEX_BORDER = "444444"
HEX_TBL_HEAD = "EEF2F7"
HEX_ZEBRA = "F9FAFB"

FONT_NAME = "Times New Roman"
VIDEO_DRIVE_URL = "https://drive.google.com/file/d/15PZQQ0Ce1JYsdlmeWkwa5WHSOJCw1WW4/view?usp=drivesdk"


# ---------------------------------------------------------------------------
# Low-level XML styling helpers
# ---------------------------------------------------------------------------
def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag.endswith("shd"):
            tcPr.remove(child)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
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


def _set_table_borders(table, color: str = HEX_BORDER, sz: str = "6", inside_h: str = "6", inside_v: str = "6") -> None:
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{inside_h}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{inside_v}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_table_booktabs(table, color: str = "222222") -> None:
    """Horizontal-only academic booktabs borders matching Tabel 1 in the template."""
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="10" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="none"/>'
        f'  <w:right w:val="none"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        f'  <w:insideV w:val="none"/>'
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


def _set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def _set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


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


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    run.font.name = FONT_NAME
    run.font.size = Pt(11)
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    run._r.append(fld3)


def _set_section_page_start(section, start_num: int = 1) -> None:
    sectPr = section._sectPr
    for child in list(sectPr):
        if child.tag.endswith("pgNumType"):
            sectPr.remove(child)
    pgNum = OxmlElement("w:pgNumType")
    pgNum.set(qn("w:start"), str(start_num))
    sectPr.append(pgNum)


# ---------------------------------------------------------------------------
# Typography & Template Box Primitives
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
        r = p.add_run(text)
        _fmt_run(r, size=size, bold=bold, italic=italic, font_name=font_name)
    return p


def add_rich_para(
    container,
    segments: list[tuple[str, bool, bool]],
    *,
    size: float = 11.0,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before: float = 0.0,
    space_after: float = 5.0,
    line_spacing: float = 1.15,
    left_indent_cm: float = 0.0,
    first_line_cm: float = 0.0,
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
    for txt, is_b, is_i in segments:
        r = p.add_run(txt)
        _fmt_run(r, size=size, bold=is_b, italic=is_i)
    return p


def add_bullet(container, lead_bold: str, body: str, size: float = 10.5, space_after: float = 3.0, align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = container.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.left_indent = Cm(0.65)
    pf.first_line_indent = Cm(-0.35)
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.15
    r0 = p.add_run("\u2022  ")
    _fmt_run(r0, size=size, bold=True)
    if lead_bold:
        r1 = p.add_run(lead_bold)
        _fmt_run(r1, size=size, bold=True)
    r2 = p.add_run(body)
    _fmt_run(r2, size=size)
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
    r0 = p.add_run(f"{num}. ")
    _fmt_run(r0, size=size, bold=True)
    if lead_bold:
        r1 = p.add_run(lead_bold)
        _fmt_run(r1, size=size, bold=True)
    r2 = p.add_run(body)
    _fmt_run(r2, size=size)
    return p


def add_equation_line(container, eq_text: str, eq_num: str, width_cm: float = 15.2) -> None:
    """Clean borderless 2-column equation row: centered formula + right-aligned (n)."""
    tbl = container.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borderless(tbl)
    _set_table_width_cm(tbl, width_cm)
    c0, c1 = tbl.rows[0].cells
    c0.width = Cm(width_cm - 1.5)
    c1.width = Cm(1.5)
    _set_cell_margins(c0, top=40, bottom=40, left=40, right=40)
    _set_cell_margins(c1, top=40, bottom=40, left=20, right=20)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(1)
    p0.paragraph_format.space_after = Pt(1)
    r0 = p0.add_run(eq_text)
    _fmt_run(r0, size=10.5, italic=False, font_name="Cambria Math")
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(1)
    p1.paragraph_format.space_after = Pt(1)
    r1 = p1.add_run(f"({eq_num})")
    _fmt_run(r1, size=10.5)
    _set_row_cant_split(tbl.rows[0])


def add_template_standalone_box(doc: Document, title: str, instruction_lines: list[str], width_cm: float = 15.92) -> None:
    """Standalone blue-header template box (PETUNJUK, A, B, C, I, J, K)."""
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, color=HEX_BORDER, sz="6", inside_h="6", inside_v="6")
    _set_table_width_cm(tbl, width_cm)

    c0 = tbl.cell(0, 0)
    c0.width = Cm(width_cm)
    _set_cell_shading(c0, HEX_BLUE_HDR)
    _set_cell_margins(c0, top=60, bottom=60, left=110, right=110)
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    p0.paragraph_format.keep_with_next = True
    r0 = p0.add_run(title)
    _fmt_run(r0, size=11.5, bold=True)
    _set_row_cant_split(tbl.rows[0])

    c1 = tbl.cell(1, 0)
    c1.width = Cm(width_cm)
    _set_cell_margins(c1, top=70, bottom=70, left=110, right=110)
    for idx, ln in enumerate(instruction_lines):
        p = c1.paragraphs[0] if idx == 0 else c1.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2.5 if idx < len(instruction_lines) - 1 else 0)
        p.paragraph_format.line_spacing = 1.12
        if ln.startswith("  "):
            p.paragraph_format.left_indent = Cm(0.65)
            p.paragraph_format.first_line_indent = Cm(-0.40)
            ln_clean = ln.strip()
        else:
            ln_clean = ln
        r = p.add_run(ln_clean)
        _fmt_run(r, size=10.0)


def create_outer_section_box(doc: Document, title: str, intro_text: str | None = None, width_cm: float = 15.92):
    """Outer bordered template section (D, E, F, G, H) returning the body cell for sub-boxes & content."""
    tbl = doc.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, color=HEX_BORDER, sz="6", inside_h="6", inside_v="6")
    _set_table_width_cm(tbl, width_cm)

    c0 = tbl.cell(0, 0)
    c0.width = Cm(width_cm)
    _set_cell_shading(c0, HEX_BLUE_HDR)
    _set_cell_margins(c0, top=60, bottom=60, left=110, right=110)
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    p0.paragraph_format.keep_with_next = True
    r0 = p0.add_run(title)
    _fmt_run(r0, size=11.5, bold=True)
    _set_row_cant_split(tbl.rows[0])

    body_cell = tbl.cell(1, 0)
    body_cell.width = Cm(width_cm)
    _set_cell_margins(body_cell, top=80, bottom=90, left=110, right=110)
    p_init = body_cell.paragraphs[0]
    if intro_text:
        p_init.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_init.paragraph_format.space_before = Pt(0)
        p_init.paragraph_format.space_after = Pt(6)
        p_init.paragraph_format.line_spacing = 1.12
        r = p_init.add_run(intro_text)
        _fmt_run(r, size=10.0)
    else:
        p_init.paragraph_format.space_before = Pt(0)
        p_init.paragraph_format.space_after = Pt(2)
    return body_cell


def add_green_subbox(body_cell, sub_title: str, instruction_text: str, width_cm: float = 15.35) -> None:
    """Green-headed nested template instruction box (D.1..H.2) inside an outer section box."""
    tbl = body_cell.add_table(rows=2, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, color=HEX_BORDER, sz="5", inside_h="5", inside_v="5")
    _set_table_width_cm(tbl, width_cm)

    c0 = tbl.cell(0, 0)
    c0.width = Cm(width_cm)
    _set_cell_shading(c0, HEX_GREEN_HDR)
    _set_cell_margins(c0, top=45, bottom=45, left=100, right=100)
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    p0.paragraph_format.keep_with_next = True
    r0 = p0.add_run(sub_title)
    _fmt_run(r0, size=10.5, bold=True)
    _set_row_cant_split(tbl.rows[0])

    c1 = tbl.cell(1, 0)
    c1.width = Cm(width_cm)
    _set_cell_margins(c1, top=55, bottom=55, left=100, right=100)
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    p1.paragraph_format.line_spacing = 1.10
    r1 = p1.add_run(instruction_text)
    _fmt_run(r1, size=9.8)
    _set_row_cant_split(tbl.rows[1])

    # Small spacer before filled answer
    sp = body_cell.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(3)


def add_data_table(
    container,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    col_aligns: list[WD_ALIGN_PARAGRAPH] | None = None,
    font_size: float = 9.0,
) -> None:
    p_cap = add_para(
        container,
        caption,
        size=10.0,
        bold=False,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=5.0,
        space_after=4.0,
        keep_with_next=True,
    )
    _ = p_cap
    tbl = container.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_booktabs(tbl)
    _set_table_width_cm(tbl, sum(col_widths_cm))

    # Header row
    hdr_row = tbl.rows[0]
    _set_row_header(hdr_row)
    _set_row_cant_split(hdr_row)
    for j, htxt in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, HEX_TBL_HEAD)
        _set_cell_margins(cell, top=55, bottom=55, left=65, right=65)
        p = cell.paragraphs[0]
        p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(htxt)
        _fmt_run(r, size=font_size, bold=True)

    # Data rows
    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        _set_row_cant_split(row)
        for j, val in enumerate(rdata):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if i % 2 == 1:
                _set_cell_shading(cell, HEX_ZEBRA)
            _set_cell_margins(cell, top=45, bottom=45, left=65, right=65)
            p = cell.paragraphs[0]
            p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(str(val))
            _fmt_run(r, size=font_size)

    sp = container.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_figure_block(container, img_path: Path, caption: str, width_cm: float = 14.6) -> None:
    p_img = container.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Cm(width_cm))

    add_para(
        container,
        caption,
        size=9.8,
        italic=False,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0.0,
        space_after=6.0,
    )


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


# ---------------------------------------------------------------------------
# Main Report Builder
# ---------------------------------------------------------------------------
def build_report() -> Path:
    df1 = pd.read_csv(TAB_DIR / "table1_iem_models.csv")
    df2 = pd.read_csv(TAB_DIR / "table2_kz_saga_stability.csv")
    df3 = pd.read_csv(TAB_DIR / "table3_cai_wenji_inverse.csv")
    df4 = pd.read_csv(TAB_DIR / "table4_audio_metrics.csv")

    doc = Document()

    # Configure default Normal style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = FONT_NAME
    normal_style.font.size = Pt(11)

    # -----------------------------------------------------------------------
    # SECTION 1: COVER PAGE (Page 1 of template, no page number)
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
    add_para(doc, "LAPORAN AKHIR", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    add_para(doc, "Pengolahan Sinyal Digital", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36)
    add_para(
        doc,
        "ANALISIS KESTABILAN DAN FUNGSI TRANSFER DOMAIN-Z\n"
        "PADA PEMROSESAN SUARA DIGITAL IN-EAR MONITOR\n"
        "(KZ SAGA BALANCED VS HARMONIC EMPIRE CAI WENJI)",
        size=13,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.35,
        space_after=84,
    )

    add_para(doc, "Disusun oleh:", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    cov_tbl = doc.add_table(rows=3, cols=2)
    cov_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borderless(cov_tbl)
    _set_table_width_cm(cov_tbl, 9.0)
    members_cov = [
        ("Ariq Yusran", "25031554070"),
        ("Gilang Hidayat", "25031554123"),
        ("Renaldo Agatha S.", "25031554211"),
    ]
    for i, (nm, nim) in enumerate(members_cov):
        c0, c1 = cov_tbl.rows[i].cells
        c0.width = Cm(5.5)
        c1.width = Cm(3.5)
        _set_cell_margins(c0, top=25, bottom=25, left=40, right=40)
        _set_cell_margins(c1, top=25, bottom=25, left=40, right=40)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.space_after = Pt(0)
        _fmt_run(p0.add_run(nm), size=11)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p1.paragraph_format.space_after = Pt(0)
        _fmt_run(p1.add_run(nim), size=11)

    add_para(doc, "", space_before=36, space_after=0)
    add_para(doc, "Dosen Pengampu:", size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    add_para(doc, "[Nama Dosen Pengampu]", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=120)

    add_para(
        doc,
        "Program Studi S1 Sains Data\n"
        "Fakultas Matematika dan Ilmu Pengetahuan Alam\n"
        "Universitas Negeri Surabaya\n"
        "2026",
        size=12,
        bold=False,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line_spacing=1.25,
        space_after=0,
    )

    # -----------------------------------------------------------------------
    # SECTION 2: CONTENT PAGES (numbered starting from 1 at bottom center)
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
    p_ftr.paragraph_format.space_before = Pt(0)
    p_ftr.paragraph_format.space_after = Pt(0)
    _add_page_number_field(p_ftr)

    # -----------------------------------------------------------------------
    # PETUNJUK PENGISIAN (preserved intact per rule #1)
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "PETUNJUK PENGISIAN",
        [
            "Proposal project akhir disusun dengan memperhatikan ketentuan berikut.",
            "  1. Mahasiswa hanya diperkenankan mengisi di tempat yang telah disediakan sesuai dengan petunjuk pengisian dan tidak diperkenankan melakukan modifikasi template atau penghapusan di setiap bagian.",
            "  2. Penulisan harus menggunakan bahasa Indonesia ilmiah, jelas, dan konsisten.",
            "  3. Setiap tabel, gambar, dan persamaan harus diberi nomor serta dirujuk dalam uraian.",
            "  4. Setiap sumber yang dikutip harus dicantumkan dalam daftar pustaka.",
            "  5. Hasil analisis harus didasarkan pada data dan proses yang benar-benar dilakukan.",
            "  6. Kode program lengkap atau informasi teknis tambahan dapat ditempatkan pada lampiran.",
            "  7. Ketentuan jumlah halaman, format berkas, dan bentuk pengumpulan mengikuti arahan dosen pengampu.",
        ],
    )
    add_para(doc, "", space_before=0, space_after=8)

    # -----------------------------------------------------------------------
    # A. JUDUL PROJECT
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "A. JUDUL PROJECT",
        [
            "Tuliskan judul project secara ringkas, spesifik, dan mencerminkan permasalahan yang dikaji serta pendekatan Sains Data yang digunakan."
        ],
    )
    add_para(
        doc,
        "Analisis Kestabilan dan Fungsi Transfer Domain-Z pada Pemrosesan Suara Digital In-Ear Monitor: Studi Komparatif KZ Saga Balanced dan Harmonic Empire Cai Wenji",
        size=11,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=6,
        space_after=10,
    )

    # -----------------------------------------------------------------------
    # B. IDENTITAS TIM DAN PEMBAGIAN TUGAS
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "B. IDENTITAS TIM DAN PEMBAGIAN TUGAS",
        [
            "Tuliskan identitas seluruh anggota tim dan uraikan tanggung jawab masing-masing anggota secara jelas."
        ],
    )
    add_data_table(
        doc,
        "Tabel 1. Identitas dan pembagian tugas anggota tim",
        ["No.", "Nama Lengkap", "NIM", "Tanggung Jawab"],
        [
            [
                "1",
                "Ariq Yusran",
                "25031554070",
                "Ketua Kelompok & Signal/Data Engineer: perumusan masalah, akuisisi dan normalisasi data FR Squiglink serta preset AutoEq, penyusunan kerangka laporan, dan koordinasi progres.",
            ],
            [
                "2",
                "Gilang Hidayat",
                "25031554123",
                "DSP Algorithm Developer & Presenter Video: pemodelan fungsi transfer H(z) 7-band biquad, implementasi uji kestabilan PEQ (SOS vs Direct Form), analisis sistem invers G(z) = 1/H(z), simulasi konvolusi audio, dan perekaman narasi video.",
            ],
            [
                "3",
                "Renaldo Agatha S.",
                "25031554211",
                "Visualizer, Animator & Technical Writer: perancangan grafik 300 DPI (Gambar 1–5), animasi pergerakan pole-zero dan spektrum, pengembangan dashboard Streamlit, penyuntingan video UAS, serta finalisasi laporan akhir.",
            ],
        ],
        col_widths_cm=[1.1, 3.6, 2.8, 8.42],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.JUSTIFY,
        ],
        font_size=9.5,
    )
    add_para(doc, "", space_before=0, space_after=4)

    # -----------------------------------------------------------------------
    # C. RINGKASAN
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "C. RINGKASAN",
        [
            "Tuliskan ringkasan project yang mencakup latar belakang permasalahan, tujuan, sumber atau karakteristik data, metode yang digunakan, serta hasil utama yang diperoleh. Ringkasan harus memberikan gambaran menyeluruh mengenai project secara singkat."
        ],
    )
    add_para(
        doc,
        "Pemrosesan suara digital pada In-Ear Monitor (IEM), seperti penerapan Parametric Equalizer (PEQ) berantai maupun koreksi invers respons frekuensi, memerlukan jaminan kestabilan Bounded-Input Bounded-Output (BIBO) agar keluaran audio tidak mengalami ringing berkepanjangan ataupun meledak secara eksponensial. Proyek ini bertujuan memodelkan karakteristik akustik dua IEM single dynamic driver nyata—KZ Saga Balanced dan Harmonic Empire Cai Wenji—ke dalam fungsi transfer rasional domain-Z H(z), mengevaluasi pengaruh struktur implementasi serta kuantisasi koefisien pada PEQ 10-band, dan menganalisis syarat kestabilan sistem invers G(z) = 1/H(z). Data riil diperoleh dari satu rig pengukuran yang sama pada basis data Fernanda Gunsan Squiglink (688 dan 689 titik frekuensi, 20 Hz–20 kHz, normalisasi 0 dB pada 1 kHz), profil resmi 10-band AutoEq KZ Saga (preamp −3,6 dB), serta klip audio musik publik 48 kHz (librosa/data). Metodologi mencakup empat eksperimen komputasional di Python: (1) pemodelan cascade 7 biquad orde 14 dengan least squares dan pemetaan pole-zero, (2) uji stres Gain/Q dan kuantisasi 16-bit Q14 antara Second-Order Sections (SOS) dan Direct Form orde 20, (3) pembalikan sistem G(z) = 1/H(z) pada kasus minimum-phase, non-minimum-phase (pantulan all-pass pita 7007 Hz), dan regularisasi G_reg(z), serta (4) verifikasi konvolusi LTI dan simulasi pemfilteran audio 48 kHz. Hasil menunjukkan kedua model IEM sangat presisi (RMSE 0,15 dB dan 0,43 dB), stabil BIBO (max|p| = 0,9937 dan 0,9944), dan bersifat minimum-phase. Pada Eksperimen 2, arsitektur SOS tetap stabil pada kuantisasi 16-bit Q14 (max|p| = 0,9978) maupun Extreme-Q 30× (max|p| = 0,9997, group delay 70,32 ms), sedangkan Direct Form orde 20 gagal total pada Q×3 (max|p| = 1,0220, peak 8,52×10¹³⁷) dan 16-bit Q14 (max|p| = 1,4261, peak = ∞). Pada Eksperimen 3, invers G_min memulihkan audio secara eksak (MSE 3,12×10⁻²⁸, Spectral RMSE 0,00 dB), sedangkan pantulan zero ke |z| = 1,1134 membuat G_nmp meledak, namun dapat dipulihkan kembali oleh G_reg (max|p| = 0,9913, galat target datar 0,36 dB).",
        size=10.5,
        space_before=6,
        space_after=10,
    )

    # -----------------------------------------------------------------------
    # D. PENDAHULUAN
    # -----------------------------------------------------------------------
    d_body = create_outer_section_box(
        doc,
        "D. PENDAHULUAN",
        "Bagian pendahuluan menjelaskan konteks permasalahan dan alasan project perlu dilakukan. Bagian ini sekurang-kurangnya mencakup latar belakang, rumusan masalah, tujuan project.",
    )

    add_green_subbox(
        d_body,
        "D.1. Latar Belakang",
        "Jelaskan konteks permasalahan yang dikaji, kondisi atau fenomena yang melatarbelakanginya, serta alasan pemanfaatan pendekatan Sains Data untuk membantu memahami atau menyelesaikan permasalahan tersebut.",
    )
    add_para(
        d_body,
        "In-Ear Monitor (IEM) merupakan perangkat transduser audio ringkas yang digunakan secara luas pada pemantauan studio, produksi musik, dan konsumsi audio harian. Meskipun dua IEM menggunakan arsitektur driver yang sama—yaitu single dynamic driver—karakteristik suara yang dihasilkan dapat berbeda signifikan akibat perbedaan desain ruang akustik, nozzle, peredam, serta tuning respons frekuensi (Frequency Response/FR). Untuk memodifikasi karakter bunyi atau mengoreksi ketidakrataan kurva FR, perangkat lunak audio dan chip Digital Signal Processing (DSP) modern menerapkan filter digital berupa Parametric Equalizer (PEQ) berantai maupun filter koreksi invers [1], [5].",
        size=10.5,
        space_after=5,
    )
    add_para(
        d_body,
        "Dalam kajian Pengolahan Sinyal Digital (PSD), filter digital dimodelkan sebagai sistem Linear Time-Invariant (LTI) diskrit dengan fungsi transfer rasional domain-Z, H(z) [1], [2]. Agar pemrosesan audio aman bagi pendengar dan perangkat keras, sistem wajib memenuhi syarat kestabilan Bounded-Input Bounded-Output (BIBO), yaitu seluruh pole berada di dalam lingkaran satuan (|p_k| < 1) untuk sistem kausal. Pada praktiknya, dua sumber kegagalan numerik dan matematis sering terjadi: pertama, penggabungan banyak pita equalizer ke dalam satu polinomial Direct Form berorde tinggi atau pembulatan koefisien fixed-point (16-bit) dapat melempar pole keluar lingkaran satuan sehingga amplitudo meledak; kedua, pembalikan fungsi alih menjadi sistem invers G(z) = 1/H(z) menukar posisi zero milik H(z) menjadi pole milik G(z), sehingga keberadaan zero di luar lingkaran satuan (non-minimum-phase) pasti mengakibatkan sistem invers kausal tidak stabil [1], [4].",
        size=10.5,
        space_after=5,
    )
    add_para(
        d_body,
        "Pendekatan Sains Data komputasional sangat dibutuhkan untuk menjembatani teori Transformasi-Z dengan data akustik nyata. Dengan mengolah kurva FR terukur dari basis data terbuka (Squiglink) dan profil PEQ resmi (AutoEq) melalui optimasi numerik least squares di Python, parameter fungsi transfer orde tinggi, pergeseran pole-zero, norma peluruhan respons impuls, hingga dampaknya pada sinyal audio musik 48 kHz dapat diukur secara objektif, terukur, dan reproducible. Proyek ini membandingkan dua IEM nyata—KZ Saga Balanced dan Harmonic Empire Cai Wenji—untuk membuktikan secara empiris batas aman arsitektur filter dan stabilisasi sistem invers di domain-Z.",
        size=10.5,
        space_after=7,
    )

    add_green_subbox(
        d_body,
        "D.2. Rumusan Masalah",
        "Rumuskan pertanyaan atau permasalahan utama yang akan dijawab melalui project. Rumusan masalah harus spesifik, dapat dianalisis, dan sesuai dengan data yang tersedia.",
    )
    add_numbered_item(
        d_body,
        1,
        "Pemodelan Fungsi Transfer H(z): ",
        "Seberapa akurat kurva respons frekuensi terukur KZ Saga Balanced dan Harmonic Empire Cai Wenji dapat dimodelkan sebagai rantai filter biquad IIR orde 14 dalam domain-Z, serta bagaimana posisi awal pole dan zero kedua model terhadap lingkaran satuan |z| = 1?",
    )
    add_numbered_item(
        d_body,
        2,
        "Kestabilan PEQ Berantai (SOS vs Direct Form): ",
        "Apa pemicu pergeseran pole mendekati hingga melewati lingkaran satuan pada filter PEQ 10-band AutoEq KZ Saga saat Q-factor/Gain dinaikkan atau koefisien dikuantisasi ke 16-bit Q14, serta bagaimana perbandingan ketahanan arsitektur Second-Order Sections (SOS) dibandingkan Direct Form orde 20?",
    )
    add_numbered_item(
        d_body,
        3,
        "Kestabilan Sistem Invers G(z) = 1/H(z): ",
        "Kapan pembalikan fungsi transfer G(z) = 1/H(z) pada Cai Wenji tetap stabil (minimum-phase) dan kapan ia berubah menjadi tidak stabil (non-minimum-phase), serta bagaimana efektivitas refleksi pole dan regularisasi G_reg(z) dalam memulihkan kestabilan?",
    )
    add_numbered_item(
        d_body,
        4,
        "Verifikasi Konvolusi dan Dampak Audio Nyata: ",
        "Apakah keluaran pemfilteran audio musik riil 48 kHz melalui konvolusi langsung y[n] = x[n] * h[n] ekuivalen secara numerik dengan implementasi sosfilt, dan bagaimana perbedaan kuantitatif (MSE, SNR, Spectral RMSE) antara skenario stabil, ringing, dan divergen?",
    )
    add_para(d_body, "", space_after=4)

    add_green_subbox(
        d_body,
        "D.3. Tujuan",
        "Tuliskan tujuan yang ingin dicapai. Setiap tujuan harus berkaitan langsung dengan rumusan masalah dan dapat ditinjau berdasarkan hasil project.",
    )
    add_numbered_item(
        d_body,
        1,
        "",
        "Memodelkan data FR riil KZ Saga Balanced dan Harmonic Empire Cai Wenji menjadi fungsi transfer H(z) 7-band biquad orde 14 dengan galat RMSE < 0,5 dB serta memetakan pole-zero awalnya terhadap lingkaran satuan.",
    )
    add_numbered_item(
        d_body,
        2,
        "",
        "Mengevaluasi dan membandingkan kestabilan, fenomena ringing (norma l1 dan group delay), serta ketahanan kuantisasi 16-bit Q14 antara arsitektur SOS dan Direct Form orde 20 pada preset PEQ 10-band KZ Saga.",
    )
    add_numbered_item(
        d_body,
        3,
        "",
        "Membuktikan secara komputasional pengaruh sifat minimum-phase dan non-minimum-phase terhadap ROC dan kestabilan sistem invers G(z) = 1/H(z) pada Cai Wenji dibandingkan KZ Saga, serta merancang invers teregularisasi G_reg(z) yang stabil.",
    )
    add_numbered_item(
        d_body,
        4,
        "",
        "Memverifikasi ekuivalensi konvolusi LTI pada klip audio musik 48 kHz, mengukur metrik MSE/SNR/Spectral RMSE seluruh skenario, serta menyediakan luaran kode reproducible, grafik 300 DPI, dashboard Streamlit, dan video edukasi.",
    )

    add_para(doc, "", space_before=0, space_after=8)

    # -----------------------------------------------------------------------
    # E. LANDASAN TEORI DAN STUDI LITERATUR
    # -----------------------------------------------------------------------
    e_body = create_outer_section_box(
        doc,
        "E. LANDASAN TEORI DAN STUDI LITERATUR",
        "Bagian ini memuat konsep, teori, algoritma, dan hasil penelitian terdahulu yang relevan dengan permasalahan dan metode yang digunakan.",
    )

    add_green_subbox(
        e_body,
        "E.1. Studi Literatur dan Penelitian Terdahulu",
        "Uraikan beberapa sumber ilmiah yang relevan. Jelaskan hubungan sumber tersebut dengan project serta posisi pendekatan yang digunakan dibandingkan dengan pendekatan terdahulu.",
    )
    add_para(
        e_body,
        "Kerangka teoretis analisis sistem diskrit, Transformasi-Z, Region of Convergence (ROC), kestabilan BIBO, serta dekomposisi sistem fase minimum dan all-pass dirumuskan secara baku oleh Oppenheim & Schafer [1] serta Proakis & Manolakis [2]. Kedua literatur tersebut menegaskan bahwa sensitivitas akar polinomial penyebut terhadap galat kuantisasi meningkat drastis pada realisasi Direct Form berorde tinggi, sehingga struktur bertingkat Second-Order Sections (SOS) menjadi standar industri untuk filter IIR orde tinggi [1], [2].",
        size=10.5,
        space_after=5,
    )
    add_para(
        e_body,
        "Pada ranah pemrosesan audio digital, Bristow-Johnson merumuskan Audio EQ Cookbook [3] yang menyediakan persamaan analitis filter biquad digital (peaking, low-shelf, dan high-shelf) berbasis transformasi bilinear yang menjadi fondasi hampir seluruh Parametric Equalizer modern. Smith [4] selanjutnya menguraikan analisis bidang-Z, group delay, serta implikasi zero di luar lingkaran satuan terhadap ketidakstabilan sistem invers audio. Di sisi data akustik terbuka, proyek AutoEq yang dikembangkan Pasanen [5] memanfaatkan kurva pengukuran FR dari komunitas Squiglink [6] untuk mengoptimasi koreksi EQ 10-band menuju target akustik tertentu. Berbeda dari penggunaan AutoEq yang umumnya berhenti pada evaluasi kurva magnitudo target, proyek ini melangkah lebih dalam dengan menganalisis kestabilan numerik domain-Z (pergeseran pole, sensitivitas Direct Form 16-bit Q14, ringing group delay, serta konstruksi all-pass non-minimum-phase pada sistem invers) dan memvalidasinya langsung pada sinyal audio musik riil [7].",
        size=10.5,
        space_after=7,
    )

    add_green_subbox(
        e_body,
        "E.2. Konsep dan Teori Pendukung",
        "Jelaskan konsep, teori, formulasi matematis, dan prinsip kerja metode atau algoritma yang relevan dengan permasalahan project.",
    )
    add_para(
        e_body,
        "1) Transformasi-Z dan Fungsi Transfer Sistem LTI: Sinyal audio digital direpresentasikan sebagai barisan sampel waktu diskrit x[n]. Transformasi-Z bilateral memetakan sinyal waktu diskrit ke bidang kompleks z sebagaimana dinyatakan pada Persamaan (1), sedangkan sistem LTI dengan respons impuls h[n] mengubah operasi konvolusi waktu diskrit menjadi perkalian aljabar dengan fungsi transfer rasional H(z) pada Persamaan (2) [1], [2].",
        size=10.5,
        space_after=3,
    )
    add_equation_line(e_body, "X(z) = \u03a3 x[n] z\u207b\u207f    (n = \u2212\u221e \u2026 +\u221e)", "1")
    add_equation_line(
        e_body,
        "H(z) = Y(z) / X(z) = (\u03a3 b\u2096 z\u207b\u1d4f) / (1 + \u03a3 a\u2096 z\u207b\u1d4f) = K \u00b7 \u03a0(z \u2212 z\u2096) / \u03a0(z \u2212 p\u2096)",
        "2",
    )
    add_para(
        e_body,
        "Akar pembilang z\u2096 disebut zero (membuat H(z) = 0), sedangkan akar penyebut p\u2096 disebut pole (membuat H(z) = \u221e). Himpunan nilai z yang membuat deret pada Persamaan (1) konvergen disebut Region of Convergence (ROC) [1].",
        size=10.5,
        space_before=2,
        space_after=5,
    )
    add_para(
        e_body,
        "2) Syarat Kestabilan BIBO, Kausalitas, dan Ringing: Suatu sistem LTI bersifat stabil BIBO jika dan hanya jika respons impulsnya terjumlahkan mutlak (norma \u2113\u2081 berhingga), yang di bidang-Z ekuivalen dengan ROC memuat lingkaran satuan |z| = 1 (Persamaan (3)). Untuk sistem kausal (ROC di luar pole terjauh, |z| > max|p\u2096|), syarat kestabilan BIBO menyederhana menjadi seluruh pole berada ketat di dalam lingkaran satuan (Persamaan (4)) [1], [2]. Apabila |p\u2096| mendekati 1 dari dalam, respons impuls p\u2096\u207f meluruh sangat lambat dengan konstanta waktu peluruhan \u2248 1/(1 \u2212 |p\u2096|) sampel sehingga menimbulkan efek dering (ringing) dan lonjakan group delay [4].",
        size=10.5,
        space_after=3,
    )
    add_equation_line(e_body, "Stabil BIBO  \u21d4  \u03a3 |h[n]| < \u221e  \u21d4  |z| = 1 \u2282 ROC", "3")
    add_equation_line(e_body, "Kausal & Stabil BIBO  \u21d4  max |p\u2096| < 1", "4")

    add_para(
        e_body,
        "3) Filter Biquad RBJ, SOS vs Direct Form, dan Kuantisasi Q14: Filter PEQ 10-band dibentuk dari 10 seksi biquad orde-2 (RBJ Audio EQ Cookbook [3]) berantai yang totalnya berorde 20. Pada arsitektur Second-Order Sections (SOS), H(z) dievaluasi sebagai perkalian seksi orde-2 terpisah (Persamaan (5)), sehingga setiap pasangan pole hanya bergantung pada dua koefisien (a\u2081, a\u2082). Sebaliknya, pada Direct Form, seluruh seksi dikalikan menjadi satu polinomial penyebut orde 20 sehingga pembulatan kecil pada kuantisasi 16-bit fixed-point Q14 (resolusi 2\u207b\u00b9\u2074) atau Q-factor tinggi memicu perpindahan akar keluar lingkaran satuan [1], [2].",
        size=10.5,
        space_before=2,
        space_after=3,
    )
    add_equation_line(
        e_body,
        "H_SOS(z) = \u03a0 [(b\u2080,\u1d62 + b\u2081,\u1d62 z\u207b\u00b9 + b\u2082,\u1d62 z\u207b\u00b2) / (1 + a\u2081,\u1d62 z\u207b\u00b9 + a\u2082,\u1d62 z\u207b\u00b2)]",
        "5",
    )

    add_para(
        e_body,
        "4) Sistem Invers G(z) = 1/H(z) dan Sifat Minimum-Phase: Pembalikan fungsi transfer G(z) = 1/H(z) menukar pembilang dan penyebut, sehingga zero milik H(z) menjadi pole milik G(z) (Persamaan (6)). Oleh karena itu, invers kausal yang stabil hanya ada apabila H(z) bersifat minimum-phase (seluruh pole dan zero berada di dalam |z| < 1). Jika suatu pasangan zero dipantulkan ke luar lingkaran (|z\u2080| > 1) melalui faktor all-pass, magnitudo |H(e^(j\u03c9))| tidak berubah, tetapi invers kausal G_nmp(z) memiliki pole di luar lingkaran sehingga meledak. Stabilisasi G_reg(z) dilakukan dengan memantulkan kembali pole tak stabil ke konjugat resiprokalnya (1/p\u2096*, sehingga |p_baru| = 1/|p\u2096| < 1) disertai regularisasi batas radius pole [1], [4].",
        size=10.5,
        space_before=2,
        space_after=3,
    )
    add_equation_line(
        e_body,
        "G(z) = 1 / H(z) = (1 / K) \u00b7 \u03a0(z \u2212 p\u2096) / \u03a0(z \u2212 z\u2096)   \u21d2   Pole G(z) = Zero H(z)",
        "6",
    )

    doc.add_page_break()

    # -----------------------------------------------------------------------
    # F. DATA DAN METODOLOGI
    # -----------------------------------------------------------------------
    f_body = create_outer_section_box(
        doc,
        "F. DATA DAN METODOLOGI",
        "Jelaskan tahapan pelaksanaan project secara sistematis sehingga proses analisis dapat dipahami dan, jika memungkinkan, direproduksi oleh pembaca.",
    )

    add_green_subbox(
        f_body,
        "F.1. Sumber dan Deskripsi Data",
        "Jelaskan asal data, cara memperoleh data, periode pengamatan (jika ada), jumlah observasi, jumlah variabel atau fitur, serta karakteristik penting lainnya. Cantumkan tautan atau informasi sumber data apabila tersedia. Perhatikan izin penggunaan dan privasi data.",
    )
    add_para(
        f_body,
        "Seluruh data yang digunakan dalam proyek ini merupakan data pengukuran sinyal dan akustik publik (open-access) yang tidak memuat data pribadi sensitif. Pengunduhan dilakukan secara otomatis dan reproducible melalui modul src/download_data.py. Ringkasan spesifikasi seluruh dataset dirangkum pada Tabel 2.",
        size=10.5,
        space_after=4,
    )
    add_data_table(
        f_body,
        "Tabel 2. Spesifikasi sumber data riil yang digunakan dalam proyek",
        ["Jenis Data", "Sumber Publik", "Jumlah Observasi / Fitur", "Karakteristik Utama"],
        [
            [
                "FR KZ Saga Balanced",
                "fernandagunsan.squig.link (REW V5.31.3) [6]",
                "688 titik (L & R), 2 variabel: Frekuensi (Hz), SPL (dB)",
                "Rentang 20 Hz–20 kHz, single dynamic driver, target utama IEM 1.",
            ],
            [
                "FR KZ Saga Bass (Pembanding)",
                "fernandagunsan.squig.link (REW V5.31.3) [6]",
                "688 titik (L & R), 2 variabel: Frekuensi (Hz), SPL (dB)",
                "Varian pembanding satu seri pada Eksperimen 1 (validasi kurva).",
            ],
            [
                "FR Harmonic Empire Cai Wenji",
                "fernandagunsan.squig.link (REW V5.31.3) [6]",
                "689 titik (L & R), 2 variabel: Frekuensi (Hz), SPL (dB)",
                "Rentang 20 Hz–20 kHz, single dynamic driver, target utama IEM 2.",
            ],
            [
                "Preset PEQ 10-Band KZ Saga",
                "github.com/jaakkopasanen/AutoEq [5]",
                "10 filter biquad (LSC, PK, HSC) + preamp −3,6 dB",
                "Parameter fc (105 Hz–10 kHz), gain (dB), dan Q-factor resmi.",
            ],
            [
                "Audio Musik Riil",
                "github.com/librosa/data (Choice/Nutcracker) [7]",
                "384.000 sampel (8 detik @ 48.000 Hz, mono)",
                "Klip musik riil dinormalisasi ke −3 dBFS untuk simulasi konvolusi.",
            ],
        ],
        col_widths_cm=[3.2, 4.1, 3.8, 4.25],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
        ],
        font_size=8.8,
    )

    add_green_subbox(
        f_body,
        "F.2. Eksplorasi dan Persiapan Data",
        "Jelaskan proses pemeriksaan kualitas data, eksplorasi awal, penanganan data hilang atau duplikat, transformasi, pengkodean, normalisasi, atau tahapan preprocessing lainnya. Jelaskan alasan setiap proses yang dilakukan.",
    )
    add_para(
        f_body,
        "Tahap persiapan data meliputi: (1) pembersihan header komentar REW serta pengecekan nilai hilang (NaN) dan duplikasi titik frekuensi; (2) perataan kanal kiri dan kanan (L dan R) untuk memperoleh kurva respons frekuensi representatif setiap IEM dari rig pengukuran yang identik sehingga perbandingan antar-IEM bebas bias perangkat ukur; (3) normalisasi level amplitudo seluruh kurva FR terhadap acuan 0 dB pada frekuensi 1 kHz agar perbedaan karakter bass, midrange, dan treble terlihat objektif; serta (4) penyeragaman frekuensi sampling audio masukan ke fs = 48.000 Hz (mono, 32/64-bit float, puncak dinormalisasi ke −3 dBFS atau ~0,708) agar konsisten dengan laju sampling rancangan seluruh filter biquad digital.",
        size=10.5,
        space_after=6,
    )

    add_green_subbox(
        f_body,
        "F.3. Metode Analisis",
        "Jelaskan bagaimana metode atau algoritma diterapkan dalam project, meliputi tahapan implementasi, konfigurasi, parameter yang digunakan, serta prosedur eksperimen yang dilakukan.",
    )
    add_para(
        f_body,
        "Prosedur eksperimen diimplementasikan secara modular pada Python 3.13 (NumPy, SciPy, Matplotlib, SoundFile) melalui src/iem_dsp.py, src/run_experiments.py, dan notebook utama analisis_kestabilan_iem_domain_z.ipynb, terbagi menjadi empat eksperimen berurutan:",
        size=10.5,
        space_after=4,
    )
    add_numbered_item(
        f_body,
        1,
        "Eksperimen 1 (Pemodelan H(z) & Peta Pole-Zero): ",
        "Kurva FR terukur (30 Hz–16 kHz, grid logaritmik) di-fit menggunakan cascade 7 biquad RBJ (orde 14, total 14 pole dan 14 zero) dengan optimasi nonlinear scipy.optimize.least_squares untuk meminimalkan selisih magnitudo (dB). Seluruh pole dan zero dihitung dari matriks SOS (signal.sos2zpk) dan dipetakan terhadap lingkaran satuan |z| = 1.",
    )
    add_numbered_item(
        f_body,
        2,
        "Eksperimen 2 (Uji Stres PEQ 10-Band KZ Saga): ",
        "Profil resmi AutoEq 10-band KZ Saga dibangun dalam dua struktur matematis yang setara: Second-Order Sections (SOS) dan Direct Form (b, a orde 20 via signal.sos2tf). Sebelas skenario diuji meliputi kondisi normal float64, peningkatan Gain (2,5×), peningkatan Q-factor (5×, 15×, 30× pada SOS; 3× pada Direct Form), serta kuantisasi koefisien fixed-point 24-bit (Q22) dan 16-bit (Q14).",
    )
    add_numbered_item(
        f_body,
        3,
        "Eksperimen 3 (Sistem Invers G(z) = 1/H(z) Cai Wenji vs KZ Saga): ",
        "Dibentuk tiga varian sistem invers Cai Wenji: (a) invers langsung minimum-phase G_min(z) = 1/H_CW(z), (b) invers non-minimum-phase G_nmp(z) = 1/H_CW,nmp(z) yang dibentuk dengan memantulkan sepasang zero kompleks pada pita treble 7007 Hz ke luar lingkaran satuan melalui faktor all-pass tanpa mengubah kurva magnitudo FR, dan (c) invers teregularisasi G_reg(z) yang memantulkan kembali pole tak stabil ke dalam lingkaran (1/p*) dengan batas radius r_max = 0,95. Hasil dibandingkan dengan invers minimum-phase G_min KZ Saga.",
    )
    add_numbered_item(
        f_body,
        4,
        "Eksperimen 4 (Verifikasi Konvolusi & Simulasi Audio 48 kHz): ",
        "Keluaran pemfilteran audio musik riil 48 kHz melalui konvolusi langsung y[n] = x[n] * h[n] (4096 tap) diverifikasi terhadap scipy.signal.sosfilt. Selanjutnya disimulasikan 8 skenario audio keluaran .wav (dengan soft-limiting tanh khusus untuk klip pemutaran tak stabil agar aman bagi speaker) beserta ekstraksi spektrum Power Spectral Density (Welch) dan metrik galat.",
    )
    add_para(f_body, "", space_after=4)

    add_green_subbox(
        f_body,
        "F.4. Evaluasi",
        "Jelaskan bagaimana keberhasilan metode atau hasil analisis dinilai. Sebutkan metrik evaluasi, prosedur pengujian, skenario pembanding, atau kriteria keberhasilan yang digunakan beserta alasan pemilihannya.",
    )
    add_para(
        f_body,
        "Keberhasilan pemodelan dan keamanan filter dinilai menggunakan kombinasi metrik domain-Z, domain waktu, dan domain frekuensi: (1) Fit RMSE (dB) untuk akurasi model H(z) terhadap kurva FR asli (target < 0,5 dB); (2) Radius pole maksimum max|p_k| dan margin kestabilan (1 − max|p_k|) sebagai kriteria mutlak kestabilan BIBO (stabil jika max|p_k| < 1); (3) Radius zero maksimum max|z_k| untuk menguji sifat minimum-phase (syarat kestabilan invers); (4) Norma l1 respons impuls ||h||_1 = \u03a3|h[n]| dan group delay maksimum (ms) untuk mengukur keparahan ringing; serta (5) Peak amplitude, Mean Squared Error (MSE), Signal-to-Noise Ratio (SNR, dB), dan Spectral RMSE (dB) pada keluaran audio 48 kHz.",
        size=10.5,
        space_after=6,
    )

    add_green_subbox(
        f_body,
        "F.5. Diagram Alir Project",
        "Sertakan diagram alir yang menggambarkan tahapan project dari identifikasi masalah hingga evaluasi dan interpretasi hasil. Berikan keterangan yang cukup agar setiap tahapan dapat dipahami.",
    )
    add_para(
        f_body,
        "Alur pelaksanaan proyek secara menyeluruh—mulai dari akuisisi data FR riil Squiglink, pemodelan fungsi transfer H(z) 7-band biquad, percabangan dua trek pengujian kestabilan bidang-Z (PEQ berantai KZ Saga dan sistem invers Cai Wenji), simulasi konvolusi audio 48 kHz, hingga penyusunan luaran visualisasi dan laporan—disajikan pada Gambar 1.",
        size=10.5,
        space_after=4,
    )
    add_figure_block(
        f_body,
        FIG_DIR / "fig0_diagram_alur_pengerjaan.png",
        "Gambar 1: Diagram alir pelaksanaan project",
        width_cm=14.6,
    )

    add_para(doc, "", space_before=0, space_after=8)

    # -----------------------------------------------------------------------
    # G. HASIL DAN PEMBAHASAN
    # -----------------------------------------------------------------------
    g_body = create_outer_section_box(
        doc,
        "G. HASIL DAN PEMBAHASAN",
        "Sajikan hasil pelaksanaan project dan pembahasannya. Hasil harus disajikan secara objektif melalui uraian, tabel, grafik, visualisasi, atau ukuran evaluasi yang sesuai.",
    )

    add_green_subbox(
        g_body,
        "G.1. Hasil Eksplorasi dan Pengolahan Data",
        "Sajikan temuan penting dari eksplorasi data dan hasil tahapan persiapan data. Jelaskan karakteristik atau pola data yang relevan dengan permasalahan.",
    )
    add_para(
        g_body,
        "Eksplorasi kurva FR terukur yang telah dinormalisasi pada 0 dB @ 1 kHz (Gambar 2a) memperlihatkan perbedaan karakter akustik yang tegas antara kedua IEM meskipun sama-sama memakai single dynamic driver. KZ Saga Balanced memiliki penguatan sub-bass hingga +10,1 dB pada rentang 20–50 Hz, diikuti puncak pinna gain di sekitar 3 kHz (+8,8 dB) serta resonansi treble sempit di ~8,5 kHz. Sementara itu, Harmonic Empire Cai Wenji menampilkan bass lebih moderat (+6,8 dB pada 40 Hz), puncak vokal/upper-midrange lebih rendah frekuensinya di ~2,2 kHz (+7,7 dB), serta penurunan (dip) cukup dalam di sekitar 10 kHz (−7,5 dB). Puncak dan lembah tajam pada area treble inilah yang secara matematis menuntut filter biquad dengan Q-factor relatif tinggi sehingga meletakkan pole dan zero dekat dengan lingkaran satuan.",
        size=10.5,
        space_after=6,
    )

    add_green_subbox(
        g_body,
        "G.2. Hasil Analisis",
        "Sajikan hasil penerapan metode atau algoritma. Sertakan tabel, grafik, visualisasi, atau keluaran lain yang relevan. Jelaskan hasil utama yang diperoleh.",
    )

    # --- Eksperimen 1 ---
    add_para(g_body, "1. Hasil Eksperimen 1: Pemodelan Fungsi Transfer H(z) dan Peta Pole-Zero", size=10.5, bold=True, space_before=2, space_after=3)
    add_para(
        g_body,
        "Hasil optimasi fitting 7-band biquad (orde 14) terhadap kurva FR terukur dirangkum pada Tabel 3 dan divisualisasikan pada Gambar 2. Kedua model IEM utama mencapai galat fitting sangat rendah (0,15 dB untuk KZ Saga Balanced dan 0,43 dB untuk Cai Wenji), dengan seluruh 14 pole dan 14 zero berada ketat di dalam lingkaran satuan (max|p| \u2264 0,9944 dan max|z| \u2264 0,9935).",
        size=10.5,
        space_after=4,
    )
    rows_t3 = []
    for _, r in df1.iterrows():
        rows_t3.append([
            str(r["model_iem"]),
            f"{int(r['jumlah_biquad'])} ({int(r['jumlah_pole'])}/{int(r['jumlah_zero'])})",
            _fmt_num(float(r["fit_rmse_db"]), 2),
            _fmt_num(float(r["max_pole_mag"]), 4),
            _fmt_num(float(r["max_zero_mag"]), 4),
            _fmt_num(float(r["l1_norm_h"]), 2),
            str(r["status_kestabilan"]),
        ])
    add_data_table(
        g_body,
        "Tabel 3. Ringkasan hasil pemodelan fungsi transfer H(z) 7-band biquad (Eksperimen 1)",
        ["Model IEM", "Biquad (P/Z)", "Fit RMSE (dB)", "max|p|", "max|z|", "||h||1", "Status"],
        rows_t3,
        col_widths_cm=[4.2, 2.0, 1.8, 1.65, 1.65, 1.4, 2.65],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size=8.6,
    )
    add_figure_block(
        g_body,
        FIG_DIR / "fig1_iem_fr_and_pole_zero.png",
        "Gambar 2: Hasil Eksperimen 1 — (a) kurva FR terukur Squiglink, (b) validasi fitting 7-band biquad, (c) peta pole-zero H_KZ(z), dan (d) peta pole-zero H_CW(z).",
        width_cm=14.6,
    )

    # --- Eksperimen 2 ---
    add_para(g_body, "2. Hasil Eksperimen 2: Kestabilan PEQ 10-Band KZ Saga (SOS vs Direct Form)", size=10.5, bold=True, space_before=4, space_after=3)
    add_para(
        g_body,
        "Pengujian 11 skenario variasi Gain/Q dan kuantisasi koefisien pada preset AutoEq 10-band KZ Saga disajikan pada Tabel 4 dan Gambar 3. Arsitektur SOS mempertahankan kestabilan BIBO pada seluruh skenario termasuk kuantisasi 16-bit Q14 (max|p| = 0,99783) maupun Extreme-Q 30× + Gain 2,5× (max|p| = 0,99970, namun memicu ringing panjang dengan group delay 70,32 ms). Sebaliknya, arsitektur Direct Form orde 20 langsung gagal (tidak stabil) ketika Q dinaikkan 3× (max|p| = 1,02198, peak audio 8,52×10¹³⁷) atau ketika dikuantisasi ke 16-bit Q14 (max|p| = 1,42613, peak = \u221e sejak t \u2248 0,6 ms).",
        size=10.5,
        space_after=4,
    )
    rows_t4 = []
    for _, r in df2.iterrows():
        rows_t4.append([
            str(r["skenario"]),
            str(r["kuantisasi_bits"]),
            _fmt_num(float(r["max_pole_mag"]), 5),
            _fmt_num(float(r["l1_norm_h"]), 2),
            _fmt_num(float(r["max_gd_ms"]), 2),
            _fmt_num(float(r["peak_audio_out"]), 3),
            "Stabil" if bool(r["audio_stabil"]) else "Tak Stabil",
        ])
    add_data_table(
        g_body,
        "Tabel 4. Perbandingan kestabilan PEQ 10-band KZ Saga pada struktur SOS vs Direct Form (Eksperimen 2)",
        ["Skenario PEQ", "Presisi", "max|p|", "||h||1", "GD Maks (ms)", "Peak Audio", "Status"],
        rows_t4,
        col_widths_cm=[5.2, 1.9, 1.7, 1.5, 1.65, 1.7, 1.7],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size=8.2,
    )
    add_figure_block(
        g_body,
        FIG_DIR / "fig2_kz_saga_peq_stability.png",
        "Gambar 3: Hasil Eksperimen 2 — (a) respons frekuensi PEQ KZ Saga, (b) pergeseran pole SOS vs Direct Form 16-bit, (c) respons impuls h[n] meluruh vs ringing vs divergen, dan (d) perbandingan max|p| antar struktur.",
        width_cm=14.6,
    )

    # --- Eksperimen 3 ---
    add_para(g_body, "3. Hasil Eksperimen 3: Kestabilan Sistem Invers G(z) = 1/H(z) Cai Wenji vs KZ Saga", size=10.5, bold=True, space_before=4, space_after=3)
    add_para(
        g_body,
        "Hasil pengujian sistem invers disajikan pada Tabel 5 dan Gambar 4. Karena model awal H_CW(z) bersifat minimum-phase, invers langsung G_min(z) stabil BIBO (max|p| = 0,99132) dan meratakan respons frekuensi hingga galat 0,00 dB (identik dengan kestabilan invers pembanding G_min KZ Saga pada max|p| = 0,99351). Ketika sepasang zero kompleks pada pita 7007 Hz dipantulkan keluar lingkaran melalui filter all-pass (|z| = 0,89818 \u2192 1,11336), selisih kurva magnitudo FR hanya ~1,63×10⁻¹⁴ dB, tetapi invers kausal G_nmp(z) memiliki pole di 1,11336 > 1 sehingga respons impuls dan audionya meledak tak terhingga. Stabilisasi G_reg(z) mengembalikan kestabilan (max|p| = 0,99132) dengan galat target datar hanya 0,36 dB.",
        size=10.5,
        space_after=4,
    )
    rows_t5 = []
    for _, r in df3.iterrows():
        rows_t5.append([
            str(r["sistem"]),
            _fmt_num(float(r["max_pole_mag"]), 5),
            _fmt_num(float(r["max_zero_mag"]), 5),
            _fmt_num(float(r["flat_target_rmse_db"]), 2),
            _fmt_num(float(r["peak_audio_out"]), 3),
            str(r["status_kestabilan"]),
        ])
    add_data_table(
        g_body,
        "Tabel 5. Hasil analisis kestabilan sistem invers G(z) = 1/H(z) Cai Wenji vs KZ Saga (Eksperimen 3)",
        ["Sistem", "max|p|", "max|z|", "Flat RMSE (dB)", "Peak Audio", "Status Kestabilan"],
        rows_t5,
        col_widths_cm=[5.2, 1.75, 1.75, 1.9, 1.75, 3.0],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size=8.4,
    )
    add_figure_block(
        g_body,
        FIG_DIR / "fig3_cai_wenji_inverse_stability.png",
        "Gambar 4: Hasil Eksperimen 3 — (a) respons frekuensi awal vs hasil koreksi invers, (b) peta pole sistem invers di bidang-Z, (c) respons impuls g[n] stabil vs divergen, dan (d) perbandingan max|p| invers Cai Wenji vs KZ Saga.",
        width_cm=14.6,
    )

    # --- Eksperimen 4 ---
    add_para(g_body, "4. Hasil Eksperimen 4: Verifikasi Konvolusi LTI dan Simulasi Audio Musik 48 kHz", size=10.5, bold=True, space_before=4, space_after=3)
    add_para(
        g_body,
        "Pengujian pada klip musik riil 48 kHz (Tabel 6 dan Gambar 5) mengonfirmasi bahwa konvolusi langsung y[n] = x[n] * h[n] (4096 tap) ekuivalen dengan pemfilteran rekursif sosfilt dengan RMSE hanya 4,19×10⁻¹⁴. Pemulihan sinyal Cai Wenji menggunakan G_min menghasilkan MSE 3,12×10⁻²⁸ dan deviasi spektral 0,00 dB (identik dengan audio asli). Sebaliknya, KZ Saga Extreme-Q 30× meningkatkan deviasi spektral menjadi 8,82 dB dengan dering terdengar jelas, sedangkan Direct Form 16-bit Q14 dan invers tak stabil G_nmp menghasilkan nilai tak hingga (\u221e) sehingga gagal disimpan tanpa soft-limiter.",
        size=10.5,
        space_after=4,
    )
    rows_t6 = []
    for _, r in df4.iterrows():
        rows_t6.append([
            str(r["skenario"]),
            _fmt_num(float(r["peak_abs"]), 3),
            _fmt_num(float(r["mse_vs_original"]), 4),
            _fmt_num(float(r["snr_db_vs_original"]), 2),
            _fmt_num(float(r["spectral_rmse_db"]), 2),
            str(r["status_sistem"]),
        ])
    add_data_table(
        g_body,
        "Tabel 6. Metrik kuantitatif simulasi pemfilteran audio musik 48 kHz (Eksperimen 4)",
        ["Skenario Audio", "Peak", "MSE vs Ori", "SNR (dB)", "Spec. RMSE (dB)", "Status"],
        rows_t6,
        col_widths_cm=[5.4, 1.4, 2.1, 1.6, 2.0, 2.85],
        col_aligns=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size=8.2,
    )
    add_figure_block(
        g_body,
        FIG_DIR / "fig4_audio_simulation_comparison.png",
        "Gambar 5: Hasil Eksperimen 4 — (a) gelombang audio KZ Saga, (b) gelombang audio invers Cai Wenji, (c) perbandingan spektrum PSD Welch 20 Hz–18 kHz, dan (d) bar chart deviasi Spectral RMSE (dB).",
        width_cm=14.6,
    )

    add_green_subbox(
        g_body,
        "G.3. Evaluasi dan Interpretasi",
        "Interpretasikan hasil evaluasi berdasarkan metrik atau kriteria yang telah dijelaskan pada Bagian F.4. Jika menggunakan beberapa metode atau skenario, bandingkan hasilnya secara objektif.",
    )
    add_para(
        g_body,
        "Berdasarkan kriteria evaluasi pada Bagian F.4, seluruh target pengujian tercapai dengan perbedaan performa yang tajam antar arsitektur. Pertama, pada pemodelan H(z), galat fitting 0,15 dB (KZ Saga Balanced) dan 0,43 dB (Cai Wenji) jauh lebih kecil dari ambang batas 0,5 dB serta margin kestabilan (1 − max|p|) berada di kisaran 0,0056–0,0063, cukup lebar untuk operasi real-time. Kedua, kontras SOS melawan Direct Form membuktikan bahwa ekuivalensi aljabar tidak menjamin ekuivalensi numerik: saat Q dinaikkan 30× pada SOS, filter tetap stabil dengan ringing terkendali (||h||_1 naik dari 1,57 menjadi 9,75 dan group delay 0,52 ms \u2192 70,32 ms), sedangkan Direct Form kolaps bahkan pada Q×3 atau kuantisasi 16-bit Q14 (max|p| = 1,4261). Ketiga, perbandingan G_min, G_nmp, dan G_reg mengonfirmasi bahwa informasi magnitudo saja tidak cukup untuk memprediksi kestabilan sistem invers; dua sistem dengan magnitudo identik (selisih ~10⁻¹⁴ dB) dapat menghasilkan invers yang satu pulih sempurna (MSE 3,12×10⁻²⁸) dan yang lain meledak secara eksponensial.",
        size=10.5,
        space_after=6,
    )

    add_green_subbox(
        g_body,
        "G.4. Pembahasan",
        "Bahas makna hasil yang diperoleh dan kaitannya dengan rumusan masalah serta teori atau penelitian terdahulu. Jelaskan pula keterbatasan data, metode, maupun implementasi yang dapat memengaruhi hasil.",
    )
    add_para(
        g_body,
        "Temuan eksperimen selaras penuh dengan teori Transformasi-Z Oppenheim & Schafer [1] serta Proakis & Manolakis [2]. Sensitivitas akar polinomial penyebut orde 20 pada Direct Form menjelaskan mengapa chip DSP audio (yang kerap bekerja pada presisi fixed-point 16–24 bit) wajib mengeksekusi filter PEQ dalam bentuk cascade biquad SOS [3]. Demikian pula, trade-off antara kausalitas dan kestabilan pada G_nmp(z) merefleksikan sifat fundamental ROC di bidang-Z: apabila sebuah sistem invers memiliki pole di |z| = 1,1134, ROC kausal |z| > 1,1134 gagal memuat lingkaran satuan, sedangkan ROC yang memuat lingkaran satuan bersifat dua sisi (non-kausal) sehingga tidak dapat dijalankan secara real-time tanpa regularisasi atau pantulan pole G_reg(z) [1], [4].",
        size=10.5,
        space_after=5,
    )
    add_para(
        g_body,
        "Beberapa keterbatasan penelitian perlu dicatat secara transparan: (1) data pengukuran Squiglink yang tersedia secara terbuka hanya berupa magnitudo FR (dB) tanpa informasi fase akustik riil, sehingga model dasar dibangun dengan asumsi minimum-phase dan kondisi non-minimum-phase dikonstruksi melalui skenario pantulan all-pass terkontrol; (2) pengujian kuantisasi 16-bit Q14 dilakukan melalui simulasi pembulatan koefisien di Python, bukan eksekusi langsung pada perangkat keras mikrokontroler DSP fisik; serta (3) pada visualisasi wilayah merah Gambar 5a dan 5b, penanda awal divergensi (t = 0,6 ms dan t = 9 ms) ditetapkan secara komputasional ketika amplitudo melewati ambang batas |y[n]| > 10 atau tidak finite sebelum terus membesar hingga melampaui batas representasi float64.",
        size=10.5,
        space_after=4,
    )

    add_para(doc, "", space_before=0, space_after=8)

    # -----------------------------------------------------------------------
    # H. KESIMPULAN DAN SARAN
    # -----------------------------------------------------------------------
    h_body = create_outer_section_box(doc, "H. KESIMPULAN DAN SARAN", None)

    add_green_subbox(
        h_body,
        "H.1. Kesimpulan",
        "Tuliskan kesimpulan berdasarkan hasil dan pembahasan. Kesimpulan harus menjawab tujuan project serta menjelaskan tingkat ketercapaian setiap tujuan berdasarkan hasil analisis. Hindari menyampaikan pernyataan atau klaim yang tidak didukung oleh hasil pelaksanaan project.",
    )
    add_numbered_item(
        h_body,
        1,
        "Keberhasilan Pemodelan H(z): ",
        "Kurva FR terukur KZ Saga Balanced dan Harmonic Empire Cai Wenji berhasil dimodelkan sebagai cascade 7 biquad orde 14 dengan akurasi sangat tinggi (RMSE 0,15 dB dan 0,43 dB). Kedua model awal memenuhi syarat kestabilan BIBO (max|p| = 0,9937 dan 0,9944 < 1) serta bersifat minimum-phase (max|z| = 0,9935 dan 0,9913 < 1).",
    )
    add_numbered_item(
        h_body,
        2,
        "Keunggulan Mutlak Arsitektur SOS pada PEQ 10-Band: ",
        "Arsitektur Second-Order Sections (SOS) terbukti tangguh menjaga kestabilan baik pada kuantisasi 16-bit Q14 (max|p| = 0,9978) maupun kondisi Extreme-Q 30× + Gain 2,5× (max|p| = 0,9997, walau menimbulkan ringing dengan group delay 70,32 ms). Sebaliknya, Direct Form orde 20 runtuh pada Q×3 (max|p| = 1,0220, peak 8,52×10¹³⁷) dan kuantisasi 16-bit Q14 (max|p| = 1,4261, peak = \u221e).",
    )
    add_numbered_item(
        h_body,
        3,
        "Syarat Kestabilan Sistem Invers G(z) = 1/H(z): ",
        "Sistem invers kausal hanya stabil jika sistem asal bersifat minimum-phase (G_min Cai Wenji max|p| = 0,9913 dan G_min KZ Saga max|p| = 0,9935, galat datar 0,00 dB). Pantulan sepasang zero pita 7007 Hz ke luar lingkaran satuan (|z| = 1,1134) mempertahankan magnitudo identik, namun membuat G_nmp meledak. Pendekatan refleksi pole dan regularisasi G_reg(z) berhasil memulihkan kestabilan (max|p| = 0,9913) dengan galat datar hanya 0,36 dB.",
    )
    add_numbered_item(
        h_body,
        4,
        "Validasi Konvolusi dan Audio Nyata: ",
        "Simulasi pada klip musik riil 48 kHz membuktikan ekuivalensi konvolusi langsung 4096 tap dengan sosfilt (RMSE 4,19×10⁻¹⁴) serta pemulihan eksak G_min (MSE 3,12×10⁻²⁸, Spectral RMSE 0,00 dB), sekaligus memperdengarkan kontras nyata antara audio bersih, ringing (8,82 dB), dan ledakan filter tak stabil.",
    )
    add_para(h_body, "", space_after=4)

    add_green_subbox(
        h_body,
        "H.2. Saran",
        "Tuliskan saran untuk perbaikan atau pengembangan project selanjutnya, misalnya penambahan data, pengembangan metode, perbaikan proses analisis, atau penerapan pada konteks yang lebih luas.",
    )
    add_numbered_item(
        h_body,
        1,
        "Pengukuran Respons Impuls dan Fase Riil: ",
        "Penelitian selanjutnya disarankan menggunakan data pengukuran sweep akustik lengkap (magnitudo dan fase) menggunakan coupler IEC 60318-4 agar keberadaan komponen non-minimum-phase alami pada rongga IEM dapat diidentifikasi langsung tanpa konstruksi sintetis.",
    )
    add_numbered_item(
        h_body,
        2,
        "Implementasi pada Perangkat Keras DSP: ",
        "Uji kuantisasi fixed-point 16-bit dan 24-bit dapat diperluas ke implementasi waktu nyata pada prosesor DSP atau mikrokontroler audio (seperti ARM Cortex-M4F / ESP32) untuk mengamati limit cycle dan derau kuantisasi perangkat keras.",
    )
    add_numbered_item(
        h_body,
        3,
        "Perluasan Objek IEM Multi-Driver: ",
        "Perbandingan dapat diperluas pada IEM hybrid multi-driver (Dynamic + Balanced Armature) yang memiliki jaringan crossover akustik/elektrik sehingga rentan memunculkan pergeseran fase kompleks di sekitar frekuensi crossover.",
    )

    add_para(doc, "", space_before=0, space_after=8)

    # -----------------------------------------------------------------------
    # I. DAFTAR PUSTAKA
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "I. DAFTAR PUSTAKA",
        [
            "Cantumkan hanya sumber yang benar-benar dikutip dalam laporan. Gunakan gaya sitasi nomor dan terapkan secara konsisten. Pastikan seluruh kutipan dalam teks memiliki pasangan dalam daftar pustaka. Gunakan Mendeley atau Zotero jika memungkinkan."
        ],
    )
    refs = [
        "[1] A. V. Oppenheim dan R. W. Schafer, Discrete-Time Signal Processing, Edisi ke-3. Upper Saddle River, NJ: Prentice Hall, 2010.",
        "[2] J. G. Proakis dan D. G. Manolakis, Digital Signal Processing: Principles, Algorithms, and Applications, Edisi ke-4. Upper Saddle River, NJ: Pearson Prentice Hall, 2007.",
        "[3] R. Bristow-Johnson, \"Cookbook Formulae for Audio Equalizer Biquad Filter Coefficients,\" Audio EQ Cookbook, W3C Audio Working Group / Music-DSP, 2005. Tersedia: https://webaudio.github.io/Audio-EQ-Cookbook/audio-eq-cookbook.html",
        "[4] J. O. Smith, Introduction to Digital Filters with Audio Applications. Stanford, CA: Center for Computer Research in Music and Acoustics (CCRMA), Stanford University, 2007. Tersedia: https://ccrma.stanford.edu/~jos/filters/",
        "[5] J. Pasanen, \"AutoEq: Automatic Headphone Equalization from Frequency Responses (Preset KZ Saga ParametricEQ),\" GitHub Repository, 2024. Tersedia: https://github.com/jaakkopasanen/AutoEq",
        "[6] Fernanda Gunsan, \"IEM Frequency Response Measurement Database (KZ Saga Balanced, KZ Saga Bass, & Harmonic Empire Cai Wenji — REW V5.31.3),\" Squiglink Database. Tersedia: https://fernandagunsan.squig.link/",
        "[7] B. McFee et al., \"librosa: Audio and Music Signal Analysis in Python (Sample Audio Dataset),\" Proceedings of the 14th Python in Science Conference (SciPy), hlm. 18–25, 2015. Tersedia: https://github.com/librosa/data",
    ]
    for idx, ref in enumerate(refs):
        p = add_para(
            doc,
            ref,
            size=10.0,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY,
            space_before=4.0 if idx == 0 else 0.0,
            space_after=3.5,
            left_indent_cm=0.85,
            first_line_cm=-0.85,
        )
        _ = p

    add_para(doc, "", space_before=0, space_after=8)

    # -----------------------------------------------------------------------
    # J. LAMPIRAN
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "J. LAMPIRAN",
        [
            "Lampiran dapat memuat informasi pendukung yang diperlukan untuk menjelaskan atau mereproduksi project, antara lain:",
            "  1. Tautan repositori kode program atau notebook.",
            "  2. Kode program penting yang tidak disajikan pada bagian utama.",
            "  3. Dokumentasi tambahan, konfigurasi eksperimen, atau hasil analisis pendukung.",
            "  4. Informasi tambahan mengenai data, sepanjang tidak melanggar privasi atau ketentuan penggunaan data.",
        ],
    )
    add_para(doc, "1. Tautan Luaran Proyek (Repositori, Notebook, & Video Edukasi)", size=10.5, bold=True, space_before=6, space_after=3)
    add_bullet(doc, "Repositori GitHub & Notebook Reproducible: ", "psd-iem-stability (berisi notebooks/analisis_kestabilan_iem_domain_z.ipynb, direktori src/, dan dashboard interaktif app/streamlit_app.py) — [Tautan GitHub Kelompok 9].", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_bullet(doc, "Video Edukasi Beranimasi UAS (Google Drive, 1920×1080, 09:54): ", VIDEO_DRIVE_URL, align=WD_ALIGN_PARAGRAPH.LEFT)

    add_para(doc, "2. Struktur Modul Kode Program & Konfigurasi Eksperimen", size=10.5, bold=True, space_before=5, space_after=3)
    add_bullet(doc, "src/download_data.py: ", "Pengunduhan otomatis kurva FR Squiglink (REW V5.31.3), parsing preset AutoEq 10-band KZ Saga, dan pemuatan sampel audio 48 kHz.")
    add_bullet(doc, "src/iem_dsp.py: ", "Implementasi filter biquad RBJ, fitting 7-band least squares, kuantisasi fixed-point Q14/Q22, konstruksi sistem invers (G_min, G_nmp, G_reg), serta perhitungan metrik kestabilan dan audio.")
    add_bullet(doc, "src/run_experiments.py & notebooks/analisis_kestabilan_iem_domain_z.ipynb: ", "Eksekusi penuh Eksperimen 1–4, penyimpanan tabel CSV (table1–table4), grafik 300 DPI (fig1–fig4), serta 8 file audio .wav.")
    add_bullet(doc, "app/streamlit_app.py: ", "Aplikasi web interaktif Streamlit untuk menggeser parameter Gain/Q secara langsung, memantau pergerakan pole di bidang-Z, dan memutar perbandingan audio before–after.")

    add_para(doc, "3. Daftar Keluaran File Audio Simulasi (.wav, 48 kHz)", size=10.5, bold=True, space_before=5, space_after=3)
    add_para(
        doc,
        "Delapan berkas audio simulasi disimpan pada direktori outputs/audio/: (1) 01_original.wav, (2) 02_kz_saga_balanced.wav, (3) 03_kz_saga_autoeq_sos_stable.wav, (4) 04_kz_saga_extreme_q_ringing.wav, (5) 05_kz_saga_directform_unstable.wav (soft-limited untuk pengaman speaker; nilai mentah = \u221e), (6) 06_cai_wenji_analog.wav, (7) 07_cai_wenji_inverse_stable.wav, dan (8) 08_cai_wenji_inverse_nmp_unstable.wav (soft-limited untuk pengaman speaker).",
        size=10.0,
        space_after=5,
    )

    if PHOTO_PATH.exists():
        add_para(doc, "4. Dokumentasi Diskusi Pengerjaan Kelompok 9", size=10.5, bold=True, space_before=5, space_after=3, keep_with_next=True)
        add_figure_block(
            doc,
            PHOTO_PATH,
            "Gambar 6: Dokumentasi sesi diskusi dan implementasi proyek PSD Kelompok 9 (3 Desember 2026).",
            width_cm=11.0,
        )

    add_para(doc, "", space_before=0, space_after=6)

    # -----------------------------------------------------------------------
    # K. PERNYATAAN PEMANFAATAN AI
    # -----------------------------------------------------------------------
    add_template_standalone_box(
        doc,
        "K. PERNYATAAN PEMANFAATAN AI",
        [
            "Jelaskan apakah dan bagaimana teknologi Artificial Intelligence (AI) digunakan dalam pelaksanaan proyek ini. Apabila menggunakan AI, uraikan jenis alat atau platform yang digunakan, tujuan pemanfaatan, serta bagian pekerjaan yang dibantu oleh AI."
        ],
    )
    add_para(
        doc,
        "Dalam pelaksanaan proyek akhir ini, tim penyusun memanfaatkan alat bantu berbasis Artificial Intelligence (AI) secara transparan, terbatas, dan bertanggung jawab sebagai asisten teknis pendamping:",
        size=10.5,
        space_before=6,
        space_after=4,
    )
    add_bullet(
        doc,
        "Jenis Alat / Platform AI yang Digunakan: ",
        "Asisten pengkodean dan penulisan berbasis Large Language Model (Google Antigravity / Gemini).",
    )
    add_bullet(
        doc,
        "Tujuan Pemanfaatan: ",
        "Mempercepat penyusunan kerangka kode Python yang bersih dan modular, membantu debugging pustaka visualisasi (Matplotlib/Pillow/FFmpeg) serta Streamlit, dan membantu perapian tata bahasa ilmiah laporan sesuai pedoman template.",
    )
    add_bullet(
        doc,
        "Bagian Pekerjaan yang Dibantu AI: ",
        "Pembuatan boilerplate skrip visualisasi grafik 300 DPI, rendering animasi/kompositing slide video edukasi, serta pemformatan dokumen DOCX sesuai template resmi.",
    )
    add_bullet(
        doc,
        "Verifikasi dan Tanggung Jawab Penuh Tim: ",
        "Seluruh perumusan masalah, pemilihan dua IEM uji, pengambilan data riil Squiglink dan AutoEq, eksekusi komputasi eksperimen di lingkungan Python, pengecekan kebenaran matematis seluruh persamaan dan angka tabel, perekaman narasi presentasi video, serta interpretasi hasil akhir sepenuhnya diperiksa, divalidasi, dan menjadi tanggung jawab akademis anggota Kelompok 9.",
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Saved DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")
    return OUT_DOCX


if __name__ == "__main__":
    build_report()
