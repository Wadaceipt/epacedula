from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

path = r"deliverables\ePACedula_Concept-Note_PSCXI.docx"
doc = Document(path)

heading = next(p for p in doc.paragraphs if p.text.strip() == "FINANCIAL REQUIREMENT")
old_paragraph = next(p for p in doc.paragraphs if p.text.strip().startswith("Proposed planning request:"))
body = doc._element.body
old_paragraph_element = old_paragraph._p
heading_element = heading._p

table = doc.add_table(rows=1, cols=3)
table.autofit = False

widths = [Inches(1.72), Inches(3.00), Inches(1.05)]
for column, width in zip(table.columns, widths):
    column.width = width

heading.paragraph_format.keep_with_next = True
for cell, label in zip(table.rows[0].cells, ["Expense", "Description", "Amount"]):
    cell.text = label

rows = [
    ("Product hardening and security", "Harden the software and address security issues before the pilot.", "₱90,000"),
    ("Privacy, legal, and treasury review", "Review privacy, legal, treasury, and procurement requirements.", "₱60,000"),
    ("Staff onboarding and pilot support", "Train assigned barangay staff and support them during the 12-week pilot.", "₱75,000"),
    ("Hosting, backups, and monitoring", "Host the pilot, maintain backups, and monitor system availability.", "₱45,000"),
    ("Field evaluation", "Measure baseline and pilot results, including processing time, rework, completion, satisfaction, and staff workload.", "₱30,000"),
    ("TOTAL", "Estimated request for 12-week pilot readiness.", "₱300,000"),
]
for row_data in rows:
    cells = table.add_row().cells
    for cell, value in zip(cells, row_data):
        cell.text = value

table_element = table._tbl
body.remove(table_element)
body.insert(list(body).index(heading_element) + 1, table_element)
body.remove(old_paragraph_element)

table_properties = table_element.tblPr
table_indent = OxmlElement("w:tblInd")
table_indent.set(qn("w:w"), "720")  # align with the indented section body
table_indent.set(qn("w:type"), "dxa")
table_properties.append(table_indent)

borders = OxmlElement("w:tblBorders")
for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
    border = OxmlElement(f"w:{edge}")
    border.set(qn("w:val"), "single")
    border.set(qn("w:sz"), "4")
    border.set(qn("w:space"), "0")
    border.set(qn("w:color"), "C7D0D8")
    borders.append(border)
table_properties.append(borders)

for row_index, row in enumerate(table.rows):
    for col_index, cell in enumerate(row.cells):
        cell.width = widths[col_index]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        cell_properties = cell._tc.get_or_add_tcPr()
        margins = OxmlElement("w:tcMar")
        for side, value in (("top", "55"), ("bottom", "55"), ("start", "75"), ("end", "75")):
            margin = OxmlElement(f"w:{side}")
            margin.set(qn("w:w"), value)
            margin.set(qn("w:type"), "dxa")
            margins.append(margin)
        cell_properties.append(margins)

        if row_index == 0:
            shading = OxmlElement("w:shd")
            shading.set(qn("w:fill"), "17334F")
            cell_properties.append(shading)
        elif row_index == len(table.rows) - 1:
            shading = OxmlElement("w:shd")
            shading.set(qn("w:fill"), "EEF2F5")
            cell_properties.append(shading)

        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        if col_index == 2:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for run in paragraph.runs:
            run.font.name = "Palatino Linotype"
            run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Palatino Linotype")
            run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Palatino Linotype")
            run.font.size = Pt(8.5)
            if row_index == 0 or row_index == len(table.rows) - 1:
                run.bold = True
            if row_index == 0:
                run.font.color.rgb = RGBColor(255, 255, 255)

disclaimer = doc.add_paragraph(
    "Planning estimate only, not an approved budget or supplier quote. Confirm costs and procurement with the LGU and vendors; cost any ongoing post-pilot operating budget separately."
)
disclaimer.paragraph_format.left_indent = Inches(0.5)
disclaimer.paragraph_format.space_before = Pt(3)
disclaimer.paragraph_format.space_after = Pt(0)
for run in disclaimer.runs:
    run.font.name = "Palatino Linotype"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Palatino Linotype")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Palatino Linotype")
    run.font.size = Pt(8)
    run.italic = True
    run.font.color.rgb = RGBColor(82, 91, 101)

doc.save(path)
print("Updated Financial Requirement as an expense, description, and amount table.")
