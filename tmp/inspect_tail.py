from docx import Document
for path in [r'deliverables\ePACedula_Concept-Note_PSCXI.docx',r'tmp\concept-note-fill\layout-candidate.docx']:
 print('\nDOC',path)
 d=Document(path)
 for p in d.paragraphs[-7:]:
  f=p.paragraph_format
  print(repr(p.text), 'break',f.page_break_before,'keepnext',f.keep_with_next,'keeplines',f.keep_together,'runs',[(r.text, [(e.tag.split('}')[-1],e.text) for e in r._r.xpath('./w:rPr/*')]) for r in p.runs])
 print('sections',len(d.sections))
