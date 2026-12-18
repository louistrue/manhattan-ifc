"""Fetch pinned public fixtures and verify IFC-Lite geometry and federation."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, tempfile, zipfile

ROOT = Path(__file__).resolve().parents[1]
CAT = json.loads((ROOT/'qa/fixtures.json').read_text())
SMOKE = {'Anchor-nuts.ifc','Eiffel.ifc','guggenheim.ifc','empire.ifc','Utilities.ifc'}
PRODUCT = re.compile(rb"^#\d+=IFC(?:MEMBER|BUILDINGELEMENTPROXY)\('([a-zA-Z0-9_$]{22})'")

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def ensure(path, expected, url, member=None, archive=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            target = Path(tmp)/'download'
            if member:
                with zipfile.ZipFile(archive) as z, z.open(member) as src, target.open('wb') as dst:
                    shutil.copyfileobj(src, dst)
            else:
                subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','3',
                                '--proto','=https','-o',target,url],check=True)
            check(digest(target)==expected, f'Download hash mismatch for {path}')
            target.rename(path)
    else:
        check(digest(path)==expected, f'Cached file changed: {path}')

def inventory(path, row):
    ids = set()
    faces = 0
    with path.open('rb') as f:
        for line in f:
            match = PRODUCT.match(line)
            if match:
                check(match[1] not in ids, f'Duplicate product in {path}')
                ids.add(match[1])
            elif b'=IFCTRIANGULATEDFACESET(' in line:
                faces += 1
    check(len(ids)==faces==row['products'], f'{path}: {len(ids)} IDs and {faces} meshes')
    return ids

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path,default=ROOT/'out/corpus')
    p.add_argument('--suite',choices=['smoke','all','manhattan','eiffel'],default='smoke')
    p.add_argument('--fetch-only',action='store_true')
    args=p.parse_args()
    cache=args.cache.resolve()
    selected=[]
    for r in CAT['files']:
        project, name = r['id'].split('/',1)
        if args.suite=='smoke':
            if Path(name).name not in SMOKE: continue
        elif args.suite not in ('all',project): continue
        base='https://github.com/'+CAT['releases'][project]+'/'
        selected.append((r,cache/r['id'],base))
    check(selected and len({r['id'] for r,_,_ in selected})==len(selected),'Invalid manifest')
    if args.suite=='all': check(len(selected)==99,'Incomplete release inventory')
    archive=cache/CAT['archive']['name']
    if any('member' in r for r,_,_ in selected):
        ensure(archive,CAT['archive']['sha256'],'https://github.com/'+CAT['releases']['manhattan']+'/'+archive.name)
    for r,path,base in selected:
        ensure(path,r['sha256'],base+path.name,r.get('member'),archive)
        check(path.stat().st_size==r['bytes'],r['id'])
    (cache/(args.suite+'.txt')).write_text(''.join(str(path)+'\n' for _,path,_ in selected))
    print(len(selected),'verified downloads',flush=True)
    if args.fetch_only:return
    groups={}
    queue=[]
    for r,path,_ in selected:
        ids=inventory(path,r)
        if args.suite!='smoke':
            bucket=groups.setdefault(r['id'].split('/')[0],{'master':set(),'part':set(),'study':set()})
            target=bucket[r['role']]
            if r['role']!='study':check(target.isdisjoint(ids),f'Overlapping {path}')
            target.update(ids)
        # parseMeshes accepts a JS string. Keep this 1.67 GB master on the streaming path.
        if path.name!='Manhattan-Connected.ifc':queue.append((r,path))
    for project,group in groups.items():
        check(group['master']==group['part'] and group['study']<=group['master'],project+' federation mismatch')
        print(project,len(group['master']),'unique products',flush=True)
    for i in range(0,len(queue),5):
        batch=queue[i:i+5]
        result=subprocess.run(['node',ROOT/'wasm.mjs',*[path for _,path in batch]],capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stderr[-2000:]+result.stdout[-1000:])
        decoded=[json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
        for (r,path),actual in zip(batch,decoded,strict=True):
            check(actual['file']==str(path) and actual['meshes']==r['products'],str(path))
            for k in ('products','triangles','colors'):
                check(actual[k]==r[k],f"{path} {k}: expected {r[k]}, got {actual[k]}")
            print('PASS',r['id'],flush=True)
    print('WASM readbacks:',len(queue))

if __name__=='__main__':main()
