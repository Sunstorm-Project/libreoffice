"""Exercise the transformed skip loop with deterministic stream reads."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()
start = source.index('void SAL_CALL XUnbufferedStream::skipBytes(')
body = source[source.index('{', start):source.index('\n}', start)+2]
probe = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <initializer_list>
using sal_Int32 = int32_t;
using sal_Int8 = int8_t;
template<class T> struct Sequence {};
struct ZipIOException { explicit ZipIOException(const char16_t*) {} };
const char16_t* operator""_ustr(const char16_t* p, size_t) { return p; }
struct Stream {
    int remaining, step, calls = 0, consumed = 0;
    int readBytes(Sequence<sal_Int8>&, int count) {
        assert(count > 0 && count <= 8192);
        ++calls;
        if (step < 0 && calls == 2) throw 42;
        int got = std::min({remaining, count, step < 0 ? 8192 : step});
        consumed += got;
        remaining -= got;
        return got;
    }
    void skipBytes(sal_Int32 nBytesToSkip)
''' + body + r'''
};
int main() {
    for (int length : {0, 1, 8191, 8192, 8193, 32768, 3000000})
        for (int skip : {0, 1, 8191, 8192, 8193, 3000000, INT32_MAX})
            for (int step : {113, 8192}) {
                Stream s{length, step};
                s.skipBytes(skip);
                assert(s.consumed == std::min(length, skip));
                assert(s.calls == (s.consumed + step - 1) / step + (skip > length));
            }
    Stream s{16384, -1};
    try { s.skipBytes(-1); assert(false); } catch (const ZipIOException&) {}
    assert(s.calls == 0);
    try { s.skipBytes(16384); assert(false); } catch (int ex) { assert(ex == 42); }
    assert(s.consumed == 8192);
}
'''
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'skip'
    subprocess.run(['c++', '-std=c++17', '-x', 'c++', '-', '-o', exe],
                   text=True, input=probe, check=True)
    subprocess.run([exe], check=True)
print('98 stream cases, negative skip and injected read error passed')
