# SPDX-License-Identifier: MPL-2.0
"""Compile the three native import paths in a disposable Solaris replay directory."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy
import shlex
import subprocess

def compile_editors(src, output, ops):
    units = {module: module+'/source/filter/xml/'+stem
             for module, (_, _, stem, _, _) in ops['editors'].items()}
    work = Path('/tmp/check/workdir')
    args = ['bash','/out/make.sh','-n','verbose=t']
    for unit in units.values():
        args.extend(['-W',str(src/(unit+'.cxx'))])
    libraries = Path('/tmp/desktop251-local/stock251/members').read_text().split()
    for lib in libraries+['libswlo.so','libsclo.so','libsdlo.so']:
        args.extend(['-o',str(work/'Headers/Library'/lib)])
    for folder in [work/'ExternalProject',src/'external']:
        for item in folder.iterdir():
            args.extend(['-o',str(work/'ExternalProject'/item.name/'build')])
    args.extend(['Library_sw','Library_sc','Library_sd'])
    with (output/'commands').open('x') as log:
        subprocess.run(args,stdout=log,check=True,cwd=output)
    lines = (output/'commands').read_text().splitlines()
    for path, text in ops['generate'](src).items():
        if path.parts[0] in units:
            target = output/'changed'/path
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('x') as stream:
                stream.write(text)

    def build(module):
        unit = units[module]
        line, = [s for s in lines if ' -c $S/'+unit+'.cxx ' in s]
        command = line[line.index('sparc-sun-solaris2.7-g++ '):]
        for var, folder in [('S',src),('W',work),('B',work.parent),('I',work.parent/'instdir')]:
            command = command.replace('$'+var+'/',str(folder)+'/')
        flags = shlex.split(command)
        old = work/'CxxObject'/(unit+'.o')
        obj = flags.index('-o')+1
        source = flags.index('-c')+1
        if (flags[obj]!=str(old) or flags[source]!=str(src/(unit+'.cxx')) or
                '-fPIC' not in flags or set(flags) & {'&&','-MD','-MMD','-MF'}):
            raise ValueError(unit)
        prior = Path('/tmp/modules57/split')/(unit+'.o')
        if prior.is_file():
            flags.append('-ffunction-sections')
        else:
            prior = old
        hashes = [sha256(prior.read_bytes()).hexdigest()]
        for mode in ['control','trial']:
            new = output/mode/(unit+'.o')
            new.parent.mkdir(parents=True,exist_ok=True)
            flags[obj] = str(new)
            if mode=='trial':
                flags[source] = str(output/'changed'/(unit+'.cxx'))
                flags[1:1] = ['-I'+str(output/'changed'/module/'inc'),
                              '-I'+str((src/unit).parent)]
            subprocess.run(flags,check=True,cwd=src)
            hashes.append(sha256(new.read_bytes()).hexdigest())
        if hashes[1]==hashes[2]:
            raise ValueError(('stale editor object',unit))
        print(prior,*hashes,flush=True)
        return hashes

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(build,units))
    if any(row[0]!=row[1] for row in results):
        raise ValueError('review editor control identity before relinking')


if __name__ == '__main__':
    ops = runpy.run_path(str(Path(__file__).resolve().parent.parent/'odf-services.py'))
    compile_editors(Path('/src'),Path.cwd(),ops)
