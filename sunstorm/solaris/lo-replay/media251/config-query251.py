# SPDX-License-Identifier: MPL-2.0
"""Avoid walking unrelated configuration interfaces on hot read paths."""
from pathlib import Path
import re
import sys

def apply(source):
    text = source.read_text()
    begin = text.index('css::uno::Any Access::queryInterface(')
    end = text.index('\n}', begin)
    old = text[begin:end]
    # cppu::queryInterface compares exact interface types, then wraps the
    # adjusted pointer using the requested UNO type. Keep every capability
    # check in place, including the group-only property interfaces.
    groups = list(re.finditer(r'res = cppu::queryInterface\(\s+aType, (.*?)\);', old, re.S))
    if len(groups) != 5:
        raise ValueError('review configuration query groups')
    code = old
    hot = []
    for index, names in ((1, ['beans::XMultiPropertySet', 'beans::XPropertySet']),
                         (0, ['container::XNameAccess', 'container::XHierarchicalNameAccess'])):
        group = groups[index]
        entries = group[1].split(',\n')
        if len(entries) != (6 if index else 12):
            raise ValueError('review configuration interface count')
        for name in names:
            cast = f'static_cast< css::{name} * >(this)'
            i, = [i for i, entry in enumerate(entries) if entry.strip()==cast]
            entries.pop(i)
            guard = ' && getNode()->kind() == Node::KIND_GROUP' if index else ''
            hot.append(f'''    if (aType == cppu::UnoType<css::{name}>::get(){guard}) {{
        auto value = {cast};
        return css::uno::Any(&value, aType);
    }}''')
        rest = ',\n'.join(entries).lstrip()
        code = code[:group.start(1)]+rest+code[group.end(1):]
    marker = '    css::uno::Any res(OWeakObject::queryInterface(aType));'
    if code.count(marker) != 1:
        raise ValueError('review weak interface lookup')
    code = code.replace(marker, '\n'.join(hot)+'\n'+marker)
    casts = r'static_cast< css::[a-z]+::\w+ \* >\(this\)'
    if sorted(re.findall(casts, old)) != sorted(re.findall(casts, code)):
        raise ValueError('changed configuration interface set')
    source.write_text(text[:begin]+code+text[end:])

if __name__ == '__main__':
    apply(Path(sys.argv[1])/'access.cxx')
