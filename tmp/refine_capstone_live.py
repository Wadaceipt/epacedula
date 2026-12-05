from pathlib import Path
import re

p=Path('app/templates/verifier/index.html')
t=p.read_text(encoding='utf-8')
t=t.replace('<form method="post" novalidate>','<form method="post" data-live-verifier novalidate>')
t=t.replace('<button class="button large full" type="submit">', '<p class="auto-verify-hint">A complete serial is checked automatically as you type.</p><div class="verify-actions"><button class="button large" type="submit">')
t=t.replace('Verify certificate</button></form>','Verify certificate</button><button class="button secondary large" type="button" data-verify-clear>Clear</button></div></form>')
t=t.replace('{% if result %}<div aria-live="polite">{% include \'verifier/_result_card.html\' %}</div>{% endif %}', '<div id="verificationOutput" aria-live="polite" aria-atomic="true">{% if result %}{% include \'verifier/_result_card.html\' %}{% endif %}</div>')
p.write_text(t,encoding='utf-8')

p=Path('app/static/js/live.js')
t=p.read_text(encoding='utf-8').replace('timer=setTimeout(()=>update(urlFor(form)),delay);','timer=setTimeout(()=>{timer=undefined;update(urlFor(form));},delay);')
t=t.replace('setInterval(()=>{timer=undefined;refresh();},12000);','setInterval(refresh,12000);')
p.write_text(t,encoding='utf-8')

p=Path('app/static/js/app.js')
t=p.read_text(encoding='utf-8').replace('function initialise(root=document){root.querySelectorAll', 'function initialise(root=document){root.querySelectorAll(\'dialog[data-auto-open]\').forEach(d=>{if(!d.open)d.showModal();});root.querySelectorAll')
p.write_text(t,encoding='utf-8')

# Allow authenticated live reads to poll all day while leaving auth and public verification limits intact.
names={
 'app/admin/routes.py':{'dashboard','users','offices','audit_logs','settings','locations'},
 'app/client/routes.py':{'dashboard','applications','cedulas','payments'},
 'app/municipal/routes.py':{'dashboard','applications','cedulas','payments','reports','verification_activity'},
}
for filename,views in names.items():
    p=Path(filename);t=p.read_text(encoding='utf-8').replace('from app.extensions import db','from app.extensions import db, limiter')
    for view in views:
        pattern=r'(@bp\.route\([^\n]+\)\n)(@roles_required\([^\n]+\)\ndef '+view+r'\()'
        t,n=re.subn(pattern,r'\1@limiter.limit("90 per minute; 1200 per hour")\n\2',t)
        assert n==1,(filename,view)
    p.write_text(t,encoding='utf-8')
