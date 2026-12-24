// SPDX-License-Identifier: MPL-2.0
// Compare logical values across builds independently of property identities.
// Lengths include embedded NULs and distinguish void, empty and missing.
static void emitText251(OUString const& value) {
    auto n = value.getLength();
    assert(std::fwrite(&n, sizeof n, 1, stdout) == 1);
    assert(std::fwrite(value.getStr(), sizeof(sal_Unicode), n, stdout) == std::size_t(n));
}

static void emitValue251(Any const& value) {
    emitText251(value.getValueTypeName());
    switch (value.getValueTypeClass()) {
        case css::uno::TypeClass_VOID: return;
        case css::uno::TypeClass_STRING: {
            OUString text;
            assert(value >>= text);
            emitText251(text);
            return;
        }
        case css::uno::TypeClass_BOOLEAN:
            std::putchar(*static_cast<sal_Bool const*>(value.getValue()));
            return;
        case css::uno::TypeClass_LONG:
            assert(std::fwrite(value.getValue(), sizeof(sal_Int32), 1, stdout) == 1);
            return;
        case css::uno::TypeClass_SEQUENCE: {
            Sequence<OUString> seq;
            if (value >>= seq) {
                auto n = seq.getLength();
                assert(std::fwrite(&n, sizeof n, 1, stdout) == 1);
                for (auto const& item : seq) emitText251(item);
                return;
            }
            break;
        }
        default: break;
    }
    std::fprintf(stderr, "unhandled type %s\n", value.getValueTypeName().toUtf8().getStr());
    std::abort();
}

static void checkRecords251(Collection& group, sal_Int32 expected) {
    auto keys = group.root->getElementNames();
    assert(keys.getLength() == expected);
    int fields = 0;
    for (auto const& key : keys) {
        emitText251(key);
        auto item = group.open(key);
        Sequence<Any> media, extensions, clipboard;
        if (expected == 185) {
            media = item->getPropertyValues({u"MediaType"_ustr});
            extensions = item->getPropertyValues({u"Extensions"_ustr});
            clipboard = item->getPropertyValues({u"ClipboardFormat"_ustr});
        }
        Reference<css::container::XNameAccess> access(item, UNO_QUERY_THROW);
        auto names = access->getElementNames();
        assert(names.hasElements());
        auto values = item->getPropertyValues(names);
        assert(values.getLength() == names.getLength());
        assert(item->getPropertyValues(names) == values);
        if (expected == 185) {
            assert(media.getLength() == 1 && extensions.getLength() == 1 && clipboard.getLength() == 1);
            auto full = item->getPropertyValues(
                {u"MediaType"_ustr, u"Extensions"_ustr, u"ClipboardFormat"_ustr});
            assert(full.getLength() == 3 && full[0] == media[0] &&
                   full[1] == extensions[0] && full[2] == clipboard[0]);
        }
        for (sal_Int32 i = 0; i < names.getLength(); ++i) {
            emitText251(names[i]);
            emitValue251(values[i]);
            ++fields;
        }
        emitText251(OUString());
    }
    std::fprintf(stderr, "%d records %d fields\n", int(expected), fields);
}
