import requests,concurrent.futures as c
def find(q):
 try:
  r=requests.get('https://api.us.socrata.com/api/catalog/v1',params={'domains':'data.cityofnewyork.us','q':q,'limit':5})
  for a in r.json()['results']:
   d=a['resource'];print(d['id'],d['name'],d.get('columns_field_name',[])[:30])
 except:print(q,r.status_code,r.text[:100])
list(c.ThreadPoolExecutor(5).map(find,['roadbed','building footprints','borough boundaries','street centerline','shoreline']))
