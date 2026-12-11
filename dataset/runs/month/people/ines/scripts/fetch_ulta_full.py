#!/usr/bin/env python3
"""Collect per-size list prices for every selected Ulta men's fragrance product.

For each product URL: fetch the page, read the sizes array (skuId + label),
then fetch each sku (?sku=<id>) to read its list price.
Writes files/state/fragrance/ulta_products.json
"""
import json, re, subprocess, sys, html, os
from concurrent.futures import ThreadPoolExecutor

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/131.0.0.0 Safari/537.36')
import os
IN = os.environ.get('FRAG_IN', '/home/bia/files/state/fragrance/lines.json')
OUT = '/home/bia/files/state/fragrance/ulta_products.json'

def fetch(url):
    p = subprocess.run(['curl', '-sL', '--max-time', '45', '-A', UA,
                        '-H', 'Accept-Language: en-US,en;q=0.9', url],
                       capture_output=True, text=True, errors='replace')
    return p.stdout or ''

SIZES = re.compile(r'\{"productId":"([^"]*)","skuId":"(\d+)","name":"([^"]*)"')
PRICE = re.compile(r'"variantLabel":"([^"]+)","productId":"[^"]*","productListPrice":"([^"]+)"')
BRAND = re.compile(r'"brandName":"([^"]+)"')
NAME  = re.compile(r'"productName":"([^"]+)"')

def parse_sizes(page):
    out, seen = [], set()
    for m in SIZES.finditer(page):
        sku, label = m.group(2), html.unescape(m.group(3))
        if sku in seen:
            continue
        seen.add(sku)
        out.append({'skuId': sku, 'label': label})
    return out

def sku_price(url, sku):
    base = re.sub(r'([?&])sku=\d+', r'\1', url).rstrip('?&')
    sep = '&' if '?' in base else '?'
    page = fetch(f'{base}{sep}sku={sku}')
    m = PRICE.search(page)
    return (m.group(2) if m else None), bool(page)

def one(rec):
    url = rec['url']
    page = fetch(url)
    if not page:
        return {**rec, 'error': 'empty page'}
    sizes = parse_sizes(page)
    first = PRICE.search(page)
    got = {}
    if first:
        got[first.group(1)] = first.group(2)
    brand = BRAND.search(page)
    name = NAME.search(page)
    prices = []
    for s in sizes:
        lab = s['label']
        if lab in got:
            p = got[lab]
        else:
            p, ok = sku_price(url, s['skuId'])
            got[lab] = p
        prices.append({'label': lab, 'skuId': s['skuId'], 'listPrice': p})
    return {'brand': html.unescape(brand.group(1)) if brand else rec['brand'],
            'name': html.unescape(name.group(1)) if name else rec['name'],
            'url': url, 'line': rec.get('line'), 'sizes': prices}

def main():
    recs = json.load(open(IN))
    done = {}
    if os.path.exists(OUT):
        for r in json.load(open(OUT)):
            done[r['url']] = r
    todo = [r for r in recs if r['url'] not in done]
    print('todo', len(todo), 'cached', len(done), flush=True)
    res = list(done.values())
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, r in enumerate(ex.map(one, todo), 1):
            res.append(r)
            if i % 10 == 0:
                json.dump(res, open(OUT, 'w'), indent=1)
                print('done', i, '/', len(todo), r['brand'], r['name'][:40],
                      [s['listPrice'] for s in r.get('sizes', [])], flush=True)
    json.dump(res, open(OUT, 'w'), indent=1)
    print('wrote', OUT, len(res), flush=True)

if __name__ == '__main__':
    main()
