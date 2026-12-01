"""Buat DOCX formal dari docs/LAPORAN_PROYEK.md.

Jalankan dari root proyek: python scripts/generate_report.py
Parser sengaja sederhana dan hanya bergantung pada python-docx.
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE = BASE_DIR / "docs" / "LAPORAN_PROYEK.md"
OUTPUT = BASE_DIR / "docs" / "LAPORAN_PROYEK.docx"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, end])


def add_inline(paragraph, text: str) -> None:
    """Dukung **tebal** dan `kode` tanpa membawa markup ke DOCX."""
    text = text.replace("  ", " ").strip()
    token_pattern = re.compile(r"(\*\*.*?\*\*|`.*?`)")
    position = 0
    for match in token_pattern.finditer(text):
        if match.start() > position:
            paragraph.add_run(text[position : match.start()])
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        else:
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Courier New"
            run.font.size = Pt(9)
        position = match.end()
    if position < len(text):
        paragraph.add_run(text[position:])


def add_code_paragraph(document: Document, code: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.left_indent = Cm(0.4)
    paragraph.paragraph_format.right_indent = Cm(0.4)
    run = paragraph.add_run(code if code else " ")
    run.font.name = "Courier New"
    run.font.size = Pt(8.5)
    p_pr = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F1F5F9")
    p_pr.append(shading)


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_table_separator(line: str) -> bool:
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def add_table(document: Document, lines: list[str]) -> None:
    rows = [split_table_row(line) for line in lines if not is_table_separator(line)]
    if not rows:
        return
    column_count = max(len(row) for row in rows)
    table = document.add_table(rows=len(rows), cols=column_count)
    table.style = "Table Grid"
    table.autofit = True
    for row_index, row in enumerate(rows):
        for column_index in range(column_count):
            cell = table.cell(row_index, column_index)
            text = row[column_index] if column_index < len(row) else ""
            paragraph = cell.paragraphs[0]
            add_inline(paragraph, text)
            for run in paragraph.runs:
                run.font.size = Pt(8.5)
                if row_index == 0:
                    run.bold = True
            if row_index == 0:
                set_cell_shading(cell, "DBEAFE")
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def configure_document(document: Document) -> None:
    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.5)

    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size in [("Title", 20), ("Subtitle", 14), ("Heading 1", 15), ("Heading 2", 12), ("Heading 3", 11)]:
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(15, 23, 42)
        style.font.bold = True

    header = section.header.paragraphs[0]
    header.text = "Peta UMKM & Kampus Indonesia — Laporan Proyek"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(100, 116, 139)
    add_page_number(section.footer.paragraphs[0])

    document.core_properties.title = "Laporan Proyek Peta UMKM dan Kampus Indonesia"
    document.core_properties.subject = "Python, Streamlit, Folium, K-Means, dan rekomendasi lokasi"
    document.core_properties.author = "[Nama Mahasiswa]"
    document.core_properties.keywords = "peta digital, Streamlit, Folium, UMKM, kampus, K-Means"


def add_cover(document: Document, lines: list[str]) -> None:
    document.add_paragraph("\n\n")
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            paragraph = document.add_paragraph(style="Title")
            add_inline(paragraph, line[2:])
        elif line.startswith("## "):
            paragraph = document.add_paragraph(style="Subtitle")
            add_inline(paragraph, line[3:])
        elif line.startswith(">"):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_before = Pt(18)
            run = paragraph.add_run(line.lstrip("> "))
            run.italic = True
            run.font.size = Pt(9)
        else:
            paragraph = document.add_paragraph()
            add_inline(paragraph, line)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_page_break()


def generate() -> Path:
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    try:
        content_start = lines.index("# ABSTRAK")
    except ValueError as exc:
        raise RuntimeError("Penanda '# ABSTRAK' tidak ditemukan pada sumber laporan.") from exc

    document = Document()
    configure_document(document)
    add_cover(document, lines[:content_start])

    index = content_start
    in_code = False
    first_content_heading = True
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if stripped.startswith("```"):
            in_code = not in_code
            index += 1
            continue
        if in_code:
            add_code_paragraph(document, line)
            index += 1
            continue
        if not stripped:
            index += 1
            continue

        if stripped.startswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            add_table(document, table_lines)
            continue

        if stripped.startswith("#"):
            match = re.match(r"^(#{1,3})\s+(.*)$", stripped)
            if match:
                hashes, title = match.groups()
                level = len(hashes)
                if level == 1 and not first_content_heading:
                    document.add_page_break()
                paragraph = document.add_heading(level=min(level, 3))
                add_inline(paragraph, title)
                if level == 1:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                first_content_heading = False
                index += 1
                continue

        if stripped.startswith(">"):
            paragraph = document.add_paragraph(style="Intense Quote")
            add_inline(paragraph, stripped.lstrip("> "))
        elif re.match(r"^[-*]\s+", stripped):
            paragraph = document.add_paragraph(style="List Bullet")
            add_inline(paragraph, re.sub(r"^[-*]\s+", "", stripped))
        elif re.match(r"^\d+\.\s+", stripped):
            paragraph = document.add_paragraph(style="List Number")
            add_inline(paragraph, re.sub(r"^\d+\.\s+", "", stripped))
        else:
            paragraph = document.add_paragraph()
            add_inline(paragraph, stripped)
        index += 1

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    output_path = generate()
    print(f"DOCX berhasil dibuat: {output_path}")
