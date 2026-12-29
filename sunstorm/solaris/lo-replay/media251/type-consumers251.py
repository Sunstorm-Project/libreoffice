# SPDX-License-Identifier: MPL-2.0
"""Group standard UNOIDL records by shared editor references at build time."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys
import os
import shutil
import subprocess

here = Path(__file__).resolve().parent
consumers = ('soffice.bin', 'libsclo.so', 'libswlo.so', 'libsdlo.so')
registry = 'types/offapi.rdb'


def hints(program, reference):
    receipt = (reference/'build508/SHA256SUMS').read_bytes()
    pin = runpy.run_path(str(here/'uno-batch251.py'))['prior']['build508/SHA256SUMS']
    if sha256(receipt).hexdigest() != pin:
        raise ValueError('unexpected editor reference')
    hashes = {key:h for h,key in (row.split('  ',1) for row in receipt.decode().splitlines())}

    def checked(root, key):
        path = root/key
        data = path.read_bytes()
        if path.is_symlink() or sha256(data).hexdigest()!=hashes['libreoffice/program/'+key]:
            raise ValueError('wrong input '+key)
        return data

    data = checked(reference/'program',registry)
    tables = runpy.run_path(str(here/'registry-layout251.py'))['directories'](data)
    names = {b'.'.join((*path,name)).decode('ascii')
             for path,(_,entries) in tables.items() for name,_,off in entries
             if data[off]&63==5}
    if len(names)!=1505:
        raise ValueError('review interface inventory')
    counts = dict.fromkeys(names,0)
    for key in consumers:
        binary = checked(program,key)
        # Name literals are only placement hints. Never infer that a
        # provider is absent or safe to discard from a missing spelling.
        used = set()
        for encoding in ('ascii','utf-16-be'):
            prefix = 'com.sun.star.'.encode(encoding)
            for match in re.finditer(re.escape(prefix), binary):
                start = match.start()
                text = binary[start:start+512].decode(encoding,errors='ignore')
                token = re.match(r'com\.sun\.star\.[A-Za-z0-9_.]+',text)
                if token and token[0] in names:
                    used.add(token[0])
        if not used:
            raise ValueError('missing type literals '+key)
        for name in used:
            counts[name]+=1
    return ''.join(f'{counts[name]} {name}\n' for name in sorted(names) if counts[name]>1)


def ordered(source, path):
    base = runpy.run_path(str(here/'type-layout251.py'))
    once = base['once']
    text = base['adapt'](source)
    groups = {}
    for line in path.read_text().splitlines():
        rank, name = line.split()
        if (rank not in ('2','3','4') or name in groups or
                not re.fullmatch(r'com\.sun\.star\.[A-Za-z0-9_.]+',name)):
            raise ValueError(line)
        groups[name]=rank
    if not groups:
        raise ValueError('empty placement')
    # Only the native build utility contains this table. Preserve module
    # order and all index entries, including names absent from the table.
    table = ''.join('        {u"'+k+'"_ustr, '+v+'},\n' for k,v in groups.items())
    text = once(text,'void leaves251(osl::File& file, Items251& map, bool interfaces)',
        '''static unsigned priority251(OUString const& name) {
    static const std::map<OUString, unsigned> shared = {
''' + table + '''    };
    auto it = shared.find(name);
    return it == shared.end() ? 1 : it->second;
}

void leaves251(osl::File& file, Items251& map, OUString const& prefix, unsigned phase)''')
    text = once(text,'''            (sort == unoidl::Entity::SORT_INTERFACE_TYPE) != interfaces)''',
        '''            (sort == unoidl::Entity::SORT_INTERFACE_TYPE
                ? priority251(prefix + i.first) : 0) != phase)''')
    text = once(text,'leaves251(file, i.second.module, interfaces);',
                'leaves251(file, i.second.module, prefix + i.first + ".", phase);')
    return once(text,'''    leaves251(file, items, true);
    leaves251(file, items, false);''',
        '''    for (unsigned priority : {4u, 3u, 2u, 1u, 0u})
        leaves251(file, items, OUString(), priority);''')


# Only these two files change. The other registry, its order and the
# original input receipt remain covered by the existing package manifest.
outputs = {Path('registry')/registry, Path('registry/output.sha256')}
profile_hash = '696fd205f05c11cd5252a5fbf0ceb8a011ab4ec3e521176b42c0ecd1e008fdc3'
result_hash = '547b62b157805c565d854bb9a3c4d9a719a607a1fe950fdf40add9b10d654cb0'


def validate(root):
    profile = root/'shared-types.list'
    if profile.is_symlink() or sha256(profile.read_bytes()).hexdigest()!=profile_hash:
        raise ValueError('unreviewed editor type placement')
    return profile


def prepare(root, archive):
    content = hints(archive/'build508/tree/libreoffice/program',root/'uno508')
    (root/'shared-types.list').write_bytes(content.encode('ascii'))
    validate(root)


def build(root, work):
    profile = validate(root)
    reference = root/'uno508'
    stock = runpy.run_path(str(here/'uno-batch251.py'))['package_inputs'](
        reference/'inputs508.sha256')
    # Recover the canonical inputs using the standard SDK. Refuse a
    # different writer or a changed provider before assigning priorities.
    original = work/'canonical-types'
    (original/'types').mkdir(parents=True)
    sdk = Path('/tmp/check/instdir_for_build')
    for name in ('types.rdb',registry):
        subprocess.run([sdk/'sdk/bin/unoidl-write',reference/'program'/name,original/name],
                       env=dict(os.environ,LD_LIBRARY_PATH=str(sdk/'program')),
                       check=True)
        if sha256((original/name).read_bytes()).hexdigest()!=stock[Path('base/libreoffice/program')/name]:
            raise ValueError('canonical type mismatch '+name)
    built = work/'ordered-types'
    subprocess.run(['bash',here/'type-layout-build251.sh',original,built,profile],check=True)
    prepared = built/'out'
    for key in ('input.sha256','types.rdb'):
        if sha256((prepared/key).read_bytes()).hexdigest()!=stock[Path('registry')/key]:
            raise ValueError('unexpected registry change '+key)
    if sha256((prepared/registry).read_bytes()).hexdigest()!=result_hash:
        raise ValueError('unreviewed interface placement')
    export = work/'types'
    lines = []
    for rel in sorted(outputs):
        target = export/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(prepared/rel.relative_to('registry'),target)
        lines.append(sha256(target.read_bytes()).hexdigest()+'  '+str(rel)+chr(10))
    (export/'SHA256SUMS').write_text(''.join(lines))


if __name__ == '__main__':
    source, profile = map(Path,sys.argv[1:])
    print(ordered(source.read_text(),profile),end='')
