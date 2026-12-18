from library import *
import random
from scipy.spatial import cKDTree
lpc={r['bin']:r for r in j.loads(open('lpc.json','rb').read()) if r.get('bin') and r.get('bin')!='1000000'}
lots={r['bbl'][:10]:r for r in j.loads(open('pluto.json','rb').read())}
attrs={r['properties']['doitt_id']:r['properties'] for r in features('buildings')}
pal={
'brick':'a76049 954837 945c46 b56448 904c3b ac674a 743d35 9c5546 9d6554 a35843 b37254 7c4537 8f5543 894537 834336 864e43 9a6655 8d5346 8a4e3b 784b40',
'brown':'795240 825849 774637 855043 91573b 774f3f 734b3e 865645 684b41',
'stone':'d7cbb4 c4b8aa cbbfac e3daca b6aea2 b5a99a cdbca2 d6c8ae dfd6be b9aa96 a89783 b7a799 c1b9aa d2c7b6 b5a394',
'buff':'ccac80 c39965 ccaa7a d8bf94 c59266 d2b78a b89567 ae8656 b99975 d5af79 c09c72',
'iron':'e0d9c6 d9d5ca b8b1a3 c4c1b4 c6cec7 928e84 e4ddca 968e81 d3c8b3 acb3ab 616262 63786e',
'glass':'5e7a87 7794a3 6b858d 455864 9aa9a8 71848b 516b76 5d7984 4d646f 798d98 465961 879caa 617583 8b9a9e 819997 607782',
'modern':'d2cfc7 a7a29b 8c8e8b bdb9af d4d6d3 77797c c2bdb1 998e84 bbb6ab e6e0d3 745a4d b1afa7 534d4b a49d93'}
db=database();db.execute("attach '../Manhattan.sqlite' as src")
db.execute('delete from geometry');db.execute("insert into geometry select * from src.geometry where layer not in ('facades','blocks')");db.commit()
print('roads',flush=True)
if not os.path.exists('curbs.npy'):
 roads=np.concatenate([s.get_coordinates(project(f['geometry']).segmentize(2)) for f in features('road')])
 np.save('curbs.npy',roads)
curbs=cKDTree(np.load('curbs.npy'))
counts=Counter();out=open('walls.jsonl','wb');walls=[];metadata=[]
for key,layer,name,x,y,w,b,e,n,Z,faces,packet in old.execute("select * from geometry where layer='blocks' order by y"):
 layer,k,nm,col,v,t=j.loads(packet)
 bid,code,mode=name.rsplit(' | ',3)[1:];bid=bid[4:]
 a=attrs[code];p=lots.get(a['mappluto_bbl']) or lots.get(a['base_bbl'],{});l=lpc.get(bid,{})
 m=l.get('mat_prim','').lower();year=int(float(l.get('date_low') or p.get('yearbuilt') or a['construction_year'] or 0))
 retail=float(p.get('retailarea',0))>0;office=float(p.get('officearea',0))>0
 base=elev([[x,y]])[0];h=Z-base;levels=round(float(p.get('numfloors',0)))
 r=random.Random(int(code))
 if 'brownstone' in m or 'brown brick' in m:g='brown'
 elif 'iron' in m and 'brick' not in m:g='iron'
 elif any(k in m for k in ['buff','yellow','tan']):g='buff'
 elif 'brick' in m and not any(k in m for k in ['light','white']):g='brick'
 elif any(k in m for k in ['stone','marble','granite','light','white','stucco','terra cotta']):g='stone'
 elif 'glass' in m or year>=1955 and h>42 and (office or year>=1995):g='glass'
 elif year>=1960:g=r.choice(['modern','modern','buff','brick','stone'])
 elif h>39:g=r.choice(['stone','stone','buff','brick'])
 else:g=r.choice(['brick','brick','brick','brick','brown','buff','stone'])
 col='#'+r.choice(pal[g].split())
 if bid=='1007227':col='#ddd4be'
 if not 2.6<h/max(1,levels)<5.6 or not levels:levels=max(1,round((h-.8)/(3.85 if office else 3.2)))
 else:counts['floors']+=1
 counts['lpc']+=bool(l);counts['pluto']+=bool(p);counts[g]+=1
 info=' | '.join(str(u) for u in [l.get('des_addres') or p.get('address'),l.get('build_nme'),l.get('mat_prim'),l.get('style_prim'),year] if u and u!='0')
 name=(name+' | '+info)[:248]
 db.execute('insert into geometry values(?,?,?,?,?,?,?,?,?,?,?,?)',(k,layer,name,x,y,w,b,e,n,Z,faces,j.dumps([layer,k,name,col,v,t])))
 if h<4 or h>400:continue
 v=np.asarray(v);t=np.asarray(t);q=t[:-1];d=t[1:];ids=(q[:,0]==d[:,0])&(q[:,2]==d[:,1])
 if not ids.any():continue
 z=v[np.column_stack((q[ids],d[ids,2]))];lo=z[:,:,2].min(1);hi=z[:,:,2].max(1)
 valid=(hi-lo>3.6)&(np.sum(z[:,:,2]<lo[:,None]+1.9,axis=1)==2)
 mi=len(metadata);metadata.append([code,bid,year,retail,office,levels,g,base,h,x,y,col])
 for quad,L,H in zip(z[valid],lo[valid],hi[valid]):
  for i in range(4):
   a,b1,c,d1=quad[[i,(i+1)%4,(i+2)%4,(i+3)%4]]
   if max(a[2],b1[2])>L+1.9:continue
   if abs(a[0]-d1[0])+abs(a[1]-d1[1])+abs(b1[0]-c[0])+abs(b1[1]-c[1])>.06:break
   dx,dy=b1[:2]-a[:2];length=math.hypot(dx,dy)
   if 3.25<length<170:walls.append([mi,a[0],a[1],dx/length,dy/length,length,L,H])
   break
db.commit()
print(len(walls),counts,flush=True)
a=np.array(walls);m,x,y,u,v,w,L,H=a.T
mid=np.column_stack([x+u*w*.5,y+v*w*.5]);outward=np.column_stack([v,-u])
dist,id=curbs.query(mid+outward*4);delta=curbs.data[id]-mid
score=(outward*delta).sum(1)
front=(score>1.3)&(score<24)&(score>.76*np.linalg.norm(delta,axis=1))
print('front',front.sum(),len(set(m[front])),flush=True)
for i in np.where(front|((H-L>22)&(w>6)))[0]:
 out.write(j.dumps([metadata[int(m[i])],walls[i][1:],bool(front[i]),score[i]],option=j.OPT_SERIALIZE_NUMPY)+b'\n')
summary(db)
