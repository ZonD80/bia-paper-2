import json, os, time, urllib.parse, urllib.request
UA='KestrelBay-bia/1.0 (contact: ines@kestrelbay.example)'
OUT='files/state/partscheckin/images'
TITLES=[
 'File:Truck trailer loading dock - Flickr - Joost J. Bakker IJmuiden.jpg',
 'File:EFTA00002251 - White door with a window and handle stands in a warehouse next to stacked cardboard boxes on a pallet.jpg',
 'File:Damaged fragile parcel delivered to doorstep.jpg',
]
def api(p):
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    r=urllib.request.Request(u,headers={'User-Agent':UA})
    return json.load(urllib.request.urlopen(r,timeout=40))
os.makedirs(OUT,exist_ok=True)
recs={}
for t in TITLES:
    d=api({'action':'query','format':'json','titles':t,'prop':'imageinfo',
           'iiprop':'url|size|extmetadata|mime','iiurlwidth':'1600'})
    for p in d['query']['pages'].values():
        ii=(p.get('imageinfo') or [{}])[0]; em=ii.get('extmetadata',{}) or {}
        thumb=ii.get('thumburl'); fn=t.split(':',1)[1]
        ext=os.path.splitext(fn)[1].lower()
        slug=''.join(c if c.isalnum() else '-' for c in os.path.splitext(fn)[0])[:60].strip('-')+ext
        path=os.path.join(OUT,slug)
        req=urllib.request.Request(thumb,headers={'User-Agent':UA})
        with urllib.request.urlopen(req,timeout=90) as r, open(path,'wb') as f:
            f.write(r.read())
        recs[slug]={'title':p.get('title'),'file':path,'bytes':os.path.getsize(path),
          'licence':(em.get('LicenseShortName') or {}).get('value'),
          'licence_url':(em.get('LicenseUrl') or {}).get('value'),
          'artist':(em.get('Artist') or {}).get('value'),
          'credit':(em.get('Credit') or {}).get('value'),
          'source':ii.get('descriptionurl'),
          'width':ii.get('width'),'height':ii.get('height')}
        print(slug, recs[slug]['bytes'], recs[slug]['licence'])
    time.sleep(3)
json.dump(recs,open('files/state/partscheckin/credits.json','w'),indent=1,ensure_ascii=False)
