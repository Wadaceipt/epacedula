from pathlib import Path
app = Path('deliverables/ePACedula_Interactive_Prototype/assets/app.js')
text = app.read_text(encoding='utf-8')
old = 'aria-label="View applications for ${e(r.b)}"><text'
new = 'aria-label="View applications for ${e(r.b)}" tabindex="0"><rect class="chart-hit" x="0" y="${12+i*34}" width="650" height="34" fill="transparent" pointer-events="all"/><text'
assert text.count(old)==1
app.write_text(text.replace(old,new),encoding='utf-8')
css = Path('deliverables/ePACedula_Interactive_Prototype/assets/styles.css')
with css.open('a',encoding='utf-8') as out:
    out.write('\n.chart a:hover .chart-hit,.chart a:focus .chart-hit{fill:#eff6f7}.chart a:focus{outline:none}\n')
