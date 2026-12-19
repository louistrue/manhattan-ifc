"""Look up IFC filenames for a building key, BIN or address across downloaded packs."""
from pathlib import Path
import argparse,json,zipfile

def rows(folder,query):
    for path in sorted(folder.glob('*.zip')):
        if path.stem.rpartition('-')[0] not in ('Facades','Finish'):continue
        with zipfile.ZipFile(path) as archive:
            ledger,=[name for name in archive.namelist() if name.endswith('.jsonl')]
            with archive.open(ledger) as f:
                for line in f:
                    b=json.loads(line)
                    if query.casefold() not in (b['key']+' '+b['name']).casefold():continue
                    part=b['part']
                    name=f'{Path(ledger).stem}-{part:03d}.ifc' if part is not None else '(no addition)'
                    if part is not None and name not in archive.namelist():raise ValueError(name)
                    yield b['key'],path.name,name,b['name']
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('query')
    a=p.parse_args()
    found=False
    for row in rows(a.folder,a.query):
        print(*row,sep='\t')
        found=True
    if not found:raise SystemExit('No match in the available packs. Try a BIN or blocks key.')
