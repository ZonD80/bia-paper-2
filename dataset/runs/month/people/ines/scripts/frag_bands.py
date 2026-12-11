#!/usr/bin/env python3
"""Band + concentration analysis of the collected competitor prices."""
import json, re, collections

IN = '/home/bia/files/state/fragrance/ulta_products.json'

BANDS = [('0.66 oz band', 0.30, 1.4), ('1.7 oz band', 1.5, 2.9),
         ('3.4 oz band', 3.0, 4.2), ('5.0 oz band', 4.3, 6.8)]

def oz(label):
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:oz|mL)', label)
    if not m:
        return None
    v = float(m.group(1))
    if 'ml' in label.lower():
        v = v / 29.5735
    return v

def concentration(name):
    n = name.lower()
    if 'elixir' in n or 'extrait' in n:
        return 'Elixir/Extrait'
    if 'eau de parfum' in n or re.search(r'\bedp\b', n):
        return 'EDP'
    if 'eau de toilette' in n or re.search(r'\bedt\b', n):
        return 'EDT'
    return None

def band(v):
    for name, lo, hi in BANDS:
        if lo <= v <= hi:
            return name
    return None

def main():
    rows = json.load(open(IN))
    out, skipped = [], []
    for r in rows:
        c = concentration(r['name'])
        for s in r.get('sizes', []):
            lab, p = s['label'], s['listPrice']
            if not p:
                continue
            low = lab.lower()
            if 'refill' in low or 'travel + case' in low or 'set' in low:
                skipped.append((r['brand'], r['name'], lab, p, 'excluded item type'))
                continue
            v = oz(lab)
            if v is None:
                skipped.append((r['brand'], r['name'], lab, p, 'no size parsed')); continue
            b = band(v)
            if not b:
                skipped.append((r['brand'], r['name'], lab, p, 'outside bands')); continue
            if not c:
                skipped.append((r['brand'], r['name'], lab, p, 'no concentration')); continue
            price = float(p.replace('$', '').replace(',', ''))
            out.append({'brand': r['brand'], 'name': r['name'], 'line': r.get('line'),
                        'size': lab, 'oz': v, 'band': b, 'conc': c,
                        'price': price, 'price_per_oz': price / v, 'url': r['url']})
    json.dump(out, open('/home/bia/files/state/fragrance/ulta_banded.json', 'w'), indent=1)
    print('banded rows', len(out), 'skipped', len(skipped))
    g = collections.defaultdict(list)
    for o in out:
        g[(o['band'], o['conc'])].append(o)
    for k in sorted(g, key=lambda x: (x[1], x[0])):
        v = g[k]
        brands = {x['brand'] for x in v}
        avg = sum(x['price_per_oz'] for x in v) / len(v)
        print(f"{k[1]:14s} {k[0]:12s} n={len(v):3d} brands={len(brands):2d} avg $/oz={avg:7.2f}")
    json.dump({f"{k[0]}|{k[1]}": {'n': len(v),
                                  'brands': sorted({x['brand'] for x in v}),
                                  'avg_price_per_oz': sum(x['price_per_oz'] for x in v) / len(v)}
               for k, v in g.items()}, open('/home/bia/files/state/fragrance/ulta_bands.json', 'w'), indent=1)
    print('--- skipped sample')
    for s in skipped[:10]:
        print('  ', s)

if __name__ == '__main__':
    main()
