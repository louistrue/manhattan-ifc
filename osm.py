from geo import *
from lxml import etree as E
def ways(path):
 root=E.parse(path);nodes={r.get('id'):[float(r.get('lon')),float(r.get('lat'))] for r in root.iter('node')}
 for w in root.iter('way'):
  tags={r.get('k'):r.get('v') for r in w.iter('tag')}
  yield w.get('id'),tags,ll(np.array([nodes[r.get('ref')] for r in w.iter('nd')]))
if __name__=='__main__':
 for k,t,v in ways('wtc.osm'):
  if 'Pool' in t.get('name','') or 'Oculus' in str(t) or t.get('water')=='reflecting_pool':print(k,t.get('name'),len(v),v.min(0),v.max(0))
