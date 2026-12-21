# SPDX-License-Identifier: MPL-2.0
"""Measure file ranges touched by the generated provider for successful queries."""
from pathlib import Path
import sys

src = Path(sys.argv[1]).read_text()


def add(before, probe):
    global src
    if src.count(before) != 1:
        raise ValueError(before)
    src = src.replace(before, probe + '\n' + before)


add('namespace unoidl::detail {', r'''
#include <iostream>
#include <set>
static std::set<size_t> pages251;
static void touch251(size_t offset, size_t length) {
    while (length) {
        pages251.insert(offset / 4096);
        size_t n = std::min(length, 4096 - offset % 4096);
        offset += n;
        length -= n;
    }
}
''')
for n in ('8', '16', '32', '64', 'Iso60599Binary32', 'Iso60599Binary64'):
    size = int(n.removeprefix('Iso60599Binary')) // 8
    add('    return get' + n + '(offset);', f'    touch251(offset, {size});')
add('    if (end - offset > SAL_MAX_INT32)', '    touch251(offset, end - offset + 1);')
add('    if (!rtl_convertStringToUString(\n            &name.pData, static_cast< char const * >(address) + off + 4, len,',
    '    touch251(off + 4, len);')
add('    sal_uInt32 off = entry->name.getUnsigned32();',
    '    touch251(reinterpret_cast<char const*>(entry) - static_cast<char const*>(file->address), 4);')
add('        sal_Unicode c2 = static_cast< unsigned char const * >(file->address)[',
    '        touch251(off + i, 1);')
add('        return\n            static_cast< unsigned char const * >(file->address)[off + min]',
    '        touch251(off + min, 1);')
add('            sal_uInt32 off = p->data.getUnsigned32();',
    '            touch251(reinterpret_cast<char const*>(p) - static_cast<char const*>(file->address) + 4, 4);')
add('                sal_uInt32 off = p[i].data.getUnsigned32();',
    '                touch251(reinterpret_cast<char const*>(p+i) - static_cast<char const*>(file->address), 8);')
print(src)
print(r'''
static void report251(char kind, std::string const& key) {
    std::cout << kind << ' ' << key;
    for (auto page : pages251) std::cout << ' ' << page;
    std::cout << '\n';
    pages251.clear();
}
int main(int argc, char** argv) {
    if (argc != 2) return 1;
    rtl::Reference<unoidl::Manager> m(new unoidl::Manager);
    m->addProvider(u"file://"_ustr + OUString::fromUtf8(argv[1]));
    std::string key;
    while (std::cin >> key) {
        auto name = OUString::fromUtf8(key);
        pages251.clear();
        auto entity = m->findEntity(name);
        if (!entity.is()) return 2;
        report251('F',key);
        if (entity->getSort() == unoidl::Entity::SORT_INTERFACE_TYPE) {
            std::vector<OUString> bases;
            if (!m->mandatoryBases251(name, bases)) return 3;
            report251('B',key);
        }
    }
    return std::cout ? 0 : 4;
}
''')
