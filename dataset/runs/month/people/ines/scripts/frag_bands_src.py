#!/usr/bin/env python3
"""Band a retailer's per-size fragrance prices: oz normalisation, concentration, size bands.

Usage: frag_bands_src.py <in.json> <out_prefix>
Input records: [{brand, name, skus:[{size, price}]}] (Sephora/Ulta shapes differ; see load()).
"""
import json, re, sys, collections

BANDS = [('0.66 oz', 0.30, 1.40), ('1.7 oz', 1.50, 2.90), ('3.4 oz', 3.00, 4.20), ('5.0 oz', 4.30, 6.80)]

EXCL_ITEM = re.compile(r'(refill|travel|mini|discovery|sampler|coffret|gift|\bset\b|duo|trio|\b\d+\s*x\b|body mist|deodorant|shower|hair|beard|aftershave|candle|soap|bundle|rollerball|roller pearl|solid|case)', re.I)

CONC_PATTERNS = [
    ('Elixir', re.compile(r'\b(elixir|extrait)\b', re.I)),
    ('Parfum', re.compile(r'\bparfum\b(?!\s+(de|with))', re.I)),
    ('EDP', re.compile(r'\beau de parfum\b', re.I)),
    ('EDT', re.compile(r'\beau de toilette\b', re.I)),
    ('Cologne', re.compile(r'\bcologne\b', re.I)),
]

def concentration(name):
    for label, rx in CONC_PATTERNS:
        if rx.search(name):
            return label
    return None

def to_oz(label):
    if not label:
        return None
    s = label.lower().replace('\u00a0', ' ')
    m = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(oz|ml|mL)\b', s)
    if not m:
        return None
    v = float(m.group(1))
    unit = m.group(2).lower()
    if unit == 'ml':
        return round(v / 29.5735, 2)
    return round(v, 2)

def to_usd(price):
    if not price:
        return None
    m = re.search(r'\$\s*([0-9]+(?:\.[0-9]{2})?)', str(price))
    return float(m.group(1)) if m else None

def band_for(oz):
    for name, lo, hi in BANDS:
        if lo <= oz <= hi:
            return name
    return None

def load(path):
    d = json.load(open(path))
    if isinstance(d, dict) and 'products' in d:
        recs = d['products']
    else:
        recs = d
    out = []
    for r in recs:
        if 'brand' not in r or 'name' not in r:
            continue
        skus = r.get('skus') or r.get('sizes') or []
        out.append((r['brand'], r['name'], skus))
    return out

def main():
    src, prefix = sys.argv[1], sys.argv[2]
    rows, skipped = [], []
    for brand, name, skus in load(src):
        conc = concentration(name)
        for s in skus:
            label = s.get('size') or s.get('label') or s.get('name')
            price = s.get('price') or s.get('listPrice')
            if not label or not price:
                continue
            if EXCL_ITEM.search(str(label)):
                skipped.append((brand, name, label, price, 'excluded item type'))
                continue
            oz = to_oz(label)
            if oz is None:
                skipped.append((brand, name, label, price, 'unparsed size'))
                continue
            band = band_for(oz)
            if band is None:
                skipped.append((brand, name, label, price, 'outside size bands'))
                continue
            if conc is None:
                skipped.append((brand, name, label, price, 'no concentration'))
                continue
            usd = to_usd(price)
            if usd is None:
                skipped.append((brand, name, label, price, 'unparsed price'))
                continue
            rows.append({'brand': brand, 'name': name, 'conc': conc, 'size_label': label,
                         'oz': oz, 'band': band, 'price': usd, 'price_per_oz': round(usd / oz, 2)})
    json.dump(rows, open(prefix + '_banded.json', 'w'), indent=1)
    agg = {}
    for r in rows:
        k = (r['conc'], r['band'])
        a = agg.setdefault(k, {'n': 0, 'sum': 0.0, 'brands': set(), 'rows': []})
        a['n'] += 1; a['sum'] += r['price_per_oz']; a['brands'].add(r['brand']); a['rows'].append(r)
    bands = {}
    for (conc, band), a in sorted(agg.items()):
        bands[f'{conc}|{band}'] = {'conc': conc, 'band': band, 'n': a['n'], 'brands': len(a['brands']),
                                   'avg_price_per_oz': round(a['sum'] / a['n'], 2),
                                   'median_price_per_oz': round(sorted(x['price_per_oz'] for x in a['rows'])[a['n'] // 2], 2)}
    json.dump(bands, open(prefix + '_bands.json', 'w'), indent=1)
    print('banded rows', len(rows), 'skipped', len(skipped))
    for k, v in bands.items():
        print(f"{v['conc']:<14} {v['band']:<8} n={v['n']:>3} brands={v['brands']:>2} avg $/oz={v['avg_price_per_oz']:>7.2f} median={v['median_price_per_oz']:>7.2f}")
    print('--- skipped sample')
    for s in skipped[:10]:
        print('  ', s)

if __name__ == '__main__':
    main()
