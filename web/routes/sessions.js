import { api, fmt } from '/web/app.js';
import { t } from '/web/i18n.js';

export default async function (root) {
  const id = decodeURIComponent(location.hash.split('/')[2] || '');
  if (!id) return renderList(root);
  return renderSession(root, id);
}

async function renderList(root) {
  const list = await api('/api/sessions?limit=100');
  root.innerHTML = `
    <div class="card">
      <h2>${t('nav.sessions')}</h2>
      <table>
        <thead><tr><th>${t('term.started')}</th><th>${t('term.project')}</th><th class="num">${t('term.turns')}</th><th class="num">${t('term.tokens')}</th><th>${t('term.session')}</th></tr></thead>
        <tbody>
          ${list.map(s => `
            <tr>
              <td class="mono">${fmt.ts(s.started)}</td>
              <td title="${fmt.htmlSafe(s.project_slug)}">${fmt.htmlSafe(s.project_name || s.project_slug)}</td>
              <td class="num">${fmt.int(s.turns)}</td>
              <td class="num">${fmt.int(s.tokens)}</td>
              <td><a href="#/sessions/${encodeURIComponent(s.session_id)}" class="mono">${fmt.htmlSafe(s.session_id.slice(0,8))}…</a></td>
            </tr>`).join('') || `<tr><td colspan="5" class="muted">${t('sessions.empty')}</td></tr>`}
        </tbody>
      </table>
    </div>`;
}

async function renderSession(root, id) {
  const turns = await api('/api/sessions/' + encodeURIComponent(id));
  let totalIn = 0, totalOut = 0, totalCacheRd = 0;
  let modelCounts = {};
  for (const r of turns) {
    if (r.type !== 'assistant') continue;
    totalIn += r.input_tokens || 0;
    totalOut += r.output_tokens || 0;
    totalCacheRd += r.cache_read_tokens || 0;
    const m = r.model || 'unknown';
    modelCounts[m] = (modelCounts[m] || 0) + 1;
  }
  const slug = (turns[0] && turns[0].project_slug) || '';
  const cwd = (turns.find(r => r.cwd) || {}).cwd || '';
  const base = cwd ? cwd.replace(/\\/g, '/').replace(/\/+$/, '').split('/').pop() : '';
  const project = base || slug;
  const started = (turns[0] && turns[0].timestamp) || '';
  const ended = (turns[turns.length-1] && turns[turns.length-1].timestamp) || '';

  const typeLabel = type => ({ user: t('sessions.user'), assistant: t('sessions.assistant'), system: t('sessions.system') })[type] || type;

  root.innerHTML = `
    <div class="card">
      <h2 style="display:flex;align-items:center">
        <span>${t('term.session')} ${fmt.htmlSafe(id.slice(0,8))}…</span>
        <span class="spacer"></span>
        <a href="#/sessions" class="muted">${t('sessions.all')}</a>
      </h2>
      <div class="flex muted" style="font-family:var(--mono);font-size:12px;flex-wrap:wrap;gap:14px">
        <span>${fmt.htmlSafe(project)}</span>
        <span>${t('sessions.span', { start: fmt.ts(started), end: fmt.ts(ended) })}</span>
        <span>${t('sessions.records', { n: turns.length })}</span>
        <span>${t('sessions.totals', { input: fmt.int(totalIn), output: fmt.int(totalOut), cache: fmt.int(totalCacheRd) })}</span>
      </div>
    </div>

    <div class="card" style="margin-top:16px">
      <h3>${t('sessions.by_record')}</h3>
      <table>
        <thead><tr><th>${t('sessions.time')}</th><th>${t('sessions.type')}</th><th>${t('term.model')}</th><th class="blur-sensitive">${t('sessions.prompt_tools')}</th><th class="num">${t('term.input')}</th><th class="num">${t('term.output')}</th><th class="num">${t('term.cache')}</th></tr></thead>
        <tbody>
          ${turns.map(r => {
            const tools = r.tool_calls_json ? JSON.parse(r.tool_calls_json) : [];
            const summary = r.prompt_text ? fmt.short(r.prompt_text, 110)
              : tools.length ? tools.map(x => x.name).join(' · ')
              : '';
            return `<tr>
              <td class="mono">${(r.timestamp || '').slice(11,19)}</td>
              <td>${typeLabel(r.type)}${r.is_sidechain ? ` <span class="badge">${t('sessions.side')}</span>` : ''}</td>
              <td>${r.model ? `<span class="badge ${fmt.modelClass(r.model)}">${fmt.htmlSafe(fmt.modelShort(r.model))}</span>` : ''}</td>
              <td class="blur-sensitive">${fmt.htmlSafe(summary)}</td>
              <td class="num">${fmt.int(r.input_tokens)}</td>
              <td class="num">${fmt.int(r.output_tokens)}</td>
              <td class="num">${fmt.int(r.cache_read_tokens)}</td>
            </tr>`;
          }).join('')}
        </tbody>
      </table>
    </div>`;
}
