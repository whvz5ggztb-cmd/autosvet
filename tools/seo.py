#!/usr/bin/env python3
"""Vyrobí statické stránky dílů pro vyhledávače (SEO).

Čte stejná data jako web: Google tabulku z config.js (SHEET_CSV),
a když není vyplněná nebo nejde stáhnout, soubor data.csv.
Vytvoří:
  dil/<kod>-<nazev>.html   stránka každého zobrazeného dílu
  dily/index.html          přehled všech dílů s odkazy
  sitemap.xml, robots.txt
Spouští se samo přes GitHub Actions (.github/workflows/seo.yml).
"""
import csv, html, io, json, os, re, sys, unicodedata, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://praguecarparts.com'
NAME = 'Prague Car Parts'
TEL = '420601003057'
TEL_TXT = '+420 601 003 057'

def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')

def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', norm(s)).strip('-')[:70] or 'dil'

def load_rows():
    cfg = open(os.path.join(ROOT, 'config.js'), encoding='utf-8').read()
    m = re.search(r'SHEET_CSV\s*=\s*"([^"]*)"', cfg)
    url = m.group(1).strip() if m else ''
    if url:
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                text = r.read().decode('utf-8-sig')
            rows = list(csv.reader(io.StringIO(text)))
            if len(rows) > 1:
                print('data: Google tabulka', len(rows) - 1, 'řádků')
                return rows
        except Exception as e:
            print('Tabulku nejde stáhnout, beru data.csv:', e, file=sys.stderr)
    rows = list(csv.reader(open(os.path.join(ROOT, 'data.csv'), encoding='utf-8-sig')))
    print('data: data.csv', len(rows) - 1, 'řádků')
    return rows

def parts(rows):
    H = [norm(h.strip()) for h in rows[0]]
    def ix(k):
        return next((i for i, h in enumerate(H) if h.startswith(k)), -1)
    I = {'id': ix('kod'), 't': ix('nazev (cesky)') if ix('nazev (cesky)') >= 0 else ix('nazev'),
         'p': ix('cena'), 'c': ix('druh'), 'b': ix('znacka'), 'm': ix('model'), 'sp': ix('parametry'),
         'k': ix('cislo dilu'), 'f': ix('fotky'), 'v': ix('zobrazit'),
         'pl': ix('nazev pl'), 'uk': ix('nazev ua'), 'en': ix('nazev en'), 'de': ix('nazev de'),
         'ppl': ix('parametry pl'), 'puk': ix('parametry ua'), 'pen': ix('parametry en'), 'pde': ix('parametry de')}
    out, seen = [], set()
    for r in rows[1:]:
        g = lambda k: (r[I[k]].strip() if 0 <= I[k] < len(r) else '')
        pid, t = g('id'), g('t')
        if not pid or not t or norm(g('v')).startswith('ne') or pid in seen:
            continue
        seen.add(pid)
        price = re.sub(r'[^\d]', '', g('p'))
        out.append({'id': pid, 't': t, 'p': int(price) if price else None, 'c': g('c'), 'b': g('b'), 'm': g('m'),
                    'sp': [s for s in re.split(r'\s*[,;]\s*', g('sp')) if s],
                    'k': [s for s in re.split(r'\s*[,;]\s*', g('k')) if s],
                    'f': [photo(u) for u in g('f').split() if photo(u)],
                    'tr': {l: g(l) for l in ('en', 'de', 'pl', 'uk') if g(l) and not g(l).startswith('#')},
                    'spl': {l: [s for s in re.split(r'\s*[,;]\s*', g('p' + l)) if s] for l in ('en', 'de', 'pl', 'uk') if g('p' + l) and not g('p' + l).startswith('#')}})
    return out

def photo(u, w=1000):
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:export=\w+&)?id=)([\w-]{20,})', u) or re.search(r'[?&]id=([\w-]{20,})', u)
    if m:
        return f'https://drive.google.com/thumbnail?id={m.group(1)}&sz=w{w}'
    if u.startswith('https://'):
        return u
    if re.fullmatch(r'[\w/.-]+', u):
        return SITE + '/' + u.lstrip('/')
    return ''


LANGS = ['cs', 'pl', 'uk', 'en', 'de']
HL = {'cs': 'cs', 'pl': 'pl', 'uk': 'uk', 'en': 'en', 'de': 'de'}
OGL = {'cs': 'cs_CZ', 'pl': 'pl_PL', 'uk': 'uk_UA', 'en': 'en_GB', 'de': 'de_DE'}
LBL = {'cs': 'CZ', 'pl': 'PL', 'uk': 'UA', 'en': 'EN', 'de': 'DE'}

def _load_L():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    i = s.index('const L=') + 8
    return json.JSONDecoder().raw_decode(s[i:])[0]
LJ = _load_L()  # texty katalogu (kategorie, zpráva, popisky) z index.html

U = {
 'cs': {'cat': 'Katalog', 'all': 'Všechny díly', 'allh': 'Všechny použité autodíly ({n})', 'alld': 'Seznam {n} použitých originálních autodílů Škoda, VW, Audi a dalších značek. Nárazníky, světla, chladiče, masky. Osobní odběr Koněprusy u Berouna.',
        'used': 'Použitý originální díl', 'pickup': 'Osobní odběr Koněprusy u Berouna', 'brand': 'Značka', 'model': 'Model', 'kind': 'Druh', 'cond': 'Stav', 'condv': 'použitý, originální',
        'wa': 'Mám zájem přes WhatsApp', 'want': 'Mám zájem', 'sms': 'Poslat SMS', 'nophoto': 'Fotka na vyžádání', 'more': 'Další díly', 'foot': 'použité originální autodíly · Koněprusy u Berouna',
        'perks': ['Originální díl', 'Osobní odběr Koněprusy', 'Fotky skutečného kusu']},
 'pl': {'cat': 'Katalog', 'all': 'Wszystkie części', 'allh': 'Wszystkie używane części samochodowe ({n})', 'alld': 'Lista {n} używanych oryginalnych części Škoda, VW, Audi i innych marek. Zderzaki, lampy, chłodnice, grille. Odbiór osobisty Koněprusy koło Berouna (Czechy).',
        'used': 'Używana oryginalna część', 'pickup': 'Odbiór osobisty Koněprusy koło Berouna (Czechy)', 'brand': 'Marka', 'model': 'Model', 'kind': 'Rodzaj', 'cond': 'Stan', 'condv': 'używana, oryginalna',
        'wa': 'Jestem zainteresowany (WhatsApp)', 'want': 'Jestem zainteresowany', 'sms': 'Wyślij SMS', 'nophoto': 'Zdjęcie na życzenie', 'more': 'Więcej części', 'foot': 'używane oryginalne części · Koněprusy, Czechy',
        'perks': ['Oryginalna część', 'Odbiór osobisty Koněprusy', 'Zdjęcia prawdziwej części']},
 'uk': {'cat': 'Каталог', 'all': 'Усі деталі', 'allh': 'Усі вживані автозапчастини ({n})', 'alld': 'Список {n} вживаних оригінальних запчастин Škoda, VW, Audi та інших марок. Бампери, фари, радіатори, решітки. Самовивіз Конєпруси біля Бероуна (Чехія).',
        'used': 'Вживана оригінальна деталь', 'pickup': 'Самовивіз Конєпруси біля Бероуна (Чехія)', 'brand': 'Марка', 'model': 'Модель', 'kind': 'Тип', 'cond': 'Стан', 'condv': 'вживана, оригінальна',
        'wa': 'Мене цікавить (WhatsApp)', 'want': 'Мене цікавить', 'sms': 'Надіслати SMS', 'nophoto': 'Фото на запит', 'more': 'Інші деталі', 'foot': 'вживані оригінальні автозапчастини · Конєпруси, Чехія',
        'perks': ['Оригінальна деталь', 'Самовивіз Конєпруси', 'Фото реальної деталі']},
 'en': {'cat': 'Catalogue', 'all': 'All parts', 'allh': 'All used car parts ({n})', 'alld': 'List of {n} used genuine car parts for Škoda, VW, Audi and other makes. Bumpers, lights, radiators, grilles. Pickup in Koněprusy near Beroun, Czech Republic.',
        'used': 'Used genuine part', 'pickup': 'Pickup in Koněprusy near Beroun, Czech Republic', 'brand': 'Make', 'model': 'Model', 'kind': 'Category', 'cond': 'Condition', 'condv': 'used, genuine',
        'wa': "I'm interested (WhatsApp)", 'want': "I'm interested", 'sms': 'Send SMS', 'nophoto': 'Photo on request', 'more': 'More parts', 'foot': 'used genuine car parts · Koněprusy, Czech Republic',
        'perks': ['Genuine part', 'Pickup in Koněprusy', 'Photos of the actual part']},
 'de': {'cat': 'Katalog', 'all': 'Alle Teile', 'allh': 'Alle gebrauchten Autoteile ({n})', 'alld': 'Liste von {n} gebrauchten Original-Autoteilen für Škoda, VW, Audi und weitere Marken. Stoßstangen, Scheinwerfer, Kühler, Grills. Abholung in Koněprusy bei Beroun, Tschechien.',
        'used': 'Gebrauchtes Originalteil', 'pickup': 'Abholung in Koněprusy bei Beroun, Tschechien', 'brand': 'Marke', 'model': 'Modell', 'kind': 'Kategorie', 'cond': 'Zustand', 'condv': 'gebraucht, original',
        'wa': 'Ich habe Interesse (WhatsApp)', 'want': 'Interesse', 'sms': 'SMS senden', 'nophoto': 'Foto auf Anfrage', 'more': 'Weitere Teile', 'foot': 'gebrauchte Original-Autoteile · Koněprusy, Tschechien',
        'perks': ['Originalteil', 'Abholung in Koněprusy', 'Fotos des echten Teils']},
}

def pre(l):
    return '' if l == 'cs' else '/' + l

def cat_url(l):
    return '/' if l == 'cs' else '/#' + l

def url(x, l='cs', absolute=True):
    p = f"{pre(l)}/dil/{x['id']}-{slug(x['t'])}.html"
    return SITE + p if absolute else p

def tt(x, l):
    return x['t'] if l == 'cs' else (x['tr'].get(l) or x['t'])

def cat(x, l):
    return LJ[l]['C'].get(x['c'], x['c']) if x['c'] else ''

def brand(x, l):
    return LJ[l]['other'] if x['b'] == 'Ostatní' else x['b']

def price_txt(p, l='cs'):
    if not p:
        return LJ[l]['agree']
    n = f"{p:,}".replace(',', '\u00a0' if l != 'en' else ',')
    return f"{n} Kč" if l in ('cs', 'pl', 'uk') else f"{n} CZK"

e = lambda s: html.escape(str(s), quote=True)


CSS = """:root{color-scheme:light;--bg:#f6f7f9;--card:#fff;--ink:#14181f;--mut:#6b7280;--line:#e4e7ec;--soft:#eef0f3;--dark:#12161d;--blue:#1a3fb8;--serif:"Inter Tight",Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--sans:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--ink);font:15.5px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
a{color:inherit}.wrap{max-width:1180px;margin:0 auto;padding:0 28px}
.top{position:sticky;top:0;z-index:5;background:rgba(255,255,255,.94);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:68px}
.logo{display:flex;align-items:center;gap:11px;color:var(--ink);text-decoration:none;font:600 15px/1 var(--sans);letter-spacing:.2em;text-transform:uppercase;white-space:nowrap}.logo img{width:30px;height:30px}
.tr8{display:flex;align-items:center;gap:22px}.langs{display:flex;gap:2px}.langs a{color:var(--mut);text-decoration:none;font:600 12px/1 var(--sans);letter-spacing:.08em;padding:9px 8px}.langs a:hover{color:var(--ink)}.langs a[aria-current=true]{color:var(--blue);box-shadow:inset 0 -2px 0 var(--blue)}
.tel{color:#fff;background:var(--blue);text-decoration:none;font:600 12px/1 var(--sans);letter-spacing:.12em;padding:15px 20px;border-radius:2px}.tel:hover{background:#13308f}
.bc{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin:34px 0 24px;display:flex;flex-wrap:wrap;gap:8px}.bc a{text-decoration:none}.bc a:hover{color:var(--blue)}.bc span{opacity:.4}
.pp{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:56px;align-items:start}
.gal .main{aspect-ratio:4/3;border-radius:3px;overflow:hidden;background:#0e1117}.gal .main img{width:100%;height:100%;object-fit:contain;display:block}
.gal .noimg{display:grid;place-items:center;height:100%;color:#9aa3b2;font-size:14px}
.thumbs{display:flex;gap:8px;margin-top:10px;overflow-x:auto}.thumbs button{flex:0 0 76px;height:58px;padding:0;border-radius:2px;overflow:hidden;border:2px solid transparent;background:var(--soft);cursor:pointer;opacity:.6;transition:.2s}.thumbs button[aria-current=true],.thumbs button:hover{opacity:1;border-color:var(--ink)}.thumbs img{width:100%;height:100%;object-fit:cover}
.inf{position:sticky;top:96px}.tags{display:flex;flex-wrap:wrap;gap:14px;margin-bottom:16px}.tags span{font:600 11px/1 var(--sans);letter-spacing:.16em;text-transform:uppercase;color:var(--blue)}
h1{font:600 clamp(30px,3.4vw,42px)/1.1 var(--serif);letter-spacing:-.015em;margin:0 0 18px}
.price{margin:0 0 28px}.price b{font:700 30px/1 var(--sans);letter-spacing:-.01em}
.cta{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:30px}
.btn{display:flex;align-items:center;justify-content:center;gap:9px;height:52px;border-radius:2px;font:600 12px/1 var(--sans);letter-spacing:.12em;text-transform:uppercase;text-decoration:none;transition:.2s;border:1px solid var(--line);background:var(--card)}.btn:hover{border-color:var(--ink)}
.btn.pri{grid-column:1/-1;background:var(--blue);border-color:var(--blue);color:#fff}.btn.pri:hover{background:#13308f}.btn svg{width:17px;height:17px}
dl{margin:0;border-top:1px solid var(--line)}dl div{display:flex;justify-content:space-between;gap:20px;padding:12px 0;border-bottom:1px solid var(--line);font-size:14.5px}dt{color:var(--mut)}dd{margin:0;text-align:right;font-weight:500}
.perks{display:flex;flex-wrap:wrap;gap:8px 22px;margin:24px 0 0;padding:0;list-style:none;color:var(--mut);font-size:13px}.perks li:before{content:"";display:inline-block;width:14px;height:1px;background:var(--blue);margin:0 9px 4px 0}
.tr{margin-top:26px;font-size:13px;color:var(--mut)}.tr p{margin:4px 0}.tr b{display:inline-block;min-width:30px;font:600 11px var(--sans);letter-spacing:.1em;color:var(--ink)}.tr a{text-decoration:none}.tr a:hover{color:var(--blue)}
.rel{margin:96px 0 0;padding-top:56px;border-top:1px solid var(--line)}.rel h2{font:600 clamp(28px,3vw,38px)/1.15 var(--serif);margin:0 0 28px}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:22px}
.cd{text-decoration:none;background:var(--card);border:1px solid var(--line);border-radius:3px;overflow:hidden;transition:.25s}.cd:hover{transform:translateY(-3px);box-shadow:0 18px 40px -22px rgba(18,22,29,.35)}.cd .ph{aspect-ratio:4/3;background:var(--soft)}.cd img{width:100%;height:100%;object-fit:cover;display:block}.cd div{padding:14px 16px 16px}.cd h3{font:600 15.5px/1.35 var(--serif);margin:0 0 8px}.cd b{font-weight:500;font-size:15px}
footer{margin-top:110px;background:var(--dark);color:#9aa3b2;font-size:13px;padding:34px 0}footer .wrap{display:flex;flex-wrap:wrap;gap:10px 22px;justify-content:space-between}footer a{text-decoration:none}footer a:hover{color:#fff}
.dock{display:none}
h2.b{font:600 30px/1.2 var(--serif);margin:46px 0 14px}ul.list{columns:2 320px;padding-left:18px}ul.list li{margin:0 0 6px;break-inside:avoid}ul.list a{text-decoration:none}ul.list a:hover{color:var(--blue)}.toc{line-height:2}.toc a{text-decoration:none;color:var(--blue)}
@media(max-width:480px){.logo{font-size:12px;gap:8px;letter-spacing:.12em}.logo img{width:24px;height:24px}.langs a{padding:8px 4px;font-size:11px}}
@media(max-width:860px){.wrap{padding:0 16px}.top .wrap{height:60px}.pp{grid-template-columns:1fr;gap:26px}.inf{position:static}.grid{grid-template-columns:repeat(2,1fr);gap:10px}.top .tel{display:none}.gal{margin:0 -16px}.gal .main{border-radius:0}.thumbs{padding:0 16px}.bc{margin:20px 0 16px}.rel{margin-top:56px;padding-top:36px}
.dock{display:grid;grid-template-columns:1fr 1.6fr;gap:8px;position:fixed;left:0;right:0;bottom:0;z-index:6;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:#fff;border-top:1px solid var(--line)}.dock .btn{height:48px}.dock .btn.pri{grid-column:auto}}"""

IC_WA = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.6.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3a.4.4 0 0 0 0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3z"/></svg>'
IC_TEL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>'
IC_SMS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'


CBAR_HTML = '<div class="cbar"><div class="wrap"><a class="cb-m" href="mailto:skodavwpart@seznam.cz" aria-label="E-mail skodavwpart@seznam.cz"><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5"/></svg></i><span>skodavwpart@seznam.cz</span></a><span class="cb-r"><a href="tel:+420601003057" aria-label="Telefon +420 601 003 057"><i><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg></i><span class="cb-n">+420 601 003 057</span></a><a class="cb-w" href="https://wa.me/420601003057" target="_blank" rel="noopener" aria-label="WhatsApp +420 601 003 057"><i><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.6.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3a.4.4 0 0 0 0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3z"/></svg></i><span class="cb-n">WhatsApp</span></a></span></div></div>'
CBAR_CSS = '.cbar{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:40;display:flex;gap:6px;padding:6px;background:linear-gradient(135deg,#2350e0,#1a3fb8 60%,#16349a);border:1px solid rgba(255,255,255,.28);border-radius:999px;box-shadow:0 0 0 4px rgba(26,63,184,.18),0 18px 40px -12px rgba(10,20,60,.55);color:#fff;font:600 14.5px/1 Inter,system-ui,sans-serif;max-width:calc(100vw - 24px)}.cbar .wrap,.cbar .cb-r{display:contents}.cbar a{position:relative;display:flex;align-items:center;gap:10px;height:44px;padding:0 18px 0 6px;border-radius:999px;color:inherit;text-decoration:none;white-space:nowrap;transition:background .2s}.cbar a:hover{background:rgba(255,255,255,.14)}.cbar .cb-r a:before{content:"";position:absolute;left:-4px;top:12px;bottom:12px;width:1px;background:rgba(255,255,255,.3)}.cbar a i{display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:#fff;color:#1a3fb8;flex:none}.cbar svg{width:16px;height:16px}.cbar .cb-w i{background:#25d366;color:#fff}footer{padding-bottom:92px!important}.ck{bottom:92px!important}@media(max-width:700px){.cbar{left:0;right:0;bottom:0;transform:none;max-width:none;border-radius:0;border-width:1px 0 0;justify-content:space-between;gap:4px;padding:8px 10px calc(8px + env(safe-area-inset-bottom));font-size:13.5px;box-shadow:0 -10px 30px -12px rgba(10,20,60,.5);border-color:rgba(255,255,255,.28)}.cbar a{height:42px;padding:0 10px 0 4px}.cbar .cb-m{flex:1 1 auto;min-width:0}.cbar .cb-m span{overflow:hidden;text-overflow:ellipsis}.cb-n{display:none}.cbar .cb-r a{padding:0 4px}.cbar a i{width:34px;height:34px}footer{padding-bottom:76px!important}.ck{bottom:calc(72px + env(safe-area-inset-bottom))!important}.pg .cbar{bottom:calc(68px + env(safe-area-inset-bottom));padding-bottom:8px}.pg footer{padding-bottom:150px!important}.pg .ck{bottom:calc(136px + env(safe-area-inset-bottom))!important}}'

def page(l, title, desc, canon, body, alts=None, image=None, ld=None, extra='', cls=''):
    u = U[l]
    ldj = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in (ld or []))
    img = f'<meta property="og:image" content="{e(image)}">\n' if image else ''
    alt = ''
    sw = ''
    if alts:
        alt = ''.join(f'<link rel="alternate" hreflang="{HL[k]}" href="{e(v)}">\n' for k, v in alts.items())
        alt += f'<link rel="alternate" hreflang="x-default" href="{e(alts["cs"])}">\n'
        sw = '<nav class="langs" aria-label="Language">' + ''.join(
            f'<a href="{e(v)}" hreflang="{HL[k]}" lang="{HL[k]}"{" aria-current=\"true\"" if k == l else ""}>{LBL[k]}</a>' for k, v in alts.items()) + '</nav>'
    home = cat_url(l)
    return f"""<!DOCTYPE html>
<html lang="{HL[l]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/svg+xml" href="/praguecarparts.svg">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon-96.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
{alt}<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="{OGL[l]}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
{img}<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>{CSS}{CBAR_CSS}</style>
<script src="/config.js" defer></script><script src="/mereni.js" defer></script>
{ldj}</head><body class="{cls}">
{CBAR_HTML}
<header class="top"><div class="wrap"><a class="logo" href="{home}"><img src="/praguecarparts.svg" alt="" width="28" height="28">{NAME}</a><div class="tr8">{sw}<a class="tel" href="tel:+{TEL}">{TEL_TXT}</a></div></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap"><span>© {NAME} · {e(u['foot'])}</span><span><a href="{home}">{e(u['cat'])}</a> · <a href="{pre(l)}/dily/">{e(u['all'])}</a> · <a href="tel:+{TEL}">{TEL_TXT}</a></span></div></footer>
{extra}</body></html>
"""

def part_page(x, l):
    u, Ll = U[l], LJ[l]
    t = tt(x, l)
    sp = x['spl'].get(l) or x['sp']
    pt = price_txt(x['p'], l)
    title = f"{t} | {NAME}"
    bits = [t, pt]
    if sp:
        bits.append(', '.join(sp))
    if x['k']:
        bits.append(Ll['pn'] + ' ' + ', '.join(x['k']))
    desc = (u['used'] + ': ' + ' · '.join(bits) + '. ' + u['pickup'] + ', tel. ' + TEL_TXT)[:300]
    kv = [(u['brand'], brand(x, l)), (u['model'], x['m']), (u['kind'], cat(x, l)), (Ll['specs'], ', '.join(sp)),
          (Ll['pn'], ', '.join(x['k'])), (u['cond'], u['condv']), (Ll['code'], x['id'])]
    dl = ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in kv if v)
    msg = Ll['msg'].replace('{t}', t).replace('{p}', pt).replace('{id}', x['id']) + ' ' + url(x, l)
    wa = 'https://wa.me/' + TEL + '?text=' + urllib.request.quote(msg)
    sms = f'sms:+{TEL}?body=' + urllib.request.quote(msg)
    if x['f']:
        main_img = f'<img id="mi" src="{e(x["f"][0])}" alt="{e(t)}" width="1000" height="750" referrerpolicy="no-referrer">'
    else:
        main_img = f'<div class="noimg">{e(u["nophoto"])}</div>'
    thumbs = ''
    if len(x['f']) > 1:
        thumbs = '<div class="thumbs">' + ''.join(
            f'<button type="button" data-src="{e(v)}" aria-label="{e(Ll["photo"])} {i + 1}" aria-current="{"true" if i == 0 else "false"}"><img src="{e(v)}" alt="" loading="lazy" referrerpolicy="no-referrer"></button>'
            for i, v in enumerate(x['f'])) + '</div>'
    tags = ''.join(f'<span>{e(v)}</span>' for v in (cat(x, l), brand(x, l)) if v)
    names = {'cs': 'CZ', 'en': 'EN', 'de': 'DE', 'pl': 'PL', 'uk': 'UA'}
    others = {k: tt(x, k) for k in LANGS if k != l}
    tr = ''.join(f'<p><b>{names[k]}</b> <a href="{e(url(x, k))}" hreflang="{HL[k]}" lang="{HL[k]}">{e(v)}</a></p>' for k, v in others.items())
    crumbs = f'<a href="{cat_url(l)}">{e(u["cat"])}</a><span>/</span><a href="{pre(l)}/dily/">{e(u["all"])}</a>' + (f'<span>/</span><a href="{pre(l)}/dily/#{slug(x["b"])}">{e(brand(x, l))}</a>' if x['b'] else '')
    rel = related(x)
    rel_html = ''
    if rel:
        cards = ''.join(f'<a class="cd" href="{e(url(y, l, False))}"><div class="ph">' +
                        (f'<img src="{e(y["f"][0])}" alt="" loading="lazy" referrerpolicy="no-referrer">' if y['f'] else '') +
                        f'</div><div><h3>{e(tt(y, l))}</h3><b>{e(price_txt(y["p"], l))}</b></div></a>' for y in rel)
        car = ' '.join(v for v in (brand(x, l), x['m']) if v)
        rel_html = f'<section class="rel"><h2>{e(u["more"])} {e(car)}</h2><div class="grid">{cards}</div></section>'
    body = f"""<nav class="bc">{crumbs}</nav>
<article class="pp"><div class="gal"><div class="main">{main_img}</div>{thumbs}</div>
<div class="inf"><div class="tags">{tags}</div><h1>{e(t)}</h1>
<div class="price"><b>{e(pt)}</b></div>
<div class="cta"><a class="btn pri" href="{e(wa)}">{IC_WA}{e(u['wa'])}</a><a class="btn" href="tel:+{TEL}">{IC_TEL}{e(Ll['callb'])}</a><a class="btn" href="{e(sms)}">{IC_SMS}{e(u['sms'])}</a></div>
<dl>{dl}</dl>
<ul class="perks">{''.join(f'<li>{e(p)}</li>' for p in u['perks'])}</ul>
<div class="tr">{tr}</div></div></article>
{rel_html}"""
    extra = f'<nav class="dock"><a class="btn" href="tel:+{TEL}">{IC_TEL}{e(Ll["callb"])}</a><a class="btn pri" href="{e(wa)}">{IC_WA}{e(u["want"])}</a></nav>'
    if thumbs:
        extra += "<script>document.querySelectorAll('.thumbs button').forEach(b=>b.onclick=()=>{document.getElementById('mi').src=b.dataset.src;document.querySelectorAll('.thumbs button').forEach(c=>c.setAttribute('aria-current',c===b))})</script>"
    prod = {'@context': 'https://schema.org', '@type': 'Product', 'name': t, 'sku': x['id'], 'url': url(x, l),
            'description': desc, 'itemCondition': 'https://schema.org/UsedCondition',
            'offers': {'@type': 'Offer', 'priceCurrency': 'CZK', 'availability': 'https://schema.org/InStock',
                       'itemCondition': 'https://schema.org/UsedCondition', 'url': url(x, l),
                       'seller': {'@type': 'Organization', 'name': NAME}}}
    if x['p']:
        prod['offers']['price'] = x['p']
    else:
        del prod['offers']['priceCurrency']
    if x['f']:
        prod['image'] = x['f']
    if x['b']:
        prod['brand'] = {'@type': 'Brand', 'name': x['b']}
    if x['k']:
        prod['mpn'] = x['k'][0]
    if x['c']:
        prod['category'] = cat(x, l)
    bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': NAME, 'item': SITE + cat_url(l)},
        {'@type': 'ListItem', 'position': 2, 'name': u['all'], 'item': SITE + pre(l) + '/dily/'},
        {'@type': 'ListItem', 'position': 3, 'name': t, 'item': url(x, l)}]}
    alts = {k: url(x, k) for k in LANGS}
    return page(l, title, desc, url(x, l), body, alts, x['f'][0] if x['f'] else SITE + '/thumb.png', [prod, bc], extra, 'pg')

ALL = []

def related(x, n=4):
    same = lambda y, k: y[k] and y[k] == x[k]
    pool = [y for y in ALL if y['id'] != x['id'] and y['f']]
    pool.sort(key=lambda y: (not same(y, 'm') or not same(y, 'b'), not same(y, 'b'), not same(y, 'c'), y['id']))
    return [y for y in pool if same(y, 'b')][:n]

def list_page(P, l):
    u = U[l]
    by = {}
    for x in P:
        by.setdefault(x['b'] or 'Ostatní', []).append(x)
    order = sorted(by, key=lambda b: (-len(by[b]), norm(b)))
    bn = lambda b: LJ[l]['other'] if b == 'Ostatní' else b
    toc = ' · '.join(f'<a href="#{slug(b)}">{e(bn(b))} ({len(by[b])})</a>' for b in order)
    secs = ''
    for b in order:
        items = sorted(by[b], key=lambda x: (norm(x['m']), norm(tt(x, l))))
        lis = ''.join(f'<li><a href="{e(url(x, l, False))}">{e(tt(x, l))}</a> – {e(price_txt(x["p"], l))}</li>' for x in items)
        secs += f'<h2 class="b" id="{slug(b)}">{e(bn(b))}</h2><ul class="list">{lis}</ul>\n'
    h = u['allh'].replace('{n}', str(len(P)))
    body = f'<nav class="bc"><a href="{cat_url(l)}">{e(u["cat"])}</a><span>/</span>{e(u["all"])}</nav><h1>{e(h)}</h1><p class="toc">{toc}</p>\n{secs}'
    desc = u['alld'].replace('{n}', str(len(P)))
    alts = {k: SITE + pre(k) + '/dily/' for k in LANGS}
    return page(l, f'{h} | {NAME}', desc, SITE + pre(l) + '/dily/', body, alts, SITE + '/thumb.png')

def write_if_changed(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p) or open(p, encoding='utf-8').read() != s:
        open(p, 'w', encoding='utf-8').write(s)

def main():
    P = parts(load_rows())
    if not P:
        sys.exit('Žádné díly, nic neměním.')
    ALL[:] = P
    for l in LANGS:
        d = os.path.join(ROOT, pre(l).lstrip('/'), 'dil')
        os.makedirs(d, exist_ok=True)
        want = {f"{x['id']}-{slug(x['t'])}.html": x for x in P}
        for f in os.listdir(d):
            if f.endswith('.html') and f not in want:
                os.remove(os.path.join(d, f))
        for f, x in want.items():
            write_if_changed(os.path.join(d, f), part_page(x, l))
        write_if_changed(os.path.join(ROOT, pre(l).lstrip('/'), 'dily', 'index.html'), list_page(P, l))
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    def entry(alts):
        links = ''.join(f'<xhtml:link rel="alternate" hreflang="{HL[k]}" href="{e(v)}"/>' for k, v in alts.items())
        return ''.join(f'<url><loc>{e(v)}</loc>{links}</url>\n' for v in alts.values())
    sm += f'<url><loc>{SITE}/</loc></url>\n'
    sm += entry({k: SITE + pre(k) + '/dily/' for k in LANGS})
    for x in P:
        sm += entry({k: url(x, k) for k in LANGS})
    sm += '</urlset>\n'
    write_if_changed(os.path.join(ROOT, 'sitemap.xml'), sm)
    write_if_changed(os.path.join(ROOT, 'robots.txt'), f'User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: {SITE}/sitemap.xml\n')
    print('hotovo:', len(P), 'dílů ×', len(LANGS), 'jazyků')

if __name__ == '__main__':
    main()
