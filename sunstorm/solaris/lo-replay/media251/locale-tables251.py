"""Separate generated sorting, index and conversion data from core text services."""
from collections import defaultdict
from pathlib import Path
import re
import subprocess
import sys

groups = {
    'sorttw': ('collator_zh_TW_',),
    'sortzh': ('collator_zh_',),
    'sortja': ('collator_ja_',),
    'sortother': ('collator_',),
    'indexko': ('indexdata_ko_', 'ko_phonetic'),
    'indexzh': ('indexdata_zh_', 'zh_pinyin', 'zh_zhuyin'),
    'convertko': ('hhc_char',),
    'convertzh': ('stc_char', 'stc_word'),
}
pool = 'libi18npoollo.so'


def libraries():
    return {'libsst'+k+'.so': 'sst_'+k+'_v1' for k in groups}


def generate(work, out):
    files = (work/'LinkTarget/Library'/f'{pool}.objectlist').read_text().split()
    sets = defaultdict(list)
    kept = []
    for item in files:
        obj = Path(item)
        if '/GenCxxObject/CustomTarget/i18npool/' not in item:
            kept.append(item)
            continue
        group = next((k for k, prefixes in groups.items() if obj.stem.startswith(prefixes)), None)
        if not group:
            raise ValueError(item)
        sets[group].append(obj)
    if sets.keys() != groups.keys():
        raise ValueError(sets.keys())
    code = ['''#include <sal/types.h>
#include <textconversion.hxx>
#include <osl/module.hxx>
#include <com/sun/star/uno/RuntimeException.hpp>
namespace { void localeAnchor251() {} }
''']
    functions = set()
    for group, objects in sets.items():
        entries = []
        for obj in sorted(objects):
            src = work/'CustomTarget/i18npool'/obj.parent.name/(obj.stem+'.cxx')
            text = src.read_text()
            decls = re.findall(r'^\s*((?:const )?[\w:]+\**)\s+(get\w+)\(([^)]*)\)', text, re.M)
            syms = subprocess.check_output(['sparc-sun-solaris2.7-nm','-g','--defined-only',obj],
                                           text=True)
            defs = {l.split()[-1] for l in syms.splitlines() if ' T ' in l}
            if not defs or defs != {name for _, name, _ in decls} or defs & functions:
                raise ValueError((obj, defs, decls))
            functions.update(defs)
            entries.extend(decls)
        lib = 'libsst'+group+'.so'
        entry = libraries()[lib]
        declarations = ''.join(f'extern "C" {typ} {name}({arg});\n' for typ,name,arg in entries)
        fields = ''.join(f'    decltype(&{name}) p_{name};\n' for _,name,_ in entries)
        table = declarations + f'struct Table_{group} {{\n{fields}}};\n'
        init = ', '.join('&'+name for _,name,_ in entries)
        (out/(group+'.cxx')).write_text('''#include <sal/types.h>
#include <textconversion.hxx>
''' + table + f'''
extern "C" SAL_DLLPUBLIC_EXPORT const Table_{group}* {entry}() {{
    static const Table_{group} api = {{ {init} }};
    return &api;
}}
''')
        (out/(group+'.list')).write_text('\n'.join(map(str, objects))+'\n')
        (out/(group+'.map')).write_text('{ global: '+entry+'; local: *; };\n')
        # Pointers escape the getter and can be cached by several services.
        # Keep a single module handle per group after successful resolution.
        invalid = ' || '.join('!p->p_'+name for _,name,_ in entries)
        code.append(table + f'''
static const Table_{group}& load_{group}() {{
    static auto const* const api = [] {{
        osl::Module m;
        if (!m.loadRelative(localeAnchor251, "{lib}", SAL_LOADMODULE_NOW))
            throw css::uno::RuntimeException(u"Cannot load {lib}"_ustr);
        auto factory = reinterpret_cast<const Table_{group}* (*)()>(
            m.getFunctionSymbol("{entry}"));
        auto p = factory ? factory() : nullptr;
        if (!p || {invalid})
            throw css::uno::RuntimeException(u"Incomplete {lib}"_ustr);
        m.release();
        return p;
    }}();
    return *api;
}}
''')
        for typ, name, arg in entries:
            if arg and not re.fullmatch(r'sal_Int(?:16|32)\s*&\s*(?:count|max_index)',arg):
                raise ValueError(arg)
            value = arg.split('&')[-1].strip()
            code.append(f'extern "C" {typ} {name}({arg}) {{ return load_{group}().p_{name}({value}); }}\n')
    (out/'dispatch.cxx').write_text(''.join(code))
    (out/'pool.list').write_text('\n'.join(kept+[str(out/'dispatch.o')])+'\n')
    print(len(functions), 'getters in', len(sets), 'independent data providers')


if __name__ == '__main__':
    generate(Path('/tmp/check/workdir'), Path.cwd())
