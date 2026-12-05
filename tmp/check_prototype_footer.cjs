const {chromium}=require('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const {pathToFileURL}=require('url'),path=require('path'),fs=require('fs'),assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const context=await browser.newContext();const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const url=pathToFileURL(path.resolve('deliverables/ePACedula_Interactive_Prototype/index.html')).href;
 const output=path.resolve('tmp/prototype-footer-qa');fs.mkdirSync(output,{recursive:true});
 for(const viewport of [{width:1440,height:1000},{width:390,height:844}]){
  await page.setViewportSize(viewport);
  for(const route of ['how','verify','login','register','privacy','']){
   await page.goto(url+'#/'+route);await page.reload();await page.locator('.public-footer').waitFor();
   const metrics=await page.evaluate(()=>{const f=document.querySelector('.public-footer'),m=document.querySelector('.public-page>main'),r=f.getBoundingClientRect();return{bottom:r.bottom+scrollY,top:r.top+scrollY,mainBottom:m.getBoundingClientRect().bottom+scrollY,height:document.documentElement.scrollHeight,viewport:innerHeight,wide:document.documentElement.scrollWidth>innerWidth+1,position:getComputedStyle(f).position};});
   assert(Math.abs(metrics.bottom-metrics.height)<=2,JSON.stringify({route,viewport,metrics}));
   assert(metrics.top>=metrics.mainBottom-1,'Footer overlaps content '+route);assert(!metrics.wide,'Horizontal overflow '+route);
   if(viewport.width===1440&&['how','verify','login'].includes(route))assert(Math.abs(metrics.bottom-viewport.height)<=2,'Short-page footer is not at bottom '+route);
   await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));
   assert(Math.abs(await page.locator('.public-footer').evaluate(e=>e.getBoundingClientRect().bottom)-viewport.height)<=2,'Footer leaves bottom gap '+route);
   if(['how','verify','login'].includes(route))await page.screenshot({path:path.join(output,route+'-'+viewport.width+'.png'),fullPage:true});
   console.log('PASS '+(route||'landing')+' '+viewport.width+'px: footer at page bottom without overlap');
  }
 }
 assert.equal(errors.length,0);console.log('PASS no JavaScript runtime errors');await browser.close();
})();
