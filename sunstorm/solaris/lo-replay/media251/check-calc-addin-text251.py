# SPDX-License-Identifier: MPL-2.0
"""Compare the existing and deferred Calc descriptor builders with a mock XAddIn."""
from pathlib import Path
import subprocess
import sys
import tempfile

original, trial = map(Path, sys.argv[1:])
desc = (trial/'funcdesc.cxx').read_text()
current = (trial/'addincol.cxx').read_text()
prior = (original/'addincol.cxx').read_text()


def function(src, marker):
    a = src.index(marker)
    return src[a:src.index('\n}',a)+2]


def fill(src, name):
    return function(src, 'bool ScUnoAddInCollection::FillFunctionDescFromData(').replace(
        'ScUnoAddInCollection::FillFunctionDescFromData', name)



def discovery(text, name):
    body = function(text,'void ScUnoAddInCollection::ReadFromAddIn(')
    desc = body[body.index('                    OUString aDescription;'):body.index('                    std::unique_ptr<ScAddInArgDesc[]>')]
    args = body[body.index('                                OUString aArgName'):body.index('                                bool bOptional')]
    return ('void '+name+r"""(ScUnoAddInFuncData& f) {
    bool deferText251 = f.deferText251;
    auto* xAddIn = &f.service;
    OUString aFuncU = "method";
""" + desc + r"""
    f.description = aDescription;
    int nParamPos = 0;
    for (auto& arg: f.args) {
        if (nParamPos == f.caller) ++nParamPos;
""" + args + r"""
        arg.aName = aArgName;
        arg.aDescription = aArgDesc;
        ++nParamPos;
    }
}
""")

dispatch = function(desc, 'static void ensureText251(const ScFuncDesc& desc)\n{')
dispatch = dispatch[:dispatch.index('    if (desc.mxFuncDesc ||')] + '}'
helper = function(desc, 'static void addInText251(')
clear = function(desc, 'void ScFuncDesc::Clear()')
code = r"""
#include <cassert>
#include <cstdint>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>
using sal_Int32 = int;
using sal_uInt16 = uint16_t;
constexpr int SAL_MAX_UINT16=65535, ocLastOpcodeId=500, VAR_ARGS=100, PAIRED_VAR_ARGS=200;
constexpr int SC_ADDINARG_VARARGS=5;
struct OUString : std::string {
    using std::string::string;
    OUString(std::string s): std::string(s) {}
    bool isEmpty() const { return empty(); }
    static OUString number(int n){ return std::to_string(n); }
};
struct ScFuncDesc {
    struct ParameterFlags { bool bOptional; };
    ParameterFlags* pDefArgFlags=nullptr;
    bool bIncomplete=false, mbHidden=false;
    int nCategory=0;
    OUString sHelpId;
    sal_uInt16 nFIndex=0,nArgCount=0,nVarArgsStart=0,nVarArgsLimit=0;
    std::optional<OUString> mxFuncName,mxFuncDesc;
    std::vector<OUString> maDefArgNames,maDefArgDescs;
    ~ScFuncDesc(){Clear();}
    void Clear();
};
namespace css::uno {
struct Exception {};
template<class T> struct Reference {
    T *obj = nullptr;
    bool is() const {return obj;}
    T* operator->() const {return obj;}
};
}
namespace css::sheet {
struct XAddIn {
    int calls=0, mode=0;
    OUString text(const OUString& key, const char *field, int index){
        assert(key=="method");
        ++calls;
        if(mode==1) throw css::uno::Exception();
        if(mode==2) return "";
        if(mode==3 && calls==2) throw std::bad_alloc();
        return std::string(field)+std::to_string(index);
    }
    OUString getFunctionDescription(const OUString& key){return text(key,"description",0);}
    OUString getDisplayArgumentName(const OUString& key,int n){return text(key,"argument",n);}
    OUString getArgumentDescription(const OUString& key,int n){return text(key,"detail",n);}
};
}
namespace uno=css::uno;
struct ScAddInArgDesc {OUString aName,aDescription;bool bOptional;int eType;};
struct Method { OUString getName() const { return "method"; } };
struct ScUnoAddInFuncData {
    bool deferText251=false, available=true, complete=true;
    void resolve251() const {assert(false && "help bound a method");}
    std::vector<ScAddInArgDesc> args;
    int caller=-1;
    OUString description;
    css::sheet::XAddIn service;
    Method method;
    css::uno::Reference<const Method> GetFunction() const {return {complete?&method:nullptr};}
    int GetArgumentCount() const {return args.size();}
    const ScAddInArgDesc* GetArguments() const {return args.data();}
    int GetCallerPos() const {return caller;}
    OUString GetUpperEnglish() const {return "ENGLISH";}
    OUString GetUpperLocal() const {return "LOCAL";}
    OUString GetLocalName() const {return "Local";}
    OUString GetDescription() const {return description;}
    OUString GetHelpId() const {return "help";}
    int GetCategory() const {return 7;}
    struct Object {
        css::sheet::XAddIn *provider;
        bool operator>>=(css::uno::Reference<css::sheet::XAddIn>& dest) const {
            dest.obj=provider; return provider;
        }
    };
    Object help251(OUString& name) const {name="method"; return GetObject();}
    Object GetObject() {return {available?&service:nullptr};}
    Object GetObject() const {return const_cast<ScUnoAddInFuncData*>(this)->GetObject();}
};
struct Collection {
    ScUnoAddInFuncData item;
    int GetFuncCount() const {return 3;}
    const ScUnoAddInFuncData* GetFuncData(int i) const {return i==2?&item:nullptr;}
} collection;
struct ScGlobal {
    static const auto *GetLegacyFuncCollection(){static std::vector<int> legacy{5,6};return &legacy;}
    static auto *GetAddInCollection(){return &collection;}
};
""" + clear + '\n' + fill(prior,'eager') + '\n' + fill(current,'candidate') + '\n' + discovery(prior,'discoverAll') + discovery(current,'discover') + helper + '\n' + dispatch + r"""
int main() {
    int cases=0;
    for(int n=0;n<=7;++n)
    for(int caller=-1;caller<=n;++caller)
    for(int var=0;var<=(n!=0);++var)
    for(int mode=0;mode<3;++mode)
    for(bool english: {true,false}) {
        auto& f=collection.item;
        f={}; f.caller=caller; f.service.mode=mode;
        for(int j=0;j<n;++j)
            f.args.push_back({{}, {}, bool(j%2), var&&j==n-1?SC_ADDINARG_VARARGS:0});
        discoverAll(f);
        assert(f.service.calls == 1+2*n);
        ScFuncDesc control,test,external;
        control.nFIndex=external.nFIndex=test.nFIndex=505;
        assert(eager(f,control,english) && control.nFIndex==0);
        f.service.calls=0;
        discover(f);
        assert(f.service.calls == 1+2*n);
        assert(candidate(f,external,english) && external.nFIndex==505);
        assert(external.mxFuncDesc==control.mxFuncDesc && external.maDefArgNames==control.maDefArgNames);
        f.deferText251=true; f.description.clear();
        for(auto& arg:f.args){arg.aName.clear();arg.aDescription.clear();}
        f.service.calls=0;
        discover(f);
        assert(!f.service.calls);
        assert(candidate(f,test,english) && test.nFIndex==505 && test.nArgCount==control.nArgCount);
        assert(!f.service.calls && !test.mxFuncDesc && test.maDefArgNames.empty() && test.maDefArgDescs.empty());
        assert(test.mxFuncName==control.mxFuncName && test.nCategory==control.nCategory && test.sHelpId==control.sHelpId);
        for(int j=0;j<n;++j) assert(test.pDefArgFlags[j].bOptional==control.pDefArgFlags[j].bOptional);
        f.available=false;
        try {ensureText251(test);assert(false);}catch(const std::logic_error&){}
        assert(!test.mxFuncDesc); f.available=true;
        if(n) {
            f.service.mode=3;
            try {ensureText251(test);assert(false);}catch(const std::bad_alloc&){}
            assert(!test.mxFuncDesc && test.maDefArgNames.empty() && test.maDefArgDescs.empty());
            f.service.mode=mode; f.service.calls=0;
        }
        ensureText251(test);ensureText251(test);
        assert(f.service.calls==1+n*2 && test.mxFuncDesc==control.mxFuncDesc);
        assert(test.maDefArgDescs==control.maDefArgDescs && test.maDefArgNames==control.maDefArgNames);
        ++cases;
    }
    assert(cases==516);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'test'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-x','c++','-','-o',exe],
                   input=code, text=True, check=True)
    subprocess.run([exe],check=True)
print('516 comparisons passed with original IDs reproduced, first and repeated use, provider failure and retry')
