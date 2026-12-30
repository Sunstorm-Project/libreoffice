"""Host tests for the generated linguistic manager's discovery gates."""
from pathlib import Path
import subprocess
import sys
import tempfile

def exercise(program):
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp)/'check'
        subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-x','c++','-','-o',exe],
                       input=program, text=True, check=True)
        subprocess.run([exe],check=True)


source = Path(sys.argv[1]).read_text()
start = source.index('void LngSvcMgr::Ensure251(')
end = source.index('void LngSvcMgr::UpdateAll(', start)
gate = source.index('        if (initial && aService ==', end)
stop = source.index('        const Sequence< Locale > aAvailLocales', gate)
for marker in ['UpdateAll(active251, active251 == 2u);', 'Ensure251(SN_THESAURUS);',
               'if (!mxThesDsp.is())\n                continue;',
               'active251 = std::getenv("SST251_LINGU_DEMAND") ? 2u : 15u;']:
    if source.count(marker) != 1:
        raise ValueError(marker)
program = r"""
#include <cassert>
#include <stdexcept>
#include <string_view>
using OUString = std::u16string_view;
constexpr OUString operator""_ustr(const char16_t* p, size_t n) { return {p,n}; }
constexpr OUString SN_GRAMMARCHECKER=u"grammar", SN_SPELLCHECKER=u"spell",
    SN_THESAURUS=u"thesaurus", SN_HYPHENATOR=u"hyphen";
struct LngSvcMgr {
    unsigned active251=2, attempts=0;
    bool bDisposing=false;
    void Ensure251(const OUString&);
    void UpdateAll(unsigned mask) {
        assert(mask == 8);
        ++attempts;
        Ensure251(SN_THESAURUS);
        if (attempts==1) throw std::runtime_error("service failure");
    }
};
namespace uno {
constexpr int UNO_QUERY=0;
template<class T> struct Reference {
    T* obj;
    Reference(T* x,int):obj(x){}
    bool is() const {return obj;}
    T* operator->() const {return obj;}
};
}
namespace lang {
struct XServiceInfo {
    OUString name;
    OUString getImplementationName() {return name;}
};
}
namespace container {
struct XContentEnumerationAccess {
    lang::XServiceInfo* info;
    int count;
    uno::Reference<XContentEnumerationAccess> createContentEnumeration(OUString service) {
        assert(service==SN_GRAMMARCHECKER);
        return {count<0 ? nullptr : this,0};
    }
    bool hasMoreElements() {return count>0;}
    auto nextElement() {assert(count>0); --count; return info;}
};
}
namespace comphelper {
struct Context {
    container::XContentEnumerationAccess* manager;
    auto getServiceManager(){return manager;}
} ctx;
auto getProcessComponentContext(){return &ctx;}
}
namespace officecfg::Office::Linguistic::GrammarChecking::LanguageTool::IsEnabled {
bool enabled;
int checks;
bool get(){++checks;return enabled;}
}
""" + source[start:end] + r"""
bool skip(bool initial, OUString aService, bool configured) {
    struct Nodes {bool any; bool hasElements()const{return any;}} aNodeNames{configured};
    do {
""" + source[gate:stop] + r"""
        return false;
    } while(false);
    return true;
}
int main() {
    namespace setting=officecfg::Office::Linguistic::GrammarChecking::LanguageTool::IsEnabled;
    assert(!skip(true,SN_GRAMMARCHECKER,false));
    lang::XServiceInfo provider{u"org.openoffice.lingu.LanguageToolGrammarChecker"};
    container::XContentEnumerationAccess access{&provider,0};
    comphelper::ctx.manager=&access;
    for (int n : {-1,0,1,2}) for (bool enabled : {false,true})
    for (bool initial : {false,true}) for (bool configured : {false,true})
    for (auto service : {SN_GRAMMARCHECKER,SN_THESAURUS,SN_SPELLCHECKER,SN_HYPHENATOR}) {
        setting::enabled=enabled;
        access.count=n;
        bool expected=initial && !configured && n==1 && service==SN_GRAMMARCHECKER;
        int before=setting::checks;
        assert(skip(initial,service,configured)==(expected && !enabled));
        assert(setting::checks-before==int(expected));
    }
    setting::enabled=false;
    for (bool unknown : {false,true}) {
        provider.name=u"org.example.Other";
        access={unknown ? nullptr : &provider,1};
        assert(!skip(true,SN_GRAMMARCHECKER,false));
    }
    LngSvcMgr mgr;
    mgr.bDisposing=true;
    mgr.Ensure251(SN_THESAURUS);
    assert(!mgr.attempts);
    mgr.bDisposing=false;
    try {mgr.Ensure251(SN_THESAURUS);assert(false);}catch(const std::runtime_error&){}
    assert(mgr.active251==2 && mgr.attempts==1);
    mgr.Ensure251(SN_THESAURUS);
    mgr.Ensure251(SN_THESAURUS);
    assert(mgr.active251==10 && mgr.attempts==2);
}
"""
exercise(program)
print('128 language discovery combinations, absent/unknown factories and retry passed')

# Execute the generated notification gates together, including their cache
# invalidations and per-batch snapshots. Keep the shared grammar iterator live.
notify = source.split('void LngSvcMgr::Notify(',1)[1].split('void LngSvcMgr::ImplCommit',1)[0]
declarations = notify[notify.index('    std::optional'):notify.index('    uno::Sequence< uno::Any')]
gates = ''
for index,(label,short) in enumerate([('SpellChecker','Spell'),('GrammarChecker','Grammar'),
                                      ('Hyphenator','Hyph'),('Thesaurus','Thes')]):
    name = 'a'+label+'List'
    begin = notify.index('            pAvail'+short+'Svcs.reset();')
    finish = notify.index('                pNames[0]',begin)
    gates += f"""
        if (branch == {index}) {{
            constexpr int {name} = {index};
            auto& pAvail{short}Svcs = available[branch];
            [[maybe_unused]] auto& mx{short}Dsp = dispatch[branch];
""" + notify[begin:finish] + """
                ++delivered[branch];
            }
        }
"""
program = r"""
#include <cassert>
#include <optional>
#include <vector>
using OUString = int;
namespace uno { template<class T> using Sequence = std::vector<T>; }
struct Dispatcher { bool live = false; bool is() const { return live; } };
struct Manager {
    Dispatcher dispatch[4];
    std::optional<int> available[4] = {1,1,1,1};
    int scans[4] = {}, delivered[4] = {};
    bool fail = false;
    uno::Sequence<int> GetNodeNames(int branch) {
        ++scans[branch];
        if (fail) throw 9;
        return {1,2};
    }
    bool lcl_SeqHasString(const uno::Sequence<int>& names,int key) {
        return names.at(0)==key || names.at(1)==key;
    }
    void notify(int mask) {
""" + declarations + """
        for (int branch=0; branch<4; ++branch) if (mask & (1<<branch))
            for (int aKeyText : {1,2,3}) {
""" + gates + """
            }
    }
};
int main() {
    for (int live=0;live<16;live++) for (int mask=0;mask<16;mask++) {
        Manager m;
        for (int i=0;i<4;++i) m.dispatch[i].live = live & (1<<i);
        m.notify(mask);
        m.notify(mask);
        for (int i=0;i<4;++i) {
            bool affected = mask & (1<<i);
            bool read = affected && (i==1 || m.dispatch[i].live);
            assert(m.available[i].has_value()==!affected);
            assert(m.scans[i]==2*read && m.delivered[i]==4*read);
        }
    }
    Manager m;
    m.fail = true;
    m.notify(13);
    m.dispatch[0].live = true;
    try { m.notify(1); assert(false); } catch (int n) { assert(n==9); }
    m.fail = false;
    m.notify(1);
    assert(m.scans[0]==2 && m.delivered[0]==2);
}
"""
exercise(program)
print('256 dispatcher and notification combinations, missing locale and retry passed')

# Execute the configured-locale merge with a counted property provider.
merge = source.split('Locale aLocale( LanguageTag::convertToLocale( rNodeName));',1)[1]
merge = merge.split('            Sequence< OUString > aAvailSvcs',1)[0]
if (source.count('aCfg.GetNodeNames(aLastFoundList)')!=1 or 'rCfg.GetNodeNames(rLastFoundList)' in source
        or 'pAvailLocales' in source or 'aAvailSpellLocales' in source):
    raise ValueError('review operation-local language data')
program = r"""
#include <algorithm>
#include <cassert>
#include <mutex>
#include <string>
#include <vector>
struct OUString : std::string {
    using std::string::string;
    OUString(std::string s):std::string(s) {}
    bool isEmpty() const {return empty();}
};
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    bool hasElements() const {return !this->empty();}
};
namespace osl {using MutexGuard = std::lock_guard<std::mutex>;}
std::mutex& GetLinguMutex() {static std::mutex m;return m;}
namespace LanguageTag {OUString convertToBcp47(OUString key) {return key;}}
enum {SN_SPELLCHECKER,SN_GRAMMARCHECKER,SN_HYPHENATOR,SN_THESAURUS};
bool lcl_SeqHasString(const Sequence<OUString>& names,const OUString& key) {
    return std::find(names.begin(),names.end(),key)!=names.end();
}
int reads;
Sequence<int> GetProperties(Sequence<OUString> names) {
    assert(names.size()==1 && names[0]=="list/en-US");
    return ++reads==1 ? Sequence<int>{} : Sequence<int>{reads};
}
Sequence<OUString> GetLangSvcList(int n) {return {std::to_string(n),"second"};}
Sequence<OUString> GetLangSvc(int n) {return {std::to_string(n)};}
int main() {
    OUString aActiveList="list";
    Sequence<OUString> aNodeNames={"en-US","alias"};
    for (int aService=0;aService<4;++aService)
        for (OUString rNodeName : aNodeNames)
            for (OUString aLocale : {"","missing","en-US"}) {
                reads=0;
                for(int i=1;i<=3;++i) {
""" + merge + """
                    assert(reads==(aLocale=="en-US" ? i : 0));
                    if (reads<2) assert(aCfgSvcs.empty());
                    else {
                        assert(aCfgSvcs.size()==(aService==0 || aService==3 ? 2u : 1u));
                        assert(aCfgSvcs[0]==std::to_string(i));
                    }
                }
            }
}
"""
exercise(program)
print('Language aliases, list cardinalities, absent and changing settings passed')
