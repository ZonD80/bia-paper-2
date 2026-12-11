#!/usr/bin/env python3
"""Build the Ulta men's-fragrance candidate list from cached listing pages.

Input : /tmp/ulta_list/p*.html
Output: files/state/fragrance/ulta_listing.json  [{brand,name,listPrice,url}]
        plus a filtered candidates list (concentration + exclusions)
"""
import glob, html, json, re, sys, os

OUT = '/home/bia/files/state/fragrance'
os.makedirs(OUT, exist_ok=True)

def unescape(s):
    return html.unescape(s.replace('\\u002F', '/').replace('\\u2019', '\u2019'))

def parse_listing(path):
    h = open(path, encoding='utf-8', errors='replace').read()
    items = []
    # product cards: brandName / productName / listPrice appear in the embedded JSON
    for m in re.finditer(r'"brandName":"([^"]+)","productName":"([^"]+)","priceLabel":"[^"]*","rating"', h):
        items.append((unescape(m.group(1)), unescape(m.group(2))))
    urls = []
    for m in re.findall(r'https:\\u002F\\u002Fwww\.ulta\.com\\u002Fp\\u002F[^"\\]+', h):
        u = m.replace('\\u002F', '/')
        if u not in urls:
            urls.append(u)
    # price ranges
    prices = re.findall(r'"listPrice":"(\$[0-9.,]+(?: - \$[0-9.,]+)?)"', h)
    return items, urls, prices

def main():
    rows = []
    seen = set()
    for path in sorted(glob.glob('/tmp/ulta_list/p*.html')):
        items, urls, prices = parse_listing(path)
        # pair by order: items and urls both come from the product cards, same sequence
        for i, (brand, name) in enumerate(items):
            url = urls[i] if i < len(urls) else ''
            key = (brand, name)
            if key in seen:
                continue
            seen.add(key)
            rows.append({'brand': brand, 'name': name, 'url': url})
        print(os.path.basename(path), 'items', len(items), 'urls', len(urls), 'total', len(rows), flush=True)
    json.dump(rows, open(f'{OUT}/ulta_listing.json', 'w'), indent=1)
    print('wrote', len(rows), 'listing rows')

if __name__ == '__main__':
    main()
