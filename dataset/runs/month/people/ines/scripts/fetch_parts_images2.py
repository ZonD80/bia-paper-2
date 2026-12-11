import json, time, urllib.parse, urllib.request
UA='KestrelBay-bia/1.0 (contact: ines@kestrelbay.example)'
QUERIES=['warehouse spare parts shelves bins','boxes stacked on pallet warehouse','semi truck trailer at loading dock','auto parts counter dealership','car parts shelf store']
def api(p):
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    r=urllib.request.Request(u,headers={'User-Agent':UA})
    return json.load(urllib.request.urlopen(r,timeout=30))
def search(q,n=10):
    d=api({'action':'query','format':'json','generator':'search','gsrsearch':f'filetype:bitmap {q}',
      'gsrnamespace':'6','gsrlimit':n,'prop':'imageinfo','iiprop':'url|size|extmetadata|mime','iiurlwidth':'1600'})
    out=[]
    for p in (d.get('query',{}).get('pages',{}) or {}).values():
        ii=(p.get('imageinfo') or [{}])[0]; em=ii.get('extmetadata',{}) or {}
        out.append({'title':p.get('title'),'w':ii.get('width'),'h':ii.get('height'),'mime':ii.get('mime'),
          'thumb':ii.get('thumburl'),'descurl':ii.get('descriptionurl'),
          'licence':(em.get('LicenseShortName') or {}).get('value'),
          'artist':(em.get('Artist') or {}).get('value'),
          'credit':(em.get('Credit') or {}).get('value')})
    return out
res={}
for q in QUERIES:
    try: res[q]=search(q)
    except Exception as e: res[q]=[{'error':str(e)}]
    time.sleep(3)
print(json.dumps(res,indent=1,ensure_ascii=False))
