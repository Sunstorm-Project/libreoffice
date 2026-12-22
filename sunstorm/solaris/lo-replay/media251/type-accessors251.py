# SPDX-License-Identifier: MPL-2.0
"""Keep the generated bootstrap type bodies shareable within each SPARC link."""
from pathlib import Path
import sys


def accessors(text):
    # The dummy pointer parameter selects the overload. On V7 GCC's IPA-SRA
    # pass can remove that parameter and turn the entire definition into a
    # local .isra clone in every object. Leave the calling convention alone
    # so normal C++ inline linkage can select a single definition.
    owner = '    ::css::uno::Type * operator()() const\n'
    getter = 'inline ::css::uno::Type const & cppu_detail_getUnoType('
    if text.count(owner) != 1 or text.count(getter) != 1:
        raise ValueError('review generated type definition')
    text = text.replace(owner, '    [[gnu::noclone]]\n' + owner)
    return text.replace(getter, '[[gnu::noclone]] ' + getter)


def overlay(src, dest):
    dest.mkdir()
    count = 0
    for header in sorted(src.rglob('*.hpp')):
        text = header.read_text()
        if 'return new ::css::uno::Type(' not in text or 'the_buffer.makeStringAndClear()' in text:
            continue
        target = dest/header.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(accessors(text))
        count += 1
    if count != 84:
        raise ValueError(('review bootstrap header set', count))
    print(count, 'bootstrap types with shared accessors')


if __name__ == '__main__':
    overlay(*map(Path, sys.argv[1:]))
