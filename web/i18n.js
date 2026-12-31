// i18n.js - interface language: choose it, load it, translate.
// Strings live in /web/locales/<code>.json. The Python side reads the same files.

const RTL = { he: true, en: false };
const DEFAULT = 'en';
const STORE = 'td.lang';

const tables = {};
let current = DEFAULT;

const supported = tag => {
  const code = String(tag || '').toLowerCase().split(/[-_]/)[0];
  const known = code === 'iw' ? 'he' : code;
  return Object.hasOwn(RTL, known) ? known : null;
};

const saved = () => { try { return localStorage.getItem(STORE); } catch { return null; } };
const save = code => { try { localStorage.setItem(STORE, code); } catch {} };

// Many Hebrew speakers run the browser in English with Hebrew second in the list,
// so Hebrew anywhere in the list wins.
function fromBrowser() {
  return (navigator.languages || [navigator.language]).some(l => supported(l) === 'he') ? 'he' : DEFAULT;
}

function apply() {
  document.documentElement.lang = current;
  document.documentElement.dir = RTL[current] ? 'rtl' : 'ltr';
  document.title = t('app.title') + ' | DN';
}

export async function initLang() {
  const url = new URL(location.href);
  const asked = supported(url.searchParams.get('lang'));
  if (url.searchParams.has('lang')) {
    // Remember it once, then clean the address so the toggle is not undone by a reload.
    if (asked) save(asked);
    url.searchParams.delete('lang');
    history.replaceState(null, '', url);
  }
  await Promise.all(Object.keys(RTL).map(async code => {
    tables[code] = await (await fetch(`/web/locales/${code}.json`)).json();
  }));
  current = asked || supported(saved()) || fromBrowser();
  apply();
}

export function t(key, values = {}) {
  const text = tables[current][key] ?? tables[DEFAULT][key] ?? key;
  return text.replace(/\{(\w+)\}/g, (whole, name) => (name in values ? String(values[name]) : whole));
}

export const getLang = () => current;
export const isRtl = () => RTL[current];

export function toggleLang() {
  current = current === 'he' ? 'en' : 'he';
  save(current);
  apply();
}

// The button shows the language it leads to.
export function langButton() {
  const flag = current === 'he' ? 'us' : 'il';
  return `<button type="button" class="lang-toggle" data-lang-toggle title="${t('lang.switch_title')}" aria-label="${t('lang.switch_title')}">
    <img src="/web/assets/flags/${flag}.svg" alt="" width="21" height="15"><span>${t('lang.switch_label')}</span></button>`;
}
