from docx import Document
p=r'deliverables\ePACedula_Concept-Note_PSCXI.docx'
d=Document(p)
print('PARAGRAPHS',len(d.paragraphs))
for i,x in enumerate(d.paragraphs):
    t=x.text.strip()
    if t:
        print(i,repr(t),'<'+x.style.name+'>')
