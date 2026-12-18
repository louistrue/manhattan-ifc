"""Fetch only the selected HSRD-100 LOD1 mesh archives."""
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source'
REVISION = 'd4d8029fd97e4823573555a5812743d21553693a'
BASE_URL = f'https://huggingface.co/datasets/digitalrealitylab/HSRD-100/resolve/{REVISION}/'


def download(path, target):
    if target.exists():
        return
    partial = target.with_suffix('.partial')
    subprocess.run(['curl', '-fLsS', '--retry', '1', '--max-time', '120',
                    BASE_URL + path, '-o', str(partial)], check=True)
    partial.replace(target)


if __name__ == '__main__':
    SOURCE.mkdir(exist_ok=True)
    manifest = SOURCE / 'poses.jsonl'
    download('manifest/poses.jsonl', manifest)
    poses = {pose['pose_id']: pose for pose in map(json.loads, manifest.read_text().splitlines())}
    selected = sys.argv[1:] or json.loads((ROOT / 'figures.json').read_text())
    for pose in selected:
        path = poses[pose]['files']['lod1']
        dest = SOURCE / Path(path).name
        download(path, dest)
        output = SOURCE / pose
        with ZipFile(dest) as archive:
            for entry in archive.namelist():
                if not (output / entry).is_file():
                    archive.extract(entry, output)
        print(pose, dest.name, flush=True)
