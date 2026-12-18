from PIL import Image, ImageDraw
from pathlib import Path
import sys
a=Path('Landmark-Review/Views')
mode=sys.argv[1];ids=sys.argv[2:]
w,h=(118,232) if mode=='towers' else (330,230)
n=9 if mode=='towers' else 4
L=[(k,tag) for k in ids for tag in (['front','rear','stack'] if mode=='towers' else ['front','rear'])]
out=Image.new('RGB',(n*w,(h+18)*((len(L)+n-1)//n)),'#1b2330')
for i,(k,tag) in enumerate(L):
 path=a/(k+'-'+tag+'-review.png')
 if not path.exists():continue
 p=Image.open(path);p.thumbnail((w-2,h));x=i%n*w;y=i//n*(h+18)
 out.paste(p,(x,y));ImageDraw.Draw(out).text((x,y+h),k+' '+tag)
out.save('audit/'+mode+'.jpg',quality=90)
