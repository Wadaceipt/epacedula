(() => {
  'use strict';
  const menu = document.querySelector('[data-client-menu]');
  const nav = document.getElementById('clientHeaderNav');
  document.body.classList.add('menu-ready');
  function closeMenu() { nav?.classList.remove('open'); menu?.setAttribute('aria-expanded', 'false'); }
  menu?.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    menu.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); });
  document.addEventListener('click', event => { if (!event.target.closest('.topbar')) closeMenu(); });

  const form = document.querySelector('[data-request-form]');
  if (!form) return;
  const officeSection = form.querySelector('[data-office-section]');
  const details = form.querySelector('[data-details-section]');
  const office = form.elements.office_id;
  const verify = form.querySelector('[data-request-verify]');
  const preview = form.querySelector('[data-verification]');
  const hint = form.querySelector('[data-verify-hint]');
  let currentStep = 1, verified = false;
  const officeValid = () => Number(office.value) > 0;
  function invalidate() {
    verified = false;
    verify.disabled = true;
    preview.hidden = true;
    hint.textContent = 'Select Proceed to check your details, then Verify to open Review & submit.';
  }
  function showStep(step, focus = true) {
    currentStep = step;
    officeSection.hidden = step !== 1;
    details.hidden = step !== 2;
    document.querySelector('[data-request-caption]').textContent = `Step ${step} of 5`;
    document.querySelectorAll('[data-request-step]').forEach(item => {
      const value = Number(item.dataset.requestStep);
      item.classList.toggle('active', value === step);
      item.classList.toggle('complete', value < step);
      if (value === step) item.setAttribute('aria-current', 'step'); else item.removeAttribute('aria-current');
    });
    form.querySelector('[data-selected-office]').textContent = office.selectedOptions[0]?.textContent || '';
    if (focus) document.getElementById(step === 1 ? 'officeHeading' : 'detailsHeading').focus();
  }
  function validateDetails() {
    const purpose = form.elements.purpose;
    purpose.setCustomValidity(purpose.value.trim().length < 3 ? 'Enter a purpose with at least 3 characters.' : '');
    form.elements.applicant_declaration.required = true;
    const upload = form.elements.supporting_document;
    const file = upload.files[0];
    upload.setCustomValidity(file && (file.size > 5 * 1024 * 1024 || !/\.(pdf|png|jpe?g)$/i.test(file.name)) ? 'Choose a PDF, PNG, or JPEG of no more than 5 MB.' : '');
    return form.reportValidity();
  }
  form.querySelector('[data-office-actions]').hidden = false;
  form.querySelector('[data-change-office]').hidden = false;
  form.querySelector('[data-details-proceed]').hidden = false;
  form.querySelector('[data-office-proceed]').addEventListener('click', () => {
    office.setCustomValidity(officeValid() ? '' : 'Select an issuing office.');
    if (office.reportValidity()) showStep(2);
  });
  form.querySelector('[data-change-office]').addEventListener('click', () => showStep(1));
  form.querySelector('[data-details-proceed]').addEventListener('click', () => {
    if (!validateDetails()) return;
    const values = form.querySelector('[data-verification-values]');
    values.replaceChildren();
    const rows = [['Issuing office', office.selectedOptions[0].textContent],
      ['Purpose', form.elements.purpose.value.trim()], ['Occupation', form.elements.occupation.value || 'Not specified'],
      ...['gross_receipts', 'salaries', 'income_other'].map(name => [form.querySelector(`label[for="${name}"]`).textContent, new Intl.NumberFormat('en-PH', {style: 'currency', currency: 'PHP'}).format(form.elements[name].value || 0)]),
      ['Supporting document', form.elements.supporting_document.files[0]?.name || 'No new document'],
      ['Declaration', 'I certify that the submitted information is complete and accurate.']];
    rows.forEach(([label, value]) => {
      const row = document.createElement('div'), term = document.createElement('dt'), description = document.createElement('dd');
      term.textContent = label; description.textContent = value; row.append(term, description); values.append(row);
    });
    verified = true; verify.disabled = false; preview.hidden = false;
    hint.textContent = 'Details checked. Select Verify to save your draft and open Review & submit.';
    document.getElementById('verificationHeading').focus();
  });
  form.addEventListener('input', event => {
    if (event.target.setCustomValidity) event.target.setCustomValidity('');
    invalidate();
  });
  form.addEventListener('change', invalidate);
  form.addEventListener('submit', event => {
    if (currentStep === 1) { event.preventDefault(); form.querySelector('[data-office-proceed]').click(); return; }
    if (!verified || !validateDetails()) { event.preventDefault(); if (!verified) form.querySelector('[data-details-proceed]').click(); return; }
    verify.disabled = true;
    verify.value = 'Verifying…';
  });
  invalidate();
  showStep(form.dataset.startDetails === 'true' && officeValid() ? 2 : 1, false);
})();
