#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Compare the integrated Weld and toolbar transfer to the sealed 743 build."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

here = Path(__file__).resolve().parent
media = here.parent/'media251'
core = runpy.run_path(str(here/'core.py'))
stage = runpy.run_path(str(media/'stage-integrated251.py'))
require, image = stage['require'], stage['audit']['Image']
digest = core['digest']
plugin = 'libvclplug_genlo.so'
menu = 'objects/overlay/0408/menubarwindow251.o'
builder = 'objects/overlay/0667/motif-builder251.o'


def inventory(root):
    return {str(p.relative_to(root)): (digest(p),p.stat().st_mode & 0o111)
            for p in root.rglob('*') if p.is_file() and
            not (p.parent == root and p.suffix == '.log')}


def compare(before, after, allowed):
    a,b = inventory(before),inventory(after)
    require(a.keys()==b.keys(),('different inventories',a.keys()^b.keys()))
    altered = sorted(k for k in a if a[k]!=b[k])
    print('Changed',before.name,altered,flush=True)
    require(set(altered)<=allowed,('unrelated changes',set(altered)-allowed))
    require(all(a[k][1]==b[k][1] for k in altered),'changed execute bits')


def objects(root):
    rows = {}
    for line in (root/'desktop/objects.tsv').read_text().splitlines():
        old,new,name = line.split('\t')
        require(name not in rows,('duplicate object',name))
        rows[name]=(old,new)
    return rows


def review(kit, result, tmp):
    inputs = kit.parent
    baseline = result.parent/'motif743'
    archive = baseline/'transfer.tar'
    require(digest(archive)=='3784979d657e45d0d9ba33e5fde3e368478306aadeb34cf4eebfc874d9d710eb',
            'wrong archived transfer')
    # Four SPARC ADD instructions in main exchange source registers.
    # Reconstruct the entire new probe from the pinned original, including
    # the destination, opcode and every other byte of the ELF file.
    original = baseline/'font-check'
    require(digest(original)=='635fbe60cbaa1aac23b588087cc732b2809b76c0a131a8d1248151e920ea8bd4','changed reference font probe')
    probe = bytearray(original.read_bytes())
    for offset in (7420,7432,7496,7520):
        word = int.from_bytes(probe[offset:offset+4],'big')
        require(word & 0xc1f82000 == 0x80000000,'expected register ADD')
        swap = ((word >> 14) ^ word) & 31
        probe[offset:offset+4] = (word ^ (swap<<14) ^ swap).to_bytes(4,'big')
    require((result/'font-check').read_bytes()==probe,'changed Motif font probe')
    core['suite']['validate'](kit)
    pin = digest(kit/'SHA256SUMS')
    transfer = result/'work/transfer.tar'
    old,new = tmp/'reference',tmp/'candidate'
    core['unpack'](archive,old)
    core['unpack'](transfer,new)
    require((new/'REVISION').read_bytes()==(kit/'REVISION').read_bytes(),'wrong revision')
    first, *other = (new/'inputs.tsv').read_text().splitlines()
    base, *expected = (old/'inputs.tsv').read_text().splitlines()
    prefix = base.split('\t')[1]
    for filename in ('desktop-batch251.py','panel-batch251.py'):
        src = 'current/media251/'+filename
        location = prefix+'/'+src
        index, = [i for i,row in enumerate(expected) if row.split('\t')[1]==location]
        expected[index] = digest(kit/src)+'\t'+location
    require(first==pin+'\t'+prefix and other==expected,'different cross-build inputs')
    owners = {'owners/'+item for item in ('class.link','constants.gz','SHA256SUMS')}
    compare(old,new,owners | {'REVISION','inputs.tsv','desktop/objects.tsv','editors/SHA256SUMS',
            'panel/SHA256SUMS','panel/trial/'+plugin,
            'editors/desktop/control/soffice.bin','editors/desktop/trial/soffice.bin'})
    receipt = new/'desktop/objects.tsv'
    runpy.run_path(str(media/'desktop-batch251.py'))['verify_receipt'](receipt)
    a,b = objects(old),objects(new)
    require(b.keys()==a.keys()|{menu} and {k for k in a if a[k]!=b[k]}=={builder}
            and a[builder][0]==b[builder][0],'unexpected desktop object delta')
    plan = json.loads((kit/'placement/pool.json').read_text())
    for mode in ('control','trial'):
        key = Path('editors/desktop')/mode/'soffice.bin'
        require(digest(new/key)==plan['after'][mode],('unverified placement',mode))
        before,after = image(old/key),image(new/key)
        for attr in ('needed','defs','refs','weak_refs','soname'):
            require(getattr(before,attr)==getattr(after,attr),
                    ('changed desktop ABI',mode,attr))
    app = new/'editors/desktop/trial/soffice.bin'
    native = new/'panel/trial'/plugin
    sdk = [inputs/'toolchain'/n for n in ('dt/lib','openwin/lib','lib')]
    stage['motif_contract'](image(inputs/'inputs508/native'/plugin),image(native),sdk)
    require('strftime' in image(inputs/'toolchain/lib/libc.so.1').defs,'missing calendar format')
    for check in ('verify_toolbar_pair','verify_motif_pair'):
        args = (True,) if check=='verify_motif_pair' else ()
        stage[check](image(native).defs,app.read_bytes(),*args)
    bundle = result/'providers/bundle'
    def fingerprint(folder):
        return sha256(core['suite']['manifest'](folder).encode()).hexdigest()
    require(fingerprint(baseline/'bundle')==
            'adff1c650c01b0dc3488ed9cf1776bf75206d35c9a22476c73af4209ada54abd',
            'changed reference providers')
    compare(baseline/'bundle',bundle,owners | {'program/soffice.bin'})
    verify = runpy.run_path(str(media/'constant-owners251.py'))['verify']
    verify(app,new/'owners')
    verify(bundle/'program/soffice.bin',bundle/'owners')
    print(json.dumps(dict(kit=pin,transfer=digest(transfer),plugin=digest(native),
                          desktop=digest(app),objects=digest(receipt),providers=fingerprint(bundle)),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    kit,result = map(lambda s:Path(s).resolve(strict=True),sys.argv[1:])
    with tempfile.TemporaryDirectory(dir=result.parent) as folder:
        review(kit,result,Path(folder))
