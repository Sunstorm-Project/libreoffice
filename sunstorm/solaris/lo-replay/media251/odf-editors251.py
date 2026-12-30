# SPDX-License-Identifier: MPL-2.0
"""Rebuild native ODF import with the exact private UNO headers of the editor links."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here.parent/'odf-services.py'))
types = runpy.run_path(str(here/'type-desktop251.py'))
units = {module: module+'/source/filter/xml/'+stem
         for module, (_, _, stem, _, _) in ops['editors'].items()}


def compile_editors(output, private):
    src, build = Path('/src'), Path('/tmp/check')
    output.mkdir()
    table = types['desktop']['recipes'](set(units.values()), src, build, output/'commands', units)
    for path, text in ops['generate'](src).items():
        if path.parts[0] in units:
            target = output/'changed'/path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('x') as stream:
                stream.write(text)

    def compile_pair(module):
        stem = units[module]
        unit = (stem, None, 'stock+split' if module == 'sd' else 'stock')
        prior = private/'trial'/(stem+'.o')
        hashes = [sha256(prior.read_bytes()).hexdigest()]
        for mode in ['control','trial']:
            new = output/mode/(stem+'.o')
            new.parent.mkdir(parents=True,exist_ok=True)
            flags = types['command'](table,src,build,None,unit,new,private/'normal')
            if mode == 'trial':
                changed = output/'changed'
                flags[flags.index('-c')+1] = str(changed/(stem+'.cxx'))
                flags[1:1] = ['-I'+str(changed/module/'inc'), '-iquote', str((src/stem).parent),
                              f'-fmacro-prefix-map={changed}={src}']
            subprocess.run(flags,check=True,cwd=src)
            hashes.append(sha256(new.read_bytes()).hexdigest())
        if hashes[0]!=hashes[1] or hashes[1]==hashes[2]:
            raise ValueError(('review editor control or stale trial',stem,hashes))
        return '\t'.join([stem,*hashes])+'\n'

    with ThreadPoolExecutor(max_workers=2) as pool:
        (output/'objects.tsv').write_text(''.join(pool.map(compile_pair,units)))


def substitute(module, active, output, private):
    name = 'lib'+module+'lo.so'
    obj = units[module]+'.o'
    old, new = private/'trial'/obj, output/'trial'/obj
    if old.read_bytes() != (output/'control'/obj).read_bytes() or old.read_bytes()==new.read_bytes():
        raise ValueError(('stale ODF object',obj))
    folder = output/'links'/module
    folder.mkdir(parents=True)
    for suffix, boundary in [('.list', r'(?=\s|$)'), ('.ld', r'(?=\s*\()')]:
        path = name+suffix
        text = (active/path).read_text()
        changed, count = re.subn(r'(?<!\S)'+re.escape(str(old))+boundary,lambda _:str(new),text)
        if not count or (suffix=='.list' and count!=1) or str(old) in changed or str(new) in text:
            raise ValueError(('review ODF object placement',path,count))
        (folder/path).write_text(changed)
    return folder


if __name__ == '__main__':
    compile_editors(*(Path(arg).resolve(strict=False) for arg in sys.argv[1:]))
