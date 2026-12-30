// SPDX-License-Identifier: MPL-2.0
// Exercise the generated reader with both UNO reply shapes and bad inputs.
#include <any>
#include <cassert>
#include <stdexcept>
#include <string_view>
#include <vector>
using sal_Int32 = int;
using OUString = std::u16string_view;
constexpr auto operator""_ustr(const char16_t* s, size_t n) { return OUString(s,n); }
namespace uno {
struct XInterface {};
template<typename T> using Reference = T*;
template<typename T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    int getLength() const {return int(this->size());}
};
struct Any {
    std::any data;
    bool hasValue() const {return data.has_value();}
    template<typename T> bool operator>>=(T& value) const {
        if (auto p=std::any_cast<T>(&data)) {value=*p;return true;}
        return false;
    }
};
}
namespace beans {
struct PropertyValue { OUString Name; uno::Any Value; };
struct NamedValue { OUString Name; uno::Any Value; };
}
namespace lang {
struct IllegalArgumentException {
    OUString message;
    uno::Reference<uno::XInterface> owner;
    int index;
};
}
@READERS@
template<typename T> void fields() {
    uno::Sequence<T> rows;
    constexpr auto key=u"Name"_ustr;
    assert(loadValue251(rows,key,-1)==-1);
    rows.push_back({key,{41}});
    rows.push_back({u"name",{42}});
    assert(providerValue251({rows},key,-1)==41);
    rows.push_back({key,{false}});
    assert(providerValue251({rows},key,-1)==-1);
    assert(!providerValue251({rows},key,true));
    rows.push_back({key,{}});
    assert(providerValue251({rows},key,true));
    rows.push_back({key,{u"other"_ustr}});
    assert(providerValue251({rows},key,OUString())==u"other");
    assert(providerValue251({rows},u"Absent",17)==17);
}
int main() {
    const auto factory = [](OUString name) { return @FACTORY@; };
    for (auto uri : {u"private:factory/swriter",u"private:factory/scalc",u"private:factory/sdraw"})
        assert(factory(uri));
    for (auto uri : {u"private:factory/swriter?slot=21053",u"private:factory/swriter/web",
                     u"private:factory/scalc#Sheet1",u"private:factory/simpress",
                     u"private:stream",u"file:///tmp/existing.odt",u""})
        assert(!factory(uri));
    fields<beans::PropertyValue>();
    fields<beans::NamedValue>();
    assert(providerValue251({},u"Name",77)==77);
    try {providerValue251({17},u"Name",0);assert(false);}
    catch(const lang::IllegalArgumentException& e) {
        assert(e.message==u"Any contains wrong type." && !e.owner && e.index==-1);
    }
}
