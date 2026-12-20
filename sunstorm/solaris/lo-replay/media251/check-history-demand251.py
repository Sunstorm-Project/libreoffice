"""Compile the generated truncation routine against strict in-memory test lists."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()
start = source.rindex('static sal_Int32 TruncateList(')
end = source.index('\nstatic void PrependItem', start)
stub = r'''
#include <cassert>
#include <stdexcept>
using sal_Int32 = int;
using sal_uInt32 = unsigned;
struct OUString {
    unsigned i = 0;
    static OUString number(unsigned i) { return {i}; }
};
static int s_sHistoryItemRef;
namespace uno { template<class T> using Reference = T*; }
namespace beans {
struct XPropertySet {
    unsigned i;
    OUString getPropertyValue(int) { return {i + 100}; }
    friend void operator>>=(XPropertySet& p, XPropertySet*& out) { out = &p; }
};
}
void operator>>=(OUString a, OUString& b) { b = a; }
namespace container {
struct XNameAccess { int flushes = 0; };
struct XNameContainer {
    int size, offset;
    int reads = 0;
    beans::XPropertySet item{};
    XNameContainer& getElementNames() { ++reads; return *this; }
    int getLength() { return size; }
    beans::XPropertySet& getByName(OUString key) {
        if (key.i >= unsigned(size)) throw std::out_of_range("order index");
        item.i = key.i;
        return item;
    }
    void removeByName(OUString key) {
        assert(size > 0 && key.i == unsigned(size - 1 + offset));
        --size;
    }
};
}
namespace comphelper::ConfigurationHelper {
void flush(container::XNameAccess* c) { ++c->flushes; }
}
'''
main = r'''
int main() {
    for (int length = 0; length <= 128; ++length)
        for (int cap = 0; cap <= 130; ++cap) {
            container::XNameAccess config;
            container::XNameContainer order{length,0}, items{length,100};
            int n = TruncateList(&config, &order, &items, cap);
            assert(n == (length < cap ? length : cap));
            assert(order.size == n && items.size == n);
            assert(config.flushes == (length > cap));
            assert(order.reads == 1 + config.flushes);
        }
}
'''
with tempfile.TemporaryDirectory() as directory:
    exe = Path(directory) / 'test'
    subprocess.run(['c++', '-std=c++17', '-x', 'c++', '-', '-o', exe],
                   input=stub + source[start:end] + main, text=True, check=True)
    subprocess.run([exe], check=True)
print('16899 history length and capacity pairs passed')

# Run the generated shifts with distinct property sets for every index.
shift = source.index('            xOrderList->getByName(OUString::number(nLength-1)) >>= xPrevSet;')
stop = source.index('// Append the item to ItemList.', shift)
prepend = source.rindex('static void PrependItem(')
move = source.index('static void MoveItemToUnpinned(', prepend)
rows = r'''
#include <cassert>
#include <algorithm>
using sal_Int32 = int;
struct OUString {
    int i;
    static OUString number(int i) { return {i}; }
    bool operator==(OUString b) const { return i == b.i; }
};
void operator>>=(OUString a, OUString& b) { b = a; }
static int s_sHistoryItemRef;
namespace uno {
template<class T> using Reference = T*;
using Any = OUString;
}
namespace beans {
struct XPropertySet {
    OUString value;
    OUString getPropertyValue(int) { return value; }
    void setPropertyValue(int, OUString v) { value = v; }
    friend void operator>>=(XPropertySet& p, XPropertySet*& out) { out = &p; }
};
}
namespace container {
struct XNameAccess { int flushes = 0; };
struct XNameContainer {
    int length, reads = 0;
    beans::XPropertySet row[128];
    beans::XPropertySet& getByName(OUString key) {
        assert(key.i >= 0 && key.i < length);
        ++reads;
        return row[key.i];
    }
};
}
namespace comphelper::ConfigurationHelper {
void flush(container::XNameAccess* c) { ++c->flushes; }
}
void insert(container::XNameContainer* xOrderList, int nLength, OUString sURL) {
    beans::XPropertySet *xPrevSet, *xNextSet;
'''
cases = r'''
int main() {
    for (int n=1; n<=128; ++n) {
        for (int pos=-1; pos<=n; ++pos) {
            container::XNameContainer list{n};
            container::XNameAccess config;
            auto* p = &list;
            auto* c = &config;
            for (int i=0; i<n; ++i) list.row[i].value = {i};
            if (pos < 0) {
                insert(p, n, {-1});
                assert(list.reads == n);
            } else {
                PrependItem(n, c, p, {pos});
                assert(config.flushes == (pos < n));
                assert(list.reads == (pos < n ? 2*pos+1 : n));
            }
            for (int i=0; i<n; ++i) {
                int expected = pos == n || (pos >= 0 && i > pos) ? i : i ? i-1 : pos;
                assert(list.row[i].value.i == expected);
            }
        }
    }
}
'''
with tempfile.TemporaryDirectory() as directory:
    exe = Path(directory) / 'shifts'
    body = rows + source[shift:stop] + '}\n' + source[prepend:move].replace(
        'std::u16string_view', 'OUString') + cases
    subprocess.run(['c++', '-std=c++17', '-x', 'c++', '-', '-o', exe],
                   input=body, text=True, check=True)
    subprocess.run([exe], check=True)
print('8512 insertion, prepend and missing-item cases passed')
