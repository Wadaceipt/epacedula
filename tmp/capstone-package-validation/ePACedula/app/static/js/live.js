(() => {
  'use strict';
  let controller,revision=0,timer,updating=false;
  const main=()=>document.getElementById('main-content');
  const status=(message,error=false)=>{const el=document.querySelector('[data-live-status]');if(el){el.textContent=message;el.classList.toggle('is-error',error);}};
  const paused=()=>document.hidden||document.querySelector('dialog[open]')||document.body.classList.contains('notifications-open');
  async function update(url,{poll=false,push=false}={}){
    if(!main()?.hasAttribute('data-live-page')||paused())return;
    const serial=++revision;controller?.abort();controller=new AbortController();updating=true;if(!poll)status('Updating…');
    const focused=document.activeElement,form=focused?.closest('[data-live-controls]'),name=focused?.name;
    const selection=focused?.tagName==='INPUT'&&['text','search'].includes(focused.type)?[focused.selectionStart,focused.selectionEnd]:null,scroll=[window.scrollX,window.scrollY];
    try{
      const response=await fetch(url,{headers:{'X-Live-Request':'1',Accept:'text/html'},cache:'no-store',signal:controller.signal});if(serial!==revision)return;
      if(response.redirected&&new URL(response.url).pathname==='/auth/login'){location.assign(response.url);return;}
      if(!response.ok)throw Error(response.status===400?'Check the selected values or date range.':response.status===403?'Your account cannot access these records.':'Connection interrupted. Retrying…');
      const doc=new DOMParser().parseFromString(await response.text(),'text/html'),next=doc.getElementById('main-content');if(!next?.hasAttribute('data-live-page'))throw Error('Sign in again to continue.');if(serial!==revision||paused())return;
      const controls=[...main().querySelectorAll('[data-live-controls]')],incoming=[...next.querySelectorAll('[data-live-controls]')];
      controls.forEach((control,i)=>{if(incoming[i]){const clone=control.cloneNode(true);[...control.elements].forEach((el,j)=>{if(clone.elements[j])clone.elements[j].value=el.value;});incoming[i].replaceWith(clone);}});
      const token=doc.querySelector('meta[name="csrf-token"]');if(token)document.querySelector('meta[name="csrf-token"]').content=token.content;
      main().replaceChildren(...next.childNodes);if(!poll)history[push?'pushState':'replaceState']({},'',url);
      if(form&&name){const replacement=main().querySelector(`[data-live-controls] [name="${CSS.escape(name)}"]`);replacement?.focus({preventScroll:true});if(selection&&replacement?.setSelectionRange)replacement.setSelectionRange(...selection);}
      window.scrollTo(...scroll);status('Live updates');document.dispatchEvent(new CustomEvent('ep:content'));
    }catch(error){if(error.name!=='AbortError'&&serial===revision)status(error.message,true);}finally{if(serial===revision)updating=false;}
  }
  const urlFor=form=>{const url=new URL(form.action||location.href,location.href);url.search='';for(const [k,v] of new FormData(form))if(v&&k!=='csrf_token'&&k!=='page')url.searchParams.set(k,v);url.hash=location.hash;return url.href;};
  const schedule=(form,delay)=>{clearTimeout(timer);controller?.abort();revision++;updating=false;timer=setTimeout(()=>{timer=undefined;update(urlFor(form));},delay);};
  document.addEventListener('input',ev=>{const f=ev.target.closest('[data-live-controls]');if(f)schedule(f,['search','text'].includes(ev.target.type)?280:0);});
  document.addEventListener('change',ev=>{const f=ev.target.closest('[data-live-controls]');if(f){const year=f.querySelector('#analytics-year'),month=f.querySelector('#analytics-month');if(year&&month){if(ev.target===month&&month.value&&!year.value)year.value=year.options[1]?.value||'';if(ev.target===year&&!year.value)month.value='';}schedule(f,0);}});
  document.addEventListener('submit',ev=>{if(ev.target.hasAttribute('data-live-controls')){ev.preventDefault();clearTimeout(timer);update(urlFor(ev.target));}});
  function controlsFromURL(url){main().querySelectorAll('[data-live-controls]').forEach(f=>{for(const el of f.elements)if(el.name)el.value=url.searchParams.get(el.name)||([...el.options||[]][0]?.value??'');});}
  document.addEventListener('click',ev=>{const a=ev.target.closest('a[data-live-navigation]');if(!a||ev.ctrlKey||ev.metaKey||ev.shiftKey||ev.altKey||ev.button!==0)return;const url=new URL(a.href,location.href);if(url.origin!==location.origin||url.pathname!==location.pathname)return;ev.preventDefault();clearTimeout(timer);controlsFromURL(url);update(url.href,{push:true});});
  window.addEventListener('popstate',()=>{if(main()?.hasAttribute('data-live-page')){controlsFromURL(new URL(location.href));update(location.href,{poll:true});}});
  const refresh=()=>{if(!updating&&!timer)update(location.href,{poll:true});};
  setInterval(refresh,12000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});window.addEventListener('focus',refresh);
  const form=document.querySelector('[data-live-verifier]');
  if(form){
    const input=form.querySelector('[name="lookup_value"]'),output=document.getElementById('verificationOutput');let delay,abort,sequence=0;
    const escape=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    async function lookup(announce=false){const value=input.value.trim().toUpperCase();if(!/^PAL-\d{4}-\d{6}$/.test(value)){output.removeAttribute('aria-busy');output.innerHTML=announce?'<div class="notice warning" role="alert">Enter a complete serial number: PAL, the four-digit year and the six-digit number.</div>':'';return;}const revision=++sequence;abort?.abort();abort=new AbortController();output.setAttribute('aria-busy','true');
      try{const r=await fetch('/api/v1/verification',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({value}),signal:abort.signal});const d=await r.json();if(revision!==sequence)return;if(!r.ok)throw Error(r.status===429?'Too many checks. Wait a moment before trying again.':d.error||'Verification is temporarily unavailable.');const labels={VALID:'Valid',REVOKED:'Revoked',EXPIRED:'Expired',NOT_FOUND:'Not Found',INVALID:'Invalid'},c=d.record,rows=c?[['Cedula serial',c.reference_number],['Issue date',c.issue_date],['Valid until',c.valid_until],['Issuing office',c.issuing_office],['Document holder',c.holder]]:[];output.innerHTML=`<div class="verification-result result-${d.result.toLowerCase()}"><div class="result-icon">${d.result==='VALID'?'✓':'!'}</div><div><span class="eyebrow">Verification result</span><h2>${escape(labels[d.result]||d.result)}</h2><p>${c?'This serial number is present in the ePACedula registry.':'No matching serial number was found. Check the printed serial and try again.'}</p>${c?'<dl>'+rows.map(([label,value])=>`<div><dt>${escape(label)}</dt><dd>${escape(value)}</dd></div>`).join('')+'</dl>':''}</div></div>`;
      }catch(error){if(error.name!=='AbortError'&&revision===sequence)output.innerHTML=`<div class="notice danger" role="alert">${escape(error.message)}</div>`;}finally{if(revision===sequence)output.removeAttribute('aria-busy');}
    }
    input.addEventListener('input',()=>{clearTimeout(delay);abort?.abort();sequence++;output.removeAttribute('aria-busy');output.innerHTML='';delay=setTimeout(lookup,550);});form.addEventListener('submit',ev=>{ev.preventDefault();clearTimeout(delay);lookup(true);});document.querySelector('[data-verify-clear]')?.addEventListener('click',()=>{clearTimeout(delay);abort?.abort();sequence++;input.value='';output.removeAttribute('aria-busy');output.innerHTML='';input.focus();});
  }
})();
