const {chromium}=require('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const qa=path.resolve('tmp/support-finance-qa'),base='http://127.0.0.1:5002';
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const a=await browser.newContext({viewport:{width:1440,height:1000}}),c=await browser.newContext({viewport:{width:390,height:844}});
 const admin=await a.newPage(),client=await c.newPage(),errors=[];let checks=0;
 for(const p of [admin,client]){p.setDefaultTimeout(20000);p.on('pageerror',e=>errors.push(e.message));}
 const login=async(p,email,password)=>{await p.goto(base+'/auth/login');await p.locator('#email').fill(email);await p.locator('#password').fill(password);await p.locator('.auth-card [type=submit]').click();await p.locator('.sidebar').waitFor();};
 const pass=name=>{console.log('PASS '+name);checks++;};
 try{
  await Promise.all([login(admin,'admin@demo.epacedula.ph','AdminDemo2026!'),login(client,'client@demo.epacedula.ph','ClientDemo2026!')]);
  const {paymentId}=JSON.parse(fs.readFileSync(path.join(qa,'browser-results.json')));
  await client.goto(base+`/client/payments/${paymentId}/distribution`);
  assert(await client.locator('[data-live-page]').count());
  await admin.goto(base+`/admin/finance/payments/${paymentId}`);
  if(!(await admin.locator('td').filter({hasText:/^BROWSER-LIVE-5$/}).count())){
   await admin.locator('[name=recipient]').selectOption('MUNICIPAL');await admin.locator('[name=amount]').fill('5.00');await admin.locator('[name=reference]').fill('BROWSER-LIVE-5');await admin.locator('[name=received_by]').fill('Municipal Treasury QA');await admin.getByRole('button',{name:'Save acknowledgment'}).click();
  }
  await client.locator('td').filter({hasText:/^BROWSER-LIVE-5$/}).waitFor();pass('Client distribution receives live acknowledgment updates');
  await client.locator('[data-support-toggle]').click();
  assert(await client.locator('.support-contacts').isHidden());
  const close=client.locator('[data-support-close]');assert(await close.evaluate(e=>getComputedStyle(e).backgroundColor!==getComputedStyle(e).color));pass('Mobile chat close control is visible and redundant contact list is hidden');
  await client.screenshot({path:path.join(qa,'08-client-chat-mobile.png'),fullPage:true});
  await close.click();await client.goto(base+'/support');
  assert((await client.locator('.page-heading').boundingBox()).x>0);pass('Full-page support has mobile page spacing');
  await client.screenshot({path:path.join(qa,'11-client-support-mobile-final.png'),fullPage:true});
  await admin.goto(base+'/admin/finance');assert(await admin.locator('[data-live-page]').count());
  await admin.locator('[name=period]').fill('2026-10');await admin.waitForURL(/period=2026-10/);pass('Treasury month filter updates through shared live controls');
  await admin.goto('file:///'+path.resolve('docs/SUPPORT_TREASURY_FLOW.html').replaceAll('\\','/'));await admin.emulateMedia({media:'print'});
  assert(await admin.locator('.step').count()===12);await admin.screenshot({path:path.join(qa,'12-printable-flow.png'),fullPage:true});pass('Printable workflow renders all process steps');
  assert(errors.length===0);pass('Final screens have no JavaScript runtime errors');
  fs.writeFileSync(path.join(qa,'final-checks.json'),JSON.stringify({checks,errors},null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
