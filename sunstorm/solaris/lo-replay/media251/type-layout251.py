# SPDX-License-Identifier: MPL-2.0
"""Separate UNO directories and interface records in the native build tool."""
from pathlib import Path
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review unoidl-write near ' + old[:64])
    return text.replace(old, new)


helpers = r'''
using Items251 = std::map<OUString, Item>;
using Counts251 = std::map<OUString, size_t>;

void countBases251(Items251 const& items, Counts251& counts) {
    for (auto const& item : items) {
        auto const& entry = item.second;
        if (entry.entity->getSort() == unoidl::Entity::SORT_MODULE) {
            countBases251(entry.module, counts);
        } else if (entry.entity->getSort() == unoidl::Entity::SORT_INTERFACE_TYPE) {
            auto const* iface = static_cast<unoidl::InterfaceTypeEntity*>(entry.entity.get());
            for (auto const& base : iface->getDirectMandatoryBases())
                ++counts[base.name];
        }
    }
}

// Include popular parents in the same file page as the root. Every
// reference uses the existing indexed-string representation.
void seed251(osl::File& file, Items251 const& items) {
    Counts251 counts;
    countBases251(items, counts);
    std::vector<std::pair<size_t, OUString>> order;
    for (auto const& entry : counts)
        if (entry.second > 1)
            order.emplace_back(entry.second, entry.first);
    std::sort(order.rbegin(), order.rend());
    for (auto const& entry : order) {
        // Reserve at least 1196 bytes for the initial module directories.
        if (getOffset(file) + 4 + entry.second.getLength() > 2900)
            break;
        writeIdxName(file, entry.second);
    }
}

struct Table251 {
    Items251* items;
    sal_uInt64* target;
    sal_uInt64 bytes;
};

void collect251(std::vector<Table251>& tables, Items251& items, sal_uInt64& target, bool root) {
    sal_uInt64 bytes = root ? 0 : 5;
    bytes += 8 * items.size();
    // Name offsets are relative to this directory until emission. Any
    // NUL-terminated suffix can share storage within the same namespace.
    for (auto& i : items) {
        if (std::none_of(items.begin(), items.end(), [&](auto const& j) {
                return j.first.getLength() > i.first.getLength() && j.first.endsWith(i.first);
            })) {
            i.second.nameOffset = bytes;
            bytes += i.first.getLength() + 1;
        }
    }
    for (auto& i : items)
        if (!i.second.nameOffset)
            for (auto const& j : items)
                if (j.second.nameOffset && j.first.endsWith(i.first)) {
                    i.second.nameOffset = j.second.nameOffset + j.first.getLength() - i.first.getLength();
                    break;
                }
    tables.push_back({&items, &target, bytes});
    for (auto& i : items)
        if (i.second.entity->getSort() == unoidl::Entity::SORT_MODULE)
            collect251(tables, i.second.module, i.second.dataOffset, false);
}

sal_uInt64 directory251(osl::File& file, Items251& items) {
    sal_uInt64 root = 0;
    std::vector<Table251> tables;
    collect251(tables, items, root, true);
    for (auto i = tables.begin(); i != tables.end(); ++i) {
        auto pos = getOffset(file);
        auto left = 4096 - pos % 4096;
        // Prefer the next namespace in directory order when it fits.
        // Fill tails with a pending table that fits before adding any padding.
        if (i != tables.begin() && left < 4096 && i->bytes > left) {
            auto chosen = tables.end();
            for (auto j = i + 1; j != tables.end(); ++j)
                if (j->bytes <= left && (chosen == tables.end() || chosen->bytes < j->bytes))
                    chosen = j;
            if (chosen == tables.end()) {
                static char const zero[4096] = {};
                write(file, zero, left);
                pos += left;
            } else {
                std::rotate(i, chosen, chosen + 1);
            }
        }
        *i->target = pos;
        if (i->target != &root) {
            write8(file, 0);
            write32(file, i->items->size());
        }
        for (size_t j = 0; j < i->items->size(); ++j)
            write64(file, 0);
        std::map<sal_uInt64, OUString> names;
        for (auto& item : *i->items) {
            if (!item.second.nameOffset)
                throw std::runtime_error("missing UNOIDL name");
            item.second.nameOffset += pos;
            names.emplace(item.second.nameOffset, item.first);
        }
        for (auto const& name : names)
            if (name.first == getOffset(file))
                writeNulName(file, name.second);
        if (getOffset(file) - pos != i->bytes)
            throw std::runtime_error("UNOIDL directory size changed");
    }
    return root;
}

void seek251(osl::File& file, sal_uInt64 offset) {
    if (offset >= 0x80000000 || file.setPos(osl_Pos_Absolut, offset) != osl::FileBase::E_None)
        throw std::runtime_error("cannot seek in UNOIDL output");
}

void fill251(osl::File& file, Items251 const& items, sal_uInt64 offset) {
    seek251(file, offset);
    for (auto const& item : items) {
        if (!item.second.nameOffset || !item.second.dataOffset)
            throw std::runtime_error("unwritten UNOIDL item");
        write32(file, item.second.nameOffset);
        write32(file, item.second.dataOffset);
    }
    for (auto const& item : items)
        if (item.second.entity->getSort() == unoidl::Entity::SORT_MODULE)
            fill251(file, item.second.module, item.second.dataOffset + 5);
}

void leaves251(osl::File& file, Items251& map, bool interfaces)
{
    for (auto & i: map) {
        auto sort = i.second.entity->getSort();
        if (sort != unoidl::Entity::SORT_MODULE &&
            (sort == unoidl::Entity::SORT_INTERFACE_TYPE) != interfaces)
            continue;
        switch (sort) {
        case unoidl::Entity::SORT_MODULE:
            leaves251(file, i.second.module, interfaces);
            break;
'''


def adapt(source):
    source = once(source, '#include <iostream>', '#include <iostream>\n#include <stdexcept>')
    source = once(source, '''sal_uInt64 writeMap(
    osl::File & file, std::map< OUString, Item > & map, std::size_t * rootSize)
{
    for (auto & i: map) {
        switch (i.second.entity->getSort()) {
        case unoidl::Entity::SORT_MODULE:
            i.second.dataOffset = writeMap(file, i.second.module, nullptr);
            break;
''', helpers)
    start = source.index('    for (auto & i: map) {\n        i.second.nameOffset = writeNulName(')
    end = source.index('    return off;\n}', start)
    if source[start:end].count('write32(') != 3:
        raise ValueError('review UNOIDL module table')
    return source[:start] + '''}

sal_uInt64 writeMap(osl::File& file, Items251& items, std::size_t* rootSize)
{
    seed251(file, items);
    *rootSize = items.size();
    auto off = directory251(file, items);
    leaves251(file, items, true);
    leaves251(file, items, false);
    auto end = getOffset(file);
    fill251(file, items, off);
    seek251(file, end);
''' + source[end:]


if __name__ == '__main__':
    print(adapt(Path(sys.argv[1]).read_text()), end='')
