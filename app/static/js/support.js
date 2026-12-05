(() => {
  'use strict';
  const panel = document.querySelector('[data-support-panel]');
  if (!panel) return;
  const $ = selector => panel.querySelector(selector);
  const admin = panel.dataset.admin === 'true', self = Number(panel.dataset.self);
  const list = $('[data-support-contacts]'), log = $('[data-support-messages]');
  const body = $('[data-support-body]'), send = $('[data-support-send]'), error = $('[data-support-error]');
  const pageHost = document.querySelector('[data-support-page]');
  const drafts = new Map(), retries = new Map();
  let active = null, revision = 0, page = 1, query = '', rows = new Map(), signature = '', busy = false, sending = false, inboxBusy = false, searchTimer;
  const node = (tag, text, cls) => { const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (cls) el.className = cls; return el; };
  const presence = online => node('span', online ? 'Active now' : 'Offline', 'presence-label ' + (online ? 'online' : 'offline'));
  async function api(path, options = {}) {
    const response = await fetch('/support' + path, {credentials:'same-origin', cache:'no-store', redirect:'error', ...options,
      headers:{Accept:'application/json', ...(options.method ? {'Content-Type':'application/json', 'X-CSRFToken':document.querySelector('meta[name="csrf-token"]').content} : {}), ...options.headers}});
    if (!response.ok) {
      let detail; try { detail = await response.json(); } catch (_) { /* HTML authentication/error response. */ }
      throw Error(detail?.error || (response.status === 429 ? 'Please wait a moment before trying again.' : 'Messages could not connect. Refresh or sign in again.'));
    }
    return response.json();
  }
  async function heartbeat() {
    if (document.hidden) return;
    try { await api('/heartbeat', {method:'POST', body:'{}'}); } catch (_) { /* Presence expires automatically when disconnected. */ }
  }
  async function inbox() {
    if (document.hidden || inboxBusy) return;
    inboxBusy = true;
    const expectedQuery = query, expectedPage = page;
    try {
      const data = await api('/inbox?' + new URLSearchParams({q:query, page}));
      document.querySelectorAll('[data-support-unread]').forEach(el => { el.textContent = data.unread; el.hidden = !data.unread; });
      if (expectedQuery !== query || expectedPage !== page) return;
      list.replaceChildren();
      data.contacts.forEach(contact => {
        const button = node('button', undefined, 'support-contact' + (active === contact.id ? ' selected' : ''));
        button.type = 'button'; button.dataset.user = contact.id;
        button.append(node('strong', contact.name), node('small', contact.email), presence(contact.online));
        if (!contact.enabled) button.append(node('small', 'Account disabled'));
        if (contact.unread) button.append(node('b', contact.unread + ' unread', 'chat-unread'));
        button.addEventListener('click', () => select(contact.id)); list.append(button);
      });
      if (!data.contacts.length) list.append(node('p', 'No users found.', 'support-empty'));
      $('[data-support-prev]').hidden = page <= 1;
      $('[data-support-next]').hidden = !data.more;
    } catch (exc) { if (!panel.hidden) error.textContent = exc.message; }
    finally { inboxBusy = false; if (expectedQuery !== query || expectedPage !== page) inbox(); }
  }
  function render() {
    const ordered = [...rows.values()].sort((a,b) => a.id-b.id);
    const next = JSON.stringify(ordered);
    if (signature === next) return;
    const bottom = log.scrollHeight - log.scrollTop - log.clientHeight < 85;
    signature = next; log.replaceChildren();
    if (!ordered.length) log.append(node('p', 'No messages yet. Start the conversation below.', 'support-empty'));
    ordered.forEach(message => {
      const bubble = node('article', undefined, 'chat-message ' + (message.from_admin === admin ? 'outgoing' : 'incoming'));
      bubble.append(node('small', message.sender), node('p', message.body));
      const time = node('time', new Intl.DateTimeFormat('en-PH', {month:'short', day:'numeric', hour:'numeric', minute:'2-digit', timeZone:'Asia/Manila'}).format(new Date(message.created_at)));
      time.dateTime = message.created_at; bubble.append(time);
      if (message.from_admin === admin) bubble.append(node('small', message.read ? 'Seen' : 'Sent', 'chat-seen'));
      log.append(bubble);
    });
    if (bottom) log.scrollTop = log.scrollHeight;
  }
  async function messages(older = false) {
    if (!active || panel.hidden || document.hidden || busy) return;
    busy = true;
    const expected = revision, user = active;
    try {
      const before = older && rows.size ? '?before=' + Math.min(...rows.keys()) : '';
      const data = await api('/threads/' + user + before);
      if (expected !== revision) return;
      const first = rows.size === 0;
      const height = log.scrollHeight, position = log.scrollTop;
      data.messages.forEach(message => rows.set(message.id, message));
      $('[data-support-peer]').replaceChildren(node('strong', data.peer.name), presence(data.peer.online));
      send.disabled = !data.peer.enabled || sending;
      if (first || older) $('[data-support-older]').hidden = !data.more;
      render();
      if (older) log.scrollTop = position + log.scrollHeight-height;
      if (first) log.scrollTop = log.scrollHeight;
      const ids = data.messages.filter(m => m.from_admin !== admin && !m.read).map(m => m.id);
      if (ids.length && !panel.hidden && !document.hidden) {
        await api('/threads/' + user + '/read', {method:'POST', body:JSON.stringify({ids})});
        ids.forEach(id => { if (rows.has(id)) rows.get(id).read = true; });
        await inbox();
      }
      error.textContent = '';
    } catch (exc) { if (expected === revision) error.textContent = exc.message; }
    finally { busy = false; if (expected !== revision) messages(); }
  }
  function select(user) {
    if (sending) return;
    if (active) drafts.set(active, body.value);
    active = Number(user); revision++; rows = new Map(); signature = ''; body.value = drafts.get(active) || '';
    error.textContent = ''; log.replaceChildren(node('p', 'Loading conversation…', 'support-empty'));
    list.querySelectorAll('[data-user]').forEach(el => el.classList.toggle('selected', Number(el.dataset.user) === active));
    send.disabled = true; $('[data-support-older]').hidden = true; messages();
  }
  function open(user) {
    panel.hidden = false;
    if (user && active !== Number(user)) select(user);
    if (!admin && !active) select(self);
    inbox(); messages(); body.focus();
  }
  document.addEventListener('click', event => {
    const trigger = event.target.closest('[data-support-toggle], [data-support-user]');
    if (!trigger) return;
    event.preventDefault(); open(trigger.dataset.supportUser);
  });
  $('[data-support-close]').addEventListener('click', () => { panel.hidden = true; document.querySelector('[data-support-toggle]')?.focus(); });
  panel.addEventListener('keydown', event => { if (event.key === 'Escape' && !pageHost) { panel.hidden = true; document.querySelector('[data-support-toggle]')?.focus(); } });
  $('[data-support-form]').addEventListener('submit', async event => {
    event.preventDefault();
    const text = body.value.trim(), user = active;
    if (!user || !text || sending) return;
    const previous = retries.get(user);
    const token = previous?.body === text ? previous.token : crypto.randomUUID();
    retries.set(user, {body:text, token}); sending = true; send.disabled = true; body.disabled = true;
    try {
      const data = await api('/threads/' + user + '/messages', {method:'POST', body:JSON.stringify({body:text, token})});
      rows.set(data.message.id, data.message); body.value = ''; drafts.delete(user); retries.delete(user); render(); log.scrollTop = log.scrollHeight; error.textContent = ''; inbox();
    } catch (exc) { error.textContent = exc.message + ' Your draft is saved here; retry Send.'; }
    finally { sending = false; send.disabled = false; body.disabled = false; body.focus(); }
  });
  $('[data-support-search]')?.addEventListener('input', event => { clearTimeout(searchTimer); query = event.target.value.trim(); page = 1; searchTimer = setTimeout(inbox, 250); });
  $('[data-support-prev]').addEventListener('click', () => { page = Math.max(1,page-1); inbox(); });
  $('[data-support-next]').addEventListener('click', () => { page++; inbox(); });
  $('[data-support-older]').addEventListener('click', () => messages(true));
  if (pageHost) {
    pageHost.append(panel); panel.classList.add('support-page-panel'); $('[data-support-close]').hidden = true;
    document.querySelector('[data-support-toggle]').hidden = true;
    open(admin ? new URLSearchParams(location.search).get('user') : self);
  }
  heartbeat(); inbox();
  setInterval(heartbeat, 25000); setInterval(inbox, 15000); setInterval(() => messages(), 5000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { heartbeat(); inbox(); messages(); } });
})();
