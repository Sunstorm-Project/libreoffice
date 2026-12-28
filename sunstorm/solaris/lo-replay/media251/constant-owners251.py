# SPDX-License-Identifier: MPL-2.0
"""Keep matched SPARC linker ownership outside the guest installation."""
import gzip
from hashlib import sha256
from pathlib import Path
import runpy
import shutil
import sys

here = Path(__file__).resolve().parent
core = runpy.run_path(str(here.parent/'ss2-16/core-traffic251.py'))
tables = runpy.run_path(str(here/'desktop-tables251.py'))
Executable = tables['words']['image']['stage']['Executable']
check = tables['check']
kinds = tables['kinds']


def category(section, part):
    suffix = part[len(section):].removeprefix('.local')
    for prefix, label in (('._ZTAXtlN3rtl','rtl-literal'), ('._ZTS','type-name'),
                          ('._ZTI','type-info'), ('._ZTV','vtable'), ('._ZTC','construction-vtable'),
                          ('._ZTT','vtt')):
        if suffix.startswith(prefix):
            return label
    return 'other'


def signature(image, section):
    return '%s %d %d %s' % (section, *image.sec[section][4:6], sha256(image.bytes(section)).hexdigest())


def export(link, target):
    exe = Executable((link/'soffice.bin').read_bytes())
    # Cross-check the text contributions against the exact map being reduced.
    digest, rows = runpy.run_path(str(here/'class-map251.py'))['rows'](link)
    expected = digest+' -\n'+''.join(f'0x{pos:08x} 0x{n:x} {obj}\n' for pos,n,obj,_ in rows)
    check((link/'class.link').read_text()==expected, 'different desktop link map')
    target.mkdir()
    shutil.copyfile(link/'class.link',target/'class.link')
    raw = []
    for section,obj,part,address,length,_ in tables['contributions'](link/'exec.map',exe):
        offset = address-exe.sec[section][3]
        raw.append(f'{section} {offset} {length} {category(section,part)} {obj}\n')
    header = ''.join(signature(exe,k)+'\n' for k in kinds)
    blob = gzip.compress((header+''.join(raw)).encode(),compresslevel=5,mtime=0)
    (target/'constants.gz').write_bytes(blob)
    (target/'SHA256SUMS').write_text(''.join(
        f'{sha256((target/name).read_bytes()).hexdigest()}  {name}\n'
        for name in ('class.link','constants.gz')))
    verify(link/'soffice.bin',target)


def read(image, source):
    # Include padding, merged pools and unassigned bytes explicitly.
    # A surviving COMDAT owner does not identify the runtime caller.
    exe = Executable(image)
    spans = []
    with gzip.open(source,'rt') as stream:
        for section in kinds:
            check(stream.readline()==signature(exe,section)+'\n','wrong constant image')
        end = {section:0 for section in kinds}
        def add(section, start, stop, label):
            base = exe.sec[section][4]
            spans.append((base+start,base+stop,(section,label)))
        for line in stream:
            section, pos, size, label, obj = line.split()
            start, length = int(pos), int(size)
            check(section in kinds and end[section]<=start<start+length<=exe.sec[section][5],
                  'overlap or out-of-range constant')
            if end[section]<start:
                add(section,end[section],start,'[unassigned]')
            add(section,start,start+length,label+'/'+obj.split('/objects/')[-1])
            end[section] = start+length
        for section in kinds:
            check(end[section]>0,'empty constant map')
            size = exe.sec[section][5]
            if end[section]<size:
                add(section,end[section],size,'[unassigned]')
    spans.sort()
    check(all(a[1]<=b[0] for a,b in zip(spans,spans[1:])), 'overlapping constant sections')
    return spans


def verify(executable, folder):
    check(not folder.is_symlink() and all(f.is_file() and not f.is_symlink() for f in folder.iterdir())
          and {f.name for f in folder.iterdir()}=={'class.link','constants.gz','SHA256SUMS'},
          'invalid desktop map transfer')
    check((folder/'SHA256SUMS').read_text()==''.join(
        f'{sha256((folder/name).read_bytes()).hexdigest()}  {name}\n'
        for name in ('class.link','constants.gz')), 'corrupt desktop map transfer')
    image = executable.read_bytes()
    _, text = core['layout'](image,folder/'class.link')
    spans = read(image,folder/'constants.gz')
    print(len(text),'text spans and',len(spans),'constant spans verified')


if __name__=='__main__':
    export(*map(Path,sys.argv[1:]))
