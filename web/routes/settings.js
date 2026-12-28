import { api, state, $ } from '/web/app.js';

const usd = n => '$' + n.toFixed(3).replace(/0$/, '');

function rateRows(models) {
  return Object.entries(models).flatMap(([name, v]) => [
    [name, '', v],
    ...(v.long_prompt ? [[name, 'פרומפט ארוך', v.long_prompt]] : []),
    ...(v.fast ? [[name, 'מצב מהיר', v.fast]] : []),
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
      <h2>הגדרות</h2>
      <h3 style="margin-top:16px">תוכנית</h3>
      <p class="muted" style="margin:0 0 12px">קובע כיצד מוצגת העלות. במצב API מוצגים תעריפים לפי שימוש בטוקנים. במצב מנוי מוצג הסכום החודשי הקבוע.</p>
      <div class="flex">
        <select id="plan">
          ${plans.map(([k,v]) => `<option value="${k}" ${k===cur.plan?'selected':''}>${v.label}${v.monthly?` · $${v.monthly} בחודש`:''}</option>`).join('')}
        </select>
        <button class="primary" id="save">שמור</button>
        <span id="msg" class="muted"></span>
      </div>

      <hr class="divider">

      <h3>טבלת תמחור</h3>
      <p class="muted" style="margin:0 0 12px">לעריכת תעריפים ניתן לערוך את <code>pricing.json</code> בתיקיית הפרויקט. לאחר העריכה יש להפעיל מחדש את הכלי.</p>
      <table>
        <thead><tr><th>מודל</th><th class="num">קלט</th><th class="num">פלט</th><th class="num">קריאת זיכרון</th><th class="num">זיכרון 5 דקות</th><th class="num">זיכרון שעה</th></tr></thead>
        <tbody>
          ${rateRows(cur.pricing.models)}
        </tbody>
      </table>
      <p class="muted" style="margin-top:8px;font-size:11px">תעריפים למיליון טוקנים, בדולר אמריקאי. נבדקו מול המחירון הרשמי בתאריך ${cur.pricing.verified}. "פרומפט ארוך" הוא פרומפט מעל ${cur.pricing.long_prompt_threshold.toLocaleString()} טוקנים. מודל שאינו בטבלה מחושב כהערכה לפי המשפחה שלו.</p>

      <hr class="divider">

      <h3>פרטיות</h3>
      <p class="muted">לחיצה על <code>Ctrl + B</code> בכל מקום מטשטשת טקסט פרומפטים ותכנים רגישים, לצורך צילומי מסך.</p>
    </div>`;

  $('#save').addEventListener('click', async () => {
    const plan = $('#plan').value;
    await fetch('/api/plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ plan }) });
    state.plan = plan;
    document.getElementById('plan-pill').textContent = plan;
    $('#msg').textContent = 'נשמר.';
    $('#msg').style.color = 'var(--good)';
  });
}
