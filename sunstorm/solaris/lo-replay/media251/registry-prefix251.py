# SPDX-License-Identifier: MPL-2.0
"""Reuse validated module ancestry on the private mapped UNOIDL reader."""
from pathlib import Path
import sys


def adapt(text):
    def change(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)

    change('#include <algorithm>', '#include <algorithm>\n#include <atomic>')
    anchor = '    explicit MappedFile(OUString fileUrl);'
    change(anchor, anchor + '''
    // Only the root lookup uses this path. A single writer publishes the
    // immutable maps after normal format and cycle checks. Never wait for it.
    mutable std::atomic_flag claiming251 = ATOMIC_FLAG_INIT;
    mutable std::atomic<bool> ready251{false};
    mutable Map prefix251[3]{};''')
    anchor = '    bool enter(Map m) {'
    change(anchor, '''    bool resume251(MappedFile const& file, Map& current) {
        if (!file.ready251.load(std::memory_order_acquire))
            return false;
        std::copy_n(file.prefix251, 3, local_);
        used_ = 3;
        current = local_[2];
        return true;
    }

    void publish251(MappedFile const& file) const {
        if (used_ == 3 && !file.claiming251.test_and_set(std::memory_order_relaxed)) {
            std::copy_n(local_, 3, file.prefix251);
            file.ready251.store(true, std::memory_order_release);
        }
    }

''' + anchor)
    change('''    Map current = map_.map;
    bool cgroup = false;
    for (sal_Int32 i = 0;;) {''', '''    Map current = map_.map;
    bool cgroup = false;
    constexpr std::u16string_view prefix = u"com.sun.star.";
    bool qualified = name.startsWith(prefix);
    sal_Int32 i = qualified && path.resume251(*file_, current) ? prefix.size() : 0;
    for (;;) {''')
    change('        i = j + 1;', '''        if (qualified && !cgroup && j == sal_Int32(prefix.size()) - 1)
            path.publish251(*file_);
        i = j + 1;''')
    return text


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(adapt(Path(sys.argv[1]).read_text()))
