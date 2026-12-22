# SPDX-License-Identifier: MPL-2.0
"""Check the generated default-graph codec and package factory boundary."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

here = Path(__file__).resolve().parent
source = Path(sys.argv[1]).read_text()
codec = (here/'rdf-default251.inc').read_text()
if source.count(codec) != 1:
    raise ValueError('missing exact generated codec')
enum = source[source.index('    enum { Pending ='):source.index('    unsigned pending251')]
program = r"""
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string_view>
#include <vector>
using sal_Int32 = int32_t;
using sal_Int8 = int8_t;
struct DocumentMetadataAccess_Impl {
""" + enum + r"""
};
namespace uno {
constexpr int UNO_QUERY = 1;
template<typename T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    int getLength() const { return this->size(); }
    T *getArray() { return this->data(); }
};
template<typename T> struct Reference {
    T *ptr;
    Reference(T *p): ptr(p) {}
    template<typename U> Reference(const Reference<U>& other, int):
        ptr(other.ptr->properties ? other.ptr : nullptr) {}
    bool is() const { return ptr; }
    T* operator->() const { return ptr; }
};
}
using sal_Int64 = int64_t;
constexpr auto operator""_ustr(const char16_t *p, size_t) { return p; }
namespace beans {
struct UnknownPropertyException {};
struct XPropertySet {
    struct Size {
        int64_t value;
        bool operator>>=(int64_t &out) const { out = value; return true; }
    };
    int64_t length;
    bool properties = true, missing = false;
    Size getPropertyValue(const char16_t* name) {
        assert(std::u16string_view(name) == u"Size");
        if (missing) throw UnknownPropertyException();
        return { length };
    }
};
}
namespace io {
struct IOException {};
struct XInputStream : beans::XPropertySet {
    int reads = 0;
    uno::Sequence<sal_Int8> data;
    virtual ~XInputStream() = default;
    int readBytes(uno::Sequence<sal_Int8>& out, int n) {
        assert(n <= 1024 && !reads++);
        int count = std::min(n, int(data.size()));
        out.assign(data.begin(), data.begin()+count);
        return count;
    }
};
}
namespace comphelper {
struct SequenceInputStream : io::XInputStream {
    SequenceInputStream(const uno::Sequence<sal_Int8> &b) { data = b; length = b.size(); }
};
}
""" + codec + r"""
int main() {
    for (unsigned mask: {1u,3u,5u,7u}) {
        auto bytes = encode251(mask);
        std::ofstream file(std::to_string(mask), std::ios::binary);
        file.write(reinterpret_cast<const char*>(bytes.data()), bytes.size());
        io::XInputStream original;
        uno::Reference<io::XInputStream> input(&original);
        original.data = bytes;
        original.length = bytes.size();
        original.properties = false;
        assert(!readDefault251(input) && !original.reads);
        original.properties = true;
        original.missing = true;
        assert(!readDefault251(input) && !original.reads);
        original.missing = false;
        original.length = int64_t(1) << 40;
        assert(!readDefault251(input) && !original.reads);
        original.length = bytes.size();
        assert(readDefault251(input) == mask && original.reads == 1);
        for (auto &b: original.data) {
            original.reads = 0;
            b ^= 1;
            assert(!readDefault251(input) && original.reads == 1 && input.ptr != &original);
            uno::Sequence<sal_Int8> replay;
            assert(input->readBytes(replay, 1024) == original.length && replay == original.data);
            delete input.ptr;
            input.ptr = &original;
            b ^= 1;
        }
        for (int delta: {1, -1}) {
            original.reads = 0;
            original.data.resize(bytes.size()+delta);
            try { readDefault251(input); assert(false); } catch (io::IOException&) {}
        }
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    subprocess.run(['c++', '-std=c++20', '-fsanitize=address,undefined',
                    '-x', 'c++', '-', '-o', out/'test'], input=program, text=True, check=True)
    subprocess.run([out/'test'], cwd=tmp, check=True)
    rdf = '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'
    meta = 'http://docs.oasis-open.org/ns/office/1.2/meta/'
    count = 0
    for mask in (1, 3, 5, 7):
        data = (out/str(mask)).read_bytes()
        count += len(data)
        root = ET.fromstring(data)
        expected = [('', rdf+'type', meta+'pkg#Document')]
        for bit, name in ((2, 'Content'), (4, 'Styles')):
            if mask & bit:
                file = name.lower()+'.xml'
                expected += [('', '{'+meta+'pkg#}hasPart', file),
                             (file, rdf+'type', meta+'odf#'+name+'File')]
        actual = [(n.attrib[rdf+'about'], x.tag, x.attrib[rdf+'resource']) for n in root for x in n]
        if (root.tag != rdf+'RDF' or any(n.tag != rdf+'Description' for n in root)
                or sorted(actual) != sorted(expected)):
            raise ValueError((mask, actual))
    for f in sys.argv[3:]:
        with zipfile.ZipFile(f) as z:
            if z.read('manifest.rdf') != (out/'3').read_bytes():
                raise ValueError(('expected content-only reference', f))
    print('4 graphs,', count, 'single-byte edits, short/long streams and', len(sys.argv)-3, 'reference documents')

nodes = runpy.run_path(str(here/'rdf-nodes251.py'))
original = Path(sys.argv[2]).read_bytes()
final = nodes['registry'](original)
for bad in (final, original.replace(b'unoxml_CURI_get_', b'unoxml_OTHER_get_'),
            original.replace(b'librdf_Repository', b'unknown_Repository')):
    try:
        nodes['registry'](bad)
    except ValueError:
        continue
    raise ValueError('accepted invalid factory map')
print('RDF service split and three registry rejection cases passed')
