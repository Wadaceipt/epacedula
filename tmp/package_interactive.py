from pathlib import Path
import hashlib
import json
import zipfile

root = Path('deliverables/ePACedula_Interactive_Prototype').resolve()
archive = root.with_suffix('.zip')
qa = Path('tmp/ePACedula_interactive_qa').resolve()
files = sorted(p for p in root.rglob('*') if p.is_file())
expected = {'index.html','README.md','START.cmd','assets/app.js','assets/data.js','assets/styles.css','assets/mark.svg'}
assert {p.relative_to(root).as_posix() for p in files} == expected
qa_results = json.loads((qa/'qa-results.json').read_text())
assert qa_results['checks']==52 and not qa_results['errors']
if archive.exists():
    raise FileExistsError(f'Archive already exists: {archive}')
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in files:
        z.write(p,Path(root.name,p.relative_to(root)).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    extract = qa/'extracted'
    z.extractall(extract)
    for p in files:
        copy = extract/root.name/p.relative_to(root)
        assert copy.read_bytes()==p.read_bytes()
    assert set(z.namelist())=={f'{root.name}/{p}' for p in expected}
print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'files':len(files),'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'extracted_entry':str(extract/root.name/'index.html'),'browser_checks':qa_results['checks']},indent=2))
