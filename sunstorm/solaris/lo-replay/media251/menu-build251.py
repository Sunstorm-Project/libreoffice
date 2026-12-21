# SPDX-License-Identifier: MPL-2.0
"""Compile three SPARC framework units and prove unchanged controls first."""
from pathlib import Path
import shlex
import subprocess
import sys

here = Path(__file__).resolve().parent
cc = 'sparc-sun-solaris2.7-g++'


def run(out, manager, shared):
    out = out.resolve()
    old, new = out/'controls', out/'objects'
    old.mkdir()
    new.mkdir()
    source = Path('/src')
    fw = source/'framework'
    xml = Path('framework/source/fwe/xml/menudocumenthandler.cxx')
    wrapper = Path('framework/source/uielement/menubarwrapper.cxx')
    subprocess.run(['python3', here/'menu-plan251.py', source,
                    manager/'menubarmanager251.cxx', new], check=True)
    hdr = Path('uielement/rootitemcontainer.hxx')
    subprocess.run(['python3', here/'menu-rows251.py', source/xml, new/xml.name,
                    fw/'inc'/hdr, new/hdr], check=True)
    lines = (shared/'log3').read_text().splitlines()
    jobs = []
    for unit in (xml, wrapper):
        row, = [line for line in lines if ' -c $S/'+str(unit)+' ' in line]
        row = row[row.index(cc+' '):]
        for key, val in [('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                         ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')]:
            row = row.replace(key, val)
        args = shlex.split(row)
        if (args[args.index('-c')+1] != str(source/unit) or '-O2' not in args or
                '-fPIC' not in args or '&&' in args or any(a.startswith('-M') for a in args)):
            raise ValueError(('review command', unit))
        args.extend(['-ffunction-sections','-Os'])
        jobs.append((source/unit, shared/unit.with_suffix('.o'), args))
    # Reuse the exact flags of the measured 182 manager.
    flags = subprocess.check_output(['bash','-ec',
        'source <(head -8 /out/media251/native-ui251.sh); printf "%s\\0" "${flags[@]}"'])
    flags = flags.decode().split('\0')[:-1]
    unit = manager/'menubarmanager251.cxx'
    jobs.append((unit, unit.with_suffix('.o'),
                 [cc, '-I/src/framework/inc', *flags, '-I/src/framework/source/uielement',
                  '-UVCL_DLLIMPLEMENTATION', '-DFWK_DLLIMPLEMENTATION', '-ffunction-sections',
                  '-c', unit.name, '-o', 'menubarmanager251.o']))
    for dest in (old, new):
        for path, ref, args in jobs:
            target = dest/ref.name
            cwd = source
            cmd = args.copy()
            cmd[cmd.index('-o')+1] = str(target)
            if path == unit:
                cwd = manager if dest == old else new
            if dest == new:
                if path != unit:
                    cmd[cmd.index('-c')+1] = str(new/path.name)
                cmd[1:1] = ['-I'+str(new), '-I'+str(here), '-iquote', str(path.parent)]
            subprocess.run(cmd, cwd=cwd, check=True)
            if dest == old and target.read_bytes() != ref.read_bytes():
                raise ValueError(('menu control differs', path))
            print(dest.name, target.name, target.stat().st_size, flush=True)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
