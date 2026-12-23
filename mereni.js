// Google Analytics 4 se souhlasem návštěvníka.
// Zapne se vyplněním GA_ID v config.js. Bez souhlasu se z Googlu nic nenačte a neuloží.
(function () {
  var ID = window.GA_ID || '', KEY = 'souhlas-mereni';
  if (!/^G-[A-Z0-9]+$/.test(ID)) return;

  var T = {
    cs: ['Můžeme měřit návštěvnost?', 'Rádi bychom pomocí cookies Google Analytics zjistili, které díly lidé hledají. Bez vašeho souhlasu nic neměříme.', 'Povolit', 'Odmítnout', 'Jak Google data používá', 'Nastavení cookies'],
    pl: ['Czy możemy mierzyć ruch na stronie?', 'Chcielibyśmy za pomocą plików cookie Google Analytics sprawdzać, jakich części szukają klienci. Bez Twojej zgody niczego nie mierzymy.', 'Zezwól', 'Odrzuć', 'Jak Google wykorzystuje dane', 'Ustawienia cookies'],
    uk: ['Чи можемо ми вимірювати відвідуваність?', 'За допомогою файлів cookie Google Analytics ми хотіли б дізнаватися, які деталі шукають люди. Без вашої згоди ми нічого не вимірюємо.', 'Дозволити', 'Відхилити', 'Як Google використовує дані', 'Налаштування cookies'],
    en: ['May we measure site traffic?', 'We would like to use Google Analytics cookies to see which parts people look for. Without your consent we measure nothing.', 'Allow', 'Decline', 'How Google uses data', 'Cookie settings'],
    de: ['Dürfen wir die Besuche messen?', 'Mit Cookies von Google Analytics möchten wir erfahren, welche Teile gesucht werden. Ohne Ihre Zustimmung messen wir nichts.', 'Erlauben', 'Ablehnen', 'Wie Google Daten verwendet', 'Cookie-Einstellungen']
  };
  function texts() { return T[document.documentElement.lang] || T.cs; }
  function read() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function save(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  var on = false;
  function gtag() { window.dataLayer.push(arguments); }
  function start() {
    window['ga-disable-' + ID] = false;
    if (on) return;
    on = true;
    window.dataLayer = window.dataLayer || [];
    gtag('consent', 'default', { analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied' });
    gtag('js', new Date());
    gtag('config', ID, { allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID;
    document.head.appendChild(s);
  }
  function stop() {
    window['ga-disable-' + ID] = true;
    document.cookie.split(';').forEach(function (c) {
      var n = c.split('=')[0].trim();
      if (!/^_ga/.test(n)) return;
      ['', ';domain=' + location.hostname, ';domain=.' + location.hostname.replace(/^www\./, '')].forEach(function (d) {
        document.cookie = n + '=;path=/;max-age=0' + d;
      });
    });
  }

  // Zájem o díl: kliknutí na WhatsApp, telefon nebo SMS. Text zprávy se neposílá.
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[href]');
    if (!a || !on || window['ga-disable-' + ID]) return;
    var h = a.getAttribute('href');
    var m = /^https:\/\/wa\.me\//.test(h) ? 'whatsapp' : /^tel:/.test(h) ? 'telefon' : /^sms:/.test(h) ? 'sms' : '';
    if (m) gtag('event', 'generate_lead', { method: m });
  }, true);

  var css = '.ck{position:fixed;left:20px;bottom:20px;z-index:50;width:min(400px,calc(100vw - 24px));padding:22px;background:#fff;color:#14181f;border:1px solid #e4e7ec;border-radius:3px;box-shadow:0 18px 50px -18px rgba(18,22,29,.45);font:14px/1.55 Inter,system-ui,sans-serif}' +
    '.ck b{display:block;font:600 19px/1.25 "Inter Tight",Inter,system-ui,sans-serif;margin-bottom:6px}.ck p{margin:0 0 14px;color:#6b7280}.ck p a{color:inherit;text-decoration:underline}' +
    '.ck div{display:grid;grid-template-columns:1fr 1fr;gap:8px}.ck button{height:46px;border:1px solid #1a3fb8;border-radius:2px;background:#1a3fb8;color:#fff;font:600 13px/1 Inter,system-ui,sans-serif;cursor:pointer}.ck button:hover{background:#13308f}' +
    '.ckl{background:none;border:0;padding:0;font:inherit;color:inherit;cursor:pointer}.ckl:hover{color:#fff}' +
    '@media(max-width:860px){.ck{left:12px;bottom:12px;padding:18px}.pg .ck{bottom:calc(80px + env(safe-area-inset-bottom))}}';

  var box = null;
  function ask() {
    if (box) box.remove();
    var t = texts();
    box = document.createElement('section');
    box.className = 'ck';
    box.setAttribute('aria-label', t[5]);
    box.innerHTML = '<b></b><p><span></span> <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener"></a></p><div><button type="button"></button><button type="button"></button></div>';
    var btn = box.querySelectorAll('button');
    btn[0].onclick = function () { done('ne'); };
    btn[1].onclick = function () { done('ano'); };
    label();
    document.body.appendChild(box);
  }
  function done(v) {
    save(v);
    box.remove();
    box = null;
    if (v === 'ano') start(); else stop();
  }
  var link = null;
  function label() {
    var t = texts();
    if (link) link.textContent = t[5];
    if (!box) return;
    box.querySelector('b').textContent = t[0];
    box.querySelector('span').textContent = t[1];
    box.querySelector('a').textContent = t[4];
    var btn = box.querySelectorAll('button');
    btn[0].textContent = t[3];
    btn[1].textContent = t[2];
  }
  function init() {
    var st = document.createElement('style');
    st.textContent = css;
    document.head.appendChild(st);
    var f = document.querySelector('footer .fl') || document.querySelector('footer .wrap');
    if (f) {
      link = document.createElement('button');
      link.type = 'button';
      link.className = 'ckl';
      link.onclick = ask;
      f.appendChild(link);
      label();
    }
    // katalog přepíná jazyk bez načtení stránky
    new MutationObserver(label).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
    var v = read();
    if (v === 'ano') start(); else if (v !== 'ne') ask();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
