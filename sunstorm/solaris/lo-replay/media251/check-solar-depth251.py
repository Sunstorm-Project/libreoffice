"""Compare the pinned SolarMutex and Solaris overlay with a counted recursive lock."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

source = Path(sys.argv[1])
recipe = runpy.run_path(str(Path(__file__).with_name('solar-depth251.py')))
unit = (source / 'comphelper/source/misc/solarmutex.cxx').read_text()
fixture = r"""
#include <mutex>
#include <atomic>
#include <cstdio>
#include <cstdint>
using sal_uInt32 = uint32_t;
#define COMPHELPER_DLLPUBLIC
static std::atomic<unsigned> locks{}, unlocks{};
namespace osl {
class Mutex {
    std::recursive_mutex m;
public:
    void acquire() { m.lock(); ++locks; }
    void release() { ++unlocks; m.unlock(); }
    bool tryToAcquire() {
        if (!m.try_lock()) return false;
        ++locks;
        return true;
    }
};
}
"""
exercise = r"""
struct Yield final : comphelper::SolarMutex {
    void restore(unsigned n) { assert(tryToAcquire()); doAcquire(n-1); }
};
static unsigned callbacks;
static bool reenter;
void before() {
    auto* m = comphelper::SolarMutex::get();
    assert(m->IsCurrentThread());
    ++callbacks;
    if (reenter) {
        reenter = false;
        m->acquire(3);
        assert(m->release(true)==3);
    }
}
int main() {
    Yield m;
    m.SetBeforeReleaseHandler(before);
    unsigned expected = 0;
    for (unsigned n=1; n<=256; ++n) {
        m.restore(n);
        assert(m.IsCurrentThread());
        assert(m.tryToAcquire());
        m.acquire(2);
        assert(m.release()==1);
        std::thread other([&] {
            assert(!m.IsCurrentThread());
            assert(!m.tryToAcquire());
        });
        other.join();
        assert(m.release(true)==n+2);
        assert(!m.IsCurrentThread());
        expected += n+3;
    }
    assert(callbacks==256 && locks==unlocks);
    printf("nested %u of %u native lock pairs\n", locks.load(), expected);
    reenter = true;
    m.acquire();
    assert(m.release()==1);
    assert(callbacks==258);
    unsigned value = 0;
    std::atomic<unsigned> ready{};
    auto run = [&] {
        ++ready;
        while (ready!=4) std::this_thread::yield();
        for (int i=0; i<10000; ++i) {
            m.acquire();
            unsigned old = value;
            m.acquire(4);
            assert(m.tryToAcquire());
            if (i%32==0) std::this_thread::yield();
            assert(m.release()==1);
            value = old+1;
            assert(m.release(true)==5);
        }
    };
    std::thread a(run), b(run), c(run);
    run();
    a.join(); b.join(); c.join();
    assert(value==40000 && callbacks==40258 && locks==unlocks);
    printf("updates %u callbacks %u\n", value, callbacks);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for header in ['sal/config.h', 'osl/mutex.hxx', 'comphelper/comphelperdllapi.h']:
        dest = root / header
        dest.parent.mkdir(exist_ok=True)
        dest.touch()
    for label, code, pairs in [('base', unit, 33664), ('trial', recipe['rewrite'](unit), 256)]:
        cpp = root / 'lock.cxx'
        cpp.write_text(fixture + code + exercise)
        exe = root / 'lock'
        subprocess.run(['c++', '-std=c++20', '-O2', '-pthread', '-I', root, '-I',
                        source/'include', cpp, '-o', exe], check=True)
        output = subprocess.check_output([exe], text=True, timeout=30)
        if output != f'nested {pairs} of 33664 native lock pairs\nupdates 40000 callbacks 40258\n':
            raise ValueError((label, output))
        print(label, output.strip())
