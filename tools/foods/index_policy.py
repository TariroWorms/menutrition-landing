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
