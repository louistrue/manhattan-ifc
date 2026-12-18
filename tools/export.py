"""Export a selection from the published SQLite snapshot via the bundled IFC-Lite writer."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'V2'))
from extension.catalog import labels

BUILDINGS = {**labels, 'gct':'Grand Central Terminal', 'patrick':"St Patrick's Cathedral",
             'nypl':'Schwarzman Building', 'met':'Met Fifth Avenue', 'times':'One Times Square',
             'haughwout':'Haughwout Building'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--layers', help='comma-separated layer IDs, default all')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    db = sqlite3.connect(args.database.resolve().as_uri()+'?mode=ro', uri=True)
    counts = dict(db.execute('SELECT layer,count(*) FROM geometry GROUP BY layer'))
    if args.list:
        for name, count in counts.items():
            print(f'{name:24} {count:8,}')
        return
    if not args.output or args.output.suffix.lower() != '.ifc' or args.output.exists():
        parser.error('Choose a new output file ending in .ifc')
    layers = sorted(set(args.layers.split(',')) if args.layers else counts)
    if set(layers) - counts.keys():
        parser.error('Unknown layer. Use --list to see layer IDs.')
    query = """SELECT g.layer,g.packet,s.info FROM geometry g
               LEFT JOIN storeys s USING(key) WHERE g.layer IN (""" + ','.join('?'*len(layers)) + ') ORDER BY g.rowid'
    first = db.execute('SELECT g.layer FROM geometry g JOIN storeys s USING(key) '
                       'WHERE g.layer IN (' + ','.join('?'*len(layers)) + ') ORDER BY g.rowid LIMIT 1', layers).fetchone()
    env = dict(os.environ, PRIMARY=BUILDINGS[first[0]] if first else 'City context')
    env.pop('INDEX', None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as folder:
        temp = Path(folder) / args.output.name
        cmd = ['node','--max-old-space-size=5700',ROOT/'V2/fusion/city.mjs',temp]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env) as proc:
            with proc.stdin as stream:
                for layer, packet, info in db.execute(query, layers):
                    if info:
                        extra = dict(json.loads(info), building=BUILDINGS[layer])
                        packet = packet[:-1] + b',' + json.dumps(extra).encode() + b']'
                    stream.write(packet + b'\n')
            result = proc.stdout.read()
            if proc.wait():
                raise SystemExit('IFC writer failed')
        summary = json.loads(result)
        if summary['products'] != sum(counts[k] for k in layers) or temp.stat().st_size != summary['fileSize']:
            raise ValueError('Export inventory mismatch')
        temp.rename(args.output)
        print(f"{args.output} · {summary['products']:,} products, {summary['fileSize']:,} bytes")

if __name__ == '__main__':
    main()
