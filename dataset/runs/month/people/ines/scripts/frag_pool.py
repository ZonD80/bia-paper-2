#!/usr/bin/env python3
"""Pool the Ulta and Sephora men's-fragrance collections into size-band x concentration benchmarks.

One classifier, one exclusion list, both sources; concentration is read in the order
Elixir/Extrait > EDT > EDP, and anything else (bare "parfum", cologne, etc.) is dropped
because the brief allows only EDP / EDT / Elixir.
Writes files/state/fragrance/pool_banded.json and pool_bands.json.
"""
import json, re, collections, statistics

BANDS = [('0.66 oz', 0.30, 1.40), ('1.7 oz', 1.50, 2.90), ('3.4 oz', 3.00, 4.20), ('5.0 oz', 4.30, 6.80)]

EXCL_NAME = re.compile(r'(gift|coffret|discovery|sampler|\bset\b|gift set|duo|trio|multi-pack|multipack|bundle|refill|limited edition|limited-edition|body mist|body spray|deodorant|after shave|aftershave|shower|hair|beard|candle|soap|solid|\bmini\b)', re.I)
EXCL_SIZE = re.compile(r'(refill|duo|trio|discovery|mini|gift|coffret|travel spray refill|twist and spray|\d+\s*x\s*\d+|,|\bw/\b|with case)', re.I)

ELIXIR = re.compile(r'\b(elixir|extrait)\b', re.I)
EDT = re.compile(r'eau de toilette|\bedt\b', re.I)
EDP = re.compile(r'eau de parfum|\bedp\b', re.I)

def concentration(name):
    if ELIXIR.search(name): return 'Elixir'
    if EDT.search(name): return 'EDT'
    if EDP.search(name): return 'EDP'
    return None

def to_oz(label):
    if not label: return None
    s = label.lower().replace('\u00a0', ' ')
    m = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(oz|ml)\b', s)
    if not m: return None
    v = float(m.group(1))
    return round(v, 2) if m.group(2) == 'oz' else round(v / 29.5735, 2)

def to_usd(p):
    if not p: return None
    m = re.search(r'([0-9]+(?:\.[0-9]{2})?)', str(p))
    return float(m.group(1)) if m else None

def band_for(oz):
    for name, lo, hi in BANDS:
        if lo <= oz <= hi: return name
    return None

def rows_from(path, kind):
    d = json.load(open(path))
    if kind == 'sephora':
        d = d['products']
    out, skipped = [], []
    for r in d:
        name, brand = r.get('name') or '', r.get('brand') or ''
        skus = r.get('skus') if kind == 'sephora' else r.get('sizes')
        conc = concentration(name)
        if EXCL_NAME.search(name):
            skipped.append((brand, name, '-', 'excluded item type')); continue
        if conc is None:
            skipped.append((brand, name, '-', 'concentration outside EDP/EDT/Elixir')); continue
        for s in (skus or []):
            label = s.get('size') if kind == 'sephora' else s.get('label')
            price = s.get('price') if kind == 'sephora' else s.get('listPrice')
            if not label or not price:
                skipped.append((brand, name, str(label), 'no price')); continue
            if EXCL_SIZE.search(str(label)):
                skipped.append((brand, name, label, 'excluded size type')); continue
            oz = to_oz(str(label))
            if oz is None:
                skipped.append((brand, name, label, 'unparsed size')); continue
            band = band_for(oz)
            if band is None:
                skipped.append((brand, name, label, 'outside size bands')); continue
            usd = to_usd(price)
            if usd is None:
                skipped.append((brand, name, label, 'unparsed price')); continue
            out.append({'source': kind, 'brand': brand, 'name': name, 'conc': conc, 'size_label': str(label),
                        'oz': oz, 'band': band, 'price': usd, 'price_per_oz': round(usd / oz, 2),
                        'url': r.get('url')})
    return out, skipped

def agg(rows):
    a = collections.defaultdict(list)
    for r in rows:
        a[(r['conc'], r['band'])].append(r)
    out = {}
    for (conc, band), rs in a.items():
        pp = sorted(x['price_per_oz'] for x in rs)
        out[f'{conc}|{band}'] = {
            'conc': conc, 'band': band, 'n': len(rs),
            'brands': len({x['brand'] for x in rs}),
            'avg_price_per_oz': round(statistics.mean(pp), 2),
            'median_price_per_oz': round(statistics.median(pp), 2),
            'min': round(pp[0], 2), 'max': round(pp[-1], 2),
            'brand_list': sorted({x['brand'] for x in rs}),
        }
    return out

def main():
    u, us = rows_from('/home/bia/files/state/fragrance/ulta_products.json', 'ulta')
    s, ss = rows_from('/home/bia/files/state/fragrance/sephora_products.json', 'sephora')
    rows = u + s
    json.dump(rows, open('/home/bia/files/state/fragrance/pool_banded.json', 'w'), indent=1)
    bands = agg(rows)
    json.dump(bands, open('/home/bia/files/state/fragrance/pool_bands.json', 'w'), indent=1)
    print('ulta rows', len(u), 'sephora rows', len(s), 'pooled', len(rows))
    print(f"{'conc':<8}{'band':<9}{'n':>4}{'brands':>7}{'mean':>9}{'median':>9}{'min':>8}{'max':>8}")
    for k in sorted(bands, key=lambda k: (k.split('|')[0], k.split('|')[1])):
        v = bands[k]
        print(f"{v['conc']:<8}{v['band']:<9}{v['n']:>4}{v['brands']:>7}{v['avg_price_per_oz']:>9.2f}{v['median_price_per_oz']:>9.2f}{v['min']:>8.2f}{v['max']:>8.2f}")
    print('--- skipped (ulta)', len(us), 'reason counts', collections.Counter(x[3] for x in us))
    print('--- skipped (sephora)', len(ss), 'reason counts', collections.Counter(x[3] for x in ss))

if __name__ == '__main__':
    main()
