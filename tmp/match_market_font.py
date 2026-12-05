from docx import Document
from docx.oxml.ns import qn
path=r'deliverables\ePACedula_Concept-Note_PSCXI.docx'
doc=Document(path)
labels=('Primary paying customer.','Primary users and beneficiaries.','Expansion customers.')
changed=0
for p in doc.paragraphs:
    if p.text.startswith(labels):
        for r in p.runs:
            r.font.name='Palatino Linotype'
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:ascii'),'Palatino Linotype')
            r._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:hAnsi'),'Palatino Linotype')
        changed+=1
if changed!=3: raise SystemExit(f'Expected 3 updated paragraphs, found {changed}')
doc.save(path)
print('Matched original font on',changed,'Target Market paragraphs')
