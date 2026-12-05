from docx import Document
from docx.oxml.ns import qn
path=r'deliverables\ePACedula_Concept-Note_PSCXI.docx'
doc=Document(path)
body=doc._body._element
removed=0
for child in list(body)[::-1]:
    if child.tag==qn('w:sectPr'):
        continue
    if child.tag==qn('w:p') and not ''.join(child.itertext()).strip():
        # Retain one final paragraph mark before sectPr.
        trailing=[e for e in list(body) if e.tag==qn('w:p') and not ''.join(e.itertext()).strip()]
        if len(trailing)>1:
            body.remove(child); removed+=1; continue
    break
doc.save(path)
print('Removed redundant trailing blank paragraphs:',removed)
