from PIL import Image, ImageDraw
import sys
names=sys.argv[1:]
sheet=Image.new('RGB',(1080,242*((len(names)+2)//3)))
for i,n in enumerate(names):
 a=Image.open(n+'-review.png');a.thumbnail((356,220));x=i%3*360;y=i//3*242
 sheet.paste(a,(x,y));ImageDraw.Draw(sheet).text((x,y+220),n)
sheet.save('sheet.jpg',quality=91)
