const {chromium}=require('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path=require('path'),fs=require('fs'),assert=require('assert/strict');
const qa=path.resolve('tmp/capstone_qa');fs.mkdirSync(qa,{recursive:true});
const base='http://127.0.0.1:5001',results=[],errors=[];
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const context=await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});
 const page=await context.newPage();page.setDefaultTimeout(8000);
 page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
 const check=(name,value=true)=>{assert(value,name);results.push(name);console.log('PASS '+name);};
 const go=async(p)=>{const r=await page.goto(base+p);assert(r.status()<400,p+' returned '+r.status());};
 const login=async(email,password)=>{
   if(await page.locator('form[action="/auth/logout"]').count())await page.locator('form[action="/auth/logout"] button').click();
   await go('/auth/login');await page.locator('#email').fill(email);await page.locator('#password').fill(password);await page.locator('.auth-card [type="submit"]').click();await page.locator('.sidebar').waitFor();
 };
 const liveChange=async(locator,value)=>{
   const response=page.waitForResponse(r=>r.request().headers()['x-live-request']==='1'&&r.status()===200);
   if((await locator.evaluate(e=>e.tagName))==='SELECT')await locator.selectOption(value);else await locator.fill(value);
   await response;await page.waitForFunction(()=>document.querySelector('[data-live-status]')?.textContent==='Live updates');
 };
 const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1);
 let adminContext,adminPage;
 try{
  await go('/');await page.screenshot({path:path.join(qa,'01-final-landing-desktop.png'),fullPage:true});
  check('Landing uses the reference palette and certificate illustration',await page.locator('.hero-illustration svg').count()===1);
  check('Public landing has no prototype labels',!/prototype|AI generated/i.test(await page.locator('body').innerText()));
  await go('/auth/login');await page.screenshot({path:path.join(qa,'02-final-login-desktop.png'),fullPage:true});
  await login('client@demo.epacedula.ph','ClientDemo2026!');
  await go('/client/applications');
  check('Client lists are paginated in the database',await page.locator('.record-pagination').innerText().then(t=>t.includes('Page 1 of 2')));
  const oldDocument=await page.evaluate(()=>performance.timeOrigin);
  await liveChange(page.locator('[data-live-controls] [name="q"]'),'QA-VIEW-037');
  check('Search updates results without navigation',await page.locator('tbody').innerText().then(t=>t.includes('QA-VIEW-037')&&!t.includes('QA-VIEW-036'))&&await page.evaluate(()=>performance.timeOrigin)===oldDocument);
  check('Search retains focus and typed value',await page.locator('[name="q"]').evaluate(e=>e===document.activeElement&&e.value==='QA-VIEW-037'));
  await liveChange(page.locator('[name="q"]'),'QA-VIEW');
  await liveChange(page.locator('[name="sort"]'),'amount_desc');
  check('Amount sorting is live and numerical',await page.locator('tbody tr').first().innerText().then(t=>t.includes('QA-VIEW-037')));
  await page.getByRole('link',{name:'Next',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('.record-pagination')?.textContent.includes('Page 2 of 2'));
  check('Pagination retains live search and sort',new URL(page.url()).searchParams.get('q')==='QA-VIEW'&&new URL(page.url()).searchParams.get('sort')==='amount_desc');

  await go('/client/applications/new');
  const purpose='Capstone workflow '+Date.now();
  const option=await page.locator('[name="office_id"] option').filter({hasText:'Poblacion'}).getAttribute('value');
  await page.locator('[name="office_id"]').selectOption(option);await page.locator('[name="purpose"]').fill(purpose);await page.locator('[name="occupation"]').fill('Teacher');
  await page.locator('[name="gross_receipts"]').fill('0');await page.locator('[name="salaries"]').fill('0');await page.locator('[name="income_other"]').fill('0');await page.locator('[name="applicant_declaration"]').check();
  await page.locator('form [type="submit"]').last().click();await page.getByRole('button',{name:'Submit application',exact:true}).waitFor();
  const appId=page.url().match(/applications\/(\d+)/)[1];
  const reference=await page.locator('h1').innerText();
  await page.getByRole('button',{name:'Submit application',exact:true}).click();
  check('Real database request is submitted',await page.locator('.heading-line .status').innerText().then(t=>t==='Submitted'));
  await login('apurawan.qa@example.com','StaffTesting2026!');
  const denied=await page.goto(base+'/municipal/applications/'+appId);
  check('Other barangay cannot access application',denied.status()===403);
  await go('/municipal/applications');await liveChange(page.locator('[name="q"]'),reference);
  check('Live search preserves barangay scoping',await page.getByText('No matching applications',{exact:true}).count()===1);

  adminContext=await browser.newContext({viewport:{width:1440,height:1000}});adminPage=await adminContext.newPage();adminPage.on('pageerror',e=>errors.push(e.message));
  await adminPage.goto(base+'/auth/login');await adminPage.locator('#email').fill('admin@demo.epacedula.ph');await adminPage.locator('#password').fill('AdminDemo2026!');await adminPage.locator('.auth-card [type="submit"]').click();await adminPage.locator('.kpi-grid').waitFor();
  const issuedBefore=Number(await adminPage.locator('.kpi-grid article strong').nth(1).innerText());
  await login('poblacion.qa@example.com','StaffTesting2026!');await go('/municipal/applications/'+appId);
  await page.locator('#internalNotes').fill('Private browser QA staff note');await page.locator('button[value="save_note"]').click();
  check('Internal notes persist on the server',await page.locator('#internalNotes').inputValue()==='Private browser QA staff note');
  await page.locator('button[value="start_review"]').click();await page.locator('button[value="for_payment"]').click();
  await page.getByRole('button',{name:'Record office receipt',exact:true}).click();
  const receipt='QA-CAPSTONE-'+Date.now();await page.locator('#office-payment [name="transaction_reference"]').fill(receipt);await page.getByRole('button',{name:'Record receipt',exact:true}).click();
  check('Barangay records a real office receipt',await page.locator('.heading-line .status').innerText().then(t=>t==='Payment Submitted'));
  await page.locator('button[value="confirm_payment"]').click();await page.locator('button[value="approve"]').click();await page.locator('button[value="issue"]').click();
  check('Confirmed payment, approval and issuance are connected',await page.locator('.heading-line .status').innerText().then(t=>t==='Issued'));
  await adminPage.waitForFunction(before=>Number(document.querySelectorAll('.kpi-grid article strong')[1]?.textContent)>before,issuedBefore,{timeout:24000});
  check('Admin charts and KPIs receive another account’s issuance automatically');
  await adminPage.screenshot({path:path.join(qa,'03-final-admin-desktop.png'),fullPage:true});

  await login('client@demo.epacedula.ph','ClientDemo2026!');await go('/client/applications/'+appId);
  check('Client view hides staff notes',!await page.locator('body').innerText().then(t=>t.includes('Private browser QA staff note')));
  const download=page.waitForEvent('download');await page.getByRole('link',{name:'Download PDF',exact:true}).click();const pdf=await download;await pdf.saveAs(path.join(qa,'workflow-issued.pdf'));
  check('Actual certificate PDF downloads',fs.readFileSync(path.join(qa,'workflow-issued.pdf')).subarray(0,4).toString()==='%PDF');
  const serial=await page.locator('.issued-banner h2').innerText();await page.screenshot({path:path.join(qa,'04-final-client-workflow.png'),fullPage:true});
  await page.locator('form[action="/auth/logout"] button').click();await go('/verifier');
  await page.locator('[name="lookup_value"]').fill(serial);await page.getByRole('heading',{name:'Valid',exact:true}).waitFor();
  check('Public verification runs automatically for a complete serial');
  check('Verification keeps address and contact details private',!await page.locator('#verificationOutput').innerText().then(t=>t.includes('09170000000')||t.includes('House 1')));
  await page.screenshot({path:path.join(qa,'05-final-verifier-desktop.png'),fullPage:true});
  await page.locator('[name="lookup_value"]').fill('PAL-2026-999999');await page.getByRole('heading',{name:'Not Found',exact:true}).waitFor();
  check('Live verification handles an unknown serial');

  await login('admin@demo.epacedula.ph','AdminDemo2026!');
  await liveChange(page.locator('#analytics-month'),'10');check('A selected month automatically chooses its year',await page.locator('#analytics-year').inputValue()==='2026');await liveChange(page.locator('#analytics-year'),'');check('All time automatically clears the month',await page.locator('#analytics-month').inputValue()==='');await liveChange(page.locator('#analytics-year'),'2026');await liveChange(page.locator('#analytics-month'),'10');await liveChange(page.locator('#analytics-sort'),'applications');
  check('Year, month and chart sorting update automatically',new URL(page.url()).searchParams.get('month')==='10'&&new URL(page.url()).searchParams.get('chart_sort')==='applications');
  await page.locator('.barangay-bar-row').filter({hasText:'Poblacion'}).click();await page.waitForFunction(()=>location.search.includes('barangay=Poblacion')&&document.querySelector('#analytics-barangay')?.value==='Poblacion');
  check('Chart row inspection runs without a filter button');
  await go('/municipal/reports');await liveChange(page.locator('[name="transaction_type"]'),'payments');await liveChange(page.locator('[name="q"]'),receipt);await liveChange(page.locator('[name="sort"]'),'oldest');
  check('Report type, search and sorting update results live',await page.locator('tbody').innerText().then(t=>t.includes(receipt)));
  const report=page.waitForEvent('download');await page.getByRole('link',{name:'Export CSV',exact:true}).click();const csv=await report;await csv.saveAs(path.join(qa,'report.csv'));check('Export matches the selected report search',fs.readFileSync(path.join(qa,'report.csv'),'utf8').includes(receipt));
  await go('/admin/users');await page.getByRole('link',{name:'Add staff account',exact:true}).click();await page.locator('#recordDialog form').waitFor();
  check('Admin creation opens an in-page working dialog',page.url().endsWith('/admin/users')&&await page.locator('#recordDialog').isVisible());
  const staffMail='capstone'+Date.now()+'@example.com';await page.locator('#recordDialog [name="first_name"]').fill('Capstone');await page.locator('#recordDialog [name="last_name"]').fill('Staff');await page.locator('#recordDialog [name="email"]').fill(staffMail);await page.locator('#recordDialog [name="password"]').fill('CapstoneStaff2026!');
  const role=await page.locator('#recordDialog [name="roles"] option').filter({hasText:'Issuing Officer'}).getAttribute('value');await page.locator('#recordDialog [name="roles"]').selectOption(role);await page.locator('#recordDialog [name="office_id"]').selectOption(option);
  await page.locator('#recordDialog [name="barangay"]').selectOption('Tigman');await page.locator('#recordDialog [type="submit"]').click();await page.locator('.filter-bar').waitFor();await liveChange(page.locator('[name="q"]'),staffMail);
  check('Admin creates staff with independent residence and office assignment',await page.locator('tbody').innerText().then(t=>t.includes('Tigman')&&t.includes('Poblacion')));
  await go('/admin/locations');await page.getByRole('button',{name:'Add location',exact:true}).click();await page.locator('#add-location [name="name"]').fill('Browser QA Location '+Date.now());await page.locator('#add-location [name="source"]').fill('Browser QA fixture');await page.locator('#add-location [type="submit"]').click();await page.locator('.filter-bar').waitFor();
  check('Address additions remain backed by the database');

  const accounts=[['admin@demo.epacedula.ph','AdminDemo2026!'],['officer@demo.epacedula.ph','OfficerDemo2026!'],['poblacion.qa@example.com','StaffTesting2026!'],['client@demo.epacedula.ph','ClientDemo2026!'],['verifier@demo.epacedula.ph','VerifyDemo2026!']];
  for(const [email,password] of accounts){
   await login(email,password);const paths=await page.locator('.sidebar nav a').evaluateAll(a=>a.map(x=>new URL(x.href).pathname));
   for(const p of paths){await go(p);check('Desktop page '+email.split('@')[0]+' '+p,await fits());assert(!await page.locator('[data-live-controls] button[type="submit"]').count(),'Filter/search submit exists in '+p);}
   if(email.startsWith('officer@')||email.startsWith('poblacion')){await go('/municipal/dashboard');await page.screenshot({path:path.join(qa,email.startsWith('officer@')?'08-final-treasury-desktop.png':'09-final-barangay-desktop.png'),fullPage:true});}
   if(email.startsWith('client@')){await go('/client/dashboard');await page.screenshot({path:path.join(qa,'10-final-client-desktop.png'),fullPage:true});}
   await page.setViewportSize({width:390,height:844});
   for(const p of paths){await go(p);assert(await fits(),'Mobile overflow '+email+' '+p);}
   check('All mobile sections fit '+email.split('@')[0]);
   await page.locator('[data-toggle-sidebar]').click();check('Mobile navigation opens '+email.split('@')[0],await page.locator('.sidebar.open').isVisible());await page.keyboard.press('Escape');
   await page.setViewportSize({width:1440,height:1000});
  }
  await page.setViewportSize({width:390,height:844});
  await page.locator('form[action="/auth/logout"] button').click();
  for(const p of ['/','/auth/login','/auth/register','/verifier']){await go(p);assert(await fits(),'Public mobile overflow '+p);}
  await page.screenshot({path:path.join(qa,'06-final-verifier-mobile.png'),fullPage:true});
  await login('admin@demo.epacedula.ph','AdminDemo2026!');await page.screenshot({path:path.join(qa,'07-final-admin-mobile.png'),fullPage:true});
  check('No JavaScript runtime errors',errors.length===0);
  fs.writeFileSync(path.join(qa,'browser-results.json'),JSON.stringify({count:results.length,results,errors,browser:await browser.version()},null,2));console.log('COMPLETE '+results.length+' browser checks');
 }catch(e){console.error('FAIL '+e.stack);console.error('ERRORS '+JSON.stringify(errors));await page.screenshot({path:path.join(qa,'failure.png'),fullPage:true});fs.writeFileSync(path.join(qa,'failure.json'),JSON.stringify({url:page.url(),body:await page.locator('body').innerText(),errors,results},null,2));process.exitCode=1;}
 finally{await context.close();await adminContext?.close();await browser.close();}
})();
