// SPDX-License-Identifier: MPL-2.0
#include <algorithm>
#include <array>
#include <cassert>
#include <deque>
#include <memory>
#include <mutex>
#include <string>
#include <vector>
using sal_Int16=short;
using sal_Int32=int;
#define SAL_CALL
struct OUString:std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const { return empty(); }
};
OUString operator""_ustr(const char16_t* text,size_t size) { return {text,size}; }
struct Context {
    int calls=0, alive=0, locale=1;
    bool missing=false;
    Context& GetComponentContext() { return *this; }
    short getLocale() const { return locale; }
};
namespace css {
namespace lang { using Locale=int; }
namespace uno {
template<typename T> struct Sequence:std::vector<T> {
    using std::vector<T>::vector;
    int getLength() const { return this->size(); }
    T* getArray() { return this->data(); }
};
}
namespace i18n {
namespace KNumberFormatType { enum { SHORT=1,MEDIUM,LONG }; }
namespace KNumberFormatUsage { enum { DATE=1,TIME,DATE_TIME,FIXED_NUMBER,FRACTION_NUMBER,
                                     PERCENT_NUMBER,SCIENTIFIC_NUMBER,CURRENCY }; }
struct FormatElement {
    OUString formatCode,formatName,formatKey,formatType,formatUsage;
    short formatIndex;
    bool isDefault;
};
struct NumberFormatCode {
    short Type=0,Usage=0;
    OUString Code,DefaultName,NameID;
    short Index=0;
    bool Default=false;
    bool operator==(const NumberFormatCode&) const = default;
};
struct NumberFormatMapper {
    Context& ctx;
    explicit NumberFormatMapper(Context& c):ctx(c) { ++ctx.alive; }
    ~NumberFormatMapper() { --ctx.alive; }
    static auto create(Context& c) {
        ++c.calls;
        if (c.missing) throw 42;
        return std::make_shared<NumberFormatMapper>(c);
    }
    NumberFormatCode getFormatCode(short,short locale) {
        NumberFormatCode result;
        result.Index=locale;
        return result;
    }
};
}
}
using namespace css;
namespace comphelper {
template<typename T> auto containerToSequence(const std::vector<T>& v) {
    return uno::Sequence<T>(v.begin(),v.end());
}
}
struct Data {
    std::vector<int> requests;
    bool fail=false;
    uno::Sequence<i18n::FormatElement> getAllFormats(int locale) {
        requests.push_back(locale);
        if (fail) throw 17;
        uno::Sequence<i18n::FormatElement> result;
        if (locale==0) return result;
        short i=0;
        for (auto usage : {u"DATE",u"TIME",u"DATE_TIME",u"CURRENCY",u"FIXED_NUMBER",u"FRACTION_NUMBER",
                           u"PERCENT_NUMBER",u"SCIENTIFIC_NUMBER",u"unknown",u"",u"DATE"})
            for (auto type : {u"short",u"medium",u"long",u"",u"other"}) {
                result.push_back({OUString(1,char16_t(locale)),u"name",u"key",type,usage,i,bool(i%2)});
                ++i;
            }
        return result;
    }
};
// MAPPERS
int main() {
    Data left,right;
    before::NumberFormatCodeMapper a(left);
    after::NumberFormatCodeMapper b(right);
    for (int locale : {0,1,2,3,0,4,3,0,5,1,6,2,3,7,8,1,0}) {
        if (locale==7) {
            left.fail=right.fail=true;
            try { a.getAllFormatCodes(locale); assert(false); } catch (int n) { assert(n==17); }
            try { b.getAllFormatCodes(locale); assert(false); } catch (int n) { assert(n==17); }
            left.fail=right.fail=false;
        }
        assert(a.getAllFormatCodes(locale)==b.getAllFormatCodes(locale));
        for (short usage=-1;usage<=9;++usage) {
            assert(a.getAllFormatCode(usage,locale)==b.getAllFormatCode(usage,locale));
            for (short type=-1;type<=4;++type)
                assert(a.getDefault(type,usage,locale)==b.getDefault(type,usage,locale));
        }
        for (short i=-1;i<57;++i)
            assert(a.getFormatCode(i,locale)==b.getFormatCode(i,locale));
        assert(left.requests==right.requests);
    }
    Context old,now;
    {
        before::ImpSvNumberformatScan s(old);
        after::ImpSvNumberformatScan t(now);
        assert(old.alive==1 && now.calls==0);
        now.missing=true;
        try { t.InitKeywords(); assert(false); } catch(int n) { assert(n==42); }
        assert(t.bKeywordsNeedInit && now.alive==0);
        now.missing=false;
        t.InitKeywords();
        t.InitKeywords();
        assert(now.calls==2 && now.alive==0);
        now.locale=2;
        t.bKeywordsNeedInit=true;
        t.InitKeywords();
        assert(now.calls==3 && now.alive==0);
    }
    assert(old.alive==0);
}
