"""Exercise the generated manager policy with a deterministic clock and fake graphics."""
from pathlib import Path
import runpy
import subprocess
import tempfile

code = runpy.run_path(str(Path(__file__).resolve().parents[1]/'graphic-pressure.py'))
stub = r'''
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <set>
using sal_Int64 = int64_t;
using sal_uInt64 = uint64_t;
using namespace std::chrono;
struct Timer {
    bool active = false;
    uint64_t delay = 1000;
    bool IsActive() { return active; }
    void Start() { active = true; }
    void Stop() { active = false; }
    void SetTimeout(uint64_t ms) { delay = ms; }
    uint64_t GetTimeout() { return delay; }
};
struct Guard {
    bool held = true;
    void lock() { assert(!held); held = true; }
    void unlock() { assert(held); held = false; }
};
struct Manager;
struct MemoryManaged {
    Manager* manager;
    int size;
    int calls = 0;
    bool fail = false;
    seconds used{0};
    MemoryManaged* remove = nullptr;
    bool canReduceMemory() { return size != 0; }
    int getCurrentSizeInBytes() { return size; }
    seconds getLastUsed() { return used; }
    bool reduceMemory();
};
struct Manager {
    seconds clock{0};
    seconds mnAllowedIdleTime{10};
    bool mbSwapEnabled = true;
    int mnTimeout = 1000, mnSmallFrySize = 100000;
    sal_Int64 mnTotalSize = 0, mnMemoryLimit = 1048576;
    Timer maSwapOutTimer;
    std::set<MemoryManaged*> maObjectList;
    Guard rGuard;
    void add(MemoryManaged& m) {
        maObjectList.insert(&m);
        mnTotalSize += m.size;
        schedule();
    }
    void schedule() {
        TIMER_CODE
    }
    void tick(bool bDropAll=false) {
        maSwapOutTimer.Stop();
        if (!mbSwapEnabled || (!bDropAll && mnTotalSize < mnMemoryLimit)) return;
        LOOP_CODE
    }
};
bool MemoryManaged::reduceMemory() {
    assert(!manager->rGuard.held);
    ++calls;
    if (fail) return false;
    if (remove) {
        manager->maObjectList.erase(remove);
        manager->mnTotalSize -= remove->size;
    }
    manager->mnTotalSize -= size;
    size = 0;
    manager->schedule();
    return true;
}
int main() {
    Manager m;
    auto& timer = m.maSwapOutTimer;
    MemoryManaged images[20];
    for (auto& image : images) {
        image = {&m, 65536};
        m.add(image);
    }
    assert(timer.active && timer.delay == 1000);
    m.clock = seconds(1);
    m.tick();
    assert(timer.active && timer.delay == 10000 && m.mnTotalSize == 1310720);
    m.clock = seconds(10);
    m.tick();
    assert(timer.active && timer.delay == 1000 && !images[0].calls);
    images[0].used = seconds(11);
    m.clock = seconds(11);
    m.tick();
    assert(m.rGuard.held && !images[0].calls && m.mnTotalSize == 1048576 && timer.active);
    m.tick();
    assert(m.mnTotalSize == 983040 && !timer.active);
    Manager n;
    n.clock = seconds(12);
    MemoryManaged items[] = {{&n, 32768}, {&n, 524288}, {&n, 524288}, {&n, 700000}};
    for (auto& item : items) n.add(item);
    items[1].remove = &items[2];
    n.tick();
    assert(!items[0].calls && items[1].calls == 1 && !items[2].calls && !items[3].calls);
    assert(!n.maSwapOutTimer.active);
    Manager p;
    p.mnMemoryLimit = 1024;
    MemoryManaged icon{&p, 2048};
    p.add(icon);
    p.clock = seconds(30);
    p.tick();
    assert(!icon.calls && !p.maSwapOutTimer.active);
    p.tick(true);
    assert(icon.calls == 1);
    MemoryManaged bad{&p, 500000};
    bad.fail = true;
    p.add(bad);
    p.tick();
    assert(bad.calls == 1 && !p.maSwapOutTimer.active && p.mnTotalSize == 500000);
    p.mbSwapEnabled = false;
    p.schedule();
    p.tick(true);
    assert(!p.maSwapOutTimer.active && bad.calls == 1);
}
'''
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    test = root/'test.cxx'
    loop = code['loop'].replace('std::chrono::high_resolution_clock::now()', 'clock')
    test.write_text(stub.replace('TIMER_CODE', code['timer']).replace('LOOP_CODE', loop))
    subprocess.run(['c++', '-std=c++20', test, '-o', root/'test'], check=True)
    subprocess.run([root/'test'], check=True)
    print('Graphic pressure timing, budgets, priority, removal, failure and disable passed')
