import json,subprocess
from PIL import Image,ImageDraw
from collections import Counter
from pathlib import Path
root='https://huggingface.co/datasets/digitalrealitylab/HSRD-100/resolve/main/'
paths=[x['path'] for x in json.load(open('source/previews.json'))]
seen=Counter()
sheet=Image.new('RGB',(1100,1000),'#ececec')
draw=ImageDraw.Draw(sheet)
for p in paths:
    name=Path(p).name
    person=name.split('-')[0]
    i=list(seen).index(person) if person in seen else len(seen)
    j=seen[person]
    seen[person]+=1
    if j>=5: continue
    dest=Path('source')/name
    if not dest.exists():
        res=subprocess.run(['curl','-fLsS','--max-time','8',root+p,'-o',str(dest)])
        if res.returncode: continue
    img=Image.open(dest)
    img.thumbnail((212,79))
    x,y=j*220,i*100
    sheet.paste(img,(x+(220-img.width)//2,y))
    draw.text((x+38,y+80),name.replace('-Cover.jpg',''),fill='black')
    sheet.save('source/choices.jpg')
