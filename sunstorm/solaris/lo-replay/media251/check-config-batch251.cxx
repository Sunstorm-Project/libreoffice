// SPDX-License-Identifier: MPL-2.0
// Host fixture. Only the methods substituted by check-config-batch251.py
// are production code. Simple paths here exercise consumer behavior. The
// real provider tests separately cover the configuration path grammar.
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
using sal_Bool = unsigned char;
using sal_Int32 = int;
struct OUString : std::u16string {
    using std::u16string::basic_string;
    OUString(std::u16string s): std::u16string(s) {}
    bool isEmpty() const { return empty(); }
};
template<typename T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    void realloc(int n) { this->resize(n); }
    int getLength() const { return this->size(); }
    T* getArray() { return this->data(); }
};
namespace css::uno { using ::Sequence; }
namespace uno = css::uno;
namespace utl {
void splitLastFromConfigurationPath(OUString const& s, OUString& parent, OUString& leaf) {
    auto i = s.rfind(u'/');
    if (i != s.npos) parent = s.substr(0,i);
    leaf = s.substr(i+1);
}
}
#define OSL_FAIL(x) ((void)0)
#define OSL_ENSURE(x,msg) ((void)0)
struct Exception {};
struct Property { int Attributes; };
namespace PropertyAttribute { constexpr int READONLY = 16; }
constexpr int UNO_QUERY = 0;
struct Provider;
using XInterface = Provider;
using XPropertySet = Provider;
using XPropertySetInfo = Provider;
using XHierarchicalNameAccess = Provider;
template<typename T> struct Reference {
    T* p = nullptr;
    bool is() const { return p; }
    void clear() { p = nullptr; }
    void set(Reference r, int) { p = r.p; }
    T* operator->() { return p; }
};
struct Any {
    Provider* p;
    bool operator>>=(Reference<Provider>& out) { out.p=p; return p; }
};
struct Provider {
    int parents=0, metadata=0, attributes=0;
    bool locked=true;
    OUString path;
    Any getByHierarchicalName(OUString const& s) {
        ++parents;
        path=s;
        if (s==u"bad") throw Exception();
        return {s==u"absent" ? nullptr : this};
    }
    Reference<Provider> getPropertySetInfo() {
        ++metadata;
        return {path==u"null" ? nullptr : this};
    }
    Property getPropertyByName(OUString const& s) {
        ++attributes;
        if (s==u"missing") throw Exception();
        if (s==u"flip") locked=!locked;
        return {locked && s!=u"free" ? PropertyAttribute::READONLY : 0};
    }
};
Provider* current;
Reference<Provider> GetTree() { return {current}; }
@OldStates@
@NewStates@
struct Name { OUString aFullPropName; int nHdl; };
const Name aNamesToHdl[] = {
@TABLE@
};
@OldNames@
@NewNames@
int scans=0;
void GetHdlByName(int& h, OUString const& name, bool) {
    ++scans;
    for (auto& row:aNamesToHdl) {
        if (row.aFullPropName.empty()) break;
        if (row.aFullPropName==name) { h=row.nHdl; break; }
    }
}
int handle(const OUString* pProperyNames, int i) {
    sal_Int32 nPropertyHandle(0);
    @HANDLE@
    return nPropertyHandle;
}
struct SvtLinguConfigItem {
    int reads=0, subscriptions=0, overrideValue=1, loaded=0;
    bool optionsReady251=false;
    auto GetPropertyNames() { return namesNew(); }
    void LoadOptions(Sequence<OUString> const& n) {
        ++reads;
        assert(n==namesOld());
        if (overrideValue<0) throw Exception();
        loaded=overrideValue;
    }
    void ClearModified() {}
    void EnableNotification(Sequence<OUString> const& n) {
        assert(n==namesOld());
        ++subscriptions;
    }
    void ensureOptions251();
};
@READY@
int main() {
    auto names=namesOld();
    assert(names.size()==30 && names==namesNew());
    Provider a,b;
    current=&a;
    auto old=statesOld(names);
    current=&b;
    assert(statesNew(names)==old && a.parents==30 && b.parents==8);
    assert(a.attributes==30 && b.attributes==30);
    for (int i=0;i<30;++i) assert(handle(names.data(),i)==100+i);
    assert(scans==0);
    std::reverse(names.begin(),names.end());
    for (int i=0;i<30;++i) assert(handle(names.data(),i)==129-i);
    assert(scans==30);
    Sequence<OUString> mixed={u"A/x",u"A/flip",u"A/x",u"A/missing",u"A/flip",u"",
        u"A/free",u"bad/p",u"absent/q",u"null/r",u"B/value",u"A/value",u"x",u"free"};
    Provider left,right;
    current=&left;
    old=statesOld(mixed);
    current=&right;
    assert(statesNew(mixed)==old && right.attributes==left.attributes);
    assert(right.parents==8 && right.metadata==7);
    current=nullptr;
    assert(statesNew(mixed)==statesOld(mixed));
    SvtLinguConfigItem item;
    assert(item.reads==0 && item.subscriptions==0);
    item.overrideValue=-1;
    try { item.ensureOptions251(); assert(false); } catch(Exception const&) {}
    assert(!item.optionsReady251 && !item.subscriptions);
    item.overrideValue=42;
    item.ensureOptions251();
    item.ensureOptions251();
    assert(item.reads==2 && item.subscriptions==1 && item.loaded==42);
    std::puts("30 permission paths -> 8 parent requests, 30 live attributes, reversed handles and retry passed");
}
