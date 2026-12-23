# SPDX-License-Identifier: MPL-2.0
"""Avoid constructing unused form controls and allocating control property maps."""
from pathlib import Path
import re


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review control source', old))
    return text.replace(old, new)


def views(text):
    # A window adapter can exist only after addWindow received a container.
    # Removing one must never construct a peer, model or listener.
    text = once(text, '''    if ( pPageWindow )
        m_pImpl->removeWindow( pPageWindow->GetControlContainer() );''', '''    if (pPageWindow)
    {
        const auto& container = pPageWindow->GetControlContainer(false);
        if (container.is())
            m_pImpl->removeWindow(container);
    }''')
    return once(text, '        m_pImpl->removeWindow(rPageWindow.GetControlContainer() );',
                '''        const auto& container = rPageWindow.GetControlContainer(false);
        if (container.is())
            m_pImpl->removeWindow(container);''')


def properties(text):
    # Parse the existing declaration list. Unknown macro shapes, duplicate
    # names or IDs, and newly occupied ID ranges require explicit review.
    first = text.index('namespace {\n\nstruct ImplPropertyInfo')
    last = text.index('bool CompareProperties(', first)
    table = text.split('static const ImpPropertyInfoMap aImplPropertyInfos {', 1)[1].split('\n    };', 1)[0]
    rows = {}
    types = {}
    for line in table.splitlines():
        line = line.strip()
        if not line or line.startswith('//'):
            continue
        match = re.fullmatch(r'DECL_(DEP_)?PROP_([123])\s*\(\s*"(\w+)",\s*(\w+),\s*([^,]+),\s*([A-Z_, ]+)\s*\),?', line)
        if not match:
            raise ValueError(('review property declaration', line))
        dep, count, name, key, kind, attrs = match.groups()
        attrs = [a.strip() for a in attrs.split(',')]
        if int(count) != len(attrs) or name in rows or not name.isascii():
            raise ValueError(line)
        bits = ' | '.join('css::beans::PropertyAttribute::'+a for a in attrs)
        index = types.setdefault(kind.strip(), len(types))
        rows[name] = f'    {{ BASEPROPERTY_{key}, {bits}, {index}, {str(bool(dep)).lower()} }},'
    if len(rows) != 180 or len(types) != 26 or text[first:last].count('cppu::UnoType<type>::get()') != 5:
        raise ValueError('review control property table')
    names = '\n'.join(f'        u"{name}"_ustr,' for name in sorted(rows))
    data = '\n'.join(rows[name] for name in sorted(rows))
    getters = '\n'.join(f'        case {i}: return &cppu::UnoType<{kind}>::get();'
                        for kind, i in types.items())
    template = Path(__file__).with_name('control-properties251.inc').read_text()
    for token, section in [('NAMES', names), ('DATA', data), ('TYPES', getters)]:
        template = once(template, '@'+token+'@', section)
    return once(text[:first], '#include <unordered_map>', '#include <array>') + template + '\n' + text[last:]


def apply(src, out):
    for stem, transform in [('svx/source/form/fmview', views),
                            ('toolkit/source/helper/property', properties)]:
        rel = Path(stem+'.cxx')
        dest = out/rel
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open('x') as f:
            f.write(transform((src/rel).read_text()))
