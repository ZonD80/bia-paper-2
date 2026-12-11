#!/usr/bin/env python3
"""Fetch Ulta men's fragrance product pages and extract per-size list prices.

Writes files/state/fragrance/ulta_products.json : list of dicts
  {brand, name, url, variants:[{label, price}]}
Usage: fetch_ulta_prices.py urls.json out.json [max]
"""
import json, re, subprocess, sys, html as htmlmod

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/131.0.0.0 Safari/537.36')

def fetch(url):
    p = subprocess.run(['curl','-sL','--max-time','40','-A',UA,'-H','Accept-Language: en-US,en;q=0.9',url],
                       capture_output=True, text=True, errors='replace')
    return p.stdout or ''

def parse(page):
    brand = re.search(r'"brandName":"([^"]+)"', page)
    name = re.search(r'"productName":"([^"]+)"', page)
    out = []
    seen = set()
    for m in re.finditer(r'\{"productId":"[^"]+","skuId":"\d+","name":"([^"]+)","shadeDescription":[^}]*?"listPrice":("[^"]*"|null)', page):
        label = htmlmod.unescape(m.group(1))
        lp = m.group(2)
        if lp and lp != 'null':
            lp = lp.strip('"')
        if label not in seen:
            seen.add(label)
            out.append({'label': label, 'listPrice': lp})
    # richer variant block
    out2 = []
    seen2 = set()
    for m in re.finditer(r'"variantLabel":"([^"]+)","productId":"[^"]*","productListPrice":"([^"]+)"', page):
        label, price = m.group(1), m.group(2)
        if label not in seen2:
            seen2.add(label)
            out2.append({'label': label, 'listPrice': price})
    return {
        'brand': htmlmod.unescape(brand.group(1)) if brand else '',
        'name': htmlmod.unescape(name.group(1)) if name else '',
        'variants': out2 or out,
    }

def main():
    urls = json.load(open(sys.argv[1]))
    maxn = int(sys.argv[3]) if len(sys.argv) > 3 else len(urls)
    res = []
    for i, u in enumerate(urls[:maxn]):
        page = fetch(u)
        d = parse(page)
        d['url'] = u
        res.append(d)
        print(i+1, d['brand'], '|', d['name'][:50], '|', len(d['variants']), 'variants', flush=True)
    json.dump(res, open(sys.argv[2],'w'), indent=1)
    print('wrote', sys.argv[2], len(res))

if __name__ == '__main__':
    main()
