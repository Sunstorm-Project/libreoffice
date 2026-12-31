# SPDX-License-Identifier: MPL-2.0
"""Produce independent SS2 comparison packages from one integrated host assembly."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
stage = runpy.run_path(str(here/'stage-integrated251.py'))
suite = runpy.run_path(str(here/'suite-batch251.py'))
editors = runpy.run_path(str(here/'editor-batch251.py'))
require, program, audit = (stage[k] for k in ('require','program','audit'))
digest = suite['digest']


def verify_catalog(tree):
    # The compiled lookup and the packaged en-US lists must describe
    # exactly the same commands, including duplicate keys and icon flags.
    registry = tree/'libreoffice/share/registry'
    table = subprocess.check_output([sys.executable,'-IB',here/'command-table251.py',registry])
    expected = runpy.run_path(str(here/'command-images251.py'))['table_hash']
    require(sha256(table).hexdigest() == expected, 'installed command catalog differs from desktop')


def inputs_manifest(inputs, batch, received, kit, providers=None):
    require((kit/'REVISION').read_bytes()==(received/'REVISION').read_bytes()
            and (received/'inputs.tsv').read_text().splitlines()[0].split('\t')[0]
                ==digest(kit/'SHA256SUMS'), 'build kit does not match returned files')
    recipes = here
    if providers:
        providers.validate()
        recipes = kit/'current/media251'
    runpy.run_path(str(recipes/'desktop-batch251.py'))['verify_receipt'](received/'desktop/objects.tsv')
    changes = batch['verify'](received/'startup',inputs,installed=True)
    editors['verify'](received/'editors',inputs,True)
    if (kit/'placement').is_dir():
        expected = json.loads((kit/'placement/links.json').read_text())['ordered']
        pool = kit/'placement/pool.json'
        if pool.is_file():
            plan = json.loads(pool.read_text())
            require(plan['before']==expected,'wrong string placement input')
            expected = plan['after']
        require(expected=={key.parent.name:digest(inputs/key) for key in editors['desktops']},
                'returned desktop differs from verified placement')
    plugin = 'libvclplug_genlo.so'
    key = Path('native')/plugin
    expected = digest(inputs/key)
    require(digest(received/'panel/trial'/plugin)==expected and
            (received/'panel/SHA256SUMS').read_text()==f'{expected}  trial/{plugin}\n',
            'panel transfer mismatch')
    changed = {*changes,*editors['desktops'],*editors['engines'],*editors['placed'],key}
    stock = batch['uno']['package_inputs'](kit/'uno508/inputs508.sha256')
    found = {}
    for f in sorted(inputs.rglob('*')):
        require(not f.is_symlink() and (f.is_file() or f.is_dir()),f)
        if f.is_file():
            with f.open('rb') as stream:
                h = sha256()
                for chunk in iter(lambda: stream.read(1024*1024),b''):
                    h.update(chunk)
            found[f.relative_to(inputs)] = h.hexdigest()
    require(found.keys()==stock.keys()|batch['additions'],'wrong input inventory')
    delta = {p for p,h in found.items() if stock.get(p)!=h}
    require(delta==changed,('unexpected combined input changes',delta^changed))
    return ''.join(f'{h}  {inputs.name}/{key}\n' for key,h in found.items())


class Capture:
    tags = ('plain','preclass','shared')

    def __init__(self, root, prior, order, sdk, providers=None):
        self.providers = providers
        self.root, self.prior, self.order, self.sdk = root, prior, order, sdk
        self.done = []

    def __call__(self, tag, out, paths):
        require(len(self.done)<len(self.tags) and tag==self.tags[len(self.done)],tag)
        pkg = self.root/tag
        pkg.mkdir()
        tree = pkg/'tree'
        # APFS clones remain independent when the next pass rewrites a DSO.
        subprocess.run(['cp','-cR',out,tree],check=True)
        (pkg/'SHA256SUMS').write_text(''.join(f'{h}  {p}\n' for p,h in paths.items()))
        audit['manifest'](pkg)
        audit['check'](tree,self.sdk)
        stage['check_canvas_pair'](tree/program,True)
        self.done.append(tag)
        if tag=='plain':
            order = self.root/'names.order'
            runpy.run_path(str(here/'desktop-names251.py'))['rebind'](
                self.prior, self.order, tree/program, order, cache=True,
                **({'providers':self.providers} if self.providers else {}))
            return order


def assemble(kit, received, inputs, dest, wait_service, bundle=None):
    require(not dest.exists() and not dest.is_symlink() and dest.parent==inputs.parent,
            'use a fresh output alongside the input directory')
    base = inputs.parent
    sdk = [base/'toolchain'/d for d in ('dt/lib','openwin/lib','lib')]
    batch = suite['validate'](kit)
    trace = kit/'trace-services251'
    diagnostic = trace.is_file()
    require(not diagnostic or trace.read_bytes()==b'diagnostic-only\n',
            'invalid service trace kit')
    helper = here/'prng/stage251.py'
    require(digest(helper)==digest(kit/'current/media251/prng/stage251.py'),
            'private service audit differs from build kit')
    policy = runpy.run_path(str(helper))
    require(digest(wait_service)==policy['trial'], 'expected verified private service')
    providers = None
    if bundle:
        providers = runpy.run_path(str(here/'provider-stage251.py'))['Providers'](
            bundle,kit,received,inputs)
    receipt = inputs_manifest(inputs,batch,received,kit,providers)
    with tempfile.TemporaryDirectory(dir=base) as scratch:
        root = Path(scratch)/'package'
        root.mkdir()
        (root/'inputs.sha256').write_text(receipt)
        final = root/'final'
        args = stage['arguments'](['ss2','--feature-tables',str(inputs),str(final),*map(str,sdk)],
                                  process_sampler=True,trace_services=diagnostic)
        args.providers = providers
        args.sortmenu = kit/'sortmenu.ui'
        require(digest(args.sortmenu)=='51658079e71d08dc1e46891521017c7dc38f715c6bfdec0930b33a49c9a026d0',
                'wrong shared sort menu')
        # The verified object inventory identifies which constructor profile
        # to expect. Never infer this from the count being checked.
        args.locale_discovery = any(
            line.endswith('\tobjects/svl/source/numbers/zforlist.o')
            for line in (received/'desktop/objects.tsv').read_text().splitlines())
        capture = Capture(root,base/'plain508/tree'/program,args.desktop_name_order,sdk,providers)
        stage['assemble'](args,capture=capture,wait_service=wait_service,cached_tables=True)
        for pkg in (final, *(root/tag for tag in capture.tags)):
            require(digest(pkg/'tree'/policy['daemon'])==policy['trial'],
                    ('incorrect private service',pkg))
        require(tuple(capture.done)==capture.tags,'missing comparison package')
        runpy.run_path(str(here/'constant-owners251.py'))['verify'](
            final/'tree'/program/'soffice.bin',providers.owners if providers else received/'owners')
        require(digest(final/'tree/libreoffice/share/config/images_colibre.zip')==
                digest(kit/'images_colibre.zip'),'installed Colibre archive differs from embedded index')
        # The sealed kit owns input verification. Run the same staged audit
        # with the host's ELF readers, including post-build verifier fixes.
        verifier = here/'startup-batch251.py'
        bundled = kit/'current/media251'/verifier.name
        # Only the explicit providers argument changes the startup audit
        # for the sealed 626 kit. Verify both sides of that transition.
        require(digest(verifier)==digest(bundled) or (providers and
                (digest(bundled),digest(verifier))==(
                'b375845b82e55e175d1e0b8247141d90ff24d1041599fa11f23197fea5aef1ed',
                'cfec6de15574c9d4f72b70dd324be76875cb7c9cf1ca8854c62c12a28d7d1967')),
                'startup audit differs from build kit')
        runpy.run_path(str(verifier))['staged'](kit,received/'startup',inputs,final/'tree',providers=providers)
        for path,token in ((program/'libuno_cppuhelpergcc3.so.3',b'uno251 end %u'),
                           (Path('watch251'),b'uno251 tick %u')):
            require((token in (final/'tree'/path).read_bytes())==diagnostic,
                    ('installed service recorder and sampler must match kit',path))
        verify_catalog(final/'tree')
        subprocess.run([sys.executable,'-IB',here/'check-launch251.py',final/'tree'],check=True)
        runpy.run_path(str(here/'check-shared-classes251.py'))['verify'](
            root/'preclass',root/'shared',*sdk,desktop_records=True,
            service_reads=args.service_reads,final=final)
        runpy.run_path(str(here/'check-self-calls251.py'))['compare'](
            root/'plain/tree',sdk,installed=final/'tree')
        runpy.run_path(str(here/'check-support-index251.py'))['optional_providers'](
            root/'plain',final/'tree')
        require(receipt==inputs_manifest(inputs,batch,received,kit,providers),'inputs changed while staging')
        if providers:
            runpy.run_path(str(here/'check-provider-split251.py'))['installed'](final/'tree'/program)
        root.rename(dest)


if __name__=='__main__':
    assemble(*(Path(arg).absolute() for arg in sys.argv[1:]))
