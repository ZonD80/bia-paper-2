#!/usr/bin/env python3
"""Parse cached Ulta men's-fragrance listing pages into product cards (name + url)."""
import glob, html, json, os, re

OUT = '/home/bia/files/state/fragrance'
os.makedirs(OUT, exist_ok=True)
CARD = re.compile(r'"brandName":"(?P<brand>[^"]+)","productName":"(?P<name>[^"]+)"')

def main():
    rows, seen = [], set()
    for path in sorted(glob.glob('/tmp/ulta_list/p*.html')):
        h = open(path, encoding='utf-8', errors='replace').read()
        urls = []
        for m in re.findall(r'https:\\u002F\\u002Fwww\.ulta\.com\\u002Fp\\u002F[^"\\]+', h):
            u = m.replace('\\u002F', '/')
            if u not in urls:
                urls.append(u)
        cards = list(CARD.finditer(h))
        for i, m in enumerate(cards):
            name = html.unescape(m.group('name'))
            key = (m.group('brand'), name)
            if key in seen:
                continue
            seen.add(key)
            rows.append({'brand': m.group('brand'), 'name': name,
                         'url': urls[i] if i < len(urls) else ''})
        print(os.path.basename(path), 'cards', len(cards), 'urls', len(urls), 'total', len(rows))
    json.dump(rows, open(f'{OUT}/ulta_listing.json', 'w'), indent=1)
    print('wrote', len(rows), 'with url', sum(1 for r in rows if r['url']))

if __name__ == '__main__':
    main()
