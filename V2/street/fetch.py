from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
root=Path(__file__).parent
base='https://data.cityofnewyork.us'
ids=dict(sidewalk='vfx9-tbb6',center='inkn-q76z',enhanced='bssx-36gg',raised='uh2s-ftgh',signal='xc4v-ntf4',shelter='t4f2-8md7',bench='kuxa-tauh',bike='mzxg-pwib',aps='umfn-twbz',poles='tbgj-tdd6',scramble='8kuj-2n3u')
def task(pair):
 n,i=pair
 try:
  meta=requests.get(f'{base}/api/views/{i}.json',timeout=12).json()
  cols={c['fieldName']:c['dataTypeName'] for c in meta['columns']}
  print(n,cols,flush=True)
  geo=next((k for k,v in cols.items() if v in ['point','multipoint','multilinestring','linestring','multipolygon','polygon']),None)
  params={'$limit':90000}
  if geo:params['$where']=f'intersects({geo}, "POLYGON ((-74.023 40.695,-73.995 40.695,-73.916 40.862,-73.939 40.882,-74.023 40.745,-74.023 40.695))")'
  r=requests.get(f'{base}/resource/{i}.'+('geojson' if geo else 'json'),params=params,timeout=70)
  print(n,r.status_code,len(r.content),r.text[:180] if not r.ok else '',flush=True)
  if r.ok:(root/(n+('.geojson' if geo else '.json'))).write_bytes(r.content)
 except Exception as e: print(n,e,flush=True)
def osm(host):
 q='''[out:json][timeout:70];(
way["highway"~"^(primary|secondary|tertiary|residential|unclassified|living_street|pedestrian|footway)$"](40.696,-74.023,40.882,-73.902);
node["highway"~"^(crossing|traffic_signals|street_lamp|stop|give_way)$"](40.696,-74.023,40.882,-73.902);
node["amenity"~"^(bench|bicycle_rental|waste_basket)$"](40.696,-74.023,40.882,-73.902);
node["traffic_sign"](40.696,-74.023,40.882,-73.902);
);out geom;'''
 try:
  r=requests.get(host,params={'data':q},timeout=85); print(host,r.status_code,len(r.content),flush=True)
  if r.ok:(root/('osm-'+host.split('/')[2]+'.json')).write_bytes(r.content)
 except Exception as e: print(e,flush=True)
def docks():
 for name in ('station_information',):
  r=requests.get(f'https://gbfs.citibikenyc.com/gbfs/en/{name}.json',timeout=25); print(name,r.status_code,len(r.content),flush=True)
  if r.ok:(root/'docks.json').write_bytes(r.content)
with ThreadPoolExecutor(8) as e:
 futures=[e.submit(osm,h) for h in ['https://overpass.kumi.systems/api/interpreter','https://overpass-api.de/api/interpreter']]
 futures.append(e.submit(docks))
 futures.extend(e.submit(task,p) for p in ids.items())
 for f in futures:
  try:f.result()
  except Exception as ex:print(ex,flush=True)
