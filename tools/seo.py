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
TEL = '420607992337'
TEL_TXT = '+420 607 992 337'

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
         'pl': ix('nazev pl'), 'uk': ix('nazev ua'), 'en': ix('nazev en'), 'de': ix('nazev de')}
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
                    'tr': {l: g(l) for l in ('en', 'de', 'pl', 'uk') if g(l) and not g(l).startswith('#')}})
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

def url(x):
    return f"{SITE}/dil/{x['id']}-{slug(x['t'])}.html"

def price_txt(p):
    return f"{p:,} Kč".replace(',', ' ') if p else 'Cena dohodou'

e = lambda s: html.escape(str(s), quote=True)

CSS = """:root{color-scheme:light dark;--bg:light-dark(#f3f5f9,#07090d);--card:light-dark(#fff,#10151f);--ink:light-dark(#0e1420,#eef2f8);--mut:light-dark(#5d6778,#8f9bb0);--line:light-dark(#e1e6ee,#1e2635);--soft:light-dark(#eef2f8,#161d2a);--blue:#1e63f0;--bluei:light-dark(#1550d0,#7aa6ff)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Barlow,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit}.wrap{max-width:1120px;margin:0 auto;padding:0 20px}
.top{position:sticky;top:0;z-index:5;background:rgba(7,9,13,.86);backdrop-filter:saturate(1.4) blur(12px);-webkit-backdrop-filter:saturate(1.4) blur(12px);border-bottom:1px solid rgba(255,255,255,.07)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:60px}
.logo{display:flex;align-items:center;gap:10px;color:#fff;text-decoration:none;font:700 19px/1 "Barlow Condensed",Barlow,sans-serif;letter-spacing:.08em;text-transform:uppercase}.logo img{width:28px;height:28px}
.tel{color:#fff;text-decoration:none;font-weight:600;font-size:15px;padding:8px 14px;border:1px solid rgba(255,255,255,.16);border-radius:999px;transition:.2s}.tel:hover{border-color:var(--blue);background:rgba(30,99,240,.15)}
.bc{font-size:13px;color:var(--mut);margin:26px 0 18px;display:flex;flex-wrap:wrap;gap:6px}.bc a{text-decoration:none}.bc a:hover{color:var(--bluei)}.bc span{opacity:.5}
.pp{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:44px;align-items:start}
.gal .main{aspect-ratio:4/3;border-radius:18px;overflow:hidden;background:var(--soft);border:1px solid var(--line)}.gal .main img{width:100%;height:100%;object-fit:cover;display:block}
.gal .noimg{display:grid;place-items:center;height:100%;color:var(--mut);font-size:14px}
.thumbs{display:flex;gap:10px;margin-top:12px;overflow-x:auto}.thumbs button{flex:0 0 76px;height:58px;padding:0;border-radius:10px;overflow:hidden;border:2px solid transparent;background:var(--soft);cursor:pointer;opacity:.65;transition:.2s}.thumbs button[aria-current=true],.thumbs button:hover{opacity:1;border-color:var(--blue)}.thumbs img{width:100%;height:100%;object-fit:cover}
.inf{position:sticky;top:84px}.tags{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}.tags span{font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--bluei);background:light-dark(#e8effe,#132341);padding:5px 10px;border-radius:999px}
h1{font:700 clamp(30px,3.6vw,42px)/1.08 "Barlow Condensed",Barlow,sans-serif;margin:0 0 16px;letter-spacing:.005em}
.price{display:flex;align-items:baseline;gap:10px;margin:0 0 26px}.price b{font:700 34px/1 "Barlow Condensed",Barlow,sans-serif}.price small{color:var(--mut);font-size:13px}
.cta{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:28px}
.btn{display:flex;align-items:center;justify-content:center;gap:8px;height:50px;border-radius:12px;font-weight:600;text-decoration:none;font-size:15px;transition:.2s;border:1px solid var(--line);background:var(--card)}.btn:hover{border-color:var(--blue)}
.btn.pri{grid-column:1/-1;background:var(--blue);border-color:var(--blue);color:#fff;font-size:16px;box-shadow:0 8px 24px -10px rgba(30,99,240,.7)}.btn.pri:hover{background:#1a56d4}.btn svg{width:18px;height:18px}
dl{margin:0;border-top:1px solid var(--line)}dl div{display:flex;justify-content:space-between;gap:20px;padding:12px 0;border-bottom:1px solid var(--line);font-size:15px}dt{color:var(--mut)}dd{margin:0;text-align:right;font-weight:500}
.perks{display:flex;flex-wrap:wrap;gap:8px 18px;margin:22px 0 0;padding:0;list-style:none;color:var(--mut);font-size:13.5px}.perks li:before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--blue);margin:0 8px 2px 0}
.tr{margin-top:22px;font-size:13px;color:var(--mut)}.tr p{margin:3px 0}.tr b{display:inline-block;min-width:26px;font-weight:600;color:var(--ink);opacity:.7}
.rel{margin:72px 0 0}.rel h2{font:700 24px/1.2 "Barlow Condensed",Barlow,sans-serif;margin:0 0 18px}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.cd{text-decoration:none;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;transition:.2s}.cd:hover{transform:translateY(-2px);border-color:var(--blue)}.cd .ph{aspect-ratio:4/3;background:var(--soft)}.cd img{width:100%;height:100%;object-fit:cover;display:block}.cd div{padding:12px 14px}.cd h3{font-size:14.5px;line-height:1.35;font-weight:600;margin:0 0 6px}.cd b{color:var(--bluei);font-size:14.5px}
footer{margin-top:80px;border-top:1px solid var(--line);color:var(--mut);font-size:13.5px;padding:26px 0 40px}footer .wrap{display:flex;flex-wrap:wrap;gap:8px 22px;justify-content:space-between}footer a{text-decoration:none}footer a:hover{color:var(--bluei)}
.dock{display:none}
h2.b{font:700 26px/1.2 "Barlow Condensed",Barlow,sans-serif;margin:38px 0 10px}ul.list{columns:2 320px;padding-left:18px}ul.list li{margin:0 0 5px;break-inside:avoid}ul.list a{text-decoration:none}ul.list a:hover{color:var(--bluei)}.toc a{text-decoration:none;color:var(--bluei)}
@media(max-width:860px){.pp{grid-template-columns:1fr;gap:26px}.inf{position:static}.grid{grid-template-columns:repeat(2,1fr)}.top .tel{display:none}.gal{margin:0 -20px}.gal .main{border-radius:0;border-left:0;border-right:0}.thumbs{padding:0 20px}
.dock{display:grid;grid-template-columns:1fr 1.6fr;gap:8px;position:fixed;left:0;right:0;bottom:0;z-index:6;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:var(--card);border-top:1px solid var(--line)}.dock .btn{height:46px}.dock .btn.pri{grid-column:auto}body.pg{padding-bottom:76px}}"""

IC_WA = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.6.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3a.4.4 0 0 0 0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3z"/></svg>'
IC_TEL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>'
IC_SMS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'

def page(title, desc, canon, body, image=None, ld=None, extra='', cls=''):
    ldj = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in (ld or []))
    img = f'<meta property="og:image" content="{e(image)}">\n' if image else ''
    return f"""<!DOCTYPE html>
<html lang="cs"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<link rel="icon" type="image/svg+xml" href="/praguecarparts.svg">
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
{img}<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;500;600&display=swap" rel="stylesheet">
<style>{CSS}</style>
{ldj}</head><body class="{cls}">
<header class="top"><div class="wrap"><a class="logo" href="/"><img src="/praguecarparts.svg" alt="" width="28" height="28">{NAME}</a><a class="tel" href="tel:+{TEL}">{TEL_TXT}</a></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap"><span>© {NAME} · použité originální autodíly · Koněprusy u Berouna</span><span><a href="/">Katalog</a> · <a href="/dily/">Všechny díly</a> · <a href="tel:+{TEL}">{TEL_TXT}</a></span></div></footer>
{extra}</body></html>
"""

def part_page(x):
    car = ' '.join(s for s in (x['b'], x['m']) if s)
    title = f"{x['t']} | {NAME}"
    bits = [x['t'], price_txt(x['p'])]
    if x['sp']:
        bits.append(', '.join(x['sp']))
    if x['k']:
        bits.append('číslo dílu ' + ', '.join(x['k']))
    desc = ('Použitý originální díl: ' + ' · '.join(bits) + '. Osobní odběr Koněprusy u Berouna, tel. ' + TEL_TXT)[:300]
    kv = [('Značka', x['b']), ('Model', x['m']), ('Druh', x['c']), ('Parametry', ', '.join(x['sp'])),
          ('Číslo dílu', ', '.join(x['k'])), ('Stav', 'použitý, originální'), ('Kód', x['id'])]
    dl = ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in kv if v)
    msg = f"Dobrý den, mám zájem o díl: {x['t']} (kód {x['id']}). {url(x)}"
    wa = 'https://wa.me/' + TEL + '?text=' + urllib.request.quote(msg)
    sms = f'sms:+{TEL}?body=' + urllib.request.quote(msg)
    if x['f']:
        main_img = f'<img id="mi" src="{e(x["f"][0])}" alt="{e(x["t"])}" width="1000" height="750" referrerpolicy="no-referrer">'
    else:
        main_img = '<div class="noimg">Fotka na vyžádání</div>'
    thumbs = ''
    if len(x['f']) > 1:
        thumbs = '<div class="thumbs">' + ''.join(
            f'<button type="button" data-src="{e(u)}" aria-label="Fotka {i + 1}" aria-current="{"true" if i == 0 else "false"}"><img src="{e(u)}" alt="" loading="lazy" referrerpolicy="no-referrer"></button>'
            for i, u in enumerate(x['f'])) + '</div>'
    tags = ''.join(f'<span>{e(t)}</span>' for t in (x['c'], x['b']) if t)
    names = {'en': 'EN', 'de': 'DE', 'pl': 'PL', 'uk': 'UA'}
    tr = ''.join(f'<p><b>{names[l]}</b> {e(t)}</p>' for l, t in x['tr'].items())
    crumbs = f'<a href="/">Katalog</a><span>/</span><a href="/dily/">Všechny díly</a>' + (f'<span>/</span><a href="/dily/#{slug(x["b"])}">{e(x["b"])}</a>' if x['b'] else '')
    rel = related(x)
    rel_html = ''
    if rel:
        cards = ''.join(f'<a class="cd" href="/dil/{e(y["id"])}-{slug(y["t"])}.html"><div class="ph">' +
                        (f'<img src="{e(y["f"][0])}" alt="" loading="lazy" referrerpolicy="no-referrer">' if y['f'] else '') +
                        f'</div><div><h3>{e(y["t"])}</h3><b>{e(price_txt(y["p"]))}</b></div></a>' for y in rel)
        rel_html = f'<section class="rel"><h2>Další díly {e(" ".join(t for t in (x["b"], x["m"]) if t) or "z katalogu")}</h2><div class="grid">{cards}</div></section>'
    body = f"""<nav class="bc">{crumbs}</nav>
<article class="pp"><div class="gal"><div class="main">{main_img}</div>{thumbs}</div>
<div class="inf"><div class="tags">{tags}</div><h1>{e(x['t'])}</h1>
<div class="price"><b>{e(price_txt(x['p']))}</b></div>
<div class="cta"><a class="btn pri" href="{e(wa)}">{IC_WA}Mám zájem přes WhatsApp</a><a class="btn" href="tel:+{TEL}">{IC_TEL}Zavolat</a><a class="btn" href="{e(sms)}">{IC_SMS}Poslat SMS</a></div>
<dl>{dl}</dl>
<ul class="perks"><li>Originální díl</li><li>Osobní odběr Koněprusy</li><li>Fotky skutečného kusu</li></ul>
{f'<div class="tr">{tr}</div>' if tr else ''}</div></article>
{rel_html}"""
    extra = f'<nav class="dock"><a class="btn" href="tel:+{TEL}">{IC_TEL}Zavolat</a><a class="btn pri" href="{e(wa)}">{IC_WA}Mám zájem</a></nav>'
    if thumbs:
        extra += "<script>document.querySelectorAll('.thumbs button').forEach(b=>b.onclick=()=>{document.getElementById('mi').src=b.dataset.src;document.querySelectorAll('.thumbs button').forEach(c=>c.setAttribute('aria-current',c===b))})</script>"
    prod = {'@context': 'https://schema.org', '@type': 'Product', 'name': x['t'], 'sku': x['id'], 'url': url(x),
            'description': desc, 'itemCondition': 'https://schema.org/UsedCondition',
            'offers': {'@type': 'Offer', 'priceCurrency': 'CZK', 'availability': 'https://schema.org/InStock',
                       'itemCondition': 'https://schema.org/UsedCondition', 'url': url(x),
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
        prod['category'] = x['c']
    bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': NAME, 'item': SITE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Všechny díly', 'item': SITE + '/dily/'},
        {'@type': 'ListItem', 'position': 3, 'name': x['t'], 'item': url(x)}]}
    return page(title, desc, url(x), body, x['f'][0] if x['f'] else SITE + '/thumb.png', [prod, bc], extra, 'pg')

ALL = []

def related(x, n=4):
    same = lambda y, k: y[k] and y[k] == x[k]
    pool = [y for y in ALL if y['id'] != x['id'] and y['f']]
    pool.sort(key=lambda y: (not same(y, 'm') or not same(y, 'b'), not same(y, 'b'), not same(y, 'c'), y['id']))
    return [y for y in pool if same(y, 'b')][:n]

def list_page(P):
    by = {}
    for x in P:
        by.setdefault(x['b'] or 'Ostatní', []).append(x)
    order = sorted(by, key=lambda b: (-len(by[b]), norm(b)))
    toc = ' · '.join(f'<a href="#{slug(b)}">{e(b)} ({len(by[b])})</a>' for b in order)
    secs = ''
    for b in order:
        items = sorted(by[b], key=lambda x: (norm(x['m']), norm(x['t'])))
        lis = ''.join(f'<li><a href="/dil/{e(x["id"])}-{slug(x["t"])}.html">{e(x["t"])}</a> – {e(price_txt(x["p"]))}</li>' for x in items)
        secs += f'<h2 class="b" id="{slug(b)}">{e(b)}</h2><ul class="list">{lis}</ul>\n'
    body = f'<nav class="bc"><a href="/">Katalog</a><span>/</span>Všechny díly</nav><h1>Všechny použité autodíly ({len(P)})</h1><p class="toc">{toc}</p>\n{secs}'
    desc = f'Seznam {len(P)} použitých originálních autodílů Škoda, VW, Audi a dalších značek. Nárazníky, světla, chladiče, masky. Osobní odběr Koněprusy u Berouna.'
    return page(f'Všechny díly ({len(P)}) | {NAME}', desc, SITE + '/dily/', body, SITE + '/thumb.png')

def main():
    P = parts(load_rows())
    ALL[:] = P
    if not P:
        sys.exit('Žádné díly, nic neměním.')
    d = os.path.join(ROOT, 'dil')
    os.makedirs(d, exist_ok=True)
    want = {}
    for x in P:
        want[f"{x['id']}-{slug(x['t'])}.html"] = part_page(x)
    for f in os.listdir(d):
        if f.endswith('.html') and f not in want:
            os.remove(os.path.join(d, f))
    for f, s in want.items():
        p = os.path.join(d, f)
        if not os.path.exists(p) or open(p, encoding='utf-8').read() != s:
            open(p, 'w', encoding='utf-8').write(s)
    os.makedirs(os.path.join(ROOT, 'dily'), exist_ok=True)
    open(os.path.join(ROOT, 'dily', 'index.html'), 'w', encoding='utf-8').write(list_page(P))
    today = date.today().isoformat()
    urls = [SITE + '/', SITE + '/dily/'] + [url(x) for x in P]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += ''.join(f'<url><loc>{e(u)}</loc></url>\n' for u in urls) + '</urlset>\n'
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
    open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: {SITE}/sitemap.xml\n')
    print('hotovo:', len(P), 'stránek dílů,', today)

if __name__ == '__main__':
    main()
