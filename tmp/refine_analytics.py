from pathlib import Path
app = Path('deliverables/ePACedula_Interactive_Prototype/assets/app.js')
text = app.read_text(encoding='utf-8')
changes = [
    ("select('Barangay','barangay',D.barangays,filters.barangay,'All barangays'):''", "select('Resident barangay','barangay',D.barangays,filters.barangay,'All resident barangays')+select('Issuing barangay','issuingBarangay',D.barangays,filters.issuingBarangay,'All issuing barangays'):''"),
    ("&&(!filters.officeId||a.officeId===filters.officeId)", "&&(!filters.issuingBarangay||db.offices.find(o=>o.id===a.officeId)?.barangay===filters.issuingBarangay)&&(!filters.officeId||a.officeId===filters.officeId)"),
    ("a.officeId!=='treasury'&&a.barangay===b", "db.offices.find(o=>o.id===a.officeId)?.barangay===b"),
    ("href=\"#/applications?barangay=${encodeURIComponent(r.b)}\"", "href=\"#/applications?issuingBarangay=${encodeURIComponent(r.b)}\""),
    ("${select('Barangay','barangay',D.barangays,filters.barangay,'All barangays')}${user().role!=='OFFICER'?select('Issuing office'", "${select('Issuing barangay','issuingBarangay',D.barangays,filters.issuingBarangay,'All issuing barangays')}${user().role!=='OFFICER'?select('Issuing office'"),
]
for old,new in changes:
    if old not in text:
        raise RuntimeError(f'Missing: {old[:100]}')
    text = text.replace(old,new)
app.write_text(text,encoding='utf-8')
