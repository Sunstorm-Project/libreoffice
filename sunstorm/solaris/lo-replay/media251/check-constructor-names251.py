"""Check exact UNO symbol round trips using the generated helpers and staged RDBs."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

helper = runpy.run_path(str(Path(__file__).resolve().parents[1]/'service-names.py'))['symbols']
program = Path(sys.argv[1])
records = []
for file in ('services.rdb', 'services/services.rdb'):
    for node in ET.parse(program/file).iter('{http://openoffice.org/2010/uno-components}implementation'):
        records.append((node.attrib['name'], node.get('constructor', '')))
if not records:
    raise ValueError('missing UNO implementations')

code = r'''
#include <algorithm>
#include <cassert>
#include <iostream>
#include <string>
#include <string_view>
struct OString : std::string {
    bool isEmpty() const { return empty(); }
    OString replace(char a, char b) const {
        auto x = *this;
        std::replace(x.begin(), x.end(), a, b);
        return x;
    }
};
constexpr int RTL_TEXTENCODING_ASCII_US = 0;
OString OUStringToOString(std::u16string_view id, int) {
    OString s;
    for (auto c: id) { assert(c && c < 128); s += char(c); }
    return s;
}
struct Entry {
    std::u16string name;
    OString constructorName;
''' + helper + r'''
};
int main() {
    using F = Entry::Form;
    assert(Entry::classify(u"é", "é") == F::Explicit);
    assert(Entry::classify(u"a.b","a_b_get_implementationX") == F::Explicit);
    assert(Entry::classify(u"a.b","A_b") == F::Explicit);
    assert(Entry::classify(std::u16string_view(u"a\0b",3),std::string_view("a\0b",3)) == F::Explicit);
    unsigned compact = 0, bytes = 0;
    std::string id, symbol;
    while (std::getline(std::cin,id) && std::getline(std::cin,symbol)) {
        Entry e;
        for (unsigned char c: id) e.name += c;
        e.form = Entry::classify(e.name, symbol);
        if (e.form == F::Explicit)
            e.constructorName.assign(symbol);
        else {
            ++compact;
            bytes += symbol.size();
        }
        assert(e.hasConstructor() == !symbol.empty());
        for (int i=0; i<2; ++i) assert(e.constructorBytes() == symbol);
    }
    assert(compact);
    std::cout << compact << " compact symbols, " << bytes << " payload bytes\n";
}
'''
if any(not name.isascii() or '\n' in name+symbol for name, symbol in records):
    raise ValueError('review staged registry encoding')
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'symbols'
    subprocess.run(['c++', '-std=c++20', '-O1', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', '-x', 'c++', '-', '-o', exe],
                   input=code, text=True, check=True)
    subprocess.run([exe], input=''.join(a+'\n'+b+'\n' for a,b in records), text=True, check=True)
print(len(records), 'registrations checked twice')
