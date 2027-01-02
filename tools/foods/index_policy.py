"""Which food pages stay in Google's index (after the Nov 2026 core-update drop: fewer thin, near-duplicate pages).
Kept: plain generic foods (no brand, no fast-food/infant/ready-to-heat variants, short name, at most 2 commas) and every food
that got search clicks (gsc_keep.json). No alcohol. The rest stay on the site for visitors but get noindex and leave the sitemap.
"""
import json,re,collections
def build_keep(data, gsc):
    lw=collections.Counter(w for f in data for w in re.findall(r'[a-z]+',f['names']['en']))
    ALC=re.compile(r'\b(beer|wine|vodka|liqueur|alcoholic|rum|whiskey|whisky|gin|brandy|sake|champagne|cocktail|margarita|daiquiri)\b',re.I)
    BAD=re.compile(r'\b(restaurant|fast food|fast-food|commercial|brand|USDA|school lunch|infant|formula|babyfood|toddler|microwaved|toasted|ready-to-heat)\b',re.I)
    keep=set()
    for f in data:
        n=f['names']['en'];w=[x for x in re.split(r'[\s,()]+',n.strip()) if x]
        brand=any(x[:1].isupper() for x in w[1:]) or (w and lw[w[0].lower().strip("'s")]<2 and w[0][:1].isupper() and len(data)>100 and w[0].lower() not in lw)
        ok=not brand and not BAD.search(n) and not ALC.search(n) and len(n)<=45 and n.count(',')<=2
        if f['slug'] in gsc and not ALC.search(n): ok=True
        if ok: keep.add(f['key'])
    return keep


# ---- second pass, 2 Jan 2027: per language, only foods Google still shows ----
# Of the foods build_keep() leaves in, a language version stays indexed only if it had a Google impression in
# December 2026 in that language (gsc_impressions.txt, "<lang>/<slug>", exported from Search Console) or the food
# ever got a search click (gsc_keep.json, all languages). "*/<slug>" = not covered by the export, kept everywhere.
# Everything else stays on the site for visitors with `noindex, follow`, leaves sitemap-foods-<lang>.xml and the
# hreflang of the other language versions. Category and hub pages are not touched.
# Runs at the end of build_foods.py, or on its own:  python3 tools/foods/index_policy.py
# To bring a page back, add "<lang>/<slug>" to gsc_impressions.txt and run it again.
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SITE = 'https://menutrition.app'
LANGS = ['en', 'ru', 'ar', 'it', 'el', 'es', 'de']
MARK = '<meta name="robots" content="noindex, follow" data-policy="gsc" />\n'
ALT = re.compile(r'[ \t]*<link rel="alternate" hreflang="[^"]+" href="[^"]*" />\n')


def food_url(lang, slug):
    return SITE + ('' if lang == 'en' else '/' + lang) + f'/foods/{slug}/'


def apply(root=ROOT):
    root = Path(root)
    rows = {l.strip() for l in (HERE / 'gsc_impressions.txt').read_text(encoding='utf-8').split('\n') if l.strip()}
    clicks = set(json.loads((HERE / 'gsc_keep.json').read_text(encoding='utf-8')))
    cats = set(json.loads((HERE / 'foods_ui.json').read_text(encoding='utf-8'))['_cats']) | {'search', 'page'}
    pages = {}                       # foods that build_keep() leaves indexable: slug -> {lang: (file, html)}
    for lang in LANGS:
        base = root / ('foods' if lang == 'en' else f'{lang}/foods')
        for d in base.iterdir():
            f = d / 'index.html'
            if d.name in cats or not f.is_file():
                continue
            html = f.read_text(encoding='utf-8')
            clean = html.replace(MARK, '')
            if '<meta name="robots" content="noindex' in clean[:4000]:
                continue
            pages.setdefault(d.name, {})[lang] = (f, html, clean)
    kept, closed, changed = {l: [] for l in LANGS}, [], 0
    for slug, vers in pages.items():
        on = [l for l in LANGS if l in vers and (slug in clicks or f'*/{slug}' in rows or f'{l}/{slug}' in rows)]
        alts = ''.join(f'<link rel="alternate" hreflang="{l}" href="{food_url(l, slug)}" />\n' for l in on) if len(on) > 1 else ''
        if alts and 'en' in on:
            alts += f'<link rel="alternate" hreflang="x-default" href="{food_url("en", slug)}" />\n'
        for lang, (f, html, clean) in vers.items():
            new = ALT.sub('', clean)
            head = alts if lang in on else MARK + alts
            new, n = re.subn(r'(<link rel="canonical"[^>]*/>\n)', lambda m: m.group(1) + head, new, count=1)
            assert n == 1, f
            (kept[lang] if lang in on else closed).append(food_url(lang, slug))
            if new != html:
                f.write_text(new, encoding='utf-8')
                changed += 1
    shut = set(closed)
    for lang in LANGS:
        sm = root / f'sitemap-foods-{lang}.xml'
        locs = [u for u in re.findall(r'<loc>([^<]+)</loc>', sm.read_text(encoding='utf-8')) if u not in shut]
        locs += sorted(set(kept[lang]) - set(locs))
        sm.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                      + ''.join(f'<url><loc>{u}</loc></url>\n' for u in locs) + '</urlset>\n', encoding='utf-8')
    print('foods index policy:', {l: len(v) for l, v in kept.items()}, 'kept,', len(closed), 'closed,', changed, 'files changed')
    return closed


if __name__ == '__main__':
    apply()
