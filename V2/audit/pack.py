from pathlib import Path
exec(Path('assemble.py').read_text().replace('Manhattan.sqlite','audit/model.sqlite').replace('Manhattan-V2.ifc','Landmark-Review/Landmarks.ifc').replace('Split-Manhattan.html','Landmark-Review/Split.html'))
p=Path('Landmark-Review/Split.html')
p.write_text(p.read_text().replace('Manhattan-V2.ifc','Landmarks.ifc').replace('Manhattan / 02','Landmarks').replace('Flight 1549 is supplied as a separate IFC.','Use individual tower files for storeys.'))
Path('audit/smoke.cjs').write_text(Path('inside-smoke.cjs').read_text().replace('Split-Interiors.html','Landmark-Review/Split.html').replace('Public-Interiors.ifc','Landmark-Review/Landmarks.ifc').replace('InteriorDetail/Skylight.ifc','audit/selection.ifc').replace('interior-split.png','audit/split.png').replace('empire','edge'))
