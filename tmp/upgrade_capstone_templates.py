from pathlib import Path
import re

ROOT=Path('app/templates')
def edit(name,callback):
    p=ROOT/name
    text=callback(p.read_text(encoding='utf-8'))
    p.write_text(text,encoding='utf-8')
sort_money="sorts=[('newest','Newest first'),('oldest','Oldest first'),('reference','Reference A–Z'),('amount_desc','Amount: high to low'),('amount_asc','Amount: low to high')]"
sort_ref="sorts=[('newest','Newest first'),('oldest','Oldest first'),('reference','Serial A–Z')]"
forms={
 'municipal/applications.html':"{{ controls(statuses=['DRAFT','SUBMITTED','UNDER_REVIEW','CORRECTION_REQUIRED','FOR_PAYMENT','PAYMENT_SUBMITTED','APPROVED','ISSUED','REJECTED','CANCELLED','REVOKED'], offices=offices, "+sort_money+", placeholder='Reference, applicant, barangay or purpose') }}",
 'municipal/cedulas.html':"{{ controls(statuses=['VALID','EXPIRED','REVOKED'], placeholder='Serial, holder or barangay') }}",
 'admin/users.html':"{{ controls(statuses=['ACTIVE','INACTIVE'], barangays=barangays, roles=roles, placeholder='Name, email or home barangay') }}",
 'admin/audit_logs.html':"{{ controls(placeholder='Action, module or target') }}",
}
for name,form in forms.items():
    def replace(text,form=form):
        text="{% from 'components/live_controls.html' import controls with context %}\n"+text
        text,n=re.subn(r'<form method="get" class="filter-bar">.*?</form>',form,text,count=1,flags=re.S)
        assert n==1,name
        return text
    edit(name,replace)
inserts={
 'client/applications.html':"{{ controls(statuses=['DRAFT','SUBMITTED','UNDER_REVIEW','CORRECTION_REQUIRED','FOR_PAYMENT','PAYMENT_SUBMITTED','APPROVED','ISSUED','REJECTED','CANCELLED','REVOKED'], "+sort_money+", placeholder='Reference, purpose or occupation') }}",
 'client/payments.html':"{{ controls(statuses=['SUBMITTED','CONFIRMED','REJECTED'], "+sort_money+", placeholder='Receipt or application reference') }}",
 'client/cedulas.html':"<section class=\"content-panel wallet-controls\">{{ controls(statuses=['VALID','REVOKED'], "+sort_ref+", placeholder='Certificate serial') }}</section>",
 'municipal/payments.html':"{{ controls(statuses=['SUBMITTED','CONFIRMED','REJECTED'], "+sort_money+", placeholder='Receipt, applicant or application') }}",
 'municipal/verification_activity.html':"{{ controls(statuses=['VALID','REVOKED','EXPIRED','NOT_FOUND'], "+sort_ref+", placeholder='Serial or verification result') }}",
 'admin/offices.html':"{{ controls(statuses=['ACTIVE','INACTIVE'], barangays=barangays, placeholder='Office, code or address') }}",
 'admin/settings.html':"{{ controls(placeholder='Setting name or description') }}",
}
for name,control in inserts.items():
    def replace(text,control=control,name=name):
        text="{% from 'components/live_controls.html' import controls with context %}\n"+text
        if name=='client/cedulas.html':
            return text.replace('<section class="document-grid">',control+'<section class="document-grid">',1)
        return text.replace('<section class="content-panel">','<section class="content-panel">'+control,1)
    edit(name,replace)

for name in ['admin/users.html','admin/offices.html','admin/settings.html']:
    edit(name,lambda text:re.sub(r'<a([^>]*href="{{ url_for\(\'admin\.(?:create_user|user_access|create_office|edit_office|edit_setting)\'[^>]+)>',r'<a\1 data-record-modal>',text))

edit('admin/_barangay_charts.html',lambda text:text.replace('class="analytics-filters" method="get"','class="analytics-filters" method="get" data-live-controls')
 .replace('<button class="button small" type="submit">Apply</button>', '''<label for="analytics-month">Month<select id="analytics-month" name="month"><option value="">All months</option>{% for value in range(1,13) %}<option value="{{ value }}" {{ 'selected' if month == value }}>{{ ['January','February','March','April','May','June','July','August','September','October','November','December'][value-1] }}</option>{% endfor %}</select></label>
      <label for="analytics-sort">Chart order<select id="analytics-sort" name="chart_sort"><option value="alphabetical" {{ 'selected' if chart_sort == 'alphabetical' }}>Barangay A–Z</option><option value="applications" {{ 'selected' if chart_sort == 'applications' }}>Most requests</option><option value="issued" {{ 'selected' if chart_sort == 'issued' }}>Most issued</option></select></label>''')
 .replace('class="analytics-reset"','class="analytics-reset" data-live-navigation')
 .replace('class="barangay-bar-row ', 'data-live-navigation class="barangay-bar-row ')
 .replace("year=year or '', barangay=row.key", "year=year or '', month=month or '', chart_sort=chart_sort, barangay=row.key")
 .replace('Monthly issuance</h2>','Monthly issuance</h2>'))

edit('admin/dashboard.html',lambda text:re.sub(r'<section class="kpi-grid">.*?</section>', '''<section class="kpi-grid">
    <article><span class="kpi-icon blue">{{ icon('file-text') }}</span><div><small>Applications</small><strong>{{ analytics.applications }}</strong><em>Submitted requests · {{ analytics.scope }}</em></div></article>
    <article><span class="kpi-icon green">{{ icon('badge-check') }}</span><div><small>Issued</small><strong>{{ analytics.issued }}</strong><em>Certificates in selected period</em></div></article>
    <article><span class="kpi-icon amber">{{ icon('clock-3') }}</span><div><small>For review</small><strong>{{ analytics.review }}</strong><em>Awaiting office review</em></div></article>
    <article><span class="kpi-icon blue">{{ icon('activity') }}</span><div><small>Processing</small><strong>{{ analytics.processing }}</strong><em>Payment or issuance pending</em></div></article>
  </section>''',text,count=1,flags=re.S).replace('<h1>System administration</h1>','<h1>Municipal overview</h1>'))

edit('client/dashboard.html',lambda text:text.replace('<div class="dashboard-grid">', '''<section class="kpi-grid">
  <article><span class="kpi-icon blue">{{ icon('file-text') }}</span><div><small>My applications</small><strong>{{ counts.applications }}</strong><em>All your requests</em></div></article>
  <article><span class="kpi-icon amber">{{ icon('clock-3') }}</span><div><small>In progress</small><strong>{{ counts.progress }}</strong><em>Review or processing</em></div></article>
  <article><span class="kpi-icon green">{{ icon('badge-check') }}</span><div><small>Issued eCedulas</small><strong>{{ counts.issued }}</strong><em>Your digital certificates</em></div></article>
  <article><span class="kpi-icon blue">{{ icon('wallet-cards') }}</span><div><small>Awaiting payment</small><strong>{{ counts.payment }}</strong><em>Office instructions ready</em></div></article>
  </section><div class="dashboard-grid">'''))

edit('municipal/reports.html',lambda text:text.replace('class="filter-bar report-filters"','class="filter-bar report-filters" data-live-controls')
 .replace("<div class=\"button-row\"><button class=\"button\" type=\"submit\">{{ icon('search', 'button-icon', 16) }} Apply filters</button>","{{ field(form.sort) }}<div class=\"button-row\">")
 .replace('href="{{ url_for(\'municipal.reports\') }}"','href="{{ url_for(\'municipal.reports\') }}" data-live-navigation')
 .replace("q=form.q.data or ''", "q=form.q.data or '', sort=form.sort.data or 'newest'")
 .replace('Your office records</span><h2>Application status', 'Matching records</span><h2>{{ transaction_type|title }} status')
 .replace('summary.applications, 1','filtered_count, 1').replace('summary.statuses.items()','report_statuses.items()'))

edit('municipal/application_detail.html',lambda text:text.replace('placeholder="Required for correction or rejection; included in the audit trail"></textarea>','placeholder="Required for correction or rejection; included in the audit trail">{{ application.internal_notes or \'\' }}</textarea>')
 .replace('<div class="action-grid">','<div class="action-grid"><button type="submit" class="button secondary" name="action" value="save_note">Save internal note</button>')
 .replace('<button class="button" name="action" value="confirm_payment">Confirm payment</button>','<button class="button" name="action" value="confirm_payment">Confirm payment</button><button class="button secondary" name="action" value="reject_payment">Request receipt correction</button>')
 .replace('<p class="muted">Waiting for action from the client.</p>', '<p class="muted">Waiting for the resident to complete the next step.</p>{% if application.status == \'FOR_PAYMENT\' %}<button type="button" class="button" data-open-modal="office-payment">Record office receipt</button>{% endif %}')
 .replace('</div></div>{% endblock %}', '''</div>
<dialog class="modal" id="office-payment"><div class="modal-head"><h2>Record office receipt</h2><button type="button" data-close-modal aria-label="Close">×</button></div><form method="post" action="{{ url_for('municipal.record_payment', application_id=application.id) }}">{{ payment_form.hidden_tag() }}{% from 'components/forms.html' import field %}{{ field(payment_form.method) }}{{ field(payment_form.amount) }}{{ field(payment_form.transaction_reference, hint='Enter the receipt issued at the office.') }}<div class="form-actions"><button class="button" type="submit">Record receipt</button><button type="button" class="button secondary" data-close-modal>Cancel</button></div></form></dialog></div>{% endblock %}'''))

for p in ROOT.rglob('*.html'):
    text=p.read_text(encoding='utf-8')
    text=text.replace('Demo transaction records tied directly to their applications and processing officers.', 'Receipt records linked to applications, issuing offices and processing officers.')
    text=text.replace('start the demo workflow', 'begin your application')
    text=text.replace('No settings initialized. Run the seed command.', 'No service settings are available.')
    p.write_text(text,encoding='utf-8')
