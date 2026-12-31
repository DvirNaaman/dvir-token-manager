import { api, fmt } from '/web/app.js';
import { barChart } from '/web/charts.js';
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
  const base = (location.hash.replace(/^#/, '').split('?')[0]) || '/skills';
  location.hash = '#' + base + '?range=' + encodeURIComponent(key);
}

function sinceIso(range) {
  if (!range.days) return null;
  return new Date(Date.now() - range.days * 86400 * 1000).toISOString();
}

export default async function (root) {
  const range = readRange();
  const since = sinceIso(range);
  const url = '/api/skills' + (since ? '?since=' + encodeURIComponent(since) : '');
  const skills = await api(url);

  const totalInvocations = skills.reduce((s, r) => s + r.invocations, 0);

  const rangeTabs = `
    <div class="range-tabs" role="tablist">
      ${RANGES.map(r => `<button data-range="${r.key}" class="${r.key === range.key ? 'active' : ''}">${t(r.label)}</button>`).join('')}
    </div>`;

  const rangeLabel = range.days ? t('range.last_days', { days: range.days }) : t('range.all_time');

  root.innerHTML = `
    <div class="flex" style="margin-bottom:14px">
      <h2 style="margin:0;font-size:17px;letter-spacing:-0.005em">${t('nav.skills')}</h2>
      <span class="muted" style="font-size:12px">${rangeLabel}</span>
      <div class="spacer"></div>
      ${rangeTabs}
    </div>

    <div class="row cols-2">
      <div class="card kpi"><div class="label">${t('skills.unique')}</div><div class="value">${fmt.int(skills.length)}</div></div>
      <div class="card kpi"><div class="label">${t('skills.total')}</div><div class="value">${fmt.int(totalInvocations)}</div></div>
    </div>

    <div class="card" style="margin-top:16px">
      <h3>${t('skills.top')}</h3>
      <div id="ch-skills" style="height:420px"></div>
    </div>

    <div class="card" style="margin-top:16px">
      <h3>${t('skills.all')}</h3>
      <p class="muted" style="margin:-4px 0 8px;font-size:12px">${t('skills.text_size')}</p>
      <p class="muted" style="margin:0 0 14px;font-size:12px">${t('skills.text_builtin')}</p>
      <table>
        <thead><tr>
          <th>${t('skills.skill')}</th>
          <th class="num">${t('skills.invocations')}</th>
          <th class="num">${t('skills.per_call')}</th>
          <th class="num">${t('term.sessions')}</th>
          <th>${t('skills.last_used')}</th>
        </tr></thead>
        <tbody>
          ${skills.map(s => `
            <tr>
              <td><span class="badge">${fmt.htmlSafe(s.skill)}</span></td>
              <td class="num">${fmt.int(s.invocations)}</td>
              <td class="num">${s.tokens_per_call == null ? `<span class="muted" title="${t('skills.builtin_title')}">${t('skills.builtin')}</span>` : fmt.int(s.tokens_per_call)}</td>
              <td class="num">${fmt.int(s.sessions)}</td>
              <td class="mono">${fmt.ts(s.last_used)}</td>
            </tr>`).join('') || `<tr><td colspan="5" class="muted">${t('skills.empty')}</td></tr>`}
        </tbody>
      </table>
    </div>
  `;

  root.querySelectorAll('.range-tabs button').forEach(btn => {
    btn.addEventListener('click', () => writeRange(btn.dataset.range));
  });

  const top = skills.slice(0, 12);
  barChart(document.getElementById('ch-skills'), {
    categories: top.map(s => s.skill.length > 26 ? s.skill.slice(0, 25) + '…' : s.skill),
    values: top.map(s => s.invocations),
    color: '#3FB68B',
  });
}
