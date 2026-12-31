// app.js - router, state, fetch helpers

import { initLang, langButton, t, toggleLang } from '/web/i18n.js';

export const $  = (sel, root=document) => root.querySelector(sel);
export const $$ = (sel, root=document) => Array.from(root.querySelectorAll(sel));

const COMPACT = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 });
export const fmt = {
  int:   n => (n ?? 0).toLocaleString('en-US'),
  compact: n => COMPACT.format(n ?? 0),
  usd:   n => n == null ? '-' : '$' + Number(n).toFixed(2),
  usd4:  n => n == null ? '-' : '$' + Number(n).toFixed(4),
  pct:   n => n == null ? '-' : (n * 100).toFixed(0) + '%',
  short: (s, n=80) => s == null ? '' : (s.length > n ? s.slice(0, n - 1) + '…' : s),
  htmlSafe: s => (s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  modelClass: m => {
    const s = (m || '').toLowerCase();
    if (s.includes('fable') || s.includes('mythos')) return 'fable';
    if (s.includes('opus'))   return 'opus';
    if (s.includes('sonnet')) return 'sonnet';
    if (s.includes('haiku'))  return 'haiku';
    return '';
  },
  modelShort: m => (m || '').replace('claude-', ''),
  ts: t => (t || '').slice(0, 16).replace('T', ' '),
};

export async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error(`${path} → ${r.status}`);
  return r.json();
}

export const state = { plan: 'api', pricing: null };

const ROUTES = {
  '/overview': { loader: () => import('/web/routes/overview.js'), label: 'nav.overview' },
  '/prompts':  { loader: () => import('/web/routes/prompts.js'),  label: 'nav.prompts' },
  '/sessions': { loader: () => import('/web/routes/sessions.js'), label: 'nav.sessions' },
  '/projects': { loader: () => import('/web/routes/projects.js'), label: 'nav.projects' },
  '/skills':   { loader: () => import('/web/routes/skills.js'),   label: 'nav.skills' },
  '/tips':     { loader: () => import('/web/routes/tips.js'),     label: 'nav.tips' },
  '/settings': { loader: () => import('/web/routes/settings.js'), label: 'nav.settings' },
};

function buildTopbar() {
  const wrap = document.createElement('header');
  wrap.className = 'topbar';
  wrap.innerHTML = `
    <a href="#/overview" class="brand" style="text-decoration:none">
      <img src="/web/assets/brand/logo-dn.png" alt="DN">
      <div class="stack">
        <span>${t('app.title')}</span>
        <span class="sub">${t('app.subtitle')}</span>
      </div>
    </a>
    <nav>
      ${Object.entries(ROUTES).map(([p, r]) => `<a href="#${p}" data-route="${p}">${t(r.label)}</a>`).join('')}
    </nav>
    <div class="spacer"></div>
    <span class="pill gold" id="plan-pill">${fmt.htmlSafe(state.plan)}</span>
    <span class="pill muted" title="${t('privacy.title')}">${t('privacy.label')}</span>
    ${langButton()}
  `;
  $('[data-lang-toggle]', wrap).addEventListener('click', () => {
    toggleLang();
    buildTopbar();
    render();
  });
  $('header.topbar')?.remove();
  document.body.prepend(wrap);
}

function setActiveTab(routeKey) {
  $$('header.topbar nav a').forEach(a => a.classList.toggle('active', a.dataset.route === routeKey));
}

async function render() {
  const hash = location.hash.replace(/^#/, '') || '/overview';
  const path = hash.split('?')[0];
  let key = path;
  if (path.startsWith('/sessions/')) key = '/sessions';
  setActiveTab(key);
  const route = ROUTES[key] || ROUTES['/overview'];
  const mod = await route.loader();
  $('#app').innerHTML = '';
  try {
    await mod.default($('#app'));
  } catch (e) {
    $('#app').innerHTML = `<div class="card"><h2>${t('app.error')}</h2><pre>${fmt.htmlSafe(String(e.stack || e))}</pre></div>`;
  }
}

async function firstRun() {
  if (localStorage.getItem('td.plan-set')) return;
  const plans = Object.entries(state.pricing.plans);
  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay';
  const draw = selected => {
    overlay.innerHTML = `
    <div class="modal">
      <h2>${t('first.title')}</h2>
      <p>${t('first.text')}</p>
      <select id="firstplan" style="width:100%">
        ${plans.map(([k,v]) => `<option value="${k}" ${k === selected ? 'selected' : ''}>${v.label}${v.monthly ? ` · ${t('plan.monthly', { price: v.monthly })}` : ''}</option>`).join('')}
      </select>
      <div class="actions">
        ${langButton()}
        <div class="spacer"></div>
        <button class="primary" id="firstsave">${t('first.continue')}</button>
      </div>
    </div>`;
  };
  draw(state.plan);
  document.body.appendChild(overlay);
  await new Promise(res => overlay.addEventListener('click', async e => {
    if (e.target.closest('[data-lang-toggle]')) {
      const chosen = $('#firstplan', overlay).value;
      toggleLang();
      buildTopbar();
      draw(chosen);
      return;
    }
    if (!e.target.closest('#firstsave')) return;
    const plan = $('#firstplan', overlay).value;
    await fetch('/api/plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ plan }) });
    localStorage.setItem('td.plan-set', '1');
    overlay.remove();
    res();
  }));
  state.plan = (await api('/api/plan')).plan;
}

async function boot() {
  await initLang();
  buildTopbar();
  const planResp = await api('/api/plan');
  state.plan = planResp.plan;
  state.pricing = planResp.pricing;
  $('#plan-pill').textContent = state.plan;

  await firstRun();

  window.addEventListener('hashchange', render);
  await render();

  // Privacy blur (Cmd+B / Ctrl+B)
  window.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'b') {
      e.preventDefault();
      document.body.classList.toggle('privacy-on');
    }
  });

  // SSE diff stream
  try {
    const es = new EventSource('/api/stream');
    es.onmessage = ev => {
      try {
        const evt = JSON.parse(ev.data);
        if (evt.type === 'scan') render();
      } catch {}
    };
  } catch {}
}

boot();
