from pathlib import Path
app = Path('deliverables/ePACedula_Interactive_Prototype/assets/app.js')
text = app.read_text(encoding='utf-8')
old = 'const btn=(label,action,id=\'\',kind=\'\')=>`<button class="btn ${kind}" type="button" data-action="${action}" data-id="${e(id)}">${label}</button>`;'
new = 'const btn=(label,action,id=\'\',kind=\'\')=>`<button class="btn ${kind}" type="button" data-action="${action}" data-id="${e(id)}" ${{close:\'Close dialog\',menu:\'Open navigation\',logout:\'Sign out\'}[action]?\'aria-label="\'+({close:\'Close dialog\',menu:\'Open navigation\',logout:\'Sign out\'}[action])+\'"\':\'\'}>${label}</button>`;'
assert text.count(old)==1
text = text.replace(old,new)
start = text.index('  function filterForm(')
end = text.index('\n  function filtered(',start)
text = text[:start] + '''  function filterForm(extra='',mode='records'){
    const section=route()[0],directory=['offices','locations'].includes(section),officeOnly=['activity','audit'].includes(section);
    const locationFilter=canManage()&&!officeOnly?select(directory?'Barangay':'Resident barangay','barangay',D.barangays,filters.barangay,'All barangays'):'';
    const jurisdictionFilter=canManage()&&!directory?select('Issuing barangay','issuingBarangay',D.barangays,filters.issuingBarangay,'All issuing barangays'):'';
    const assignedOfficeFilter=canManage()&&!directory&&user().role!=='OFFICER'?select('Issuing office','officeId',officeOptions(),filters.officeId,'All offices'):'';
    return `<form class="filters" data-form="filter" data-mode="${mode}"><label class="field search-field">Search<input name="search" value="${e(filters.search||'')}" placeholder="Reference, name or serial…"></label>${locationFilter}${jurisdictionFilter}${assignedOfficeFilter}${extra}<button class="btn primary" type="submit">${icon('filter')}Apply filters</button>${btn('Clear','clear','','small')}</form>`;
  }''' + text[end:]
old = "${btn(icon('edit')+'Edit','setting-edit',key,'small')}</div>"
new = "${['municipality','province'].includes(key)?'<span class=\"fine-print\">Jurisdiction</span>':btn(icon('edit')+'Edit','setting-edit',key,'small')}</div>"
assert text.count(old)==1
text=text.replace(old,new)
text=text.replace("const today=()=>new Date().toISOString().slice(0,10);", "const today=()=>new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Manila'});")
app.write_text(text,encoding='utf-8')
css = Path('deliverables/ePACedula_Interactive_Prototype/assets/styles.css')
with css.open('a',encoding='utf-8') as out:
    out.write('\n@media(max-width:800px){.chart{max-width:100%;overflow-x:auto}.chart svg{min-width:660px}.chart::after{content:"Scroll sideways to view the full chart.";display:block;color:var(--muted);font-size:11px;margin-top:12px;width:265px}}\n')
