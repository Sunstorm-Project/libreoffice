# SPDX-License-Identifier: MPL-2.0
"""Transport a sealed suite kit and compare the returned files independently."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import subprocess
import tarfile
import tempfile

here = Path(__file__).resolve().parent
suite = runpy.run_path(str(here.parent/'media251/suite-batch251.py'))
digest = suite['digest']
font = '60b9f1ba64f8d52e5050d8e089938595c14bed51de03597ca568d1e5ef79d631'
providers = 'b74e38984328eea8368968ae86e7f87c1ff039e9fc4da4c75c48025b9f140fb9'


def unpack(archive, target):
    target.mkdir()
    with tarfile.open(archive, 'r:') as stream:
        for member in stream:
            name = Path(member.name)
            if name.is_absolute() or '..' in name.parts or not (member.isdir() or member.isfile()):
                raise ValueError(member.name)
            dest = target/name
            if member.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with stream.extractfile(member) as src, dest.open('xb') as out:
                    shutil.copyfileobj(src, out)
                dest.chmod(0o700 if member.mode & 0o100 else 0o600)


def cross(kit, pin, tmp, *, placement=False):
    if digest(kit/'SHA256SUMS') != pin:
        raise ValueError('wrong build kit')
    suite['validate'](kit)
    with tarfile.open(tmp/'request.tar','w') as tf:
        tf.add(kit, arcname='kit138')
        tf.add(here/'members', arcname='members')
        tf.add(here/'replay-core.sh', arcname='replay.sh')
    with (tmp/'request.tar').open('rb') as src, (tmp/'results.tar').open('xb') as dst:
        subprocess.run(['bash',here/'worker.sh','placement' if placement else 'full',pin],stdin=src,stdout=dst,check=True)
    unpack(tmp/'results.tar',tmp/'result')
    result = tmp/'result'
    if placement:
        folder = result/'placement'
        require = {'links.json','pool.json','order.ld','order.ld.json'}
        if {p.name for p in folder.iterdir() if p.is_file()}!=require or len(list(folder.iterdir()))!=4:
            raise ValueError('incomplete placement proof')
        return folder
    unpack(result/'work/transfer.tar',tmp/'received')
    if (tmp/'received/REVISION').read_bytes() != (kit/'REVISION').read_bytes():
        raise ValueError('revision mismatch')
    if (tmp/'received/inputs.tsv').read_text().split('\t',1)[0] != pin:
        raise ValueError('wrong transfer')
    return result


def compare(tmp, reference):
    result = tmp/'result'
    unpack(reference,tmp/'reference')
    # Outer tar timestamps and diagnostic logs are not link inputs.
    def payload(root):
        return {f.relative_to(root): (digest(f), bool(f.stat().st_mode & 0o100))
                for f in root.rglob('*') if f.is_file() and
                not (f.parent == root and f.suffix == '.log')}
    old, new = [payload(tmp/d) for d in ('reference','received')]
    changed = [str(k) for k in old.keys() | new.keys() if old.get(k) != new.get(k)]
    if changed:
        raise ValueError(('different full-build outputs', sorted(changed)))
    if digest(result/'font-check') != font:
        raise ValueError('different native font check')
    bundle = result/'providers/bundle'
    files = suite['manifest'](bundle)
    if sha256(files.encode()).hexdigest() != providers:
        raise ValueError('different providers')
    print(len(new), 'suite files and',len(files.splitlines()),'provider files match the archived build',flush=True)
    return bundle


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Cross-build a new sealed kit for provider review')
    p.add_argument('kit',type=Path)
    p.add_argument('sha256')
    p.add_argument('destination',type=Path)
    p.add_argument('--placement-only',action='store_true')
    args = p.parse_args()
    dest = args.destination.absolute()
    if dest.exists() or dest.is_symlink() or dest.is_relative_to(args.kit.resolve()):
        raise ValueError('choose a new destination outside the kit')
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        result = cross(args.kit.resolve(),args.sha256,Path(scratch),placement=args.placement_only)
        if not args.placement_only:
            print('Review transfer',digest(result/'work/transfer.tar'))
        result.rename(dest)
