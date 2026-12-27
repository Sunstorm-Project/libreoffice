# SPDX-License-Identifier: MPL-2.0
"""Reuse validated module ancestry on the private mapped UNOIDL reader."""
from pathlib import Path
import sys


# The hash selects a candidate, never a result. Keep all spellings and
# indices in one read-only block without string pointer relocations.
modules = """beans container io lang reflection script security task uno uri util
awt chart chart2 configuration datatransfer document drawing embed form formula
frame graphic i18n linguistic2 sheet style table text ucb ui view xml""".split()


def directory():
    slots = [0]*64
    offsets = []
    size = 0
    for index,key in enumerate(modules):
        slot = (27*ord(key[0])+ord(key[1])+38*ord(key[-1])+49*len(key)) & 63
        if slots[slot] or not key.isascii() or not 2 <= len(key) <= 13:
            raise ValueError(('review namespace hash',key))
        slots[slot] = index+1
        offsets.append(size)
        size += len(key)+1
    if size > 255:
        raise ValueError('namespace offset overflow')
    return r"""
    // Each value belongs to this mapping only. Zero is unknown, one
    // records absence. All other values encode the raw directory offset.
    // Racing lookups compute the same word, with no other state to publish.
    mutable std::atomic<sal_uInt32> children251[COUNT251]{};
    std::atomic<sal_uInt32>* child251(std::u16string_view key) const {
        static constexpr unsigned char ids[] = {IDS251};
        static constexpr unsigned char starts[] = {STARTS251};
        static constexpr char names[] = "NAMES251";
        auto n = key.size();
        if (n < 2 || n > 13)
            return nullptr;
        auto id = ids[(27*key[0]+key[1]+38*key[n-1]+49*n) & 63];
        if (!id)
            return nullptr;
        auto p = names + starts[id-1];
        for (std::size_t i = 0; i < n; ++i)
            if (!p[i] || key[i] != p[i])
                return nullptr;
        return p[n] ? nullptr : &children251[id-1];
    }""".replace('COUNT251',str(len(modules))).replace(
        'IDS251',','.join(map(str,slots))).replace(
        'STARTS251',','.join(map(str,offsets))).replace('NAMES251',r'\0'.join(modules))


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
    mutable Map prefix251[3]{};''' + directory())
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
    change('''        sal_Int32 off = findInMap(
            file_, current.begin, current.size, name, i, j - i);''','''        auto child = qualified && !cgroup && i == sal_Int32(prefix.size())
            ? file_->child251(std::u16string_view(name).substr(i, j-i)) : nullptr;
        sal_uInt32 cached = child ? child->load(std::memory_order_relaxed) : 0;
        sal_Int32 off;
        if (cached)
            off = cached - 1;
        else {
            off = findInMap(file_, current.begin, current.size, name, i, j - i);
            // Keep bounds, cycle and entity checks below on every hit.
            // UINT32_MAX wraps to unknown and is always checked afresh.
            if (child)
                child->store(off + 1u, std::memory_order_relaxed);
        }''')
    change('        i = j + 1;', '''        if (qualified && !cgroup && j == sal_Int32(prefix.size()) - 1)
            path.publish251(*file_);
        i = j + 1;''')
    return text


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(adapt(Path(sys.argv[1]).read_text()))
