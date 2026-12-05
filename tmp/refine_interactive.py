from pathlib import Path

app = Path('deliverables/ePACedula_Interactive_Prototype/assets/app.js')
text = app.read_text(encoding='utf-8')
changes = [
    ('<strong>ePACedula</strong><small>Electronic Aborlan Community Tax Certificate<br>Management and Verification System</small>', '<strong>${e(db.settings.displayName)}</strong><small>${e(db.settings.serviceDescription)}</small>'),
    ('up to 5 MB. Only its filename', 'up to ${e(db.settings.uploadLimit)} MB. Only its filename'),
    ('const p=db.payments.find(p=>p.appId===id),c=db.certificates.find(c=>c.appId===id);', 'const p=db.payments.filter(p=>p.appId===id).at(-1),c=db.certificates.filter(c=>c.appId===id).at(-1);'),
    ("if(a.status==='Payment submitted'&&p?.status==='Pending confirmation')", "if(a.status==='Awaiting payment'&&(!p||p.status==='Rejected'))actions=btn('Record payment','payment-new',id,'primary');if(a.status==='Payment submitted'&&p?.status==='Pending confirmation')"),
    ("${btn('Add internal note','note',id,'small')}</div>", "${a.internalNote?'<p class=\"fine-print\"><strong>Internal note</strong><br>'+e(a.internalNote)+'</p>':''}${btn('Add internal note','note',id,'small')}</div>"),
    ("user().role==='CLIENT'&&payable.length?btn('Submit payment details','payment-new',payable[0].id,'primary'):''", "payable.length?btn(user().role==='CLIENT'?'Submit payment details':'Record payment','payment-new',payable[0].id,'primary'):''"),
    ("save();closeDialog();toast('Internal note saved.');", "save();closeDialog();render();toast('Internal note saved.');"),
    ("data-id=\"${e(sample.serial)}\">${e(sample.serial)}", "data-id=\"${e(sample?.serial||'ABR-2026-000001')}\">${e(sample?.serial||'ABR-2026-000001')}"),
]
for old,new in changes:
    if text.count(old) != 1:
        raise RuntimeError(f'Expected one match: {old[:100]} (found {text.count(old)})')
    text = text.replace(old,new)
app.write_text(text,encoding='utf-8')
