const {chromium}=require('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const qa=path.resolve('tmp/support-finance-qa'),base='http://127.0.0.1:5002',results=[],errors=[];
const check=(name,value=true)=>{assert(value,name);results.push(name);console.log('PASS '+name);};
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const adminContext=await browser.newContext({viewport:{width:1440,height:1000}}),residentContext=await browser.newContext({viewport:{width:1440,height:1000}});
 const admin=await adminContext.newPage(),resident=await residentContext.newPage();
 for(const p of [admin,resident]){p.setDefaultTimeout(12000);p.on('pageerror',e=>errors.push(e.message));}
 const go=async(p,url)=>{const r=await p.goto(base+url);assert(r.status()<400,url+' returned '+r.status());};
 const login=async(p,email,password)=>{await go(p,'/auth/login');await p.locator('#email').fill(email);await p.locator('#password').fill(password);await p.locator('.auth-card [type=submit]').click();await p.locator('.sidebar').waitFor();};
 const fits=p=>p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1);
 let residentId,paymentId;
 try{
  await Promise.all([login(admin,'admin@demo.epacedula.ph','AdminDemo2026!'),login(resident,'client@demo.epacedula.ph','ClientDemo2026!')]);
  residentId=await resident.locator('[data-support-panel]').getAttribute('data-self');
  await resident.locator('[data-support-toggle]').click();
  await resident.locator('[data-support-send]').waitFor({state:'visible'});
  await resident.waitForFunction(()=>!document.querySelector('[data-support-send]').disabled);
  const text='Concern about my receipt <img src=x onerror="window.injected=true">';
  await resident.locator('[data-support-body]').fill(text);await resident.locator('[data-support-send]').click();
  await resident.getByText(text,{exact:true}).waitFor();
  check('Client sends persistent support message as text',!(await resident.evaluate(()=>window.injected)));
  await go(admin,'/admin/users');
  const row=admin.locator('tr').filter({hasText:'client@demo.epacedula.ph'});
  check('Admin sees online client separately from account status',await row.locator('.presence-label').innerText()==='Active now');
  await row.locator('[data-support-user]').click();
  await admin.getByText(text,{exact:true}).waitFor();
  check('Per-user Chat opens the correct saved conversation');
  await admin.locator('[data-support-body]').fill('Please send your receipt reference so we can help.');await admin.locator('[data-support-send]').click();
  await resident.getByText('Please send your receipt reference so we can help.',{exact:true}).waitFor({timeout:18000});
  check('Admin reply arrives in a separate client session');
  await admin.waitForFunction(()=>[...document.querySelectorAll('.chat-seen')].some(e=>e.textContent==='Seen'),null,{timeout:18000});
  check('Read acknowledgment updates the sender');
  await admin.screenshot({path:path.join(qa,'01-admin-chat-desktop.png'),fullPage:true});
  await go(resident,'/support');await resident.getByText(text,{exact:true}).waitFor();check('Conversation survives page navigation');
  await resident.screenshot({path:path.join(qa,'02-client-chat-desktop.png'),fullPage:true});
  await go(admin,'/admin/finance?q=BROWSER-001');
  const paymentRow=admin.locator('tr').filter({hasText:'BROWSER-001'});
  const link=paymentRow.getByRole('link',{name:'View / reconcile'});paymentId=Number((await link.getAttribute('href')).split('/').pop());await link.click();
  if(await admin.locator('[name=collecting_office_id]').count()){
   const option=admin.locator('[name=collecting_office_id] option').filter({hasText:'Poblacion'}).first();
   await admin.locator('[name=collecting_office_id]').selectOption(await option.getAttribute('value'));
   await admin.locator('[name=tax_amount]').fill('100.00');await admin.locator('[name=national_amount]').fill('0.00');
   await admin.getByRole('button',{name:'Save collection allocation'}).click();
  }
  await admin.getByRole('heading',{name:'Record treasury acknowledgment'}).waitFor();
  check('Barangay collection displays 50/50 treasury shares',(await admin.locator('.distribution-grid article > strong').allTextContents()).slice(0,2).every(t=>t.includes('50.00')));
  if(!(await admin.locator('td').filter({hasText:/^BROWSER-ACK-40$/}).count())){
   await admin.locator('[name=recipient]').selectOption('MUNICIPAL');await admin.locator('[name=amount]').fill('40.00');
   await admin.locator('[name=reference]').fill('BROWSER-ACK-40');await admin.locator('[name=received_by]').fill('Municipal Treasury QA');
   await admin.getByRole('button',{name:'Save acknowledgment'}).click();
  }
  check('Partial remittance has an outstanding balance',(await admin.locator('.distribution-grid').innerText()).includes('Partially received'));
  await admin.screenshot({path:path.join(qa,'03-admin-payment-distribution.png'),fullPage:true});
  await go(resident,`/client/payments/${paymentId}/distribution`);
  check('Client can see the actual acknowledgment reference',(await resident.locator('#main-content').innerText()).includes('BROWSER-ACK-40'));
  check('Client sees the remaining municipal balance',(await resident.locator('.distribution-grid article').nth(1).innerText()).includes('10.00'));
  await resident.screenshot({path:path.join(qa,'04-client-payment-distribution.png'),fullPage:true});
  await go(admin,'/admin/dashboard?year=2026&month=10');
  check('Admin sees monthly leaders and all twelve months',await admin.locator('.monthly-ranking tbody tr').count()===12);
  await admin.locator('#monthly-ranking').screenshot({path:path.join(qa,'05-monthly-request-ranking.png')});
  await go(admin,'/admin/finance');await admin.screenshot({path:path.join(qa,'06-admin-treasury-totals.png'),fullPage:true});
  await resident.setViewportSize({width:390,height:844});
  await go(resident,'/client/payments');check('Mobile payments do not overflow horizontally',await fits(resident));
  await resident.screenshot({path:path.join(qa,'07-client-payments-mobile.png'),fullPage:true});
  await resident.locator('[data-support-toggle]').click();
  check('Mobile chat fits within the screen',await resident.locator('[data-support-panel]').evaluate(e=>{const b=e.getBoundingClientRect();return b.left>=0&&b.right<=innerWidth&&b.top>=0&&b.bottom<=innerHeight;}));
  await resident.screenshot({path:path.join(qa,'08-client-chat-mobile.png'),fullPage:true});
  await resident.locator('[data-support-close]').click();
  await go(resident,`/client/payments/${paymentId}/distribution`);check('Mobile distribution cards fit',await fits(resident));
  await resident.screenshot({path:path.join(qa,'09-client-distribution-mobile.png'),fullPage:true});
  await resident.locator('form[action="/auth/logout"] button').click();
  await go(admin,'/admin/users');
  check('Signing out marks the client offline',await admin.locator('tr').filter({hasText:'client@demo.epacedula.ph'}).locator('.presence-label').innerText()==='Offline');
  await admin.setViewportSize({width:390,height:844});await go(admin,'/support?user='+residentId);
  await admin.getByText(text,{exact:true}).waitFor();check('Admin mobile inbox fits',await fits(admin));
  await admin.screenshot({path:path.join(qa,'10-admin-inbox-mobile.png'),fullPage:true});
  await go(admin,'/admin/dashboard?year=2026&month=10');check('Mobile admin ranking fits',await fits(admin));
  check('No JavaScript runtime errors',errors.length===0);
  fs.writeFileSync(path.join(qa,'browser-results.json'),JSON.stringify({results,errors,residentId,paymentId},null,2));
 }catch(error){await admin.screenshot({path:path.join(qa,'failure-admin.png'),fullPage:true});await resident.screenshot({path:path.join(qa,'failure-client.png'),fullPage:true});throw error;}
 finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
