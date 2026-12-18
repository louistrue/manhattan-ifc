"""Package the Connected folder beside a separately distributed master IFC."""
from pathlib import Path
import hashlib, re, sys, zipfile

root = Path(__file__).resolve().parents[1]
source, target = map(Path, sys.argv[1:])
digests = []
def add(name, data):
    archive.writestr(name, data)
    digests.append(hashlib.sha256(data).hexdigest() + '  ./' + name)

with zipfile.ZipFile(target, 'x', zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
    for entry in (source/'checksums.sha256').read_text().splitlines():
        sha, path = entry.split('  ./', 1)
        if path == 'Manhattan-Connected.ifc':
            continue
        data = (source/path).read_bytes()
        assert hashlib.sha256(data).hexdigest() == sha, path
        if path == 'Split.html':
            data = re.sub(rb'(?:\.\./)*\.t3/worktrees/ifc-lite/[^/]+/packages/', b'packages/', data)
        if path.startswith('Sources/') or path=='README.md':
            data = (root/'V2/Connected'/path).read_bytes()
        add(path, data)
    for name in ('NOTICE.md','LICENSE'):
        add(name, (root/name).read_bytes())
    archive.writestr('checksums.sha256', '\n'.join(digests)+'\n')
