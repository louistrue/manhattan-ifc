"""Export the reviewed replacements separately, or substitute them during city export."""
from pathlib import Path
import sys,subprocess,orjson,os
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'tools'))
from export import BUILDINGS
studies={'nypl':['nypl/nypl.jsonl','audit/civic/nypl.jsonl'],'guggenheim':['extension/gugfix/gugfix.jsonl']}

def packets(layer):
    for part,path in enumerate(studies[layer]):
        for i,line in enumerate((root/path).read_bytes().splitlines()):
            name,color,v,t=orjson.loads(line)
            a,b,c=np.asarray(v)[np.asarray(t)].transpose(1,0,2)
            assert len(v)<=24000 and np.isfinite(v).all() and np.min(t)>=0
            assert (np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10).all(),name
            item=[layer,f'{layer}-study-{part}-{i}',name,color,v,t]
            if layer=='nypl':
                levels=[25.509,31.829,40.209]
                k=max(0,np.searchsorted(levels,min(q[2] for q in v)+.42,side='right')-1)
                item.append(dict(building=BUILDINGS[layer],label=f'Level {k+1}',z=levels[k],
                                 description='Model datum. Multi-level products grouped at their base.'))
            yield item

def write(out,items):
    proc=subprocess.Popen(['node','--experimental-global-webcrypto',str(root/'fusion/city.mjs'),str(out)],stdin=subprocess.PIPE,env=dict(os.environ,PRIMARY="Schwarzman Building" if "NYPL" in str(out) else "Guggenheim Museum"))
    try:
        for item in items:
            proc.stdin.write(orjson.dumps(item,option=orjson.OPT_APPEND_NEWLINE))
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError(out)

if __name__=='__main__':
    for layer in studies:write(layer.upper()+"-Study.ifc",packets(layer))
