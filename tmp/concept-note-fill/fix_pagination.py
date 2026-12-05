from __future__ import annotations

import os
import zipfile
from pathlib import Path

from lxml import etree


OUTPUT = Path(r"C:\Users\Darrell Cabañal\OneDrive\Desktop\Aziz 2027\Programming\Attendance Systems\ePACedula\deliverables\ePACedula_Concept-Note_PSCXI.docx")
TEMP = OUTPUT.with_name("ePACedula_Concept-Note_PSCXI.layout.tmp.docx")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}

with zipfile.ZipFile(OUTPUT, "r") as source:
    root = etree.fromstring(source.read("word/document.xml"))
    paragraphs = root.find("w:body", NS).findall("w:p", NS)
    if len(paragraphs) != 40:
        raise ValueError(f"Expected 40 body paragraphs, got {len(paragraphs)}")

    for index in [7, 10, 13, 16, 19, 22, 25, 28, 31, 34]:
        ppr = paragraphs[index].find("w:pPr", NS)
        if ppr is None:
            ppr = etree.Element(f"{{{W}}}pPr")
            paragraphs[index].insert(0, ppr)
        if ppr.find("w:keepNext", NS) is None:
            ppr.insert(0, etree.Element(f"{{{W}}}keepNext"))

    for index in [8, 11, 14, 17, 20, 23, 26, 29, 32, 35]:
        ppr = paragraphs[index].find("w:pPr", NS)
        if ppr is None:
            ppr = etree.Element(f"{{{W}}}pPr")
            paragraphs[index].insert(0, ppr)
        if ppr.find("w:keepLines", NS) is None:
            ppr.insert(0, etree.Element(f"{{{W}}}keepLines"))

    updated = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(TEMP, "w") as target:
        for info in source.infolist():
            data = updated if info.filename == "word/document.xml" else source.read(info.filename)
            target.writestr(info, data)

os.replace(TEMP, OUTPUT)
print("Added keep-with-next to all section headings and keep-together to each response paragraph.")
print("Only word/document.xml was rewritten; all other package parts were copied unchanged.")
