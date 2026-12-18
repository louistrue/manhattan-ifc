"""Compare GitHub's uploaded assets with local SHA256SUMS before publishing."""
import hashlib,json,subprocess,sys
from pathlib import Path
manifest = Path(sys.argv[1])
expected = {name: 'sha256:'+sha for sha,name in (line.split('  ') for line in manifest.read_text().splitlines())}
expected[manifest.name] = 'sha256:'+hashlib.sha256(manifest.read_bytes()).hexdigest()
assets = json.loads(subprocess.check_output(['gh','release','view','v2.0.0','--json','assets']))['assets']
actual = {a['name']:a['digest'] for a in assets if a['state']=='uploaded'}
if actual != expected:
    raise SystemExit(f'Asset differences: {actual.items() ^ expected.items()}')
print(len(actual),'release digests verified')
