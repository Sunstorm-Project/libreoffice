#include "cacheitem.hxx"
#include "constant.hxx"
#include <com/sun/star/beans/NamedValue.hpp>
#include <cstdio>

using namespace filter::config;
using css::uno::Any;
using css::uno::Sequence;
using css::beans::NamedValue;

static void compare(const StoredItem251& row, const CacheItem& expected)
{
    auto actual = row.snapshot();
    assert(actual.size() == expected.size());
    for (const auto& pair: expected)
    {
        auto key = pair.first.maString;
        assert(row.lookup(key) && row.getValue(key) == pair.second);
    }
    assert(!row.lookup(u"Absent"_ustr));
    for (bool f : {true,false})
        for (bool m : {true,false})
            assert(actual.getAsPackedPropertyValueList(f,m) == expected.getAsPackedPropertyValueList(f,m));
    const NamedValue cases[] = {
        {PROPNAME_NAME,Any(u"writer8"_ustr)},
        {PROPNAME_EXTENSIONS,Any(Sequence<OUString>{ u"odt"_ustr })},
        {PROPNAME_EXTENSIONS,Any(Sequence<OUString>{ u"doc"_ustr })},
        {PROPNAME_FLAGS,Any()}, {PROPNAME_FLAGS,Any(sal_Int32(12))},
        {PROPNAME_FLAGS,Any(true)}, {PROPNAME_TYPE,Any(u"writer8"_ustr)},
        {PROPNAME_DOCUMENTSERVICE,Any(u"service"_ustr)}, {u"Absent"_ustr,Any()},
        {PROPNAME_CLIPBOARDFORMAT,Any()}, {PROPNAME_PREFERRED,Any(true)}
    };
    for (size_t i=0; i<=std::size(cases); ++i)
        for (size_t j=i; j<=std::size(cases); ++j)
        {
            auto props = std::span(cases).subspan(i,j-i);
            assert(expected.haveProps(props) == row.matches(props,true));
            assert(expected.dontHaveProps(props) == row.matches(props,false));
        }
}

#include "check-filter-extensions251.inc"

int main()
{
    checkExtensions251();
    static_assert(sizeof(StoredItem251)==2*sizeof(void*));
    StoredItem251 pending;
    assert(pending.pendingType251() && !pending.lookup(PROPNAME_NAME));
    assert(pending.snapshot().empty() && pending.pendingType251());
    auto copy = pending;
    copy.edit()[PROPNAME_NAME] <<= u"new"_ustr;
    assert(!copy.pendingType251() && pending.pendingType251());
    copy = pending;
    assert(copy.pendingType251() && !copy.lookup(PROPNAME_NAME));
    const OUString key = u"writer8"_ustr;
    const Sequence<OUString> typeKeys{ PROPNAME_PREFERREDFILTER, PROPNAME_DETECTSERVICE,
        PROPNAME_URLPATTERN, PROPNAME_EXTENSIONS, PROPNAME_PREFERRED, PROPNAME_CLIPBOARDFORMAT };
    const Sequence<OUString> filterKeys{ PROPNAME_TYPE, PROPNAME_FILTERSERVICE,
        PROPNAME_DOCUMENTSERVICE, PROPNAME_FLAGS };
    // Include all-constant, dense and partially packed rows. Empty lists of
    // another element type must never be canonicalized to string lists.
    for (unsigned mask = 0; mask < 64; ++mask) {
        Sequence<Any> data{Any(), Any(OUString()), Any(Sequence<OUString>{}),
                           Any(Sequence<OUString>{}), Any(false), Any(OUString())};
        CacheItem expected;
        expected[PROPNAME_NAME] <<= key;
        for (int i = 0; i != 6; ++i) {
            if (mask & (1u << i))
                data.getArray()[i] = i == 2 ? Any(Sequence<sal_Int32>{}) : Any(key);
            expected[typeKeys[i]] = data.getConstArray()[i];
        }
        StoredItem251 row(typeKeys, data, Any(key));
        auto clone = row;
        data.getArray()[0] <<= sal_Int32(-1);
        compare(clone, expected);
        row.edit()[PROPNAME_PREFERRED] <<= true;
        compare(clone, expected);
    }
    for (int kind = 0; kind != 4; ++kind)
    {
        bool type = kind == 0;
        auto fields = type ? typeKeys : filterKeys;
        Sequence<Any> values = type
            ? Sequence<Any>{Any(key),Any(u"detect"_ustr), Any(Sequence<OUString>{}),
                Any(Sequence<OUString>{u"odt"_ustr,u"ott"_ustr}), Any(true), Any()}
            : Sequence<Any>{Any(key),Any(u"filter"_ustr),Any(u"service"_ustr),Any(sal_Int32(12))};
        if (kind==2)
            values.realloc(3);
        if (kind==3)
            values.getArray()[3] <<= sal_Int32(0);
        CacheItem original;
        if (type)
            original[PROPNAME_NAME] <<= key;
        for (sal_Int32 i = 0; i != values.getLength(); ++i)
            original[fields[i]] = values[i];
        Any extra;
        if (type)
            extra <<= key;
        else
        {
            if (kind == 1 || kind == 3)
            {
                extra = values.getConstArray()[3];
                values.getArray()[3] <<= kind == 3 ? Sequence<OUString>{}
                    : Sequence<OUString>{u"IMPORT"_ustr, u"ALIEN"_ustr};
            }
            else
                values.realloc(4); // A void provider field is absent from the descriptor.
        }
        StoredItem251 entry(fields, values, extra);
        if (!type)
            assert(entry.lookup(fields.getConstArray()[0]) == &values.getConstArray()[0]);
        if (kind == 1) {
            Sequence<OUString> raw;
            assert((values.getConstArray()[3] >>= raw) && raw.getLength() == 2);
        }
        fields.getArray()[0]=u"changed"_ustr;
        values.getArray()[0].clear();
        compare(entry,original);
        assert(entry.getUnpackedValueOrDefault(PROPNAME_FLAGS,sal_Int32(-1)) == (kind==1 ? 12 : kind==3 ? 0 : -1));
        CacheItemList left;
        left[key] = entry;
        CacheItemList right = left;
        CacheItem delta;
        delta[PROPNAME_MEDIATYPE] <<= u"text/plain"_ustr;
        delta[PROPNAME_NAME] <<= key;
        delta[PROPNAME_FLAGS] <<= sal_Int32(3);
        right.at(key).update(delta);
        CacheItem changed = original;
        changed.update(delta);
        compare(right.at(key),changed);
        compare(left.at(key),original);
        left = right;
        right.at(key).edit()[PROPNAME_MEDIATYPE].clear();
        compare(left.at(key),changed);
        left.at(key) = original;
        compare(left.at(key),original);
        left.at(key) = std::move(entry);
        compare(left.at(key),original);
    }
    std::puts("Native filter and type snapshots, queries, packing, overrides and clone isolation passed");
}
