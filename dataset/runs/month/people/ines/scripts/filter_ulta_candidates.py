#!/usr/bin/env python3
"""Filter the Ulta listing to the brief's competitive set (concentration + exclusions)."""
import json, re, sys

IN = '/home/bia/files/state/fragrance/ulta_listing.json'
OUT = '/home/bia/files/state/fragrance/ulta_candidates.json'

EXCLUDE = ['gift set', 'giftset', 'refill', 'limited edition', 'limited-edition',
           'multi-pack', 'multipack', 'duo set', 'set', 'travel spray refill', 'coffret',
           'discovery', 'sampler', 'bundle', 'mini cologne duo']

def concentration(name):
    n = name.lower()
    if 'eau de parfum' in n or re.search(r'\bedp\b', n):
        return 'EDP'
    if 'eau de toilette' in n or re.search(r'\bedt\b', n):
        return 'EDT'
    if 'elixir' in n or 'extrait' in n:
        return 'Elixir'
    if 'parfum' in n or 'cologne' in n:
        return 'Parfum/other'
    return ''

def main():
    rows = json.load(open(IN))
    keep, drop = [], []
    for r in rows:
        n = r['name'].lower()
        if any(x in n for x in EXCLUDE):
            drop.append(r['name']); continue
        c = concentration(r['name'])
        if c not in ('EDP', 'EDT', 'Elixir'):
            drop.append(r['name']); continue
        r['concentration'] = c
        keep.append(r)
    json.dump(keep, open(OUT, 'w'), indent=1)
    print('kept', len(keep), 'dropped', len(drop))
    from collections import Counter
    print(Counter(r['concentration'] for r in keep))
    print('--- sample dropped:')
    for d in drop[:15]:
        print(' ', d)

if __name__ == '__main__':
    main()
