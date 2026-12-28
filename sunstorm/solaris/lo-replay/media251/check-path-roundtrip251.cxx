// SPDX-License-Identifier: MPL-2.0
// Exercise generated control and trial methods after URL normalization.
#include <algorithm>
#include <array>
#include <cassert>
#include <deque>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
using sal_Int32 = int;
using sal_uInt32 = unsigned;
using sal_Unicode = char16_t;
using LanguageType = int;
using View = std::u16string_view;
static std::deque<std::u16string> strings;
static unsigned scans;
struct OUString : View {
    using View::View;
    constexpr OUString(View v) : View(v) {}
    int getLength() const { return int(size()); }
    const char16_t* getStr() const { return data(); }
    bool equalsIgnoreAsciiCase(View v) const {
        return std::equal(begin(),end(),v.begin(),v.end(),[](auto a, auto b) {
            return a == (b >= 'A' && b <= 'Z' ? b + 32 : b);
        });
    }
    int indexOf(View v, int pos=0) const {
        ++scans;
        auto p = find(v,pos);
        return p == npos ? -1 : int(p);
    }
    int indexOf(char c, int pos) const { assert(c==')'); return indexOf(u")",pos); }
    int indexOf(const char* v, int pos=0) const {
        assert(std::string_view(v)=="$(");
        return indexOf(u"$(",pos);
    }
    OUString replaceAt(int pos, int len, View v) const {
        assert(strings.size()<100);
        strings.emplace_back(*this);
        strings.back().replace(pos,len,v);
        return View(strings.back());
    }
};
constexpr OUString operator""_ustr(const char16_t* s,size_t n) { return View(s,n); }
namespace cppu { struct OWeakObject {}; }
struct NoSuchElementException { OUString message; cppu::OWeakObject* source; };
@COMMON@
@CONTROL@
@TRIAL@
template<class T> void seed(T& obj, int variant) {
    auto& values = obj.m_aPreDefVars.m_FixedVar;
    for (int i=0; i<PREDEFVAR_COUNT; ++i) values[i]=u"file:///opt/sst";
    for (auto i : {PREDEFVAR_USER,PREDEFVAR_USERPATH,PREDEFVAR_USERURL,PREDEFVAR_USERDATAURL})
        values[i]=u"file:///home/user";
    for (auto i : {PREDEFVAR_PROG,PREDEFVAR_PROGPATH,PREDEFVAR_PROGURL})
        values[i]=u"file:///opt/sst/program";
    values[PREDEFVAR_HOME]=variant ? u"file:///home/user" : u"file:///home";
    values[PREDEFVAR_WORK]=obj.work=u"file:///home/user";
    values[PREDEFVAR_TEMP]=u"file:///tmp";
    values[PREDEFVAR_USERNAME]=u"person";
    values[PREDEFVAR_LANGID]=u"1033";
    values[PREDEFVAR_VLANG]=variant ? u"person" : u"en-US";
    values[PREDEFVAR_PATH]=u"file:///bin";
    obj.impl_initialize();
}
template<class T> auto run(T& obj,OUString input,int mode) {
    strings.clear();
    scans=0;
    try {
        auto result = mode==2 ? obj.reverse(input) : obj.impl_substituteVariable(input,mode==1);
        return std::pair(false,std::u16string(result));
    } catch (const NoSuchElementException& e) {
        return std::pair(true,std::u16string(e.message));
    }
}
int main() {
    Control control;
    Trial trial;
    unsigned before[3]{}, after[3]{}, count=0;
    auto compare = [&](OUString input,int mode) {
        auto expected=run(control,input,mode);
        before[mode]+=scans;
        auto got=run(trial,input,mode);
        after[mode]+=scans;
        assert(expected==got);
        ++count;
    };
    for (int variant : {0,1,0}) {
        seed(control,variant);
        seed(trial,variant);
        for (auto dir : {u"file:///home/user",u"file:///new",u"file:///opt/sst"}) {
            control.work=trial.work=dir;
            for (auto url : {u"file:///opt/sst/program/a",u"file:///new/person/foo",
                    u"file:///home/user/1033",u"file:///person2",u"file:///other",
                    u"file:///opt/sst/a%3Bfile:///home/user/x",u"file:///tmp/en-US/a"})
                compare(url,2);
            for (int mode : {0,1}) {
                for (auto& key : aFixedVarTable) compare(key.pVarName,mode);
                for (auto v : {u"",u"plain",u"$(WORK)/dir;$(user)",u"$(user)/$(vlang)",
                        u"x$(inst)",u"$(",u"$()",u"$(bad)",u"$(home)/$(missing)",
                        u"$(workdirurl);$(path)",u"$(username)/$(username)"})
                    compare(v,mode);
            }
        }
        for (auto value : {u"$(home)",u"$(home)/more",u"$(user)",u"$(unknown)"}) {
            control.m_aPreDefVars.m_FixedVar[PREDEFVAR_HOME]=value;
            trial.m_aPreDefVars.m_FixedVar[PREDEFVAR_HOME]=value;
            for (int mode : {0,1}) compare(u"$(home)",mode);
        }
    }
    for (int mode : {0,1,2}) assert(after[mode]<before[mode]);
    std::cout << count << " matched path results and errors, reverse scans "
              << before[2] << " -> " << after[2] << '\n';
}
