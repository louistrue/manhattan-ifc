import requests,concurrent.futures as c,orjson,os,time
def get(t):
 n,id,w=t
 for i in range(3):
  r=requests.get('https://data.cityofnewyork.us/resource/'+id+'.geojson',params={'$limit':100000,'$where':w},timeout=110)
  print(n,r.status_code,len(r.content),r.text[:120],flush=True)
  if r.ok:
   print(n,len(r.json()['features']),flush=True);open(n+'.geojson','wb').write(r.content);return
  time.sleep(2)
if __name__=='__main__': get(('buildings','5zhs-2jue','bin between 1000000 and 1999999'))
