# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated code on the host without loading office providers."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'locale-queries251.py'))
src = Path(sys.argv[1])


def source(key):
    return (src/(api[key]+'.cxx')).read_text()


def section(text,start,end):
    i = text.index(start)
    return text[i:text.index(end,i)]


def numbering():
    text = source('numbering')
    table = lambda s:section(s,'#define LANG_ALL','OUString DefaultNumberingProvider::makeNumberingIdentifier')
    names = re.findall('style::NumberingType::(\\w+)',table(text))
    assert len(names)==len(set(names))==75
    return (section(text,'#define C_CYR_A','#include <sal/macros.h>')+
            'namespace style {enum NumberingType: short {'+','.join(names)+'};}\n'
            'namespace original {\n'+table(text)+'}\n'+table(api['numbers'](text))+r"""
void numbers() {
    static_assert(sizeof(aSupportedTypes[0])==6);
    static_assert(nSupported_NumberingTypes==original::nSupported_NumberingTypes);
    for (int i=0;i<nSupported_NumberingTypes;i++) {
        auto& a=original::aSupportedTypes[i];
        auto& b=aSupportedTypes[i];
        assert(a.nType==b.nType && a.langOption==b.langOption);
        assert(bool(a.cSymbol)==bool(b.offset));
        if (a.cSymbol) assert(!strcmp(a.cSymbol,reinterpret_cast<const char*>(&symbols251)+b.offset));
    }
}
""")


def breaks():
    baseline = source('iterator')
    def method(s,name):
        s = section(s,'BreakIteratorImpl::getLocaleSpecificBreakIterator(', '\n}\n')+'\n}\n'
        s = s.replace('BreakIteratorImpl::getLocaleSpecificBreakIterator',name)
        s = s.replace('static constexpr OUString under(u"_"_ustr);','const std::string under("_");')
        s = s.replace('.getLength()', '.size()').replace('u"Unicode"_ustr','"Unicode"')
        return 'Ref '+re.sub('throw RuntimeException\\(.*?\\);','throw 1;',s)
    return r"""
struct Ref {int value=0; bool is() const {return value!=0;}};
struct Locale {std::string Language,Country,Variant; bool operator==(const Locale&) const=default;};
struct lookupTableItem {Locale aLocale; Ref xBI; lookupTableItem(Locale l, Ref b):aLocale(l),xBI(b){}};
struct Iterator {
    Ref xBI, m_xContext{1};
    Locale aLocale;
    std::vector<lookupTableItem> lookupTable;
    std::vector<std::string> calls;
    std::string provider;
    bool createLocaleSpecificBreakIterator(std::string name) {
        calls.push_back(name);
        if (provider!=name) return false;
        ++xBI.value;
        return true;
    }
""" + method(baseline,'original') + method(api['breaks'](baseline),'changed') + r"""
};
void retry() {
    for (bool trial:{false,true}) {
        Iterator it;
        auto get = [&](const Locale& locale){return (trial?it.changed(locale):it.original(locale)).value;};
        it.provider="en_US";
        assert(get({"en","US",""})==1);
        Locale hk={"zh","HK","variant"};
        try {get(hk);assert(false);} catch(int) {}
        assert((it.calls==std::vector<std::string>{"en_US","zh_HK_variant","zh_HK","zh_TW","zh","Unicode"}));
        it.provider="zh_TW";
        assert(get(hk)==(trial?2:1));
        it.calls.clear();
        assert(get(hk)==(trial?2:1) && it.calls.empty());
        if (trial) assert(get({"en","US",""})==1 && it.calls.empty());
    }
}
"""


def classification():
    original = source('classification')
    def loops(s,ns):
        service = section(s,'    // to share service','    Reference < XInterface >')
        locale = section(s,'        for (const auto & i : lookupTable)','        // Load service')
        return 'namespace '+ns+' {\n'+r"""
struct Cache {
    std::vector<Entry> lookupTable;
    std::optional<Entry> cachedItem;
    bool find(int serviceName,int rLocale) {
""" + service + """
        return false;
    }
    int lookup(int rLocale) {
""" + locale + """
        return -1;
    }
};
}
"""
    return r"""
int copies;
struct Entry {
    int loc, aName, xCI;
    Entry(int l,int n,int service):loc(l),aName(n),xCI(service){}
    Entry(const Entry& e) : Entry(e.loc,e.aName,e.xCI) { ++copies; }
    Entry& operator=(const Entry& e) {
        ++copies; loc=e.loc; aName=e.aName; xCI=e.xCI; return *this;
    }
    Entry(Entry&&)=default;
    bool equals(int l) const { return loc==l; }
};
""" + loops(original,'before')+loops(api['classify'](original),'after') + r"""
template<typename Cache> int classify() {
    Cache c;
    for (int i=0;i<32;i++) c.lookupTable.emplace_back(i,i,100+i);
    copies=0;
    assert(!c.find(42,99));
    assert(c.lookup(42)==-1);
    assert(c.find(31,99));
    assert(c.cachedItem->xCI==131 && c.lookup(99)==131 && c.lookup(0)==100);
    return copies;
}
void classifications() {
    int a=classify<before::Cache>(), b=classify<after::Cache>();
    assert(a==131 && b==3);
}
"""


def symbols():
    text = (src/'i18npool/source/localedata/localedata.cxx').read_text()
    names = sorted(set(re.findall(r'getFunctionSymbol\( rLocale, "(\w+)"',text))
                   | {'getAllFormats0','getAllFormats1'})
    assert len(names)==19
    return 'const char* names[] = {'+','.join('"'+n+'"' for n in names)+'};\n'+r"""
using oslGenericFunction = int(*)();
struct OString:std::string {
    OString(std::string s):std::string(s){}
    static std::string Concat(const char* p){ return p; }
    const char* getStr() const {return c_str();}
};
int one(){return 1;}
int two(){return 2;}
namespace osl {
struct Module {
    int count=0;
    oslGenericFunction address=nullptr;
    std::string last;
    oslGenericFunction getFunctionSymbol(const char* s) {++count;last=s;return address;}
};
}
struct LocaleDataLookupTableItem {osl::Module* module;const char* localeName;};
class Table {
    std::mutex maMutex;
""" + (here/'locale-symbols251.inc').read_text()+r"""
};
void resolve() {
    Table table;
    osl::Module all;
    all.address=one;
    for (int i=0;i<100;i++)
        for (auto name:names)
            assert(table.cached251({&all,"en_US"},name)==one);
    assert(all.count==19);
    osl::Module a,b;
    const char *us="en_US", *name="getLocaleItem";
    assert(!table.cached251({&a,us},name));
    a.address=one;
    for(int i=0;i<100;++i) assert(table.cached251({&a,us},name)==one);
    assert(a.count==2 && a.last=="getLocaleItem_en_US");
    b.address=two;
    assert(table.cached251({&b,us},name)==two);
    assert(table.cached251({&b,"en_GB"},name)==two && b.last=="getLocaleItem_en_GB");
    assert(table.cached251({&b,us},"getAllFormats1")==two && b.last=="getAllFormats1_en_US");
    assert(table.cached251({&a,us},name)==one && a.count==3);
}
"""


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)/'queries'
    program = ''.join('#include <'+s+'>\n' for s in ['cassert','cstring','cstddef','mutex','string','vector','optional'])
    program += 'using sal_Int16=short; using sal_uInt16=unsigned short; using sal_Int32=int;\n'
    program += numbering()+breaks()+classification()+symbols()+'int main(){numbers();retry();classifications();resolve();}\n'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-x','c++','-','-o',out],
                   input=program,text=True,check=True)
    subprocess.run([out],check=True)
print('75 numbering rows, iterator retry and demand-only locale symbols passed')
