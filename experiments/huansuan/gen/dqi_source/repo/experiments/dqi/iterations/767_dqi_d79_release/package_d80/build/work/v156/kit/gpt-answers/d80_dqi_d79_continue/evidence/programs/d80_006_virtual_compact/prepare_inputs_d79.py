"""Prepare the pinned inputs in D79's owned directory; never alter host files.

Download the two ZIPs through the GitHub connector first (input_manifest.json).
This script performs no network operations. Existing extracted files must be
byte-identical to their archive members; it never overwrites a different file.
Credit: the lineage starting from Syed Asad Ali, Ertuğrul Özer, Areeb Ali,
Atakan Aldemir, and Danish Ali / ThemBones / R81-DQI-FOLD.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
HOST_SHA = 'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e'

def sha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def archive(path, dest, verify_only):
    count = 0
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            name = PurePosixPath(info.filename)
            assert not name.is_absolute() and '..' not in name.parts, name
            assert (info.external_attr >> 16) & 0o170000 != 0o120000, name
            if info.is_dir():
                continue
            target = dest.joinpath(*name.parts)
            assert target.resolve().is_relative_to(HERE)
            data = z.read(info)
            if target.exists():
                assert target.is_file() and target.read_bytes() == data, target
            else:
                assert not verify_only, 'Missing extracted input: ' + str(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as f:
                    f.write(data)
            count += 1
    return count

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--verify-only', action='store_true')
    args = ap.parse_args()
    manifest = json.loads((HERE/'input_manifest.json').read_text())
    roles = {row['role']: row for row in manifest['inputs'] if row['role'] in ('builder580','leader')}
    result = dict(verify_only=args.verify_only, archives={}, host_sha256=HOST_SHA)
    for role, destination in [('builder580','work/repo'), ('leader','inputs/leader')]:
        row = roles[role]
        source = HERE/row['path']
        assert source.stat().st_size == row['bytes'] and sha(source) == row['sha256'], source
        result['archives'][role] = archive(source, HERE/destination, args.verify_only)
    source = KIT/'host_provided/kickmix/kickmix.so'
    assert sha(source) == HOST_SHA
    targets = ['host_provided/kickmix/kickmix.so',
        'experiments/dqi/iterations/541_dqi_public_821bf8d1_base/builder/dqi_source/src/pro1_controller_bundle/1_task/official/kickmix.so']
    for name in targets:
        target = HERE/'work/repo'/name
        if not target.exists():
            assert not args.verify_only, target
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        assert sha(target) == HOST_SHA, target
    for row in manifest['inputs']:
        if row['role'] == 'frozen_v150_source':
            assert sha(HERE/row['path']) == row['sha256'], row['path']
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
