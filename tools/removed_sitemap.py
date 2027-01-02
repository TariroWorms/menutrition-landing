"""Temporary sitemap-removed.xml: pages that got noindex but may still be in Google's index, so Google recrawls them sooner.

Lists the dish-section pages closed on 6 Dec 2026 and the foods closed on 2 Jan 2027 (both marked data-policy="gsc");
lastmod is the day the noindex was added. Foods closed on 3 Dec 2026 are left out: Google had already seen most of them.
It is listed in robots.txt. Delete the file, this script and that line once "Unsubmitted pages" / this sitemap
show almost nothing indexed in Search Console > Pages (check around March 2027).
    python3 tools/removed_sitemap.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = 'content="noindex, follow" data-policy="gsc"'
SECTIONS = {'dishes': ('2026-12-06', ['', 'ru', 'ar', 'it', 'el', 'es']), 'foods': ('2027-01-02', ['', 'ru', 'ar', 'it', 'el', 'es', 'de'])}
rows = []
for section, (day, langs) in SECTIONS.items():
    for lang in langs:
        for f in sorted((ROOT / lang / section).rglob('index.html')):
            if MARK in f.read_text(encoding='utf-8')[:4000]:
                rows.append(f'<url><loc>https://menutrition.app/{f.parent.relative_to(ROOT).as_posix()}/</loc><lastmod>{day}</lastmod></url>\n')
assert len(rows) <= 50000, 'a sitemap holds at most 50,000 URLs'
(ROOT / 'sitemap-removed.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                          + ''.join(rows) + '</urlset>\n', encoding='utf-8')
print(len(rows), 'urls in sitemap-removed.xml')
