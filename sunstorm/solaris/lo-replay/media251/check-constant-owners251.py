# SPDX-License-Identifier: MPL-2.0
"""Verify the ownership report against section totals and a matched capture."""
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile

here = Path(__file__).resolve().parent
owners = runpy.run_path(str(here/'constant-owners251.py'))
measure = runpy.run_path(str(here.parent/'ss2-16/launch-sources251.py'))['measure']


def check(package, vm, folder):
    image = package/'tree/libreoffice/program/soffice.bin'
    manifest = package/'SHA256SUMS'
    blocks = vm/'map.tsv'
    receipt = (vm/'provenance305.txt').read_text().splitlines()
    assert [sha256(f.read_bytes()).hexdigest() for f in (manifest,blocks)] == [
        row.split()[0] for row in receipt[:2]]
    raw = image.read_bytes()
    assert sha256(raw).hexdigest()+'  libreoffice/program/soffice.bin' in manifest.read_text().splitlines()
    owners['verify'](image,folder)
    args = blocks,vm,image,folder/'class.link'
    constants = folder/'constants.gz'
    original = measure(*args)
    expanded = measure(*args,constants)
    reduced = Counter()
    classes = Counter()
    for key, count in expanded.items():
        section, source = key[-2:]
        if section in owners['kinds']:
            classes[section,source.split('/')[0]] += count
            key = key[:-2]+('section',section)
        reduced[key] += count
    assert reduced==original and classes
    for (section,name),size in classes.most_common():
        print(section,name,size)
    with tempfile.TemporaryDirectory() as tmp:
        rows = gzip.decompress(constants.read_bytes()).splitlines(keepends=True)
        first = len(owners['kinds'])
        for bad in ([b'wrong digest\n',*rows[1:]],rows[:first],rows[:first+1]+rows[first:]):
            trial = Path(tmp)/'bad.gz'
            trial.write_bytes(gzip.compress(b''.join(bad),compresslevel=1))
            try:
                owners['read'](raw,trial)
            except ValueError:
                continue
            raise AssertionError('accepted inconsistent constant ownership')
    print('preserved',sum(original.values()),'repeated bytes across',len(original),'original groups')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
