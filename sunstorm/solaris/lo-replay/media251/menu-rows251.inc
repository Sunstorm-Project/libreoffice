// SPDX-License-Identifier: MPL-2.0
// A SAX menu child stores the XML fields once. Only callers of the UNO
// descriptor API need a six-property sequence. Arbitrary edits preserve
// the exact property order, handles, values and types supplied by the user.
namespace
{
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

        OUString command(const std::string& ids) const
        {
            if (offset < Extended)
                return OUString::createFromAscii(ids.c_str() + offset);
            return offset == Extended ? details->command : OUString();
        }

        Row() = default;
        Row(Row&&) noexcept = default;
        Row& operator=(Row&&) noexcept = default;
        Row(const Row& other)
            : child(other.child),
              details(other.details ? std::make_unique<Details>(*other.details) : nullptr),
              style(other.style), offset(other.offset) {}

        Any descriptor(const Reference<XIndexContainer>& source, const std::string& ids) const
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
    sal_uInt16 first = 0;

    std::vector<Row>& editable()
    {
        if (frozen)
            throw css::uno::RuntimeException(u"Read-only menu view"_ustr);
        if (rows.use_count() > 1)
            rows = std::make_shared<Rows>(*rows);
        return rows->entries;
    }

    sal_Int32 visible() const { return sal_Int32(rows->entries.size()) - hidden; }

    // Translate a checked visible index, skipping excluded rows. Leaves
    // have no slot, so an ordinary leaf menu needs no secondary array.
    const Reference<XIndexContainer>& resolve(sal_Int32& index) const
    {
        if (!hidden && !rows->entries[index].child.is())
            return rows->entries[index].child;
        for (const auto& slot : slots)
        {
            if (slot.index > index)
                break;
            if (!slot.child.is())
                ++index;
            else if (slot.index == index)
                return slot.child;
        }
        return rows->entries[index].child;
    }

    // All parsed children use the root's mutex. No external UNO calls
    // are needed to walk the tree. Arbitrary edits are never interpreted.
    Reference<XIndexContainer> snapshotLocked(sal_uInt16 start)
    {
        auto* view = new MenuRows251(mutex, rows, start);
        Reference<XIndexContainer> result(view);
        view->hidden = hidden;
        sal_Int32 count = 0;
        if (!frozen)
        {
            for (const auto& row : rows->entries)
            {
                if (row.offset == Row::Custom)
                    return {};
                count += row.child.is();
            }
        }
        view->slots.reserve(frozen ? slots.size() : size_t(count));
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
        if (frozen)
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

        const OUString& expand(const Row& row, const std::string& ids)
        {
            if (row.offset >= Row::Extended)
            {
                if (row.offset == Row::Extended)
                    return row.details->command;
                return empty;
            }
            const std::string_view key(ids.c_str() + row.offset);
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

    // Only used before the new snapshot is published. The live tree
    // detaches on mutation. Never call command policy under its mutex.
    sal_uInt16 reserveIds(PolicyCommand& scratch, const OUString& module, sal_uInt16 next,
                          css::uno::Reference<css::uno::XInterface>& policy,
                          bool (*include)(const OUString&, const OUString&, css::uno::Reference<css::uno::XInterface>&))
    {
        if (!frozen)
            throw css::uno::RuntimeException(u"Missing menu snapshot"_ustr);
        std::vector<sal_Int32> excluded;
        auto slot = slots.begin();
        sal_Int32 logical = 0;
        for (sal_Int32 i = 0; i < sal_Int32(rows->entries.size()); ++i)
        {
            const Slot* current = nullptr;
            if (slot != slots.end() && slot->index == i)
            {
                current = &*slot++;
                if (!current->child.is())
                    continue;
            }
            const sal_Int32 index = logical++;
            if (!include(scratch.expand(rows->entries[i], rows->ids), module, policy))
            {
                excluded.push_back(index);
                continue;
            }
            if (next == SAL_MAX_UINT16)
                throw css::uno::RuntimeException(u"Menu command ID overflow"_ustr);
            ++next;
            if (current)
            {
                // snapshotLocked constructs every child as a MenuRows251.
                auto* sub = dynamic_cast<MenuRows251*>(current->child.get());
                if (!sub)
                    throw css::uno::RuntimeException(u"Invalid frozen menu descriptor"_ustr);
                next = sub->reserveIds(scratch, module, next, policy, include);
            }
        }
        if (!excluded.empty())
            exclude(excluded);
        return next;
    }

    // Merge ordered visible exclusions with prior physical slots. Do
    // not detach or copy the XML rows, even for repeated filtering.
    void exclude(const std::vector<sal_Int32>& excluded)
    {
        ShareGuard lock(mutex);
        if (!frozen)
            throw css::uno::RuntimeException(u"Missing menu snapshot"_ustr);
        if (excluded.empty())
            return;
        std::vector<Slot> merged;
        merged.reserve(slots.size() + excluded.size());
        auto old = slots.begin();
        sal_Int32 skipped = 0;
        sal_Int32 previous = -1;
        for (sal_Int32 index : excluded)
        {
            check(index);
            if (index <= previous)
                throw css::uno::RuntimeException(u"Unordered menu exclusions"_ustr);
            previous = index;
            while (old != slots.end() && old->index <= index + skipped)
            {
                if (!old->child.is())
                    ++skipped;
                else if (old->index == index + skipped)
                {
                    ++old;
                    break;
                }
                merged.push_back(*old++);
            }
            merged.push_back({index + skipped, {}});
        }
        while (old != slots.end())
            merged.push_back(*old++);
        slots.swap(merged);
        hidden += sal_Int32(excluded.size());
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
        const auto& nested = resolve(index);
        const auto& row = rows->entries[index];
        if (row.offset == Row::Custom)
            return false;
        command = row.command(rows->ids);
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
        const auto& nested = resolve(index);
        return rows->entries[index].descriptor(nested, rows->ids);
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
