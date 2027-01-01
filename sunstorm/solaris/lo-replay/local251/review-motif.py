#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Compare the integrated toolbar interface against its sealed predecessor."""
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
    # Keep the original 743 -> 746 audit available for the pinned 746 kit.
    v4 = digest(kit/'SHA256SUMS')!='940dc4fccc378451d2f47a01d09ba9e0989cecbdf381a3c36cdb00d823ed253b'
    if not v4:
        require(core['suite']['manifest'](kit)==(kit/'SHA256SUMS').read_text(),'changed kit145')
    api = media if v4 else kit/'current/media251'
    contract = runpy.run_path(str(api/'stage-integrated251.py'))
    if v4:
        baseline = result.parent/'motif746'
        archive = baseline/'work/transfer.tar'
        require(digest(archive)=='9e8820a7d03d7e6a391b84db9cbaa844327414f88da98b64de52cf89d519ec29',
                'wrong 746 transfer')
        require(digest(baseline/'font-check')==
                '60b9f1ba64f8d52e5050d8e089938595c14bed51de03597ca568d1e5ef79d631',
                'changed 746 font probe')
        require(digest(result/'font-check')==core['font_probe'](digest(kit/'SHA256SUMS')),
                'changed native font probe for this kit')
    else:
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
    writer = {'editors/engine/'+mode+'/libswlo.so' for mode in ('raw','visible')}
    changes = writer | {'odf/objects.tsv'} if v4 else set()
    compare(old,new,owners | changes | {'REVISION','inputs.tsv','desktop/objects.tsv','editors/SHA256SUMS',
            'panel/SHA256SUMS','panel/trial/'+plugin,
            'editors/desktop/control/soffice.bin','editors/desktop/trial/soffice.bin'})
    receipt = new/'desktop/objects.tsv'
    runpy.run_path(str(api/'desktop-batch251.py'))['verify_receipt'](receipt)
    a,b = objects(old),objects(new)
    extra,changed = ('objects/overlay/2093/layoutmanager.o',{menu,builder}) if v4 else (menu,{builder})
    require(b.keys()==a.keys()|{extra} and {k for k in a if a[k]!=b[k]}==changed
            and all(a[k][0]==b[k][0] for k in changed),'unexpected desktop object delta')
    if v4:
        def editor_rows(folder):
            return (folder/'odf/objects.tsv').read_text().splitlines()
        unit = 'sw/source/uibase/app/apphdl'
        rows = editor_rows(new)
        row, = [s for s in rows if s.startswith(unit+'\t')]
        _,original,control,trial = row.split('\t')
        require(original==control=='85166665e539ded2768a167877013c4148dce296e30a5436eed666d92adeb55c'
                and trial=='76bd753540ca811e8e296a69487bd62db34099aa365497ae3b179e643816d4f6',
                'invalid Writer object receipt')
        rows.remove(row)
        if pin == 'd1218c6874089f2ddacae226328f3b238084e99f66b9349722a197a86d286606':
            # Recompiled independently from the options478 Writer headers.
            unit = 'sw/source/uibase/docvw/edtwin2'
            original = '8719f1fe48dc1a03e85b660c7a6828aaa5b75a642488181ffe937904dcd46725'
            trial = '403c8fe61edc6a9d5aa975630b6b88298956742c023a94283ace076c73fb025a'
            rows.remove('\t'.join((unit,original,original,trial)))
        require(rows==editor_rows(old),'unrelated editor object changes')
        for key in writer:
            require(digest(old/key)!=digest(new/key),('unchanged Writer link',key))
            before,after = image(old/key),image(new/key)
            for attr in ('needed','defs','refs','weak_refs','soname'):
                require(getattr(before,attr)==getattr(after,attr),('changed Writer ABI',key,attr))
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
    contract['motif_contract'](image(inputs/'inputs508/native'/plugin),image(native),sdk)
    require('strftime' in image(inputs/'toolchain/lib/libc.so.1').defs,'missing calendar format')
    for check in ('verify_toolbar_pair','verify_motif_pair'):
        args = (True,) if check=='verify_motif_pair' else ()
        contract[check](image(native).defs,app.read_bytes(),*args)
    bundle = result/'providers/bundle'
    def fingerprint(folder):
        return sha256(core['suite']['manifest'](folder).encode()).hexdigest()
    reference = baseline/'providers/bundle' if v4 else baseline/'bundle'
    require(fingerprint(reference)==
            ('994791c4b270a076ea348bc7767b28e4690723288af682b8d191e42c5ada761d' if v4 else
             'adff1c650c01b0dc3488ed9cf1776bf75206d35c9a22476c73af4209ada54abd'),
            'changed reference providers')
    compare(reference,bundle,owners | {'program/soffice.bin'})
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
