import requests,os
q='''[out:json][timeout:60];(
way["indoor"](40.698,-74.023,40.879,-73.905);
way["room"](40.698,-74.023,40.879,-73.905);
way["level"]["shop"](40.698,-74.023,40.879,-73.905);
way["level"]["highway"~"^(steps|corridor|footway)$"](40.698,-74.023,40.879,-73.905);
node["door"]["level"](40.698,-74.023,40.879,-73.905);
);out geom;'''
for host in ['overpass-api.de','overpass.kumi.systems','overpass.private.coffee']:
 try:
  r=requests.get('https://'+host+'/api/interpreter',params={'data':q},timeout=70)
  print(host,r.status_code,len(r.content),flush=True)
  if r.ok and r.json()['elements']:open('indoor.json','wb').write(r.content);break
 except Exception as e:print(e)
