"""Split profiled XML and compression archive members for the private SPARC link."""
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys

edges = runpy.run_path(str(Path(__file__).with_name('data-order251.py')))
ar = 'sparc-sun-solaris2.7-ar'
cc = 'sparc-sun-solaris2.7-gcc'


def compile_member(plan, build, src, original, output):
    work = build/'workdir'
    source = str(original.relative_to(work/'GenCObject').with_suffix('.c'))
    fragment = ' -c $W/'+source+' '
    line, = [s for s in plan.splitlines() if fragment in s and cc+' ' in s]
    cmd = shlex.split(line.split(cc+' ', 1)[1].split('&&', 1)[0]
                      .replace('$W', str(work)).replace('$S', str(src)).replace('$B', str(build)))
    if cmd[cmd.index('-o')+1] != str(original) or '-mcpu=v7' not in cmd:
        raise ValueError(original)
    if any(arg.startswith('-M') for arg in cmd):
        raise ValueError('dependency generation enabled')
    cmd[cmd.index('-o')+1] = str(output)
    subprocess.run([cc, *cmd], cwd=src, check=True)
    if output.read_bytes() != original.read_bytes():
        raise ValueError(('control differs', original))
    subprocess.run([cc, *cmd, '-ffunction-sections', '-fdata-sections'], cwd=src, check=True)


def prepare(build, src, base, trace, out):
    out.mkdir()
    inputs = (base/'inputs').read_text().splitlines()
    order = (base/'order.ld').read_text()
    link = (base/'core.map').read_text(errors='replace')
    scores = {s: (int(m),) for s, m in (line.split() for line in trace.read_text().splitlines())}
    if not scores or any(m <= 0 or m & ~0xfffffffe for m, in scores.values()):
        raise ValueError('expected SPARC workload masks')
    objects = []
    for lib in ('expat', 'zlib'):
        rel = 'workdir/LinkTarget/StaticLibrary/lib'+lib+'.a'
        order = ''.join(row for row in order.splitlines(keepends=True)
                        if not row.strip().startswith(rel+':'))
        index, = [i for i, s in enumerate(inputs) if s == rel]
        archive = build/rel
        original = {Path(s).name: Path(s) for s in Path(str(archive)+'.objectlist').read_text().split()}
        members = re.findall('^'+re.escape(rel)+r'\(([\w.-]+\.o)\)$', link, re.M)
        if not members or len(set(members)) != len(members):
            raise ValueError((lib, members))
        flags = []
        for member in members:
            obj = original[member]
            flags.extend(['-W', str(build/'workdir'/obj.relative_to(build/'workdir/GenCObject').with_suffix('.c'))])
        plan = subprocess.check_output(['make', '-n', 'gb_FULLDEPS=', '-f', src/'Makefile.gbuild',
                                        'BUILDDIR='+str(build), 'SRCDIR='+str(src),
                                        *flags, 'StaticLibrary_'+lib, 'verbose=t'], cwd=build, text=True)
        new = out/archive.name
        shutil.copyfile(archive, new)
        paths = []
        for member in members:
            path = out/member
            if path.exists() or subprocess.check_output([ar, 'p', archive, member]) != original[member].read_bytes():
                raise ValueError(member)
            compile_member(plan, build, src, original[member], path)
            objects.append((str(new)+':'+member, path))
            paths.append(path)
        subprocess.run([ar, 'rs', new, *paths], check=True)
        if subprocess.check_output([ar, 't', new]) != subprocess.check_output([ar, 't', archive]):
            raise ValueError('member order changed')
        inputs[index] = str(new)
        print(lib, len(paths), 'identical controls', flush=True)
    masks = edges['references'](objects, scores)
    rows = []
    for obj, path in objects:
        for section in edges['order']['sections'](path)[2]:
            if not re.fullmatch(r'\.(?:text|rodata)\.[a-zA-Z0-9_.$]+', section):
                continue
            if re.search(r'\.(?:str\d+\.\d+|cst\d+)$', section):
                continue
            mask = scores.get(section[6:], (0,))[0] if section.startswith('.text.') else masks.get((obj, section), 0)
            if mask:
                rows.append((-mask.bit_count(), mask, obj, section))
    for group in ('.text', '.rodata'):
        items = [f'  {obj}({part})\n' for _, _, obj, part in sorted(rows) if part.startswith(group+'.')]
        header = group+' : {\n'
        if not items or order.count(header) != 1:
            raise ValueError(group)
        end = order.index('\n}', order.index(header))
        order = order[:end]+'\n'+''.join(items).rstrip()+order[end:]
        print(group, len(items), 'selectors')
    (out/'inputs').write_text('\n'.join(inputs)+'\n')
    (out/'order.ld').write_text(order)


if __name__ == '__main__':
    prepare(*(Path(p).resolve() for p in sys.argv[1:]))
