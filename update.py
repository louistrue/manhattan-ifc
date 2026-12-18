from pathlib import Path
p=Path('export.py');s=p.read_text().replace("db=sqlite3.connect((root/'Manhattan.sqlite').as_uri()+'?mode=ro',uri=True)","").replace("args=p.parse_args()","""p.add_argument('--flat',action='store_true',help='Use the alternative level base and local z=0 grade')
args=p.parse_args()
db=sqlite3.connect((root/('Flat.sqlite' if args.flat else 'Manhattan.sqlite')).as_uri()+'?mode=ro',uri=True)""").replace("root/'writer.mjs',file]","root/'writer.mjs',file,'flat' if args.flat else 'relief']")
p.write_text(s)
p=Path('writer.ts');s=p.read_text().replace("Description:'NYC","Description:'NYC").replace("local schematic grade'","' + (process.argv[3]==='flat'?'level grade':'estimated terrain from municipal elevations')")
p.write_text(s)
p=Path('render.py');s=p.read_text().replace('p.z< -2.98&&p.z> -3.02','abs(p.z)<.002').replace('for name in sys.argv',"""views.update({'Heights':((3975,7700,60),[-.1,-1,.78],3200),'Spire':((630,-3675,254),[-.41,-.91,.34],640,.86),'Crown':((1590,-3350,196),[.8,-.66,.45],560,.95),'City':((1350,-2490,120),[-1,-.22,.42],3700,1.9)})
for name in sys.argv""");p.write_text(s)
