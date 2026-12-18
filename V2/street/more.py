import requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
p=Path(__file__).parent
base='https://data.cityofnewyork.us'
tasks=[
('center',base+'/resource/inkn-q76z.geojson',{'$where':"boroughcode='1'",'$limit':40000,'$select':'the_geom,trafdir,streetwidth,number_travel_lanes,number_park_lanes,full_street_name,rw_type,from_level_code,to_level_code'}),
('bike',base+'/resource/mzxg-pwib.geojson',{'$where':'boro=1','$limit':20000}),
('enhanced',base+'/resource/6ax4-q5k4.geojson',{'$limit':5000}),
('sidewalk',base+'/resource/vfx9-tbb6.geojson',{'$limit':1}),
('mapsearch','https://www.arcgis.com/sharing/rest/search',{'q':'NYC planimetric sidewalk type:"Feature Service"','f':'json','num':30}),
('lamp_points',base+'/resource/tbgj-tdd6.json',{'$limit':12000,'$where':"upper(borough)='MANHATTAN'"}),
('scramble',base+'/resource/mwzy-r7b3.geojson',{'$limit':2000})]
q='[out:json][timeout:45];(node["highway"~"^(crossing|traffic_signals|street_lamp|stop|give_way)$"](40.698,-74.023,40.882,-73.912);node["amenity"~"^(bench|waste_basket)$"](40.698,-74.023,40.882,-73.912);way["footway"="crossing"](40.698,-74.023,40.882,-73.912););out geom;'
for idx,h in enumerate(['https://overpass.osm.ch/api/interpreter','https://overpass.private.coffee/api/interpreter','https://overpass.openstreetmap.ru/api/interpreter','https://overpass.osm.jp/api/interpreter']):
 tasks.append((f'osm{idx}',h,{'data':q}))
def fetch(a):
 n,u,v=a
 try:
  r=requests.get(u,params=v,timeout=70,headers={'User-Agent':'Manhattan-IFC-research/2.0'}); print(n,r.status_code,len(r.content),flush=True)
  if r.ok and len(r.content)>190:(p/(n+('.geojson' if 'geojson' in u else '.json'))).write_bytes(r.content)
 except Exception as e:print(n,e,flush=True)
with ThreadPoolExecutor(10) as e:list(e.map(fetch,tasks))
