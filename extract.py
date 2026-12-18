import zipfile,re,orjson,collections
z=zipfile.ZipFile('NYC.zip')
ids={i['properties']['doitt_id'] for i in orjson.loads(open('buildings.geojson','rb').read())['features']}
def records(f):
 buf=b''
 while data:=f.read(2**21):
  *rows,buf=(buf+data).split(b'</bldg:Building>')
  yield from rows
with open('lod2.jsonl','wb') as out:
 for i in [12,10,13,19,14,15]:
  hits=collections.Counter()
  for x in records(z.open(f'DA_WISE_GMLs/DA{i}_3D_Buildings_Merged.gml')):
   key=re.search(rb'name="DOITT_ID">\s*<gen:value>(\d+)<',x[:4000])
   if not key or (k:=key[1].decode()) not in ids:continue
   faces=[]
   for typ,body in re.findall(rb'<bldg:(\w+Surface) .*?>(.*?)</bldg:\1>',x,re.S):
    for poly in re.findall(rb'<gml:Polygon.*?>(.*?)</gml:Polygon>',body,re.S):
     rings=[p.strip().decode() for p in re.findall(rb'<gml:posList.*?>(.*?)</gml:posList>',poly,re.S)]
     if rings:faces.append([chr(typ[0]),rings])
   if faces:out.write(orjson.dumps([k,faces])+b'\n');hits[k]+=1
  print(i,len(hits),sum(hits.values()),flush=True)
