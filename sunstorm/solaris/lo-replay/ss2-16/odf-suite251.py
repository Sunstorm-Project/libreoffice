# SPDX-License-Identifier: MPL-2.0
"""Prepare private diagnostic media and verify a complete untimed CDE capture."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
media = here.parent/'media251'
ufs = runpy.run_path(str(here/'package-ufs251.py'))
decode = runpy.run_path(str(media/'verify-saved.py'))['decode']
features = 'features251.odt'
groups = ('drawing', 'streams')
names = [features] + [group+'251.'+ext for group in groups for ext in ('odt','ods','odg')]


def fixtures(directory, seeds=None):
    def invoke(script, *args):
        subprocess.run([sys.executable, '-IB', here/('odf-'+script+'251.py'), *args], check=True)

    invoke('roundtrip', directory/features, *(['--from-blank', seeds/'blank.odt'] if seeds else []))
    for group in groups:
        if seeds:
            out = directory/group
            invoke(group, out, '--seeds', seeds)
            for path in out.iterdir():
                path.rename(directory/path.name)
            out.rmdir()
        else:
            invoke(group, directory)


def prepare(package, probe, output):
    original = ufs['inventory'](package)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'private'
        subprocess.run(['cp', '-cR', package, stage], check=True)
        checks = stage/'tree/checks251'
        checks.mkdir()
        fixtures(checks, package/'tree')
        shutil.copyfile(here/'odf-suite251.sh', checks/'run.sh')
        native = checks/'check-native-font251'
        shutil.copyfile(probe, native)
        if native.read_bytes()[:6] != b'\x7fELF\x01\x02' or native.read_bytes()[18:20] != b'\x00\x02':
            raise ValueError('expected 32-bit big-endian SPARC executable')
        native.chmod(0o755)
        expected = original.copy()
        for name in names + ['run.sh', native.name]:
            data = (checks/name).read_bytes()
            expected['checks251/'+name] = sha256(data).hexdigest(),len(data),name == native.name
        sums = stage/'SHA256SUMS'
        sums.write_text(''.join(expected[n][0]+'  '+n+'\n' for n in sorted(expected)))
        ufs['verify'](expected, ufs['inventory'](stage))
        print(sha256(sums.read_bytes()).hexdigest(), 'private manifest')
        stage.rename(output)


def verify(serial, output):
    lines = serial.read_bytes().splitlines()
    events = [s for s in lines if s.startswith(b'fixture251 ')]
    remaining = set(['native', *names])
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'saved'
        stage.mkdir()
        for begin, done in zip(events[::2], events[1::2], strict=True):
            name = begin.split()[-1].decode('ascii')
            remaining.remove(name)
            if (begin != ('fixture251 begin '+name).encode() or
                    done != ('fixture251 done '+name).encode()):
                raise ValueError((begin, done))
            body = lines[lines.index(begin)+1:lines.index(done)]
            if name == 'native':
                if not any(line.startswith(b'Motif list batches,') and line.endswith(b'release passed')
                           for line in body):
                    raise ValueError('missing native completion')
                continue
            launches = [s for s in body if s.startswith(b'launch251 ')]
            if len(launches) != 1 or not re.fullmatch(
                    b'launch251 --norestore fresh '+name[-3:].encode()+b' [0-9]+ private', launches[0]):
                raise ValueError('missing or unexpected launch '+name)
            header = ('begin 600 '+name).encode()
            if body.count(header) != 1 or body.count(b'end') != 1:
                raise ValueError('missing or duplicate transfer '+name)
            payload = body[body.index(header)+1:body.index(b'end')]
            if not payload or payload[-1] not in (b' ', b'`') or any(
                    not s or not 33 <= s[0] <= 77 for s in payload[:-1]):
                raise ValueError('invalid transfer '+name)
            (stage/name).write_bytes(b''.join(map(decode, payload[:-1])))
        if remaining:
            raise ValueError(('missing', sorted(remaining)))
        fixtures(stage)
        stage.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(required=True)
    for action, fields in [(prepare, ('package','probe')), (verify, ('serial',))]:
        command = actions.add_parser(action.__name__)
        command.set_defaults(action=action)
        for field in (*fields, 'output'):
            command.add_argument(field, type=Path)
    args = vars(parser.parse_args())
    if args['output'].exists() or args['output'].is_symlink():
        parser.error('choose a new output directory')
    args.pop('action')(**args)
