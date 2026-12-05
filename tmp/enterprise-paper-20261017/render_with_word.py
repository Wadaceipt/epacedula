"""Use the packaged PNG rasterizer with Word's native PDF export on Windows.

The packaged renderer's LibreOffice executable is absent in this Windows bundle.
Only its conversion callback is replaced; no installed LibreOffice is used.
"""
import argparse, importlib.util, os, subprocess
from pathlib import Path

SKILL = Path('C:/Users/Darrell Cabañal/.codex/plugins/cache/openai-primary-runtime/documents/26.1013.11914/skills/documents')
POPLER = Path('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin')
os.environ['PATH'] = str(POPLER) + os.pathsep + os.environ['PATH']
spec = importlib.util.spec_from_file_location('packaged_docx_renderer', SKILL/'render_docx.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


def word_pdf(doc_path, user_profile, convert_tmp_dir, stem, verbose=False):
    output = Path(convert_tmp_dir)/(stem+'.pdf')
    env = os.environ.copy()
    env['EPAPER_INPUT'] = str(Path(doc_path).resolve())
    env['EPAPER_OUTPUT'] = str(output)
    script = '''$ErrorActionPreference='Stop'; $w=New-Object -ComObject Word.Application; $w.Visible=$false; $w.DisplayAlerts=0; try { $d=$w.Documents.Open($env:EPAPER_INPUT,$false,$true); $d.ExportAsFixedFormat($env:EPAPER_OUTPUT,17); $d.Close(0) } finally { $w.Quit(); [System.Runtime.InteropServices.Marshal]::ReleaseComObject($w)|Out-Null }'''
    completed = subprocess.run(['C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe','-NoProfile','-NonInteractive','-Command',script], env=env, capture_output=True, text=True, timeout=120)
    if completed.returncode or not output.exists():
        raise RuntimeError(completed.stdout + completed.stderr)
    return str(output), 'Microsoft Word native PDF export; packaged render_docx.py rasterization'


renderer.convert_to_pdf = word_pdf
parser=argparse.ArgumentParser()
parser.add_argument('input');parser.add_argument('output');parser.add_argument('--dpi',type=int,default=115)
args=parser.parse_args()
pages=renderer.rasterize(args.input,args.output,args.dpi,verbose=False,emit_pdf=True)
print(f'Rendered {len(pages)} pages to {args.output}')
