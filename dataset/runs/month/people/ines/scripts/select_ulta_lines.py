#!/usr/bin/env python3
"""Pick the competitor product lines to price from the Ulta listing.

A line = one brand + fragrance line (all its concentrations/sizes).
Rules from the brief: only EDP/EDT/Elixir/Extrait; exclude gift sets, refills,
limited editions, multi-packs, minis, discovery sets, duos.
"""
import json, re

IN = '/home/bia/files/state/fragrance/ulta_listing.json'
OUT = '/home/bia/files/state/fragrance/lines.json'

# well-known designer/house men's lines sold in the same channels
LINES = [
    'sauvage', 'bleu de chanel', 'allure homme', 'myslf', ' y eau', 'y eau de', 'y elixir',
    'la nuit de l homme', "l'homme", 'eros', 'dylan blue', 'pour homme', 'man eau fraiche',
    'eau fraiche extreme', 'le male', 'le beau', '1 million', 'invictus', 'phantom', 'million gold',
    'acqua di gio', 'armani code', 'code eau', 'stronger with you', 'i will',
    'bad boy', 'good girl', 'spicebomb', 'guilty', 'polo', "ralph's club",
    'light blue', 'the one for men', 'k by dolce', 'boss bottled', 'hugo man', 'bottled beyond',
    'explorer', 'legend', 'gentleman', 'hero', 'luna rossa', 'wanted', 'chrome',
    'eternity', 'obsession', 'ck everyone', 'man intense', 'man extreme', 'man aqua',
    'coach for men', 'for men eau de', 'man blue', 'brit for men', 'touch for men', 'pi eau de',
    'fahrenheit', 'dior homme', 'homme intense', 'homme sport', 'hommecologne', 'dior homme cologne',
    'paradigme', 'vendetta', 'most wanted', 'the one', 'infusion',
]
DROP = ['gift set', 'gift case', 'giftset', 'refill', 'limited edition', 'limited-edition',
        'holiday', 'duo set', 'set', 'discovery', 'sampler', 'bundle', 'mini', 'trio',
        'coffret', 'travel spray refill', 'shower gel', 'after shave', 'deodorant', 'body']
KEEP_CONC = re.compile(r'\b(eau de parfum|eau de toilette|elixir|extrait|parfum intense)\b')

def line_key(name):
    n = name.lower().replace('&', 'and')
    for k in LINES:
        if k in n:
            return k
    return None

def main():
    rows = json.load(open(IN))
    kept, dropped = [], []
    for r in rows:
        n = r['name'].lower()
        if any(x in n for x in DROP) or not KEEP_CONC.search(n):
            dropped.append(r['name']); continue
        k = line_key(r['name'])
        if not k:
            dropped.append(r['name']); continue
        r['line'] = k
        kept.append(r)
    json.dump(kept, open(OUT, 'w'), indent=1)
    print('kept', len(kept), 'dropped', len(dropped))
    from collections import Counter
    c = Counter(r['line'] for r in kept)
    print('lines', len(c))
    for k, v in sorted(c.items()):
        print('  ', k, v)

if __name__ == '__main__':
    main()
