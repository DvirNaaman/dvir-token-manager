import { api, fmt, state } from '/web/app.js';
import { barChart, donutChart, groupedBarChart, stackedBarChart } from '/web/charts.js';
import { t } from '/web/i18n.js';

const RANGES = [
  { key: '7d',  label: 'range.7d',  days: 7 },
  { key: '30d', label: 'range.30d', days: 30 },
  { key: '90d', label: 'range.90d', days: 90 },
  { key: 'all', label: 'range.all', days: null },
];

function readRange() {
  const q = (location.hash.split('?')[1] || '');
  const m = /(?:^|&)range=([^&]+)/.exec(q);
  const k = m && decodeURIComponent(m[1]);
  return RANGES.find(r => r.key === k) || RANGES[1];
}

function writeRange(key) {
  const base = (location.hash.replace(/^#/, '').split('?')[0]) || '/overview';
  location.hash = '#' + base + '?range=' + encodeURIComponent(key);
}

function sinceIso(range) {
  if (!range.days) return null;
  return new Date(Date.now() - range.days * 86400 * 1000).toISOString();
}

function withSince(url, since) {
  if (!since) return url;
  return url + (url.includes('?') ? '&' : '?') + 'since=' + encodeURIComponent(since);
}

export default async function (root) {
  const range = readRange();
  const since = sinceIso(range);

  const [totals, projects, sessions, tools, daily, byModel] = await Promise.all([
    api(withSince('/api/overview', since)),
    api(withSince('/api/projects', since)),
    api(withSince('/api/sessions?limit=10', since)),
    api(withSince('/api/tools', since)),
    api(withSince('/api/daily', since)),
    api(withSince('/api/by-model', since)),
  ]);

  const cacheCreate =
    (totals.cache_create_5m_tokens || 0) +
    (totals.cache_create_1h_tokens || 0);

  const kpi = (label, compactVal, fullVal, cls = '') => `
    <div class="card kpi ${cls}">
      <div class="label">${label}</div>
      <div class="value" title="${fullVal}">${compactVal}</div>
    </div>`;

  const rangeTabs = `
    <div class="range-tabs" role="tablist">
      ${RANGES.map(r => `<button data-range="${r.key}" class="${r.key === range.key ? 'active' : ''}">${t(r.label)}</button>`).join('')}
    </div>`;

  const rangeLabel = range.days ? t('range.last_days', { days: range.days }) : t('range.all_time');

  root.innerHTML = `
    <div class="flex" style="margin-bottom:14px">
      <h2 style="margin:0;font-size:17px;letter-spacing:-0.005em">${t('nav.overview')}</h2>
      <span class="muted" style="font-size:12px">${rangeLabel}</span>
      <div class="spacer"></div>
      ${rangeTabs}
    </div>

    <div class="row cols-7">
      ${kpi(t('term.sessions'),  fmt.int(totals.sessions),       fmt.int(totals.sessions))}
      ${kpi(t('term.turns'),  fmt.int(totals.turns),          fmt.int(totals.turns))}
      ${kpi(t('term.input'),  fmt.compact(totals.input_tokens),       t('term.n_tokens', { n: fmt.int(totals.input_tokens) }))}
      ${kpi(t('term.output'),  fmt.compact(totals.output_tokens),      t('term.n_tokens', { n: fmt.int(totals.output_tokens) }))}
      ${kpi(t('term.cache_reads'),    fmt.compact(totals.cache_read_tokens),  t('term.n_tokens', { n: fmt.int(totals.cache_read_tokens) }))}
      ${kpi(t('term.cache_writes'),      fmt.compact(cacheCreate),               t('term.n_tokens', { n: fmt.int(cacheCreate) }))}
      <div class="card kpi cost">
        <div class="label">${t('overview.cost')}</div>
        <div class="value" title="${fmt.usd(totals.cost_usd)}">${fmt.usd(totals.cost_usd)}</div>
        <div class="sub">${rangeLabel}</div>
        ${planSubtitle()}
        ${estimateNote(totals.estimated_models)}
      </div>
    </div>

    <details class="card glossary" style="margin-top:16px">
      <summary><h3 style="display:inline-block;margin:0">${t('overview.glossary')}</h3><span class="muted" style="font-size:12px"> · ${t('overview.expand')}</span></summary>
      <dl>
        ${[
          ['overview.g_session', 'overview.g_session_text'],
          ['overview.g_turn', 'overview.g_turn_text'],
          ['overview.g_input', 'overview.g_input_text'],
          ['overview.g_output', 'overview.g_output_text'],
          ['term.cache_reads', 'overview.g_reads_text'],
          ['term.cache_writes', 'overview.g_writes_text'],
          ['term.billable', 'overview.g_billable_text'],
        ].map(([term, text]) => `<dt>${t(term)}</dt><dd>${t(text)}</dd>`).join('')}
      </dl>
    </details>

    <div class="row cols-2" style="margin-top:16px">
      <div class="card">
        <h3>${t('overview.daily')}</h3>
        <p class="muted" style="margin:-4px 0 10px;font-size:12px">${t('overview.daily_text')}</p>
        <div id="ch-daily-billable" style="height:380px"></div>
      </div>
      <div class="card">
        <h3>${t('overview.daily_cache')}</h3>
        <p class="muted" style="margin:-4px 0 10px;font-size:12px">${t('overview.daily_cache_text')}</p>
        <div id="ch-daily-cache" style="height:380px"></div>
      </div>
    </div>

    <div class="row cols-2" style="margin-top:16px">
      <div class="card"><h3>${t('overview.by_project')}</h3><div id="ch-projects" style="height:400px"></div></div>
      <div class="card">
        <h3>${t('overview.by_model')}</h3>
        <p class="muted" style="margin:-4px 0 4px;font-size:12px">${t('overview.by_model_text')}</p>
        <div id="ch-model" style="height:380px"></div>
      </div>
    </div>

    <div class="row cols-2" style="margin-top:16px">
      <div class="card"><h3>${t('overview.tools')}</h3><div id="ch-tools" style="height:400px"></div></div>
      <div class="card">
        <h3 style="display:flex;align-items:center"><span>${t('overview.recent')}</span><span class="spacer"></span><a href="#/sessions" style="font-weight:400;font-size:12px">${t('overview.all_sessions')}</a></h3>
        <table>
          <thead><tr><th>${t('term.started')}</th><th>${t('term.project')}</th><th class="num">${t('term.tokens')}</th></tr></thead>
          <tbody>
            ${sessions.map(s => `
              <tr>
                <td class="mono">${fmt.ts(s.started)}</td>
                <td><a href="#/sessions/${encodeURIComponent(s.session_id)}">${fmt.htmlSafe(s.project_name || s.project_slug)}</a></td>
                <td class="num">${fmt.compact(s.tokens)}</td>
              </tr>`).join('') || `<tr><td colspan="3" class="muted">${t('overview.empty')}</td></tr>`}
          </tbody>
        </table>
      </div>
    </div>
  `;

  // range buttons
  root.querySelectorAll('.range-tabs button').forEach(btn => {
    btn.addEventListener('click', () => writeRange(btn.dataset.range));
  });

  // billable tokens
  stackedBarChart(document.getElementById('ch-daily-billable'), {
    categories: daily.map(d => d.day),
    series: [
      { name: t('term.input'), values: daily.map(d => d.input_tokens),        color: '#F5A623' },
      { name: t('term.output'), values: daily.map(d => d.output_tokens),       color: '#FAC864' },
      { name: t('term.cache_writes'), values: daily.map(d => d.cache_create_tokens), color: '#3FB68B' },
    ],
  });

  // daily cache reads
  stackedBarChart(document.getElementById('ch-daily-cache'), {
    categories: daily.map(d => d.day),
    series: [
      { name: t('term.cache_reads'), values: daily.map(d => d.cache_read_tokens), color: '#5BCEDA' },
    ],
  });

  // by-model donut
  donutChart(document.getElementById('ch-model'),
    byModel.map(m => ({
      name: fmt.modelShort(m.model) || t('overview.unknown_model'),
      value: (m.input_tokens || 0) + (m.output_tokens || 0)
           + (m.cache_create_5m_tokens || 0) + (m.cache_create_1h_tokens || 0),
    })).filter(d => d.value > 0),
  );

  // projects
  const topProjects = projects.slice(0, 8);
  groupedBarChart(document.getElementById('ch-projects'), {
    categories: topProjects.map(p => {
      const name = p.project_name || p.project_slug;
      return name.length > 20 ? name.slice(0, 19) + '…' : name;
    }),
    series: [
      { name: t('term.input'), values: topProjects.map(p => p.input_tokens  || 0), color: '#F5A623' },
      { name: t('term.output'), values: topProjects.map(p => p.output_tokens || 0), color: '#FAC864' },
    ],
  });

  // tools
  const topTools = tools.slice(0, 8);
  barChart(document.getElementById('ch-tools'), {
    categories: topTools.map(t => t.tool_name),
    values: topTools.map(t => t.calls),
    color: '#F5A623',
  });
}

function estimateNote(models) {
  if (!models || !models.length) return '';
  const names = models.map(m => fmt.htmlSafe(fmt.modelShort(m))).join(', ');
  return `<div class="sub" title="${names}">${t('overview.estimate')} <a href="#/settings">${t('overview.estimate_link')}</a></div>`;
}

function planSubtitle() {
  if (!state.pricing || state.plan === 'api') return '';
  const p = state.pricing.plans[state.plan];
  if (!p || !p.monthly) return '';
  return `<div class="sub">${t('overview.plan_note', { price: p.monthly, plan: fmt.htmlSafe(p.label) })}</div>`;
}
