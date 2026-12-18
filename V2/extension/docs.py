from pathlib import Path
from catalog import *
import shutil,json,hashlib
p=Path('README.md')
s=p.read_text().replace('Open **Views/index.html**','Open **TowerViews/index.html** for the revised Empire State Building, Guggenheim and 13 additional tower interiors. Open **Views/index.html**').replace('4,321 products and 1,798,958 triangles','7,649 products and 5,194,677 triangles').replace('12 independent IFCs','26 independent IFCs').replace('Interiors.sqlite','Landmarks.sqlite').replace('Empire State lobby, mezzanine, visitor galleries and observation floors. The 102nd floor was lowered 2.82 m to fit the existing mast.','104 populated storeys including B2 and B1, rebuilt envelope, lobby, Suite 4205, galleries and observatories.').replace('Continuous spiral ramp, skylight, galleries and theater','Rebuilt exterior, closed roof junction, continuous spiral ramp, skylight, galleries and theater')
p.write_text(s.replace('## Choosing files','''## Landmark update

Start with **Interiors/empire.ifc** or **Interiors/guggenheim.ifc** in a fresh viewer session. Reopen the saved files if you already loaded the earlier versions. **Empire-Floors** contains B2, B1 and L001–L102 as separate IFCs. **Landmarks/Empire-Structure-and-Rooms.ifc** removes the exterior for a vertical cutaway. **Landmarks/Suite-4205.ifc** contains the entire 42nd floor. Hide the ceiling and exterior for a plan view. All these options overlap.

The full Empire State file preserves its floor tree. Public-Interiors.ifc and browser subsets use site-level containment. Products are colored tessellated proxies. The assembly is a visual reconstruction. Floors 87–101 are estimated mast landings. Typical tenant levels contain structure and service openings. The suite layout follows the published 2020 test fit. Actual occupancy is unknown.

Use Landmarks/Skyline.ifc for neighboring blocks above the model Z threshold of 60 m. Landmarks/Tower-Shells.ifc replaces Parts/towers.ifc when used with Interiors/empire.ifc and Interiors/edge.ifc. It omits the earlier Empire State and the two pre-existing Edge deck objects. In the city, hide the original Guggenheim block with tag blocks-21543, BIN 1046946. Keep the original city master separate to avoid duplicates. Hide host shells when viewing the tower studies, especially Steinway Hall and SUMMIT. Facade openings, through-routes and adjacent rooms are incomplete. 432 Park Avenue has two choices. Use Interiors/park432.ifc for a light room or add Interiors/crystals.ifc for the crystal drops. Landmarks/432-Park-with-crystals.ifc contains both.

See LandmarkSources for references and camera coordinates. The 13 additional studies in Interiors are listed below.

'''+'\n'.join('- '+slug+'.ifc • '+labels[slug] for slug in new)+'''

From the Linux model workspace use `../.venv/bin/python floor-export.py selection.ifc --levels 2 42 86 102`. Add `--rooms` to omit the envelope. Use a directory and `--split` to write one IFC per level.

## Choosing files'''))
e=Path('References/empire.md')
detail=Path('empire/empire.md').read_text().split('## Regeneration')[0]
detail='\n'.join(line for line in detail.splitlines() if '393.460' not in line).replace('395.06','397.88').replace('395.01','397.83')
e.write_text('''# Revised Empire State Building

The final observatory finish is 381.00 m above the tower datum, at model Z 396.28 m. The old mast base was lifted clear of the room. The exterior uses floor-aligned window bands and setbacks with annular roofs. In the straight tower zone the estimated south lift bank was narrowed for the office ring. The published suite diagram guided the furniture, partitions and room positions. The southwest registration, suspended ceiling, finishes, lighting and fittings are inferred. The 41st floor remains open. [Suite 4205 plan](https://www.esrtreit.com/wp-content/uploads/ESB_4205_4498RSF-6B-06-23-20.pdf) · [Owner’s full-floor offering](https://www.esrtreit.com/blog/leasing/customize-your-full-floor-office-at-the-empire-state-building/)

'''+Path('extension/esbstack/esbstack.md').read_text().split('## Integration')[0]+'\n\n## Earlier public-room study and original city shell identifiers\n\n'+detail)
shutil.copyfile('extension/gugfix/gugfix.md','References/guggenheim.md')
for name in ['empire','guggenheim']:shutil.copyfile(f'References/{name}.md',f'LandmarkSources/{name}.md')
shutil.copyfile('extension/gugfix/cameras.json','LandmarkSources/guggenheim-cameras.json')
Path('LandmarkSources/empire-levels.csv').write_text('Level,Above datum m,Model Z m\n'+''.join(f"{a['level']},{a['z']:.3f},{15.28+a['z']:.3f}\n" for a in json.loads(Path('extension/esbstack/levels.json').read_bytes())))
rows=[json.loads(l) for p in ['landmarks.log','extension/floors.log'] for l in open(p) if l.startswith('{"file"')]
assert len(rows)==137,len(rows)
Path('LandmarkSources/readback.json').write_text(json.dumps(rows,indent=2))
with open('LandmarkSources/checksums.sha256','w') as f:
 for r in rows:
  with open(r['file'],'rb') as fp:print(hashlib.file_digest(fp,'sha256').hexdigest(),r['file'],file=f)
v=Path('Views/index.html')
if 'TowerViews' not in v.read_text():v.write_text(v.read_text().replace('</style>','</style><p><a href="../TowerViews/index.html">Updated landmark gallery and IFC files</a></p>'))
