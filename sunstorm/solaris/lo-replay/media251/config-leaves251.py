# SPDX-License-Identifier: MPL-2.0
"""Avoid temporary names and redundant ownership transfers in Access::resolve251."""
from pathlib import Path
import runpy
import sys

replace = runpy.run_path(str(Path(__file__).with_name('config-paths251.py')))['replace']


def transform(text):
    start = text.index('bool Access::resolve251(')
    end = text.index('\n}', start)
    body = text[start:end]
    # Data::parseSegment terminates plain names on exactly these two characters.
    # Keep the caller's string, including embedded zeros and empty names.
    body = replace(body, '    sal_Int32 i = 0;', '''    if (!node) {
        sal_Int32 end = 0;
        while (end < path.getLength() && path[end] != '/' && path[end] != '[')
            ++end;
        if (end == path.getLength())
            return value ? getByNameFast(path, *value) : hasChild251(path);
    }
    sal_Int32 i = 0;''')
    # rtl::Reference only has same-type moves. Keep the owning cursor typed
    # as ChildAccess and borrow its Access base for one loop iteration.
    body = replace(body, '    for (rtl::Reference< Access > parent(this);;) {',
                   '''    rtl::Reference<ChildAccess> cursor;
    for (;;) {
        Access* parent = cursor.is() ? static_cast<Access*>(cursor.get()) : this;''')
    body = replace(body, '        parent = child.get();', '        cursor = std::move(child);')
    body = replace(body, '                *node = child;', '                *node = std::move(child);')
    return text[:start]+body+text[end:]


if __name__ == '__main__':
    source = Path(sys.argv[1])/'access.cxx'
    source.write_text(transform(source.read_text()))
