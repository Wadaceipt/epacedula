(() => {
  'use strict';
  const csrf=()=>document.querySelector('meta[name="csrf-token"]')?.content||'';
  const sidebar=document.getElementById('sidebar'),backdrop=document.querySelector('[data-modal-backdrop]'),panel=document.getElementById('notificationPanel'),list=document.getElementById('notificationList');
  const escape=v=>String(v??'').replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
  function closePanels(){sidebar?.classList.remove('open');panel?.classList.remove('open');panel?.setAttribute('aria-hidden','true');document.body.classList.remove('sidebar-open','notifications-open');document.querySelector('[data-toggle-sidebar]')?.setAttribute('aria-expanded','false');if(backdrop)backdrop.hidden=true;}
  async function notifications(){
    if(!list||document.hidden)return;
    try{const r=await fetch('/api/v1/notifications',{headers:{Accept:'application/json'},cache:'no-store'});if(!r.ok)return;const data=await r.json(),unread=data.items.filter(n=>!n.is_read).length,button=document.querySelector('[data-notification-toggle]');let count=button?.querySelector('span');if(unread){if(!count){count=document.createElement('span');button.append(count);}count.textContent=unread;}else count?.remove();
      if(panel?.classList.contains('open'))list.innerHTML=data.items.length?data.items.map(n=>`<a class="notification-item ${n.is_read?'':'unread'}" href="${escape(n.action_url||'#')}" data-notification-id="${n.id}"><span></span><div><strong>${escape(n.title)}</strong><small>${escape(n.message)}</small></div></a>`).join(''):'<div class="loading-state">You are all caught up.</div>';
    }catch{if(panel?.classList.contains('open'))list.textContent='Notifications are temporarily unavailable.';}
  }
  async function recordModal(link){
    const url=new URL(link.href,location.href);if(url.origin!==location.origin)return;
    const modal=document.getElementById('recordDialog'),content=modal.querySelector('[data-record-content]');document.getElementById('recordDialogTitle').textContent='Loading record…';content.textContent='Loading…';modal.showModal();
    try{const r=await fetch(url,{cache:'no-store'});if(!r.ok)throw Error('This record is unavailable to your account.');const doc=new DOMParser().parseFromString(await r.text(),'text/html'),form=doc.querySelector('.form-page form[method="post"]');if(!form)throw Error('Your session has expired. Sign in to continue.');form.setAttribute('action',url.href);
      form.querySelectorAll('a.button.ghost').forEach(a=>{const b=document.createElement('button');b.type='button';b.className=a.className;b.textContent='Cancel';b.setAttribute('data-close-modal','');a.replaceWith(b);});document.getElementById('recordDialogTitle').textContent=doc.querySelector('.form-page h1')?.textContent||'Edit record';content.replaceChildren(form);initialise(content);form.querySelector('input:not([type="hidden"]),select,textarea')?.focus();
    }catch(error){content.textContent=error.message;}
  }
  document.addEventListener('click',async event=>{
    const t=event.target.closest('button,a');if(!t)return;
    if(t.matches('.flash button')){t.closest('.flash').remove();return;}
    if(t.hasAttribute('data-toggle-sidebar')){const open=!sidebar?.classList.contains('open');closePanels();sidebar?.classList.toggle('open',open);document.body.classList.toggle('sidebar-open',open);t.setAttribute('aria-expanded',String(open));if(backdrop)backdrop.hidden=!open;}
    if(t.hasAttribute('data-notification-toggle')){closePanels();panel?.classList.add('open');panel?.setAttribute('aria-hidden','false');document.body.classList.add('notifications-open');if(backdrop)backdrop.hidden=false;await notifications();}
    if(t.hasAttribute('data-notification-close'))closePanels();
    if(t.hasAttribute('data-read-all')){const r=await fetch('/api/v1/notifications/read-all',{method:'POST',headers:{'X-CSRFToken':csrf()}});if(r.ok)await notifications();}
    if(t.dataset.notificationId)fetch(`/api/v1/notifications/${t.dataset.notificationId}/read`,{method:'POST',headers:{'X-CSRFToken':csrf()},keepalive:true}).catch(()=>{});
    if(t.hasAttribute('data-record-modal')){event.preventDefault();await recordModal(t);}
    if(t.dataset.openModal)document.getElementById(t.dataset.openModal)?.showModal();
    if(t.hasAttribute('data-close-modal'))t.closest('dialog')?.close();
    if(t.dataset.passwordToggle){const input=document.getElementById(t.dataset.passwordToggle);if(input){const show=input.type==='password';input.type=show?'text':'password';t.setAttribute('aria-pressed',String(show));t.setAttribute('aria-label',show?'Hide password':'Show password');}}
    if(t.dataset.confirmAction&&!window.confirm(t.dataset.confirmAction))event.preventDefault();
  });
  document.addEventListener('submit',event=>{
    const form=event.target;if(form.method!=='post'||form.hasAttribute('data-live-verifier')||event.defaultPrevented)return;
    if(form.dataset.confirm&&!window.confirm(form.dataset.confirm)){event.preventDefault();return;}
    if((form.getAttribute('action')||'').includes('/reissue'))return;
    if(form.dataset.submitting==='true'){event.preventDefault();return;}form.dataset.submitting='true';
    if(event.submitter?.name){const input=document.createElement('input');input.type='hidden';input.name=event.submitter.name;input.value=event.submitter.value;form.append(input);}
    form.querySelectorAll('button[type="submit"],input[type="submit"],button:not([type])').forEach(b=>{b.disabled=true;b.setAttribute('aria-busy','true');});
  });
  backdrop?.addEventListener('click',closePanels);document.addEventListener('keydown',ev=>{if(ev.key==='Escape')closePanels();});
  document.addEventListener('click',ev=>{if(ev.target.matches('dialog[open]')){const r=ev.target.getBoundingClientRect();if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)ev.target.close();}});
  let addressData;
  async function directory(url){if(!addressData){const r=await fetch(url,{headers:{Accept:'application/json'}});if(!r.ok)throw Error('Directory unavailable');addressData=(await r.json()).barangays;}return addressData;}
  function other(container,select){const group=container.querySelector(`[data-other-field="${select.dataset.location}"]`);if(group){group.hidden=select.value!=='__other__';const input=group.querySelector('input');if(input)input.required=!group.hidden;}}
  async function populate(container,reset){const b=container.querySelector('[data-barangay]');try{const data=await directory(container.dataset.directory);container.querySelectorAll('[data-location]').forEach(s=>{const old=reset?'':s.value,names=data[b.value]?.[s.dataset.location]||[];s.replaceChildren(new Option('Select or leave blank',''),...names.map(n=>new Option(n,n)),new Option('My location is not listed','__other__'));s.value=[...s.options].some(o=>o.value===old)?old:'';other(container,s);});}catch{if(reset)container.querySelectorAll('[data-location]').forEach(s=>{s.replaceChildren(new Option('Select or leave blank',''),new Option('My location is not listed','__other__'));s.value='__other__';other(container,s);});}}
  document.addEventListener('change',ev=>{const c=ev.target.closest('[data-address-fields]');if(!c)return;if(ev.target.hasAttribute('data-barangay'))populate(c,true);if(ev.target.hasAttribute('data-location'))other(c,ev.target);});
  function initialise(root=document){root.querySelectorAll('.flash:not(.danger):not(.error)').forEach(f=>{if(!f.dataset.dismissScheduled){f.dataset.dismissScheduled='true';setTimeout(()=>f.remove(),7000);}});root.querySelectorAll('dialog[data-auto-open]').forEach(d=>{if(!d.open)d.showModal();});root.querySelectorAll('[data-address-fields]').forEach(c=>{if(c.dataset.initialised)return;c.dataset.initialised='true';c.querySelectorAll('[data-location]').forEach(s=>other(c,s));populate(c,false);});}
  document.addEventListener('ep:content',()=>initialise(document.getElementById('main-content')));initialise();if(list)setInterval(notifications,20000);
  window.addEventListener('pageshow',ev=>{if(ev.persisted)document.querySelectorAll('[data-submitting]').forEach(f=>{delete f.dataset.submitting;f.querySelectorAll('[aria-busy]').forEach(b=>{b.disabled=false;b.removeAttribute('aria-busy');});});});
})();
