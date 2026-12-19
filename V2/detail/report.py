"""Reconcile the ledger, IFC-Lite reader, writer and archive for each published strip."""
from pathlib import Path
from collections import Counter
import hashlib,json,zipfile,sys
root=Path(sys.argv[1])
seen=set()
total=Counter()
out={}
for i in range(8):
    folder=root/f'Facades-{i}'
    log=folder/'export.log'
    ledger=folder/'parts'/f'walls-{i}.jsonl'
    stats=Counter()
    bypart=Counter()
    for line in ledger.read_text().splitlines():
        b=json.loads(line)
        assert b['key'] not in seen
        seen.add(b['key'])
        stats['records']+=1
        if b['part'] is None:stats['unchanged']+=1
        else:
            bypart[b['part']]+=b['triangles']
            if b.get('windows') or b.get('doors'):stats['with_bays']+=1
            elif b.get('cornices'):stats['cornice_or_both']+=1
            else:stats['roof_only']+=1
        for k in ('windows','doors','triangles','cornices','curb_segments'):
            stats[k]+=b.get(k,0)
    assert stats['records']>0
    rows=[json.loads(line) for line in log.read_text().splitlines() if line.startswith('{')]
    written={Path(x['path']).name:x for x in rows if 'path' in x}
    read={Path(x['file']).name:x for x in rows if 'file' in x}
    path=folder/f'Facades-{i}.zip'
    with zipfile.ZipFile(path) as z:
        assert z.read(ledger.name)==ledger.read_bytes()
        files={f for f in z.namelist() if f.endswith('.ifc')}
        assert files==set(written)==set(read)=={f'walls-{i}-{j:03}.ifc' for j in bypart}
        hashes={name:digest for digest,name in (l.split() for l in z.read('SHA256SUMS').decode().splitlines())}
        for name in files:
            assert hashlib.sha256(z.read(name)).hexdigest()==hashes[name]
            w,r=written[name],read[name]
            assert r['products']==w['products']==r['expected']
            assert r['triangles']==w['stats']['relief']['triangles']==bypart[int(name[-7:-4])]
            stats['products']+=r['products']
            stats['files']+=1
    total.update(stats)
    out[path.name]=dict(stats,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(path.name,stats)
print('Total',total)
Path('Facade-Coverage.json').write_text(json.dumps(dict(total=total,strips=out),indent=2))
