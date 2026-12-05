from copy import deepcopy
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

path = Path(r'deliverables\ePACedula_Concept-Note_PSCXI.docx')
doc = Document(path)
source = next((p for p in doc.paragraphs if p.text.startswith('The first institutional customer is the Municipal Government of Aborlan')), None)
if source is None:
    raise SystemExit('Could not locate the existing Target Market/Beneficiaries paragraph.')

sections = [
    ('Primary paying customer. ', 'The initial institutional customer is the Municipal Government of Aborlan, which may procure the system for shared operations across its 19 barangays. Aborlan is the proposed pilot and baseline-study site; it is the starting market, not the system’s limit.'),
    ('Primary users and beneficiaries. ', 'Barangay staff review applications, record and confirm payments, and issue digital CTC PDFs within their assigned jurisdictions. Municipal administrators use a centralized registry to oversee all offices, generate reports, and maintain audit logs. Residents can submit applications online, track request status, and verify certificates. PSA’s 2024 population count of 39,972 indicates potential service-area reach; it is not a count of eligible Cedula applicants or expected annual transactions. Pilot rollout should include staff guidance for residents who need help using online intake.'),
    ('Expansion customers. ', 'After validation in Aborlan, ePACedula could be adapted for municipalities in Palawan and nearby provinces with comparable workflows, followed by cities and LGUs elsewhere in the Philippines. Its shared registry and verification framework may also support other local-government services, such as permits, clearances, and community tax certificate processes. Each expansion would require fit assessment, local authorization, procurement, and validation of demand.'),
]

def set_content(paragraph, lead, body):
    p = paragraph._p
    for child in list(p):
        if child.tag != qn('w:pPr'):
            p.remove(child)
    r = paragraph.add_run(lead)
    r.bold = True
    paragraph.add_run(body)

set_content(source, *sections[0])
last = source
for lead, body in sections[1:]:
    new_xml = deepcopy(source._p)
    last._p.addnext(new_xml)
    from docx.text.paragraph import Paragraph
    new_para = Paragraph(new_xml, source._parent)
    set_content(new_para, lead, body)
    last = new_para

doc.save(path)
reopened = Document(path)
paras = [p.text for p in reopened.paragraphs]
start = next(i for i,t in enumerate(paras) if t.startswith('Primary paying customer.'))
actual = paras[start:start+3]
if len(actual) != 3 or any('Startup Challenge' in x for x in actual):
    raise SystemExit('Post-save content verification failed.')
print('UPDATED', path.resolve())
for text in actual: print(text)
