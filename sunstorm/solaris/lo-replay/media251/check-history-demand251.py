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
