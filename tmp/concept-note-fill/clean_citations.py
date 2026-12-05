from __future__ import annotations

import os
import zipfile
from pathlib import Path

from lxml import etree


OUTPUT = Path(r"C:\Users\Darrell Cabañal\OneDrive\Desktop\Aziz 2027\Programming\Attendance Systems\ePACedula\deliverables\ePACedula_Concept-Note_PSCXI.docx")
TEMP = OUTPUT.with_name("ePACedula_Concept-Note_PSCXI.citations.tmp.docx")
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
CHANGES = {
    14: (
        "this is a design goal, not a measured impact. UN source: https://sdgs.un.org/goals/goal16.",
        "this is a design goal, not a measured impact (United Nations Sustainable Development Goals).",
    ),
    29: (
        "Existing office processes and named competitors have not been independently verified. Validate current channels, transaction volumes, staff needs, connectivity, alternatives, and willingness to pay before final pricing or expansion. Source: PSA PSGC, Municipality of Aborlan: https://psa.gov.ph/classification/psgc/barangays/1705301000.",
        "Existing office processes and named competitors have not been independently verified, and annual Cedula demand and digital-adoption trends are unconfirmed. Validate current channels, transaction volumes, staff needs, connectivity, alternatives, and willingness to pay before final pricing or expansion.",
    ),
}

with zipfile.ZipFile(OUTPUT, "r") as source:
    root = etree.fromstring(source.read("word/document.xml"))
    body = root.find("w:body", NS)
    paragraphs = body.findall("w:p", NS)
    for index, (old, new) in CHANGES.items():
        nodes = paragraphs[index].xpath(".//w:t", namespaces=NS)
        current = "".join(node.text or "" for node in nodes)
        if len(nodes) != 1 or old not in current:
            raise AssertionError(f"Citation text did not match at paragraph {index}: {current}")
        nodes[0].text = current.replace(old, new)
    updated = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(TEMP, "w") as target:
        for info in source.infolist():
            content = updated if info.filename == "word/document.xml" else source.read(info.filename)
            target.writestr(info, content)

os.replace(TEMP, OUTPUT)
print("Replaced long raw URLs with concise source attributions and stated unverified market trends.")
