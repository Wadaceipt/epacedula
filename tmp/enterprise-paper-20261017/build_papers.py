from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib, json, re, textwrap
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[2]
WORK=Path(__file__).resolve().parent
OUT=ROOT/'deliverables/academic-papers'
OUT.mkdir(parents=True,exist_ok=True)
DOWNLOADS=Path('C:/Users/Darrell Cabañal/Downloads')
FONT=Path('C:/Windows/Fonts/arial.ttf')
BOLD=Path('C:/Windows/Fonts/arialbd.ttf')
MONO=Path('C:/Windows/Fonts/consola.ttf')


def font(size,bold=False):
    return ImageFont.truetype(str(BOLD if bold else FONT),size)


def box(draw,rect,title,detail,size=30):
    x1,y1,x2,y2=rect
    draw.rounded_rectangle(rect,radius=14,fill='white',outline='#303030',width=3)
    title_lines=textwrap.wrap(title,width=max(18,int((x2-x1)/size*1.6)))
    detail_lines=textwrap.wrap(detail,width=max(24,int((x2-x1)/size*1.9)))
    y=y1+20
    for line in title_lines:
        draw.text(((x1+x2)/2,y),line,font=font(size,True),fill='black',anchor='mt');y+=size+9
    for line in detail_lines:
        draw.text(((x1+x2)/2,y+4),line,font=font(size-3),fill='black',anchor='mt');y+=size+6


def arrow(draw,start,end):
    draw.line([start,end],fill='black',width=4)
    x,y=end
    if end[1]>start[1]:
        draw.polygon([(x,y),(x-10,y-18),(x+10,y-18)],fill='black')
    else:
        draw.polygon([(x,y),(x-18,y-10),(x-18,y+10)],fill='black')


def diagram_assets():
    image=Image.new('RGB',(1500,1350),'white');d=ImageDraw.Draw(image)
    box(d,(130,20,1370,160),'Resident registration and submitted application','Profile, eligible issuing office, supporting documents and request reference',32)
    arrow(d,(750,160),(750,215))
    box(d,(130,215,1370,355),'Office review and payment confirmation','Correction or review decision; approved request and sufficient payment required',32)
    arrow(d,(750,355),(750,405));d.line([(370,405),(1130,405)],fill='black',width=4)
    arrow(d,(370,405),(370,455));arrow(d,(1130,405),(1130,455))
    box(d,(30,455,710,660),'Certificate issuance','Authorized office issues PDF; serial registry supports later validity checks',31)
    box(d,(790,455,1470,660),'Collection allocation','Actual treasury and national cost; local proceeds 50/50 for barangay or 100% direct municipal collection',31)
    arrow(d,(1130,660),(1130,715))
    box(d,(790,715,1470,920),'Treasury acknowledgment','Record received or credited amount, date, reference and receiving officer',31)
    arrow(d,(1130,920),(1130,975))
    box(d,(790,975,1470,1195),'Payment distribution view','Received amounts, partial balances, acknowledgment references and void history',31)
    box(d,(30,805,710,1055),'Support and municipal oversight','Private messages, recent activity, audit records and monthly barangay request leaders',31)
    d.text((750,1300),'Shared records connect the stages; acknowledgment entries do not transfer funds.',font=font(27),fill='black',anchor='mm')
    image.save(WORK/'workflow.png')
    image=Image.new('RGB',(1500,1030),'white');d=ImageDraw.Draw(image)
    box(d,(40,25,1460,185),'Role specific web interfaces','Resident | Barangay or municipal officer | Verifier | Administrator',34)
    arrow(d,(750,185),(750,255))
    box(d,(40,255,1460,475),'Shared Flask services and access checks','Application workflow | Payment confirmation | Issuance and verification | Support | Finance and reports',34)
    arrow(d,(750,475),(750,550))
    box(d,(40,550,1460,810),'Linked relational records','User and profile → Application and office → Payment → Allocation → Acknowledgments; application → Certificate and registry',34)
    d.text((750,880),'Local SQLite database   •   PostgreSQL deployment configuration',font=font(30),fill='black',anchor='mm')
    d.text((750,950),'Audit history, notifications and protected documents support the shared workflow.',font=font(27),fill='black',anchor='mm')
    image.save(WORK/'architecture.png')
    log=(WORK/'pytest-results.txt').read_text(encoding='utf-8-sig').strip()
    image=Image.new('RGB',(1500,285),'white');d=ImageDraw.Draw(image)
    d.rectangle((2,2,1497,282),outline='#808080',width=2)
    d.text((35,30),'Local automated validation on 17 October 2026',font=font(31,True),fill='black')
    d.text((35,95),'python -m pytest -o addopts= -q --disable-warnings',font=ImageFont.truetype(str(MONO),27),fill='black')
    for i,line in enumerate(log.splitlines()[-2:]):
        d.text((35,155+i*46),line,font=ImageFont.truetype(str(MONO),29),fill='black')
    image.save(WORK/'test-log.png')


ASSETS={
    'workflow':WORK/'workflow.png','architecture':WORK/'architecture.png',
    'screen_overview':WORK/'treasury-readable.png',
    'screen_distribution':WORK/'distribution-readable.png',
    'screen_ranking':WORK/'ranking-readable.png',
    'screen_chat':WORK/'chat-clean.png','test_log':WORK/'test-log.png',
}

CODE={
 'ranking':'''# app/services/report_service.py, monthly_request_ranking
rows = sorted(
    [{"name": name, "count": counts.get(name, 0)}
     for name in sorted(set(BARANGAYS) | set(counts))],
    key=lambda r: (-r["count"], r["name"]),
)
highest = rows[0]["count"] if rows else 0
# The function stores all names with this count as leaders.''',
 'transition':'''# app/services/cedula_service.py, transition
if new_status not in cls.TRANSITIONS.get(
        application.status, set()):
    raise InvalidTransition(
        f"Cannot change {application.status} to {new_status}")
old = application.status
application.status = new_status
application.version += 1''',
 'hash':'''# app/services/token_service.py, fingerprint
return hashlib.sha256(
    value.strip().upper().encode("utf-8")
).hexdigest()''',
}


def formatted_run(run,bold=False,italic=False,size=12,font_name='Aptos'):
    run.font.name=font_name;run.font.size=Pt(size)
    run.font.bold=bold;run.font.italic=italic;run.font.color.rgb=RGBColor(0,0,0)
    fonts=run._element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ('ascii','hAnsi','eastAsia','cs'):
        fonts.set(qn('w:'+attr),font_name)
    return run


def paragraph(doc,text='',style=None,bold=False,italic=False,keep=False):
    p=doc.add_paragraph(style=style)
    formatted_run(p.add_run(text),bold=bold,italic=italic)
    f=p.paragraph_format
    f.space_after=Pt(8);f.line_spacing=278/240
    f.keep_with_next=keep;f.widow_control=True
    return p


def heading(doc,text,level=1):
    p=paragraph(doc,text,style='Heading '+str(min(level,3)),bold=True,keep=True)
    p.paragraph_format.space_before=Pt(12 if level==1 else 8)
    return p


def title_page(doc,kind,course):
    paragraph(doc,'Western Philippines University',bold=True)
    paragraph(doc,'BSIS-2B')
    p=paragraph(doc,'ePACedula',style='Title',bold=True)
    p.paragraph_format.space_before=Pt(40)
    paragraph(doc,'Electronic Aborlan Community Tax Certificate Management and Verification System',bold=True)
    paragraph(doc,kind,bold=True)
    paragraph(doc,course)
    paragraph(doc,'Focus Area Aborlan')
    p=paragraph(doc,'Submitted by',bold=True);p.paragraph_format.space_before=Pt(32)
    paragraph(doc,'Devine Grace Mahinay')
    p=paragraph(doc,'Submitted to',bold=True);p.paragraph_format.space_before=Pt(16)
    paragraph(doc,'Hannah Mae Golez')
    paragraph(doc,'17 October 2026')
    doc.add_page_break()


def table(doc,rows):
    cols=len(rows[0]);table=doc.add_table(rows=1,cols=cols)
    table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
    # The source uses four-column academic matrices; widths are adjusted to the completed data.
    if cols==5:
        widths=[1.06,1.30,1.42,1.83,.65]
    elif cols==4:
        widths=[1.30,1.65,1.65,1.66]
    else:
        widths=[3.10,3.16] if cols==2 else [.55,2.65,3.06]
    for i,width in enumerate(widths):table.columns[i].width=Inches(width)
    for n,row in enumerate(rows):
        cells=table.rows[0].cells if n==0 else table.add_row().cells
        for i,text in enumerate(row):
            cell=cells[i];cell.width=Inches(widths[i]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4);p.paragraph_format.line_spacing=1.05
            if i==cols-1 and cols==5:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            formatted_run(p.add_run(text),bold=n==0)
            tcPr=cell._tc.get_or_add_tcPr()
            margins=OxmlElement('w:tcMar')
            for side in ('top','left','bottom','right'):
                m=OxmlElement('w:'+side);m.set(qn('w:w'),'85');m.set(qn('w:type'),'dxa');margins.append(m)
            tcPr.append(margins)
            if n==0:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E7E6E6');tcPr.append(sh)
        pr=table.rows[n]._tr.get_or_add_trPr()
        cant=OxmlElement('w:cantSplit');pr.append(cant)
        if n==0:
            repeat=OxmlElement('w:tblHeader');pr.append(repeat)
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        b=OxmlElement('w:'+edge);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
    table._tbl.tblPr.append(borders)
    paragraph(doc,'').paragraph_format.space_after=Pt(2)


def figure(doc,key):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
    p.paragraph_format.space_before=Pt(6);p.paragraph_format.space_after=Pt(6)
    with Image.open(ASSETS[key]) as source_image:
        image_width,image_height=source_image.size
    width=min(6.1,6.3*image_width/image_height)
    if key=='screen_overview':width=min(width,5.0)
    p.add_run().add_picture(str(ASSETS[key]),width=Inches(width))
    pic=p._p.xpath('.//wp:docPr')[0]
    pic.set('descr', {'workflow':'Connected application, payment, issuance and treasury process','architecture':'Role interfaces and shared service and data architecture','screen_overview':'Administrator treasury collection and balance screen','screen_distribution':'Resident payment shares and acknowledgment screen','screen_ranking':'Monthly barangay request leaders','screen_chat':'Controlled support conversation in the actual application','test_log':'Captured passing automated test output'}[key])


def content(doc,path):
    lines=path.read_text(encoding='utf-8').splitlines();i=0;in_references=False
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            data=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=[s.strip() for s in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch('[-: ]+',s) for s in row):data.append(row)
                i+=1
            table(doc,data);continue
        if line.startswith('#'):
            marks=len(line)-len(line.lstrip('#'));title=line[marks:].strip()
            in_references=bool(re.fullmatch(r'(16 )?REFERENCES',title))
            heading(doc,title,marks);i+=1;continue
        if line.startswith('{{figure:'):
            figure(doc,line[9:-2]);i+=1;continue
        if line.startswith('{{code:'):
            key=line[7:-2]
            p=doc.add_paragraph();p.paragraph_format.space_after=Pt(8);p.paragraph_format.line_spacing=1.0
            p.paragraph_format.keep_together=True
            formatted_run(p.add_run(CODE[key]),size=10,font_name='Consolas')
            i+=1;continue
        text=line;i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','{{')):
            text+=' '+lines[i].strip();i+=1
        p=paragraph(doc,text,italic=text.startswith('Figure '))
        if text.startswith('Figure '):p.paragraph_format.space_after=Pt(12)
        if in_references:
            p.paragraph_format.left_indent=Inches(.3);p.paragraph_format.first_line_indent=Inches(-.3)
            titles=['ePACedula application and validation records','Application factories','Local Government Code of 1991','Data Privacy Act of 2012','Data structures','hashlib Secure hashes and message digests','Sorting techniques','Configuring a version counter']
            for title in titles:
                if title in text:
                    for run in list(p.runs):p._p.remove(run._r)
                    before,after=text.split(title,1)
                    formatted_run(p.add_run(before));formatted_run(p.add_run(title),italic=True);formatted_run(p.add_run(after));break


def preserve_package(reference,staging,destination):
    with ZipFile(reference) as original,ZipFile(staging) as modified,ZipFile(destination,'w',ZIP_DEFLATED) as out:
        changed={'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'}
        for info in original.infolist():
            out.writestr(info,modified.read(info.filename) if info.filename in changed else original.read(info.filename))
        for name in modified.namelist():
            if name not in original.namelist():out.writestr(name,modified.read(name))
    with ZipFile(reference) as original,ZipFile(destination) as final:
        mismatches=[n for n in original.namelist() if n not in changed and original.read(n)!=final.read(n)]
        assert not mismatches,mismatches
        assert Document(reference).sections[0]._sectPr.xml==Document(destination).sections[0]._sectPr.xml
    return {'preserved_original_parts':len(original.namelist())-len(changed),'unexpected_changes':mismatches}


def build(reference_name,markdown,dest_name,kind,course,expected_hash):
    reference=DOWNLOADS/reference_name
    assert hashlib.sha256(reference.read_bytes()).hexdigest()==expected_hash
    d=Document(reference)
    for child in list(d.element.body):
        if child.tag!=qn('w:sectPr'):d.element.body.remove(child)
    title_page(d,kind,course)
    content(d,WORK/markdown)
    staging=WORK/(dest_name+'.staging.docx');d.save(staging)
    destination=OUT/(dest_name+'.docx')
    report=preserve_package(reference,staging,destination)
    report.update(output=str(destination),paragraphs=len(d.paragraphs),tables=len(d.tables),images=len(d.inline_shapes),words=sum(len(p.text.split()) for p in d.paragraphs),source_sha256=expected_hash)
    assert hashlib.sha256(reference.read_bytes()).hexdigest()==expected_hash
    return report


if __name__=='__main__':
    diagram_assets()
    reports=[build('ENTERPRISE SYSTEM PROJECT PROPOSAL TEMPLATE.docx','proposal.md','ePACedula_ADV101_Enterprise_System_Project_Proposal','Enterprise System Project Proposal','ADV101', '950ec069a0c150b1c0f8942ad43b64d38198174437347dc85f634f5dba888059'),
             build('ADV101–CC104 INTEGRATION REQUIREMENTS.docx','integration.md','ePACedula_ADV101_CC104_Integration_Documentation','ADV101 and CC104 Integration Documentation','CC104 Data Structures and Algorithms', '7f079697b1938b6cb96a964d84a5f9f2df1e092c4dcd2a27d50e5be79835dcd8')]
    (WORK/'build-report.json').write_text(json.dumps(reports,indent=2),encoding='utf-8')
    print(json.dumps(reports,indent=2))
