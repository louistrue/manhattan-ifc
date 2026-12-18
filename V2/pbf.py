import requests
urls=['https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf','https://download.geofabrik.de/north-america/us/new-york-latest.osm.pbf']
for u in urls:
 try:
  r=requests.head(u,allow_redirects=True,timeout=10);print(u,r.status_code,r.headers.get('Content-Length'))
 except Exception as e:print(e)
