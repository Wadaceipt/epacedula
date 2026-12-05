const {chromium}=require('C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const {pathToFileURL}=require('url');
const path=require('path');
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const p=await b.newPage({viewport:{width:1280,height:900}});
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(path.resolve('tmp/ePACedula_interactive_qa/extracted/ePACedula_Interactive_Prototype/index.html')).href);
 await p.getByRole('link',{name:'Sign in',exact:true}).click();
 await p.getByRole('button',{name:'Choose an account',exact:true}).click();
 await p.locator('[data-action="use-account"][data-id="u-admin"]').click();
 await p.getByRole('heading',{name:'Municipal overview',level:1,exact:true}).waitFor();
 if(errors.length)throw Error(errors.join('; '));
 console.log(JSON.stringify({extracted_zip:'PASS',browser:await b.version(),chart_links:await p.locator('svg[aria-label*="all 19"] a').count(),errors}));
 await b.close();
})().catch(e=>{console.error(e);process.exitCode=1});
