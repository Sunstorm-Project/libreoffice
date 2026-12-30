// SPDX-License-Identifier: MPL-2.0
// A SAX menu child stores the XML fields once. Only callers of the UNO
// descriptor API need a six-property sequence. Arbitrary edits preserve
// the exact property order, handles, values and types supplied by the user.
namespace
{
// Immutable, indexed sibling ranges shared by all windows. Only the
// installed reader supplies a source, after comparing the full XML stream.
struct MenuSource251
{
    struct Item { sal_uInt16 command; unsigned char branch, style; };
    struct Range { sal_uInt16 first, count; };
    const char* commands;
    const sal_Int16* styles;
    const Item* items;
    const Range* ranges;

    const Item& at(sal_uInt16 branch, sal_Int32 i) const
    {
        return items[ranges[branch].first + i];
    }
};

class MenuRows251 final : public cppu::WeakImplHelper<XIndexContainer>
{
    struct Row
    {
        // Installed menu rows normally have only an ID and style.
        // Keep optional XML strings and arbitrary UNO edits off that path.
        struct Details
        {
            OUString command;
            OUString help;
            OUString label;
            Sequence<PropertyValue> custom;
        };
        // Ordinary IDs are ASCII. Offsets survive vector moves and snapshot
        // detachment. Reserved values cannot name a byte in the command pool.
        static constexpr sal_uInt16 Custom = SAL_MAX_UINT16;
        static constexpr sal_uInt16 Separator = Custom - 1;
        static constexpr sal_uInt16 Extended = Separator - 1;
        Reference<XIndexContainer> child;
        std::unique_ptr<Details> details;
        sal_Int16 style = 0;
        sal_uInt16 offset = Separator;

        OUString command(const char* ids) const
        {
            if (offset < Extended)
                return OUString::createFromAscii(ids + offset);
            return offset == Extended ? details->command : OUString();
        }

        Row() = default;
        Row(Row&&) noexcept = default;
        Row& operator=(Row&&) noexcept = default;
        Row(const Row& other)
            : child(other.child),
              details(other.details ? std::make_unique<Details>(*other.details) : nullptr),
              style(other.style), offset(other.offset) {}

        Any descriptor(const Reference<XIndexContainer>& source, const char* ids) const
        {
            if (offset == Custom)
                return Any(details->custom);
            if (offset == Separator)
                return Any(Sequence<PropertyValue>{comphelper::makePropertyValue(
                    ITEM_DESCRIPTOR_TYPE, css::ui::ItemType::SEPARATOR_LINE)});

            Sequence<PropertyValue> props(6);
            const OUString empty;
            menuProperties251(props, command(ids), details ? details->help : empty,
                              details ? details->label : empty, style);
            props.getArray()[2].Value <<= source;
            return Any(props);
        }
    };

    static_assert(sizeof(void*) != 4 || sizeof(Row) == 12);

    ShareableMutex mutex;
    struct Rows
    {
        std::vector<Row> entries;
        std::string ids;
    };
    std::shared_ptr<Rows> rows;
    // The generated catalog is shared by the whole translation unit.
    // Branch zero denotes ordinary SAX rows with a private string pool.
    static constexpr MenuSource251 source{};
    const char* commands() const { return branch ? source.commands : rows->ids.c_str(); }
    sal_Int32 count() const {
        return rows ? sal_Int32(rows->entries.size()) : source.ranges[branch].count;
    }

    static Row decoded(const MenuSource251& data, const MenuSource251::Item& item)
    {
        Row row;
        if (item.command)
            row.offset = item.command;
        row.style = data.styles[item.style];
        return row;
    }
    // Physical row numbers never change in a frozen view. Store only
    // submenus and hidden entries. A null child marks a hidden row.
    struct Slot
    {
        sal_Int32 index;
        Reference<XIndexContainer> child;
    };
    std::vector<Slot> slots;
    sal_Int32 hidden = 0;
    bool frozen = false;
    unsigned char branch = 0;
    sal_uInt16 first = 0;

    std::vector<Row>& editable()
    {
        if (frozen)
            throw css::uno::RuntimeException(u"Read-only menu view"_ustr);
        if (!rows)
        {
            // Materialize only the edited level. Previously returned child
            // references keep their identity, including any descendant edits.
            auto data = std::make_shared<Rows>();
            data->entries.reserve(count());
            for (sal_Int32 i = 0; i < count(); ++i)
            {
                Row row;
                sal_Int32 physical = i;
                auto child = resolve(physical, row);
                row.child = std::move(child);
                data->entries.push_back(std::move(row));
            }
            rows = std::move(data);
            slots.clear();
        }
        else if (rows.use_count() > 1)
            rows = std::make_shared<Rows>(*rows);
        return rows->entries;
    }

    sal_Int32 visible() const { return count() - hidden; }

    // Slots are ordered by physical row. Only an actual request for a
    // child publishes its UNO identity. Never alias the editable child
    // of a frozen snapshot. All slot mutations hold the root mutex.
    Reference<XIndexContainer> resolve(sal_Int32& index, Row& scratch)
    {
        if (rows && !hidden && !rows->entries[index].child.is())
            return {};
        auto pos = slots.begin();
        for (; pos != slots.end() && pos->index <= index; ++pos)
        {
            if (!pos->child.is())
                ++index;
            else if (pos->index == index)
                break;
        }
        const bool cached = pos != slots.end() && pos->index == index;
        if (rows)
            return cached ? pos->child : rows->entries[index].child;
        const auto& item = source.at(branch, index);
        scratch = decoded(source, item);
        if (!item.branch)
            return {};
        if (cached)
            return pos->child;
        Reference<XIndexContainer> child(new MenuRows251(mutex, item.branch, frozen));
        slots.insert(pos, Slot{index, child});
        return child;
    }

    // All parsed children use the root's mutex. No external UNO calls
    // are needed to walk the tree. Arbitrary edits are never interpreted.
    Reference<XIndexContainer> snapshotLocked(sal_uInt16 start)
    {
        auto* view = new MenuRows251(mutex, rows, start);
        Reference<XIndexContainer> result(view);
        view->branch = branch;
        view->hidden = hidden;
        sal_Int32 count = 0;
        if (!frozen && rows)
        {
            for (const auto& row : rows->entries)
            {
                if (row.offset == Row::Custom)
                    return {};
                count += row.child.is();
            }
        }
        view->slots.reserve((frozen || !rows) ? slots.size() : size_t(count));
        auto freeze = [&](sal_Int32 index, const Reference<XIndexContainer>& child) {
            auto* sub = dynamic_cast<MenuRows251*>(child.get());
            if (!sub)
                return false;
            auto copy = sub->snapshotLocked(0);
            if (!copy.is())
                return false;
            view->slots.push_back({index, std::move(copy)});
            return true;
        };
        if (frozen || !rows)
        {
            for (const auto& slot : slots)
            {
                if (!slot.child.is())
                    view->slots.push_back(slot);
                else if (!freeze(slot.index, slot.child))
                    return {};
            }
        }
        else if (count)
        {
            for (sal_Int32 i = 0; i < sal_Int32(rows->entries.size()); ++i)
                if (rows->entries[i].child.is() && !freeze(i, rows->entries[i].child))
                    return {};
        }
        return result;
    }

    MenuRows251(const ShareableMutex& guard, const std::shared_ptr<Rows>& data,
                sal_uInt16 start)
        : mutex(guard), rows(data), frozen(true), first(start) {}

    void check(sal_Int32 index)
    {
        if (index < 0 || index >= visible())
            throw IndexOutOfBoundsException(OUString(), static_cast<cppu::OWeakObject*>(this));
    }

    Row customRow(const Any& value)
    {
        Row row;
        row.offset = Row::Custom;
        row.details = std::make_unique<Row::Details>();
        if (!(value >>= row.details->custom))
            throw IllegalArgumentException(
                u"Type must be css::uno::Sequence< css::beans::PropertyValue >"_ustr,
                static_cast<cppu::OWeakObject*>(this), 2);
        return row;
    }

public:
    const ShareableMutex& menuMutex251() const { return mutex; }

    explicit MenuRows251(const ShareableMutex& guard)
        : mutex(guard), rows(std::make_shared<Rows>()) {}

    MenuRows251(const ShareableMutex& guard, unsigned char range, bool snapshot = false)
        : mutex(guard), frozen(snapshot), branch(range) {}

    sal_uInt16 firstId() const { return first; }

    Reference<XIndexContainer> snapshot(sal_uInt16 start)
    {
        ShareGuard lock(mutex);
        return snapshotLocked(start);
    }

    // A policy callback can retain the ID. Detach in that case before
    // reusing the temporary storage for the next sibling or child.
    struct PolicyCommand
    {
        OUString text;
        sal_Int32 capacity = 0;

        const OUString& expand(const Row& row, const char* ids)
        {
            if (row.offset >= Row::Extended)
            {
                if (row.offset == Row::Extended)
                    return row.details->command;
                return empty;
            }
            const std::string_view key(ids + row.offset);
            const auto n = static_cast<sal_Int32>(key.size());
            if (!n)
                return empty;
            if (capacity >= n)
            {
                auto* previous = text.pData;
                rtl_uString_ensureCapacity(&text.pData, text.getLength());
                if (text.pData != previous)
                    capacity = text.getLength();
            }
            if (n > capacity)
            {
                capacity = std::max<sal_Int32>(n, 48);
                rtl_uString_new_WithLength(&text.pData, capacity);
            }
            std::copy(key.begin(), key.end(), text.pData->buffer);
            text.pData->buffer[n] = 0;
            text.pData->length = n;
            return text;
        }

        const OUString empty;
    };

    using Policy = css::uno::Reference<css::uno::XInterface>;
    using Include = bool (*)(const OUString&, const OUString&, Policy&);

    // Compute depth-first IDs on the unpublished snapshot. A branch
    // without edits or exclusions needs no UNO object during this walk.
    // No policy callback runs under the root mutex.
    sal_uInt16 scan(PolicyCommand& scratch, const OUString& module, sal_uInt16 next,
                    Policy& policy, Include include, unsigned char range, const Rows* data,
                    std::vector<Slot>& state, sal_Int32& omitted)
    {
        // A recursive call without a child object always scans a stock
        // range. Mutable rows can occur only at this object's own level.
        const auto n = data ? sal_Int32(data->entries.size()) : source.ranges[range].count;
        size_t cursor = 0;
        for (sal_Int32 i = 0; i < n; ++i)
        {
            const bool current = cursor < state.size() && state[cursor].index == i;
            if (current && !state[cursor].child.is())
            {
                ++cursor;
                continue;
            }
            const auto* item = data ? nullptr : &source.at(range, i);
            Row local;
            if (item)
                local = decoded(source, *item);
            const auto& row = item ? local : data->entries[i];
            if (!include(scratch.expand(row, commands()), module, policy))
            {
                if (current)
                    state[cursor].child.clear();
                else
                    state.insert(state.begin() + cursor, Slot{i, {}});
                ++cursor;
                ++omitted;
                continue;
            }
            if (next == SAL_MAX_UINT16)
                throw css::uno::RuntimeException(u"Menu command ID overflow"_ustr);
            ++next;
            if (current)
            {
                auto* sub = dynamic_cast<MenuRows251*>(state[cursor++].child.get());
                if (!sub)
                    throw css::uno::RuntimeException(u"Invalid frozen menu descriptor"_ustr);
                next = sub->reserveIds(scratch, module, next, policy, include);
            }
            else if (item && item->branch)
            {
                std::vector<Slot> nested;
                sal_Int32 skipped = 0;
                next = scan(scratch, module, next, policy, include, item->branch, nullptr, nested, skipped);
                if (!nested.empty())
                {
                    auto* child = new MenuRows251(mutex, item->branch, true);
                    Reference<XIndexContainer> owner(child);
                    child->slots.swap(nested);
                    child->hidden = skipped;
                    state.insert(state.begin() + cursor, Slot{i, std::move(owner)});
                    ++cursor;
                }
            }
        }
        return next;
    }

    sal_uInt16 reserveIds(PolicyCommand& scratch, const OUString& module, sal_uInt16 next,
                          Policy& policy, Include include)
    {
        if (!frozen)
            throw css::uno::RuntimeException(u"Missing menu snapshot"_ustr);
        return scan(scratch, module, next, policy, include, branch, rows.get(), slots, hidden);
    }

    void append(const OUString& command, const OUString& help,
                const Reference<XIndexContainer>& child, const OUString& label,
                sal_Int16 style, bool separator)
    {
        ShareGuard lock(mutex);
        Row row;
        auto& entries = editable();
        row.child = child;
        row.style = style;
        if (!separator)
        {
            const std::u16string_view text(command);
            assert(!branch);
            auto& ids = rows->ids;
            if (text.size() < Row::Extended - ids.size()
                && std::all_of(text.begin(), text.end(), [](char16_t c) { return c && c < 128; }))
            {
                row.offset = static_cast<sal_uInt16>(ids.size());
                ids.resize(ids.size() + text.size() + 1);
                std::copy(text.begin(), text.end(), ids.begin() + row.offset);
            }
            else
                row.offset = Row::Extended;
        }
        if (row.offset == Row::Extended || !help.isEmpty() || !label.isEmpty())
        {
            row.details = std::make_unique<Row::Details>();
            if (row.offset == Row::Extended)
                row.details->command = command;
            row.details->help = help;
            row.details->label = label;
        }
        entries.push_back(std::move(row));
    }

    bool compact()
    {
        ShareGuard lock(mutex);
        if (!rows)
            return true;
        for (const auto& row : rows->entries)
            if (row.offset == Row::Custom)
                return false;
        return true;
    }

    bool read(sal_Int32 index, OUString& command, Reference<XIndexAccess>& child,
              OUString& label, sal_Int16& style, bool& separator)
    {
        ShareGuard lock(mutex);
        check(index);
        Row scratch;
        const auto nested = resolve(index, scratch);
        const auto& row = rows ? rows->entries[index] : scratch;
        if (row.offset == Row::Custom)
            return false;
        command = row.command(commands());
        if (row.details)
            label = row.details->label;
        else
            label.clear();
        style = row.style;
        separator = row.offset == Row::Separator;
        child.set(nested.get());
        return true;
    }

    css::uno::Type SAL_CALL getElementType() override
    {
        return cppu::UnoType<Sequence<PropertyValue>>::get();
    }

    sal_Bool SAL_CALL hasElements() override
    {
        ShareGuard lock(mutex);
        return visible() != 0;
    }

    sal_Int32 SAL_CALL getCount() override
    {
        ShareGuard lock(mutex);
        return visible();
    }

    Any SAL_CALL getByIndex(sal_Int32 index) override
    {
        ShareGuard lock(mutex);
        check(index);
        Row scratch;
        const auto nested = resolve(index, scratch);
        const auto& row = rows ? rows->entries[index] : scratch;
        return row.descriptor(nested, commands());
    }

    void SAL_CALL insertByIndex(sal_Int32 index, const Any& value) override
    {
        // ItemContainer validates the argument type before the index.
        Row row = customRow(value);
        ShareGuard lock(mutex);
        if (index != visible())
            check(index);
        auto& data = editable();
        data.insert(data.begin() + index, std::move(row));
    }

    void SAL_CALL replaceByIndex(sal_Int32 index, const Any& value) override
    {
        Row row = customRow(value);
        ShareGuard lock(mutex);
        check(index);
        editable()[index] = std::move(row);
    }

    void SAL_CALL removeByIndex(sal_Int32 index) override
    {
        ShareGuard lock(mutex);
        check(index);
        auto& data = editable();
        data.erase(data.begin() + index);
    }
};
}

// Only the Solaris menubar implementation calls these private readers.
// Never reinterpret arbitrary UNO descriptors as XML rows.
bool menuCompact251(const Reference<XIndexAccess>& rows)
{
    auto* menu = dynamic_cast<MenuRows251*>(rows.get());
    return menu && menu->compact();
}

bool menuRead251(const Reference<XIndexAccess>& rows, sal_Int32 i, OUString& command,
                 Reference<XIndexAccess>& child, OUString& label, sal_Int16& style,
                 bool& separator)
{
    auto* menu = dynamic_cast<MenuRows251*>(rows.get());
    return menu && menu->read(i, command, child, label, style, separator);
}

Reference<XIndexAccess> menuSnapshot251(const Reference<XIndexAccess>& rows, sal_uInt16 first)
{
    auto* menu = dynamic_cast<MenuRows251*>(rows.get());
    if (!menu)
        return {};
    return Reference<XIndexAccess>(menu->snapshot(first).get());
}

sal_uInt16 menuFirst251(const Reference<XIndexAccess>& rows)
{
    auto* menu = dynamic_cast<MenuRows251*>(rows.get());
    return menu ? menu->firstId() : 0;
}

sal_uInt16 menuReserve251(const Reference<XIndexAccess>& rows, const OUString& module,
                          sal_uInt16 first, css::uno::Reference<css::uno::XInterface>& policy,
                          bool (*include)(const OUString&, const OUString&, css::uno::Reference<css::uno::XInterface>&))
{
    auto* menu = dynamic_cast<MenuRows251*>(rows.get());
    if (!menu)
        throw css::uno::RuntimeException(u"Missing menu snapshot"_ustr);
    MenuRows251::PolicyCommand scratch;
    return menu->reserveIds(scratch, module, first, policy, include);
}
