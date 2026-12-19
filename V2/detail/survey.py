"""Produce an inventory shard without removing nearby buildings from the index."""
import sys,sqlite3,orjson
from pathlib import Path
from coverage import inventory
from roofs import roof
from typology import classify

def main():
    source,index,count=sys.argv[1:]
    db=sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)
    with open(f'walls-{index}.jsonl','wb') as out:
        for n,row in enumerate(inventory(db,None,int(index),int(count))):
            packet=orjson.loads(db.execute('select packet from geometry where key=?',(row['key'],)).fetchone()[0])
            row['roof']=roof(packet)
            row['profile']=classify(row['name'],row['color'],(row['top'] or 0)-(row['base'] or 0))
            out.write(orjson.dumps(row,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_APPEND_NEWLINE))
            if n%500==0:print(n,row['key'],flush=True)
if __name__=='__main__':main()
