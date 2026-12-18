"""Build and audit a private dispatch library for the fixed Solaris package."""
from pathlib import Path
import hashlib
import os
import re
import subprocess as sp
import sys
import tempfile

inventory = Path(sys.argv[1]).resolve()
expected = sys.argv[2]  # SHA-256 of the unmodified staged library
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
import desktop251 as desk  # changes cwd to /tmp/check

lib = 'libepoxy.so'
out = Path(tempfile.mkdtemp(prefix='epoxy251.'))
print(out, flush=True)
source = Path('/tmp/check/workdir/UnpackedTarball/epoxy')
original = Path(desk.liblists[lib]).read_text().split()
keep = set()
exports = set()
for line in inventory.read_text().splitlines():
    owner, kind, name = line.split()
    if owner == lib and kind == 'D':
        exports.add(name)
    elif name.startswith('epoxy_'):
        keep.add(name)  # include overlapping definitions
assert keep and keep <= exports and all(re.fullmatch(r'epoxy_\w+', k) for k in keep)

def build(variant):
    dest = out / variant
    if desk.link(lib, dest):
        raise RuntimeError((desk.logs / lib).read_text()[-1200:])
    path = dest / lib
    sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', path], check=True)
    return path

def inspect(path):
    def elf(flag):
        return sp.check_output(['readelf', '-W', flag, path], text=True)
    defined, imports = {}, set()
    for line in elf('--dyn-syms').splitlines():
        fields = line.split()
        if len(fields) < 8 or fields[4] == 'LOCAL' or not fields[0][:-1].isdigit():
            continue
        if fields[6] == 'UND':
            imports.add(fields[7])
        else:
            defined[fields[7]] = (fields[3:6], fields[2] if fields[3] == 'OBJECT' else None)
    deps = re.findall(r'\((?:NEEDED|SONAME)\).*?\[(.*?)\]', elf('-d'))
    print(path.parent.name, path.stat().st_size, 'bytes', elf('-r').count('R_SPARC_'), 'relocations')
    return defined, imports, deps

control = build('control')
assert hashlib.sha256(control.read_bytes()).hexdigest() == expected
before, old_imports, old_deps = inspect(control)
assert set(before) == exports
for stem in ('gl_generated_dispatch', 'glx_generated_dispatch'):
    obj = out / (stem + '.o')
    index, = [i for i, p in enumerate(original) if Path(p).name == obj.name]
    sp.run([desk.cc, '-mcpu=v7', '-mtune=cypress', '-Os', '-fPIC', '-fvisibility=hidden',
            '-fstack-protector-strong', '-ffunction-sections', '-fdata-sections',
            '-DNDEBUG', '-DSUN', '-DSUN4', '-DSYSV', '-D__EXTENSIONS__', '-D_REENTRANT',
            '-DUNX', '-DUNIX', '-DSST_SOLARIS7', '-std=gnu11', '-Wno-error=implicit-int',
            '-I/src/include', '-I/tmp/check/config_host', '-I/tmp/epoxy-compat',
            '-I' + str(source / 'include'), '-I' + str(source / 'src'),
            '-isystem', '/opt/sysroot-build/usr/openwin/include',
            '-c', source / 'src' / (stem + '.c'), '-o', obj], check=True)
    original[index] = str(obj)
desk.liblists[lib] = out / 'objects.list'
desk.liblists[lib].write_text('\n'.join(original) + '\n')
script = out / 'exports.map'
script.write_text('{ global: ' + '; '.join(sorted(keep)) + '; local: epoxy_gl*; };\n')
desk.flags = [*desk.flags, '-Wl,--gc-sections,--version-script=' + str(script)]
after, imports, deps = inspect(build('limited'))
assert deps == old_deps and imports <= old_imports
assert keep <= after.keys() <= before.keys()
assert all(after[k] == before[k] for k in after)
assert all(k.startswith('epoxy_gl') for k in before.keys() - after.keys())
print('Retained', len(keep), 'package references')
