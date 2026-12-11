#!/usr/bin/env python3
"""Find and download openly licensed images from Wikimedia Commons for the
District Parts Manager check-in procedure. Records licence + author per file."""
import json, os, sys, time, urllib.parse, urllib.request

UA = 'KestrelBay-bia/1.0 (contact: ines@kestrelbay.example)'
OUT = 'files/state/partscheckin/images'
QUERIES = [
    'semi trailer loading dock warehouse',
    'cardboard boxes pallet warehouse shipping label',
    'damaged cardboard box parcel',
    'delivery van boxes unloading',
    'clipboard paperwork inspection',
]

def api(params):
    url = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def search(q, n=8):
    d = api({'action':'query','format':'json','generator':'search','gsrsearch':f'filetype:bitmap {q}',
             'gsrnamespace':'6','gsrlimit':n,'prop':'imageinfo','iiprop':'url|size|extmetadata|mime',
             'iiurlwidth':'1600'})
    out = []
    for p in (d.get('query',{}).get('pages',{}) or {}).values():
        ii = (p.get('imageinfo') or [{}])[0]
        em = ii.get('extmetadata',{}) or {}
        out.append({
            'title': p.get('title'),
            'w': ii.get('width'), 'h': ii.get('height'),
            'mime': ii.get('mime'),
            'thumb': ii.get('thumburl'),
            'descurl': ii.get('descriptionurl'),
            'licence': (em.get('LicenseShortName') or {}).get('value'),
            'artist': (em.get('Artist') or {}).get('value'),
        })
    return out

res = {}
for q in QUERIES:
    try:
        res[q] = search(q)
    except Exception as e:
        res[q] = [{'error': str(e)}]
    time.sleep(2)
print(json.dumps(res, indent=1, ensure_ascii=False))
