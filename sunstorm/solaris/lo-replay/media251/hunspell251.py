"""Reproduce the SS2 spelling component before changing its private static archive."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
pinned = {
    'hunspell.cxx': 'd5c4db048f249b67576d08ca47bba67181cb0e35d1ac2aae8fad72703086b212',
    'hashmgr.cxx': '60e77d0c260c7c2e9345331a491ba88fcf8d3926f2d261807e0fe0fe6deb095a',
    'affixmgr.cxx': '09f82f2dece7b8ecd64bd4f3abc369f8382d22d905c892d767b3e4aafa2a9ef7',
    'filemgr.hxx': '290088d12fb35f5ce152ec3da84df8c8e9ed8282b3ef625e3951bb4dfe601b6f',
    'filemgr.cxx': '108902389fc97b90bd73e505983989618305118193d495752f2ac8fe69c9102e',
}
name = 'libspelllo.so'


def patched(src, out):
    for file, digest in pinned.items():
        if sha256((src/file).read_bytes()).hexdigest() != digest:
            raise ValueError('Review Hunspell changes against the new source: '+file)
        shutil.copyfile(src/file, out/file)
    sp.run(['patch', '-F', '0', '-p1', '-i', here/'hunspell251.patch'], cwd=out, check=True)
    return out/'hunspell.cxx'


def build(standard, out):
    out.mkdir()
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    os.environ.pop('SST251_SHARED_UNWIND', None)
    import desktop251 as desk
    orig, = [p for p in desk.archives if 'hunspell' in str(p)]
    src = orig.parent.parent.resolve()
    index = desk.archives.index(orig)
    runtime = standard/'shared/libstdc++.so.6'
    flags = desk.flags
    copy = out/'configured'
    shutil.copytree(src.parents[1], copy, symlinks=True)
    private = copy/'src/hunspell'
    for rev in ('baseline', 'candidate'):
        work = out/rev
        work.mkdir()
        if rev == 'candidate':
            patched(src, private)
        objects = [p.stem for p in sorted(src.glob('*.cxx')) if (src/(p.stem+'.lo')).exists()]
        if not set(Path(p).stem for p in pinned) <= set(objects):
            raise ValueError('Missing private Hunspell object')
        sp.run(['make', '-j2', *('-W'+o+'.cxx' for o in objects),
                *(o+'.lo' for o in objects)], cwd=private, check=True)
        if rev == 'baseline':
            for obj in objects:
                sp.run(['cmp', src/(obj+'.o'), private/(obj+'.o')], check=True)
        local = work/orig.name
        shutil.copyfile(orig, local)
        sp.run(['sparc-sun-solaris2.7-ar', 'rs', local, *(o+'.o' for o in objects)],
               cwd=private, check=True)
        desk.archives[index] = local
        for mode in ('control', 'shared'):
            dest = work/mode
            desk.logs = dest/'logs'
            desk.logs.mkdir(parents=True)
            desk.flags = flags
            os.environ.pop('SST251_SHARED_UNWIND', None)
            if mode == 'shared':
                desk.flags = [*flags, '-Wl,-T,'+str(here/'readonly-frames251.ld')]
                os.environ['SST251_SHARED_UNWIND'] = str(runtime)
            if desk.link(name, dest):
                raise RuntimeError((desk.logs/name).read_text())
            sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', dest/name], check=True)
            print(mode, rev, sha256((dest/name).read_bytes()).hexdigest(), flush=True)
            if rev == 'baseline':
                sp.run(['cmp', standard/mode/name, dest/name], check=True)


def validate(folder, standard, installed, image, require):
    """Bind both control and shared builds to the replay that reproduced them."""
    import runpy
    frames = runpy.run_path(str(here/'check-readonly-frames251.py'))
    contract = runpy.run_path(str(here/'shared-unwind251.py'))['contract']
    expected = {
        'control': ('26f16f850da18cb03576343fef3afdf06e4e0f2d37a94c2040fd7ecd50b0638b',
                    '6a3b4a43dc4ba6dfa5b85781a69623844703a1f38d12cfe0a958d5ef9c0c40a0'),
        'shared': ('0707efd222bb2602cf88d064c3b79a50fcbd84e4302cd806660eafdf0e1d13c7',
                   '07ba4d071368d56b8a5be6b44e3b61555506a47920821bb0f8b0668d362c6341'),
    }
    require(installed.read_bytes() == (standard/'shared'/name).read_bytes(),
            'unexpected preexisting spelling service')
    for mode, pair in expected.items():
        pair_paths = (standard/mode/name, folder/mode/name)
        blobs = [p.read_bytes() for p in pair_paths]
        require(tuple(sha256(b).hexdigest() for b in blobs) == pair,
                ('review spelling link', mode))
        before, after = map(image, pair_paths)
        require(all(getattr(before, key) == getattr(after, key)
                    for key in ('needed', 'defs', 'refs', 'weak_refs')), ('spelling ABI', mode))
        a, b = map(frames['Elf'], blobs)
        require(contract(a) == contract(b), ('spelling exports', mode))
        if mode == 'shared':
            frames['normalized'](b, True)


if __name__ == '__main__':
    base, output = [Path(s).resolve() for s in sys.argv[1:]]
    build(base, output)
