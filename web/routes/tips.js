import { api, fmt } from '/web/app.js';
import { getLang, t } from '/web/i18n.js';

export default async function (root) {
  const lang = getLang();
  const tips = await api('/api/tips?lang=' + lang);
  if (lang !== getLang()) return; // switched while loading: the newer render owns the page
  root.innerHTML = `
    <div class="card">
      <h2>${t('nav.tips')}</h2>
      ${tips.length === 0
        ? `<p class="muted">${t('tips.empty')}</p>`
        : `<p class="muted" style="margin:-8px 0 14px">${t('tips.text')}</p>`}
      ${tips.map(tip => `
        <div class="tip">
          <div class="tip-head">
            <span class="badge">${fmt.htmlSafe(tip.category)}</span>
            <strong>${fmt.htmlSafe(tip.title)}</strong>
            <span class="spacer"></span>
            <button class="ghost" data-key="${fmt.htmlSafe(tip.key)}">${t('tips.dismiss')}</button>
          </div>
          <p class="tip-body">${fmt.htmlSafe(tip.body)}</p>
        </div>`).join('')}
    </div>`;
  root.querySelectorAll('button[data-key]').forEach(b => {
    b.addEventListener('click', async () => {
      await fetch('/api/tips/dismiss', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key: b.dataset.key }),
      });
      location.reload();
    });
  });
}
