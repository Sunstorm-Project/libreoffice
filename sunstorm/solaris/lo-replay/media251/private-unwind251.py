# SPDX-License-Identifier: MPL-2.0
"""Reuse the suite unwinder in the launch SAL and two demand-loaded providers."""
from pathlib import Path
import os
import subprocess
import sys

here = Path(__file__).resolve().parent
program = Path('libreoffice/program')
launch = Path('pipewake/libuno_sal.so.3')
targets = (launch, program/'libsstinteraction.so', program/'libsstcalendar.so')
runtime = 'libstdc++.so.6'
# Imports lost in the equivalent service links. Do not permit unrelated
# implementation changes to ride along with the unwinder.
removed = {'memcpy', 'memset', 'strlen', 'free', 'malloc', 'abort',
           'dl_iterate_phdr', '.div', '.urem', '.umul'}
weak = {'__wrap_pthread_mutex_lock', '__wrap_pthread_mutex_unlock', 'pthread_once'}


def commands(name, args, provider, output):
    # Replay the actual control link. Keep every startup object, version
    # script, wrap flag and dependency in its original position.
    args = list(map(str, args))
    if (name not in {p.name for p in targets} or len(args) < 4 or args[-2] != '-o'
            or not any('-z,text' in arg for arg in args)
            or not provider.is_absolute() or provider.name != runtime
            or not output.is_absolute() or not provider.is_file()
            or any('_Unwind_Resume' in arg for arg in args)):
        raise ValueError(('review private link', name))
    slot, = [i for i, arg in enumerate(args) if Path(arg).name == runtime and not arg.startswith('-')]
    args[slot] = str(provider)
    flags = [arg for arg in args if arg.endswith('/readonly-frames251.ld')]
    if len(flags) != int(name == launch.name):
        raise ValueError(('unexpected control frame layout', name))
    if flags:
        args.remove(flags[0])
    for mode in ('unwind', 'shared'):
        extra = ['-Wl,--wrap=_Unwind_Resume']
        if mode == 'shared':
            extra.append('-Wl,-T,'+str(here/'readonly-frames251.ld'))
        yield [args[0], *extra, *args[1:-1], str(output/mode/name)]


def build(name, args):
    provider = Path(os.environ['SST251_PRIVATE_RUNTIME'])
    output = Path(os.environ['SST251_PRIVATE_OUTPUT'])
    links = list(commands(name, args, provider, output))
    control = output/'control'/name
    control.parent.mkdir(parents=True, exist_ok=True)
    if control.exists():
        raise FileExistsError(control)
    strip = ['sparc-sun-solaris2.7-strip', '--strip-unneeded']
    subprocess.run([*strip, '-o', control, args[-1]], check=True)
    for cmd in links:
        path = Path(cmd[-1])
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            raise FileExistsError(path)
        subprocess.run(cmd, check=True)
        subprocess.run([*strip, path], check=True)


def stage(folder, out, paths, unwind, audit, replace):
    image, require = audit['Image'], audit['require']
    require(unwind['alias'] in image(out/program/runtime).defs, 'missing shared unwinder')
    for rel in targets:
        require((folder/'control'/rel.name).read_bytes() == (out/rel).read_bytes(),
                ('unmatched private control', rel))
    unwind['verify_services'](folder, image, require, [rel.name for rel in targets])
    for rel in targets:
        control, shared = out/rel, folder/'shared'/rel.name
        old, new = image(control), image(shared)
        require(runtime in old.needed and old.needed == new.needed and old.defs == new.defs
                and new.refs - old.refs == {unwind['alias']}
                and 'dl_iterate_phdr' in old.refs - new.refs and old.refs - new.refs <= removed
                and new.weak_refs <= old.weak_refs and old.weak_refs - new.weak_refs <= weak
                and shared.stat().st_size < control.stat().st_size, ('private client', rel))
    for rel in targets:
        replace(out, paths, rel, (folder/'shared'/rel.name).read_bytes())


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2:])
