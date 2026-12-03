"""Food pages to keep out of the search index: branded products and restaurant / fast-food items.

These are thin, near-duplicate pages with brand names in the title; they stay on the site
(people can open them, links still work) but get <meta name="robots" content="noindex,follow">
and are left out of sitemap-foods-<lang>.xml. Used by build_foods.py; run directly for a report:
    python3 tools/foods/weak_foods.py
"""
import json, re
from pathlib import Path

BRANDS = r"""Quaker McDonald's Malt-O-Meal Mars V8 Chobani Archway Vitasoy Kraft Nestlé Nestle Wendy's KFC Hormel
Hershey's T.G.I. Oscar Breyers Pepperidge Carrabba's Snickers Bolthouse Nabisco Reese's Klondike Campbell's Papa
Twizzlers M&M's M&M Subway Dannon Unilever Frito-Lay Kashi Ralston Pillsbury Abbott Kellogg's Applebee's Pop'ables
Tony's Heinz Thomas' Gamesa Bimbo Schiff Smucker's Tootsie Odwalla Zespri Heath Banquet Hungry-Man Benecol Mezzetta
Powerade Barbara's Slim-Fast Moderna Ensure Goldfish Butterfinger Twix Skittles Milky Kit\ Kat Cheerios Weight\ Watchers
Popeyes Domino's Denny's Arby's Sonic Chick-fil-A Starbucks Dunkin Healthy\ Choice Lean\ Cuisine Smart\ Ones
Cracker\ Barrel On\ The\ Border Olive\ Garden Burger\ King Pizza\ Hut Taco\ Bell Little\ Caesars Red\ Lobster
Ocean\ Spray Post Silk Naked Betty\ Crocker Uncle\ Ben's Minute\ Maid Muscle\ Milk Sun-Maid Martha\ White Jimmy\ Dean
Health\ Valley Nature's\ Valley Granny\ Goose Van's Mr\. York Special\ K Mrs\.""".split()
BRANDS = [b.replace('\\ ', ' ') for b in ' '.join(BRANDS).replace('\\ ', '\x00').split()]
BRANDS = [b.replace('\x00', ' ') for b in BRANDS]
BRAND_RE = re.compile(r"(?<![\w'])(" + '|'.join(re.escape(b) for b in sorted(BRANDS, key=len, reverse=True)) + r")(?![\w'])")
FAST_RE = re.compile(r'\b(restaurant|fast[- ]food|fast foods|kids\' menu|from kids)\b', re.I)


def reason(food):
    n = food['names']['en']
    if FAST_RE.search(n):
        return 'restaurant'
    m = BRAND_RE.search(n)
    if m and not (m.group(1) == 'Post' and not n.startswith('Post ')) and not (m.group(1) in ('Silk', 'Naked', 'Sun-Maid', 'York', 'Mars') and not n.startswith(m.group(1))):
        return 'brand'
    if food.get('category') == 'meals-fast-food' and re.search(r"[A-Z][\w'’]+'s\b", n):
        return 'brand'
    return ''


def weak_keys(data):
    return {f['key'] for f in data if reason(f)}


if __name__ == '__main__':
    import collections
    data = json.load(open(Path(__file__).parent / 'foods_data.json', encoding='utf-8'))
    r = collections.Counter(reason(f) or 'keep' for f in data)
    print(r, 'pages per language out of index:', r['brand'] + r['restaurant'])
    for f in data:
        if reason(f):
            print(reason(f), '|', f['names']['en'])
