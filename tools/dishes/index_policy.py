"""Which dish-section pages stay in Google's index (after the Nov 2026 core-update drop, 6 Dec 2026).

Kept: every dish / country / cuisine / ingredient ("with") page that had at least one Google impression
from 1 Oct to 5 Dec 2026 in that language (tools/dishes/gsc_keep.txt, exported from Search Console),
plus the section hubs (/dishes/, cook, how-we-count) and the guides. Everything else stays on the site
for visitors but gets `noindex, follow`, leaves sitemap-dishes.xml and is dropped from the hreflang
alternates of the other language versions.

Idempotent: run it after tools/dishes/build_dishes.py (it is called from there) or on its own:
    python3 tools/dishes/index_policy.py
To bring a page back into the index, add "<lang>/<path>" to gsc_keep.txt and run the script again.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SITE = 'https://menutrition.app'
LANGS = ['en', 'ru', 'ar', 'it', 'el', 'es']
ALWAYS = {'', 'cook', 'how-we-count'}           # hub pages under /dishes/
MARK = '<meta name="robots" content="noindex, follow" data-policy="gsc" />'
ALT = re.compile(r'[ \t]*<link rel="alternate" hreflang="[^"]+" href="[^"]*" />\n')


def page_url(lang, rel):
    return SITE + ('' if lang == 'en' else '/' + lang) + '/dishes/' + (rel + '/' if rel else '')


def load_keep():
    return {l.strip() for l in (HERE / 'gsc_keep.txt').read_text(encoding='utf-8').split('\n') if l.strip()}


def collect(root):
    """(lang, rel) -> file for every real dish-section page (redirect stubs skipped)."""
    pages = {}
    for lang in LANGS:
        base = root / ('dishes' if lang == 'en' else f'{lang}/dishes')
        for f in base.rglob('index.html'):
            head = f.read_text(encoding='utf-8')[:3000]
            if 'http-equiv="refresh"' in head:
                continue
            pages[(lang, str(f.parent.relative_to(base)) if f.parent != base else '')] = f
    return pages


def apply(root=ROOT, quiet=False):
    keep = load_keep()
    pages = collect(root)
    indexed = {k for k in pages if k[1] in ALWAYS or f'{k[0]}/{k[1]}' in keep}
    by_rel = {}
    for lang, rel in pages:
        by_rel.setdefault(rel, []).append(lang)
    changed = 0
    for (lang, rel), f in pages.items():
        html = f.read_text(encoding='utf-8')
        new = html.replace(MARK + '\n', '').replace(MARK, '')
        if (lang, rel) not in indexed:
            new = re.sub(r'(<link rel="canonical"[^>]*/>\n)', lambda m: m.group(1) + MARK + '\n', new, count=1)
        # hreflang: only the language versions that are themselves indexed
        m = ALT.search(new)
        if m:
            alts = [l for l in LANGS if l in by_rel[rel] and (l, rel) in indexed]
            block = ''.join(f'<link rel="alternate" hreflang="{l}" href="{page_url(l, rel)}" />\n' for l in alts)
            if 'en' in alts:
                block += f'<link rel="alternate" hreflang="x-default" href="{page_url("en", rel)}" />\n'
            if len(alts) < 2:
                block = ''
            new = ALT.sub('', new)
            new = new[:m.start()] + block + new[m.start():]
        if new != html:
            f.write_text(new, encoding='utf-8')
            changed += 1
    # sitemap: every indexed dish-section page + the other URLs already listed there (guides)
    sm = root / 'sitemap-dishes.xml'
    section = {page_url(l, r) for (l, r) in pages}
    xml = sm.read_text(encoding='utf-8')
    locs = re.findall(r'<loc>([^<]+)</loc>', xml)
    kept = sorted({u for u in locs if u not in section} | {page_url(l, r) for (l, r) in indexed})
    sm.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                  + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in kept) + '</urlset>\n', encoding='utf-8')
    if not quiet:
        print(f'dish section: {len(pages)} pages, {len(indexed)} indexed, {len(pages) - len(indexed)} noindex; '
              f'{changed} files changed; sitemap-dishes.xml {len(locs)} -> {len(kept)} URLs')
    return indexed


if __name__ == '__main__':
    apply()
