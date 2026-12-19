"""Retry VCL graphic eviction when idle graphics actually become eligible."""
from pathlib import Path
import sys

unit = 'vcl/source/graphic/Manager.cxx'

timer = '''    if (!mbSwapEnabled || mnTotalSize < mnMemoryLimit)
    {
        if (maSwapOutTimer.IsActive())
            maSwapOutTimer.Stop();
        return;
    }

    // A size change can introduce an already idle image. Never postpone
    // an existing short timer when more graphics arrive.
    if (!maSwapOutTimer.IsActive() || maSwapOutTimer.GetTimeout() > sal_uInt64(mnTimeout))
    {
        maSwapOutTimer.SetTimeout(mnTimeout);
        maSwapOutTimer.Start();
    }'''

loop = '''    // The last VCL cache purge runs after temporary directory cleanup.
    // Do not serialize disposable graphics while draining shutdown events.
    if (ImplGetSVData()->mbDeInit)
    {
        if (maSwapOutTimer.IsActive())
            maSwapOutTimer.Stop();
        return;
    }
    // Keep the scan bounded if callbacks insert new graphics.
    const auto scanLimit = maObjectList.size();
    const auto now = std::chrono::high_resolution_clock::now();
    sal_uInt64 nextMs = 0;
    sal_Int64 released = 0;
    unsigned swapped = 0;
    // Prefer large graphics before spending disk I/O on smaller ones.
    // Explicit cache drops retain the upstream idle rule with no size floor.
    for (int pass = 0; pass < (bDropAll ? 1 : 2); ++pass)
    {
        auto cursor = maObjectList.begin();
        auto remaining = scanLimit;
        while (remaining && cursor != maObjectList.end())
        {
            --remaining;
            MemoryManaged* object = *cursor++;
            if (!bDropAll && mnTotalSize < mnMemoryLimit)
                return;
            if (!object->canReduceMemory())
                continue;
            const auto bytes = object->getCurrentSizeInBytes();
            if (!bDropAll && (bytes < 16384 || ((bytes > mnSmallFrySize) != (pass == 0))))
                continue;
            const auto age = std::chrono::duration_cast<std::chrono::seconds>(
                now - object->getLastUsed());
            if (age <= mnAllowedIdleTime)
            {
                // Upstream compares whole seconds strictly greater than the
                // configured idle time. Clamp negative ages after clock changes.
                const sal_Int64 seconds = mnAllowedIdleTime.count()
                                          - std::max<sal_Int64>(0, age.count()) + 1;
                const sal_uInt64 delay = 1000 * std::max<sal_Int64>(1, seconds);
                if (!nextMs || delay < nextMs)
                    nextMs = delay;
                continue;
            }
            rGuard.unlock();
            const bool ok = object->reduceMemory();
            rGuard.lock();
            // The callback can erase, insert or reallocate. Recover the
            // next position by pointer order without dereferencing object.
            cursor = maObjectList.upper_bound(object);
            if (ok)
            {
                ++swapped;
                if (!bDropAll)
                {
                    released += bytes;
                    if (swapped >= 4 || released >= 262144)
                        break;
                }
            }
        }
        if (!bDropAll && (swapped >= 4 || released >= 262144))
        {
            nextMs = mnTimeout;
            break;
        }
    }
    if (nextMs && mnTotalSize >= mnMemoryLimit && !maSwapOutTimer.IsActive())
    {
        maSwapOutTimer.SetTimeout(nextMs);
        maSwapOutTimer.Start();
    }'''


def transform(s):
    def replace(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError(old)
        s = s.replace(old, new)
    replace('#include <graphic/Manager.hxx>', '#include <graphic/Manager.hxx>\n#include <algorithm>\n#include <svdata.hxx>')
    replace('    // will be started again on size change', '    // Recheck at the next eligible age if still over budget.')
    replace('    setupConfigurationValuesIfPossible(mnMemoryLimit, mnAllowedIdleTime, mbSwapEnabled);',
            '''    mnMemoryLimit = 1048576; // Match the port schema before configuration becomes available.
    setupConfigurationValuesIfPossible(mnMemoryLimit, mnAllowedIdleTime, mbSwapEnabled);''')
    replace('''    if (!mbSwapEnabled || mnTotalSize < mnMemoryLimit)
        return;

    // start the timer
    if (!maSwapOutTimer.IsActive())
        maSwapOutTimer.Start();''', timer)
    first = s.index('    //', s.index('void MemoryManager::loopAndReduceMemory('))
    last = s.index('\n}', first)
    if 'aSeconds > mnAllowedIdleTime' not in s[first:last] or 'pMemoryManaged->reduceMemory();' not in s[first:last]:
        raise ValueError('graphic reduction code changed')
    replace(s[first:last], loop)
    return s


if __name__ == '__main__':
    path = Path(sys.argv[1])/unit
    path.write_text(transform(path.read_text()))
