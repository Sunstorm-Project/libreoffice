# SPDX-License-Identifier: MPL-2.0
"""Rebuild all ODF enumeration arrays with the desktop and Writer profile flags."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
types = runpy.run_path(str(here/'type-desktop251.py'))
desktop = types['desktop']
maps = runpy.run_path(str(here/'xml-enums251.py'))


def rebuild(src, build, profile, sources, narrow, writer_list, out, jobs):
    counts = maps['producers'](src)
    writer = maps['writer']
    work, custom = desktop['inventory'](profile)
    names = [key for key, p in work.items() if p.parts[:2] == ('CxxObject','xmloff')]
    names += [key for key, unit in custom.items() if unit[0] in counts]
    units = types['units'](profile,names)
    plan = {key:unit for key,unit in units.items() if unit[0] in counts}
    wr = writer+'.o'
    if writer_list.read_text().split().count(str(build/'workdir/CxxObject'/wr)) != 1:
        raise ValueError('review Writer table input')
    plan[wr] = (writer,None,'stock')
    if len(plan) != len(counts) or {u[0] for u in plan.values()} != counts.keys():
        raise ValueError('review desktop XML input list')
    out.mkdir()
    maps['generate'](src,out/'include')
    recipes = desktop['recipes'](set(counts),src,build,out/'commands',['xo','sw'])

    def compile_pair(rel):
        unit = plan[rel]
        is_writer = rel == wr
        original = (build/'workdir/CxxObject' if is_writer else profile)/rel
        overlay = narrow/('editors' if is_writer else 'desktop')
        private = overlay/'normal' if (overlay/'trial'/rel).is_file() else None
        for mode in ('control','trial'):
            target = out/mode/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            args = types['command'](recipes,src,build,sources,unit,target,private)
            if mode == 'trial':
                args.insert(1,'-I'+str(out/'include'))
            subprocess.run(args,cwd=src,check=True)
            if (target.read_bytes() == original.read_bytes()) != (mode == 'control'):
                raise ValueError(('unexpected XML table object',rel,mode))

        # Require the compiler to prove every definition in this unit can
        # use constant initialization. Check the selected overlay source.
        idx = args.index('-c')+1
        source = Path(args[idx])
        text,n = re.subn(
            r'^([ \t]*)(?=[^\n;]*SvXMLEnum(?:String)?MapEntry<[^>\n]+>[^\n;]*\[\])',
            r'\1constinit ',source.read_text(),flags=re.M)
        if n != counts[unit[0]]:
            raise ValueError(('review XML array declarations',unit[0],n))
        proof = target.with_suffix('.cxx')
        proof.write_text(text)
        args[idx] = str(proof)
        args[1:1] = ['-fsyntax-only','-iquote',str(source.parent)]
        del args[args.index('-o'):args.index('-o')+2]
        args.remove('-c')
        subprocess.run(args,cwd=src,check=True)
        return rel

    with ThreadPoolExecutor(jobs) as pool:
        done = list(pool.map(compile_pair, sorted(plan)))
    (out/'objects').write_text(''.join(name+'\n' for name in done))
    print(len(done),'matched controls and rebuilt objects,',sum(counts.values()),'declarations')


if __name__ == '__main__':
    rebuild(*(Path(p).resolve() for p in sys.argv[1:-1]), int(sys.argv[-1]))
