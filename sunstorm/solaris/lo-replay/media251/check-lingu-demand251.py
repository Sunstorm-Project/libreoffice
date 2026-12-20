"""Host tests for the generated linguistic manager's discovery gates."""
from pathlib import Path
import subprocess
import sys
import tempfile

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
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'check'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-x','c++','-','-o',exe],
                   input=program, text=True, check=True)
    subprocess.run([exe],check=True)
print('128 language discovery combinations, absent/unknown factories and retry passed')
