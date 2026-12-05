const {chromium}=require('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path=require('path');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const context=await browser.newContext({viewport:{width:600,height:1100}});const page=await context.newPage();
 try{
  await page.goto('http://127.0.0.1:5004/auth/login');await page.locator('#email').fill('admin@demo.epacedula.ph');await page.locator('#password').fill('AdminDemo2026!');await page.locator('.auth-card [type=submit]').click();await page.locator('.sidebar').waitFor();
  await page.goto('http://127.0.0.1:5004/support?user=3');await page.getByText('Good afternoon. May I ask about the remaining balance for my cedula payment?',{exact:true}).waitFor();
  await page.locator('[data-support-body]').blur();await page.locator('[data-support-panel]').screenshot({path:path.resolve('tmp/enterprise-paper-20261017/chat-clean.png')});
  await page.goto('http://127.0.0.1:5004/admin/finance');await page.locator('.finance-totals').screenshot({path:path.resolve('tmp/enterprise-paper-20261017/treasury-readable.png')});
  await page.goto('http://127.0.0.1:5004/admin/dashboard?year=2026&month=10');await page.locator('.ranking-highlight').screenshot({path:path.resolve('tmp/enterprise-paper-20261017/ranking-readable.png')});
  await page.locator('form[action="/auth/logout"] button').click();await page.goto('http://127.0.0.1:5004/auth/login');await page.locator('#email').fill('client@demo.epacedula.ph');await page.locator('#password').fill('ClientDemo2026!');await page.locator('.auth-card [type=submit]').click();await page.locator('.sidebar').waitFor();
  await page.goto('http://127.0.0.1:5004/client/payments/2/distribution');await page.locator('[data-support-toggle]').evaluate(e=>e.hidden=true);await page.locator('.distribution-grid').screenshot({path:path.resolve('tmp/enterprise-paper-20261017/distribution-readable.png')});
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
