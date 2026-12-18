from pathlib import Path
src=Path('assemble.py').read_text().replace('Manhattan.sqlite','Interiors.sqlite').replace('Manhattan-V2.ifc','Public-Interiors.ifc').replace('Split-Manhattan','Split-Interiors')
exec(src)
p=Path('Split-Interiors.html')
p.write_text(p.read_text().replace('Manhattan-V2.ifc','Public-Interiors.ifc').replace('Manhattan / 02','Public interiors').replace('Flight 1549 is supplied as a separate IFC.','Select a building or search its named elements.').replace('Filter by name or BIN','Filter rooms or details'))
src=Path('smoke.cjs').read_text().replace('Split-Manhattan','Split-Interiors').replace('Manhattan-V2.ifc','Public-Interiors.ifc').replace('Haughwout','Skylight').replace('Scenes/','InteriorDetail/').replace('blocks','empire').replace('split-check.png','interior-split.png')
Path('InteriorDetail').mkdir(exist_ok=True)
Path('inside-smoke.cjs').write_text(src)
