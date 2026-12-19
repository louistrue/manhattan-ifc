"""Recheck the revised release independently of the original 99 files."""
from corpus import ROOT, check, ensure, inventory, json, subprocess, zipfile, PRODUCT
from tempfile import TemporaryDirectory
from pathlib import Path

def run(folder):
    base='https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/'
    for name,digest in json.loads((ROOT/'qa/skyline-hashes.json').read_text()).items():
        ensure(folder/name,digest,base+name)
    city=folder/'Manhattan-Skyline.ifc'
    with city.open('rb') as f:
        count=sum(bool(PRODUCT.match(line)) for line in f)
    check(count==252414,'short city inventory')
    master=inventory(city,{'products':count})
    union=set()
    with zipfile.ZipFile(folder/'Skyline-Landmarks.zip') as archive:
        rows=[json.loads(line) for line in archive.read('views/readback.jsonl').splitlines() if line.startswith(b'{')]
        check(len(rows)==21,'expected 21 landmarks')
        for row in rows:
            name=row['file']
            path=folder/Path(name).name
            check(not path.exists(),'duplicate landmark name')
            path.write_bytes(archive.read(name))
            ids=inventory(path,row)
            check(ids<=master and ids.isdisjoint(union),name+' registration')
            union.update(ids)
            out=subprocess.check_output(['node',ROOT/'wasm.mjs',path],text=True)
            actual=json.loads(out.strip().splitlines()[-1])
            for key in ('products','meshes','triangles','colors'):
                check(actual[key]==row[key],name+' '+key)
            print(name,actual['products'],actual['triangles'],flush=True)
    check((folder/'guggenheim.ifc').read_bytes()==(folder/'Guggenheim-Rotunda.ifc').read_bytes(),'museum edition mismatch')
    print('City',len(master),'landmark products',len(union),'landmark triangles',sum(r['triangles'] for r in rows))

if __name__=='__main__':
    with TemporaryDirectory() as folder:run(Path(folder))
