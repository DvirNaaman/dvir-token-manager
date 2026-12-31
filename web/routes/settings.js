import { api, fmt, state, $ } from '/web/app.js';
import { t } from '/web/i18n.js';

const usd = n => '$' + n.toFixed(3).replace(/0$/, '');

function rateRows(models) {
  return Object.entries(models).flatMap(([name, v]) => [
    [name, '', v],
    ...(v.long_prompt ? [[name, t('settings.long_prompt'), v.long_prompt]] : []),
    ...(v.fast ? [[name, t('settings.fast'), v.fast]] : []),
  ].map(([n, note, r]) => `
    <tr><td><span class="badge ${v.tier}" dir="ltr">${n}</span>${note ? ` <span class="muted" style="font-size:11px">${note}</span>` : ''}</td>
      ${['input', 'output', 'cache_read', 'cache_create_5m', 'cache_create_1h'].map(k => `<td class="num">${usd(r[k])}</td>`).join('')}
    </tr>`)).join('');
}

export default async function (root) {
  const cur = await api('/api/plan');
  const plans = Object.entries(cur.pricing.plans);
  root.innerHTML = `
    <div class="card">
      <h2>${t('nav.settings')}</h2>
      <h3 style="margin-top:16px">${t('settings.plan')}</h3>
      <p class="muted" style="margin:0 0 12px">${t('settings.plan_text')}</p>
      <div class="flex">
        <select id="plan">
          ${plans.map(([k,v]) => `<option value="${k}" ${k===cur.plan?'selected':''}>${v.label}${v.monthly?` · ${t('plan.monthly', { price: v.monthly })}`:''}</option>`).join('')}
        </select>
        <button class="primary" id="save">${t('settings.save')}</button>
        <span id="msg" class="muted"></span>
      </div>

      <hr class="divider">

      <h3>${t('settings.prices')}</h3>
      <p class="muted" style="margin:0 0 12px">${t('settings.prices_text')}</p>
      <table>
        <thead><tr><th>${t('term.model')}</th><th class="num">${t('term.input')}</th><th class="num">${t('term.output')}</th><th class="num">${t('settings.cache_read')}</th><th class="num">${t('settings.cache_5m')}</th><th class="num">${t('settings.cache_1h')}</th></tr></thead>
        <tbody>
          ${rateRows(cur.pricing.models)}
        </tbody>
      </table>
      <p class="muted" style="margin-top:8px;font-size:11px">${t('settings.prices_note', { date: cur.pricing.verified, limit: fmt.int(cur.pricing.long_prompt_threshold) })}</p>

      <hr class="divider">

      <h3>${t('settings.privacy')}</h3>
      <p class="muted">${t('settings.privacy_text')}</p>
    </div>`;

  $('#save').addEventListener('click', async () => {
    const plan = $('#plan').value;
    await fetch('/api/plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ plan }) });
    state.plan = plan;
    document.getElementById('plan-pill').textContent = plan;
    $('#msg').textContent = t('settings.saved');
    $('#msg').style.color = 'var(--good)';
  });
}
