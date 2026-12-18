import requests,concurrent.futures
def get(row):
 name,id,sel=row
 r=requests.get(f'https://data.cityofnewyork.us/resource/{id}.json',params={'$where':"borough='MN'",'$select':sel,'$limit':100000},timeout=120)
 print(name,r.status_code,len(r.content),r.text[:125]);r.raise_for_status()
 open(name+'.json','wb').write(r.content)
list(concurrent.futures.ThreadPoolExecutor(2).map(get,[('lpc','gpmc-yuvp','bin,bbl,des_addres,date_low,style_prim,mat_prim,mat_sec,build_type,build_nme,hist_dist'),('pluto','64uk-42ks','bbl,address,landuse,bldgclass,yearbuilt,numfloors,numbldgs,retailarea,officearea,unitsres,version')]))
