import { api, fmt } from '/web/app.js';
import { t } from '/web/i18n.js';

export default async function (root) {
  const rows = await api('/api/projects');
  root.innerHTML = `
    <div class="card">
      <h2>${t('nav.projects')}</h2>
      <p class="muted" style="margin:-8px 0 14px">${t('projects.text')}</p>
      <table>
        <thead><tr><th>${t('term.project')}</th><th class="num">${t('term.sessions')}</th><th class="num">${t('term.turns')}</th><th class="num">${t('term.billable')}</th><th class="num">${t('term.cache_reads_short')}</th></tr></thead>
        <tbody>
          ${rows.map(r => `
            <tr>
              <td title="${fmt.htmlSafe(r.project_slug)}">${fmt.htmlSafe(r.project_name || r.project_slug)}</td>
              <td class="num">${fmt.int(r.sessions)}</td>
              <td class="num">${fmt.int(r.turns)}</td>
              <td class="num">${fmt.int(r.billable_tokens)}</td>
              <td class="num">${fmt.int(r.cache_read_tokens)}</td>
            </tr>`).join('') || `<tr><td colspan="5" class="muted">${t('projects.empty')}</td></tr>`}
        </tbody>
      </table>
    </div>`;
}
