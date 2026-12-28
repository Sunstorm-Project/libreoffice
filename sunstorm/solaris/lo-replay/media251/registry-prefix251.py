# SPDX-License-Identifier: MPL-2.0
"""Reuse validated module ancestry on the private mapped UNOIDL reader."""
from pathlib import Path
from textwrap import indent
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
    // records absence. A clear high bit encodes offset + 1. A set high
    // bit carries a validated module offset and size in the same word.
    // A race can drop a size hint but never combine parts of two maps.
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

    # A component contains at most INT32_MAX code units. Preserve the wide
    # extent check but keep the comparison loop native-width on SPARC V7.
    change('if (off > file->size - 1) { // at least a trailing NUL',
           'if (off >= file->size) { // at least a trailing NUL')
    change('''    sal_uInt64 min = std::min(
        static_cast< sal_uInt64 >(nameLength), file->size - off);
    for (sal_uInt64 i = 0; i != min; ++i) {
        sal_Unicode c1 = name[nameOffset + i];
        sal_Unicode c2 = static_cast< unsigned char const * >(file->address)[
            off + i];''','''    auto min = static_cast<sal_uInt32>(std::min(
        static_cast<sal_uInt64>(nameLength), file->size - off));
    auto bytes = static_cast<unsigned char const*>(file->address) + off;
    for (sal_uInt32 i = 0; i != min; ++i) {
        sal_Unicode c1 = name[nameOffset + i];
        sal_Unicode c2 = bytes[i];''')
    change('static_cast< unsigned char const * >(file->address)[off + min] == 0',
           'bytes[min] == 0')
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
        for (unsigned n = 0; n != 3; ++n)
            local_[n] = file.prefix251[n];
        used_ = 3;
        current = local_[2];
        return true;
    }

    void publish251(MappedFile const& file) const {
        if (used_ == 3 && !file.claiming251.test_and_set(std::memory_order_relaxed)) {
            for (unsigned n = 0; n != 3; ++n)
                file.prefix251[n] = local_[n];
            file.ready251.store(true, std::memory_order_release);
        }
    }

''' + anchor)
    change('''    Map current = map_.map;
    bool cgroup = false;
    for (sal_Int32 i = 0;;) {''', '''    Map current = map_.map;
    bool cgroup = false;
    constexpr std::u16string_view prefix = u"com.sun.star.";
    // Compare the fixed UTF-16 prefix directly on the registry hot path.
    bool qualified = name.getLength() >= sal_Int32(prefix.size());
    for (sal_Int32 n = 0; qualified && n != sal_Int32(prefix.size()); ++n)
        qualified = name[n] == prefix[n];
    sal_Int32 i = qualified && path.resume251(*file_, current) ? prefix.size() : 0;
    for (;;) {''')
    change('''        sal_Int32 off = findInMap(
            file_, current.begin, current.size, name, i, j - i);''','''        auto child = qualified && !cgroup && i == sal_Int32(prefix.size())
            ? file_->child251(std::u16string_view(name).substr(i, j-i)) : nullptr;
        sal_uInt32 cached = child ? child->load(std::memory_order_relaxed) : 0;
        constexpr sal_uInt32 module251 = 0x80000000u;
        constexpr sal_uInt32 offset251 = (1u << 21) - 1;
        sal_uInt32 off;
        if (cached & module251)
            off = cached & offset251;
        else if (cached)
            off = cached - 1;
        else {
            off = findInMap(file_, current.begin, current.size, name, i, j - i);
            if (child && off < module251 - 1)
                child->store(off + 1u, std::memory_order_relaxed);
        }''')
    start = text.index('        int v = file_->read8(off);',text.index('static sal_uInt32 findOffset251('))
    end = text.index('        current.begin = reinterpret_cast< MapEntry const * >(',start)
    block = text[start:end]
    if block.count('current.size')!=2 or 'file_->size' not in block or '(v & 0x3F) == 7' not in block:
        raise ValueError('review map validation')
    change(block,'''        if (cached & module251)
            current.size = (cached & ~module251) >> 21;
        else {
''' + indent(block,'    ') + '''        }
''')
    change('        i = j + 1;', '''        // Only publish immutable module headers after validating the extent
        // and entering the ancestry. Constant groups have different semantics.
        if (child && !(cached & module251) && !cgroup
            && off <= offset251 && current.size < 1024)
            child->store(module251 | (current.size << 21) | off, std::memory_order_relaxed);
        if (qualified && !cgroup && j == sal_Int32(prefix.size()) - 1)
            path.publish251(*file_);
        i = j + 1;''')
    return text


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(adapt(Path(sys.argv[1]).read_text()))
