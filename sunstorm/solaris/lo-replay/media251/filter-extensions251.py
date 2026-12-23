# SPDX-License-Identifier: MPL-2.0
"""Keep extension registrations together and read shared sequences as const."""
from pathlib import Path


def adapt(header, code):
    mark = '        mutable CacheItemRegistration m_lExtensions2Types;'
    if header.count(mark) != 1 or header.count('m_lExtensions2Types') != 1:
        raise ValueError('review filter extension directory')
    body = Path(__file__).with_suffix('.inc').read_text()
    # This type is private to FilterCache.
    header = header.replace(mark, '\n'.join('        '+s if s else '' for s in body.splitlines())
                            + '\n        ExtensionIndex251 m_lExtensions2Types;')
    if code.count('m_lExtensions2Types') != 5:
        raise ValueError('review extension index consumers')
    for begin, end, expected, new in [
        ('    CacheItemRegistration::const_iterator pExtReg', '    // <- SAFE',
         ['m_lExtensions2Types.find(sExtension)', 'aInfo.bMatchByExtension = true;',
          'rFlatTypes.push_back(aInfo);'],
         '''    m_lExtensions2Types.each(sExtension, [&](const OUString& type) {
        FlatDetectionInfo info;
        info.sType = type;
        info.bMatchByExtension = true;
        rFlatTypes.push_back(info);
    });

'''),
        ('            std::vector<OUString>& lTypesForExtension', '\n        }',
         ['m_lExtensions2Types[sNormalizedExtension]', '::std::find(',
          'lTypesForExtension.insert(lTypesForExtension.begin(), sType);',
          'lTypesForExtension.push_back(sType);'],
         '            m_lExtensions2Types.add(sNormalizedExtension, sType, bPreferred, m_lTypes.size());')]:
        if code.count(begin) != 1:
            raise ValueError(begin)
        start = code.index(begin)
        stop = code.index(end, start)
        if any(code[start:stop].count(s) != 1 for s in expected):
            raise ValueError('review extension precedence')
        code = code[:start] + new + code[stop:]
    for name, field in [('lExtensions', 'rExt'), ('lURLPattern', 'rURLPattern')]:
        old = f'for (const OUString& {field} : {name})'
        if code.count(old) != 1:
            raise ValueError(old)
        code = code.replace(old, f'for (const OUString& {field} : std::as_const({name}))')
    anchor = '#include "filtercache.hxx"'
    if code.count(anchor) != 1:
        raise ValueError(anchor)
    return header, code.replace(anchor, anchor + '\n#include <utility>')
