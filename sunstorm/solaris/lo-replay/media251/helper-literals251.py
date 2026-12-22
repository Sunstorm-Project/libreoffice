# SPDX-License-Identifier: MPL-2.0
"""Use SAL's static UTF-16 storage for private cppuhelper type descriptions."""
from pathlib import Path
from collections import Counter
import re
import runpy
import sys

# Preserve the bootstrap type generator's registration order, including
# the recursive dependency calls and the second (member) initialization.
# Only its ASCII constant declarations have a lifetime independent of
# the current provider. Never capture a dynamic or parameterized name.
constant = re.compile(r'^ +::rtl::OUString (\w+)\( "([ -~]+)" \);$', re.M)
handles = re.compile(r'(?:s(?:MethodName|ReturnType|ParamName|ParamType|MemberName|MemberType|'
                     r'AttributeName|AttributeType|EnumValue)|the_ExceptionName|the_name|the_tname)\d+')
types = ('sTypeName', 'the_name')


def record(identity, fields):
    body = ['#include <rtl/ustring.hxx>', 'namespace sst_names251 {',
            f'struct Names_{identity} {{']
    for value, index in fields.items():
        body.append(f'    ::rtl::OUStringLiteral<{len(value)+1}> s{index}{{u"{value}"}};')
    body += ['};', f'inline constexpr Names_{identity} {identity}{{}};', '}']
    return '\n'.join(body)


def rewrite(text, identity, frequency, common):
    pointers = set()
    fields = {}

    def replace(m):
        key, value = m.groups()
        if '"' in value or '\\' in value:
            raise ValueError(('escaped type metadata', key))
        prefix = m.group().split('::', 1)[0]
        literal = 'u"' + value + '"_ustr'
        # Place each type's private names together. A single GOT entry can
        # address the whole record on SPARC. Use the standard _ustr
        # operator for names shared by only two or three headers.
        if value in common:
            literal = f'::rtl::OUString(::sst_names251::common.s{common[value]})'
        elif frequency[value] == 1:
            n = fields.setdefault(value, len(fields))
            literal = f'::rtl::OUString(::sst_names251::{identity}.s{n})'
        if key not in types and not handles.fullmatch(key):
            raise ValueError(('unknown generated constant', key))
        pointers.add(key)
        return f'{prefix}constexpr auto {key} = {literal}.pData;'

    result, count = constant.subn(replace, text)
    if pointers:
        # These locals only supply a borrowed rtl_uString* to the typelib.
        # Extract it at compile time so there is no temporary to release.
        names = '|'.join(sorted(pointers))
        uses = re.compile(r'\b(' + names + r')\b(\.pData)?')
        def borrow(m):
            left = result[result.rfind('\n', 0, m.start())+1:m.start()].strip()
            if m[2] or left == 'constexpr auto':
                return m[1]
            if m[1] in types and left.startswith('return new ::css::uno::Type('):
                return '::rtl::OUString::unacquired(&' + m[1] + ')'
            raise ValueError(('unexpected use of generated constant', m[1]))
        result = uses.sub(borrow, result)
    if count:
        body = ['#include "sst-common251.hxx"']
        if fields:
            body.append(record(identity, fields))
        anchor = '#include "sal/config.h"'
        if result.count(anchor) != 1:
            raise ValueError(identity)
        result = result.replace(anchor, anchor + '\n' + '\n'.join(body))
    return result, count


def generate(source, dest):
    dest.mkdir()
    accessors = runpy.run_path(str(Path(__file__).with_name('type-accessors251.py')))['accessors']
    files = total = 0
    headers = {f: f.read_text() for f in sorted(source.rglob('*.hpp'))}
    occurrences = Counter(value for text in headers.values()
                          for value in {m[2] for m in constant.finditer(text)})
    # Four or more users put 70 shared names in one roughly 4 KiB record.
    common = {value: i for i, value in enumerate(sorted(k for k, n in occurrences.items() if n >= 4))}
    (dest/'sst-common251.hxx').write_text('#pragma once\n' + record('common', common) + '\n')
    for header, original in headers.items():
        identity = '_'.join(header.relative_to(source).with_suffix('').parts)
        output, count = rewrite(original, identity, occurrences, common)
        if count:
            path = dest/header.relative_to(source)
            path.parent.mkdir(exist_ok=True, parents=True)
            if 'the_buffer.makeStringAndClear()' not in original:
                output = accessors(output)
            path.write_text(output)
            files += 1
            total += count
    if (files, total) != (337, 4321):
        raise ValueError(('review comprehensive UNO headers', files, total))
    print(source.name, files, 'headers', total, 'constant uses')


if __name__ == '__main__':
    generate(*(Path(x) for x in sys.argv[1:]))
