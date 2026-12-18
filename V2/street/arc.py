from concurrent.futures import ThreadPoolExecutor
import requests
from pathlib import Path
out=Path(__file__).parent
datasets={'side':'https://services6.arcgis.com/yG5s3afENB5iO9fj/arcgis/rest/services/Sidewalk_2022/FeatureServer/22','cross':'https://services3.arcgis.com/ImYoiBnIj5kSaAsi/arcgis/rest/services/Crosswalk_NYC/FeatureServer/0'}
def ids(item):
 name,url=item
 p=dict(f='json',where='1=1',geometry='-74.022,40.699,-73.908,40.880',geometryType='esriGeometryEnvelope',inSR=4326,returnIdsOnly='true')
 raw=requests.get(url+'/query',params=p,timeout=20).json()
 a=sorted(raw.get('objectIds') or [])
 print(name,len(a),str(raw.get('error')),flush=True)
 return [(name,url,a[i:i+75],i) for i in range(0,len(a),75)]
def batch(x):
 name,url,a,i=x
 if name=='cross' and (out/'cross-00000.geojson').exists():return
 p=dict(f='geojson',objectIds=','.join(map(str,a)),outSR=4326,outFields='OBJECTID',geometryPrecision=7)
 for _ in range(2):
  try:
   r=requests.get(url+'/query',params=p,timeout=15)
   if r.ok and len(r.json().get('features',[]))==len(a):
    (out/f"{name}{'-retry' if name=='side' else ''}-{i:05}.geojson").write_bytes(r.content)
    return
  except Exception as e: print(name,i,e,flush=True)
 print('missing',name,i,flush=True)
with ThreadPoolExecutor(8) as e:
 tasks=[t for group in e.map(ids,datasets.items()) for t in group]
 list(e.map(batch,tasks))
