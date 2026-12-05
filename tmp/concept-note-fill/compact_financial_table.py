from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

path = r"deliverables\ePACedula_Concept-Note_PSCXI.docx"
doc = Document(path)

paragraphs = list(doc.paragraphs)
start = next(i for i, p in enumerate(paragraphs) if p.text.strip() == "BUSINESS MODEL")
end = next(i for i, p in enumerate(paragraphs) if p.text.strip() == "FINANCIAL REQUIREMENT")
for paragraph in paragraphs[start + 1 : end]:
    if not paragraph.text.strip():
        paragraph._element.getparent().remove(paragraph._element)

table = doc.tables[0]
table.cell(5, 1).text = "Measure the pilot against baseline on processing time, rework, completion, satisfaction, and workload."
disclaimer = next(p for p in doc.paragraphs if p.text.strip().startswith("Planning estimate only,"))
disclaimer.text = "Planning estimate only, not an approved budget or quote. Confirm costs and procurement with the LGU; cost post-pilot operations separately."
for run in disclaimer.runs:
    run.font.name = "Palatino Linotype"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Palatino Linotype")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Palatino Linotype")
    run.font.size = Pt(8)
    run.italic = True
    run.font.color.rgb = RGBColor(82, 91, 101)

for row in table.rows:
    for cell in row.cells:
        cell_properties = cell._tc.get_or_add_tcPr()
        margins = cell_properties.find(qn("w:tcMar"))
        if margins is None:
            margins = OxmlElement("w:tcMar")
            cell_properties.append(margins)
        for side in ("top", "bottom"):
            margin = margins.find(qn(f"w:{side}"))
            if margin is None:
                margin = OxmlElement(f"w:{side}")
                margins.append(margin)
            margin.set(qn("w:w"), "30")
            margin.set(qn("w:type"), "dxa")
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.line_spacing = 1.0
            for run in paragraph.runs:
                run.font.name = "Palatino Linotype"
                run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Palatino Linotype")
                run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Palatino Linotype")
                run.font.size = Pt(8)

header_properties = table.rows[0]._tr.get_or_add_trPr()
repeat_header = OxmlElement("w:tblHeader")
repeat_header.set(qn("w:val"), "true")
header_properties.append(repeat_header)

doc.save(path)
print("Compacted the financial table to keep it with its heading and total.")
