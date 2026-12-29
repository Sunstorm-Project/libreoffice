// SPDX-License-Identifier: MPL-2.0
    // Construct an unpublished tree with the same lock and descriptor
    // conventions as the SAX handler. Only UNO edits need private text.
    static Reference<XIndexContainer> installedChild(const ShareableMutex& guard,
                                                      const StockRow251*& cursor, unsigned count)
    {
        auto* menu = new MenuRows251(guard);
        Reference<XIndexContainer> result(menu);
        auto& data = *menu->rows;
        data.installed = true;
        data.entries.reserve(count);
        while (count--)
        {
            const auto& input = *cursor++;
            auto& row = data.entries.emplace_back();
            if (input.command)
                row.offset = input.command;
            row.style = stockStyles251[input.style];
            if (input.children != 255)
                row.child = installedChild(guard, cursor, input.children);
        }
        return result;
    }

// Stream reader
Reference<XIndexAccess> stockMenu251(const Reference<css::io::XInputStream>& input)
{
    Reference<css::io::XSeekable> seek(input, UNO_QUERY);
    if (!seek.is() || seek->getPosition() != 0)
        return {};
    const auto length = seek->getLength();
    for (const auto& bar : stockBars251)
    {
        if (length != bar.bytes)
            continue;
        // Read only the selected file. A same-length customization must
        // reach the ordinary XML parser with the original stream position.
        Sequence<sal_Int8> block;
        sal_Int32 pos = 0;
        for (auto i = bar.begin; i < bar.end; ++i)
        {
            const char* p = stockText251 + stockTokens251[i];
            auto left = std::strlen(p);
            while (left)
            {
                if (pos == block.getLength())
                {
                    pos = 0;
                    auto got = input->readBytes(block, 2048);
                    if (got <= 0 || got != block.getLength())
                        throw css::io::IOException(u"Short menubar stream"_ustr);
                }
                const auto n = std::min(left, size_t(block.getLength() - pos));
                if (std::memcmp(p, block.getConstArray() + pos, n))
                {
                    seek->seek(0);
                    return {};
                }
                p += n;
                pos += static_cast<sal_Int32>(n);
                left -= n;
            }
        }
        if (pos != block.getLength() || seek->getPosition() != length)
            throw css::io::IOException(u"Inconsistent menubar stream"_ustr);
        auto* root = new RootItemContainer();
        Reference<XIndexAccess> result(static_cast<XIndexContainer*>(root));
        const StockRow251* cursor = stockRows251 + bar.first;
        for (sal_Int32 i = 0; i < bar.count; ++i)
        {
            const auto& item = *cursor++;
            auto child = MenuRows251::installedChild(root->menuMutex251(), cursor, item.children);
            Sequence<PropertyValue> props(6);
            menuProperties251(props, OUString::createFromAscii(stockText251 + item.command),
                              {}, {}, stockStyles251[item.style]);
            props.getArray()[2].Value <<= child;
            root->insertByIndex(i, Any(props));
        }
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "stockMenu251 %u\n", unsigned(bar.bytes));
        return result;
    }
    return {};
}
