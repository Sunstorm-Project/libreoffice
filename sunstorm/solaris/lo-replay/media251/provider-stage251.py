# SPDX-License-Identifier: MPL-2.0
"""Install a matched deferred-provider link before any address specialization."""
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import tempfile

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-provider-split251.py'))
plan, resident, require = (audit[k] for k in ('plan','stage','require'))
uno = runpy.run_path(str(here/'uno-batch251.py'))
helper = uno['helper']
main = resident['main']
registry = plan['registry']


class Providers:
    def __init__(self, bundle, kit, received, inputs):
        self.bundle = bundle
        self.source = bundle/'program'
        self.owners = bundle/'owners'
        self.control = inputs/'desktop/trial'/main
        self.validate()
        require(uno['digest'](kit/'SHA256SUMS') ==
                '7af1a0c372550aabe28f8157494b58db69e30cc974a67ef583bcb767371f5340'
                and uno['digest'](received/'desktop/objects.tsv') ==
                '6b4b8b250914bbdeda78a9b7c4b7612a1359f11403d547ddc11e8e8f0e54094b'
                and uno['digest'](self.control) ==
                '0b5b3ae65e999b83834d313da114bcadd68d2aec3ead0df6f26bf06236f3b927',
                'provider link belongs to a different desktop')
        links = bundle/'links'
        for mode in ('baseline',*uno['modes']):
            uno['compare'](inputs/'runtime/registry'/mode/helper, links/mode/helper,
                           mode != 'baseline')
        uno['compare'](links/'shared'/helper,self.source/helper,False)
        uno['shared']['verify_services'](links,uno['Image'],require,[helper])
        runpy.run_path(str(here/'constant-owners251.py'))['verify'](self.source/main,self.owners)

    def validate(self):
        files = runpy.run_path(str(here/'suite-batch251.py'))['manifest'](self.bundle)
        require(sha256(files.encode()).hexdigest() ==
                'f0e89e48af4f7a54dd3fd209e02ec90cca23cea047cb43268e4de73772316e07',
                'unreviewed provider build')

    def install(self, args, out, paths, replace, control):
        root = out/uno['program']
        def put(name, data):
            replace(out,paths,uno['program']/name,data)
        # Capture the validated old adapter and constructor table without
        # installing fixed editor addresses for the wrong executable.
        with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
            prior = Path(scratch)
            (prior/'services').mkdir()
            for name in (registry,'libtklo.so','libsvtlo.so'):
                shutil.copyfile(root/name,prior/name)
            for name in (main,resident['core']):
                (prior/name).write_bytes(control[name])
            require(plan['partition']((prior/registry).read_bytes(),plan['inventory']())
                    == (self.source/registry).read_bytes(), 'wrong office registry')
            for name in (registry,main,resident['core']):
                put(name,(self.source/name).read_bytes())
            for name in plan['inventory']():
                rel = uno['program']/name
                require(rel not in paths and not (out/rel).is_symlink(),rel)
                with (out/rel).open('xb') as stream:
                    stream.write((self.source/name).read_bytes())
                (out/rel).chmod(0o755)
                paths[rel] = uno['digest'](out/rel)
                require(paths[rel]==uno['digest'](self.source/name),rel)
            exe = resident['Executable']((root/main).read_bytes())
            targets = resident['targets'](exe)
            clients = []
            for name in resident['apps']:
                client = resident['bind_module'](resident['rel']['read_image'](root,name),targets)
                put(name,client.b)
                clients.append(client)
            put(main,resident['arrange'](exe,clients).b)
            audit['check'](prior,root,args.sdk)


def collect(link, links, dest):
    """Collect the split link and the four matching registry helper builds."""
    require(not dest.exists() and not dest.is_symlink(),'use a fresh bundle directory')
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        root = Path(scratch)/'bundle'
        program = root/'program'
        (program/'services').mkdir(parents=True)
        for name in (main,resident['core'],registry,*plan['inventory']()):
            shutil.copyfile(link/name,program/name)
        for mode in ('baseline',*uno['modes']):
            folder = root/'links'/mode
            folder.mkdir(parents=True)
            shutil.copyfile(links/mode/helper,folder/helper)
        shutil.copyfile(root/'links/shared'/helper,program/helper)
        # The split changes text and constant ownership. Generate a new
        # reduced attribution map without modifying the compiler output.
        work = Path(scratch)/'link'
        work.mkdir()
        for name in (main,'exec.map'):
            (work/name).symlink_to((link/name).resolve(strict=True))
        digest, rows = runpy.run_path(str(here/'class-map251.py'))['rows'](work)
        with (work/'class.link').open('x') as stream:
            print(digest,'-',file=stream)
            for pos,size,obj,_ in rows:
                print(f'0x{pos:08x} 0x{size:x} {obj}',file=stream)
        runpy.run_path(str(here/'constant-owners251.py'))['export'](work,root/'owners')
        files = runpy.run_path(str(here/'suite-batch251.py'))['manifest'](root)
        print('provider bundle for review',sha256(files.encode()).hexdigest())
        root.rename(dest)


if __name__=='__main__':
    import sys
    collect(*(Path(arg).absolute() for arg in sys.argv[1:]))
