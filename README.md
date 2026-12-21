# Autosvět – katalog použitých autodílů

Statický web s katalogem dílů (CZ, PL, UA, EN, DE). Díly se načítají z Google tabulky publikované jako CSV, odkaz je v `config.js`.
Když tabulka není dostupná, použije se záloha `data.csv`.

- `index.html` – celý web (vzhled, filtry, detail dílu, tlačítko Mám zájem)
- `config.js` – odkaz na Google tabulku (CSV)
- `data.csv` – záloha dílů (stav k 19. 12. 2026)
- `img/` – fotky stávajících dílů
- `admin/katalog-dilu-tabulka.xlsx` – výchozí tabulka k nahrání na Google Disk
- `NAVOD.txt` – jak web spustit a propojit s tabulkou

Hosting: funguje na GitHub Pages i Cloudflare Pages (bez build kroku, kořen repozitáře).

## SEO
- `tools/seo.py` vyrobí z Google tabulky (nebo `data.csv`) stránku každého dílu v `dil/`, přehled `dily/index.html`, `sitemap.xml` a `robots.txt`.
- Spouští se samo přes GitHub Actions (`.github/workflows/seo.yml`) po změně `config.js`/`data.csv` a každé 3 hodiny, takže nové díly z tabulky se do vyhledávačů dostanou bez zásahu.
