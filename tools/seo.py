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

CSS = """:root{color-scheme:light dark;--bg:light-dark(#eef1f6,#07090d);--card:light-dark(#fff,#121722);--ink:light-dark(#111722,#e9edf4);--mut:light-dark(#5a6475,#9aa5b8);--line:light-dark(#d5dbe5,#232b3a);--blue:#1e63f0;--bluei:light-dark(#1550d0,#7aa6ff)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--bluei)}header{background:#0a0d14;color:#e9edf4;padding:14px 0}header a{color:#e9edf4;text-decoration:none;font-weight:700;letter-spacing:.02em}
.wrap{max-width:1000px;margin:0 auto;padding:0 18px}nav.bc{font-size:14px;color:var(--mut);margin:18px 0 8px}
.box{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:grid;grid-template-columns:1.2fr 1fr}
.box img{width:100%;height:auto;display:block;background:#000}.inf{padding:22px}h1{font-size:26px;line-height:1.25;margin:0 0 10px}
.price{font-size:26px;font-weight:800;color:var(--bluei);margin:6px 0 14px}dl{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0 0 18px}dt{color:var(--mut)}dd{margin:0}
.btn{display:inline-block;padding:11px 16px;border-radius:10px;background:var(--blue);color:#fff;text-decoration:none;font-weight:700;margin:0 8px 8px 0}.btn.o{background:none;color:var(--bluei);border:1px solid var(--line)}
.more{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px;margin-top:8px}.more img{width:100%;border-radius:8px}
.tr{color:var(--mut);font-size:14px;margin-top:18px}footer{color:var(--mut);font-size:14px;padding:30px 0}
ul.list{columns:2 320px;padding-left:18px}ul.list li{margin:0 0 4px;break-inside:avoid}h2{margin:28px 0 8px}
@media(max-width:760px){.box{grid-template-columns:1fr}h1{font-size:22px}}"""

def page(title, desc, canon, body, image=None, ld=None):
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
<style>{CSS}</style>
{ldj}</head><body>
<header><div class="wrap"><a href="/">{NAME}</a></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">{NAME} · použité originální autodíly · osobní odběr Koněprusy u Berouna · <a href="tel:+{TEL}">{TEL_TXT}</a> · <a href="/dily/">Všechny díly</a></div></footer>
</body></html>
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
    kv = [('Druh', x['c']), ('Značka', x['b']), ('Model', x['m']), ('Parametry', ', '.join(x['sp'])),
          ('Číslo dílu', ', '.join(x['k'])), ('Stav', 'použitý, originální'), ('Kód v katalogu', x['id'])]
    dl = ''.join(f'<dt>{e(k)}</dt><dd>{e(v)}</dd>' for k, v in kv if v)
    wa = 'https://wa.me/' + TEL + '?text=' + urllib.request.quote(f"Dobrý den, mám zájem o díl: {x['t']} (kód {x['id']}). {url(x)}")
    main_img = f'<img src="{e(x["f"][0])}" alt="{e(x["t"])}" width="1000" height="750" referrerpolicy="no-referrer">' if x['f'] else ''
    more = ''.join(f'<img src="{e(u)}" alt="{e(x["t"])}, fotka {i + 2}" loading="lazy" referrerpolicy="no-referrer">' for i, u in enumerate(x['f'][1:]))
    tr = ' · '.join(f'{l.upper()}: {e(t)}' for l, t in x['tr'].items())
    crumbs = f'<a href="/">{NAME}</a> › <a href="/dily/">Všechny díly</a>' + (f' › <a href="/dily/#{slug(x["b"])}">{e(x["b"])}</a>' if x['b'] else '')
    body = f"""<nav class="bc">{crumbs}</nav>
<article class="box"><div>{main_img}</div><div class="inf">
<h1>{e(x['t'])}</h1><div class="price">{e(price_txt(x['p']))}</div><dl>{dl}</dl>
<a class="btn" href="{e(wa)}">Mám zájem (WhatsApp)</a><a class="btn o" href="tel:+{TEL}">Zavolat {TEL_TXT}</a><a class="btn o" href="/#p{e(x['id'])}">Zobrazit v katalogu</a>
{f'<p class="tr">{tr}</p>' if tr else ''}</div></article>
{f'<div class="more">{more}</div>' if more else ''}"""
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
    return page(title, desc, url(x), body, x['f'][0] if x['f'] else SITE + '/thumb.png', [prod, bc])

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
        secs += f'<h2 id="{slug(b)}">{e(b)}</h2><ul class="list">{lis}</ul>\n'
    body = f'<nav class="bc"><a href="/">{NAME}</a> › Všechny díly</nav><h1>Všechny použité autodíly ({len(P)})</h1><p>{toc}</p>\n{secs}'
    desc = f'Seznam {len(P)} použitých originálních autodílů Škoda, VW, Audi a dalších značek. Nárazníky, světla, chladiče, masky. Osobní odběr Koněprusy u Berouna.'
    return page(f'Všechny díly ({len(P)}) | {NAME}', desc, SITE + '/dily/', body, SITE + '/thumb.png')

def main():
    P = parts(load_rows())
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
