# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated catalog binding bodies without a running office."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()
start = source.index('struct ScAddInBinding251\n{')
end = source.index('\n}', source.index('void ScUnoAddInFuncData::resolve251()', start))+2
binding = source[start:end]
code = r"""
#include <cassert>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
using sal_Int32=int;
using OUStringBase=std::string;
struct OUString:OUStringBase {
    using std::string::string;
    OUString(std::string s):std::string(s){}
    int getLength()const{return size();}
    OUString copy(int n)const{return substr(n);}
};
OUString operator""_ustr(const char16_t* s,size_t n){return std::string(s,s+n);}
namespace uno {
constexpr int UNO_QUERY_THROW=1;
struct RuntimeException { explicit RuntimeException(OUString){} };
template<class T> struct Reference {
    T* obj=nullptr;
    Reference()=default;
    Reference(T* p):obj(p){}
    Reference(T* p,int):obj(p){if(!p)throw RuntimeException("missing");}
    T* operator->()const{return obj;}
    bool is()const{return obj;}
};
struct Any {
    void* value=nullptr;
    bool hasValue()const{return value;}
    template<class T> void operator<<=(Reference<T> p){value=p.obj;}
};
template<class T> struct Sequence:std::vector<T> {
    using std::vector<T>::vector;
    int getLength()const{return this->size();}
    bool hasElements()const{return !this->empty();}
    const T* getConstArray()const{return this->data();}
};
}
struct Provider {
    OUString service="sheet.Analysis",impl="sheet.AnalysisImpl";
    int locales=0;
    bool fail=false;
    OUString getServiceName(){return service;}
    OUString getImplementationName(){return impl;}
    void setLocale(int){++locales;if(fail)throw uno::RuntimeException("locale");}
} provider;
namespace lang {using XServiceName=Provider;using XServiceInfo=Provider;}
namespace sheet {using XAddIn=Provider;}
namespace comphelper {int getProcessComponentContext(){return 1;}}
constexpr int LANGUAGE_ENGLISH_US=1,SC_ADDINARG_CALLER=9;
struct LanguageTag {int n;int getLocale(){return n;}};
struct Factory {
    int calls=0;
    Provider* result=nullptr;
    Provider* createInstanceWithContext(int){++calls;return result;}
} factory;
namespace reflection {
enum ParamMode {ParamMode_IN,ParamMode_OUT};
struct Param {ParamMode aMode;int aType;};
struct XIdlMethod {
    OUString name="getFoo";
    int result=1;
    uno::Sequence<Param> args{{ParamMode_IN,9},{ParamMode_IN,3}};
    OUString getName(){return name;}
    int getReturnType(){return result;}
    auto getParameterInfos(){return args;}
} method;
}
bool lcl_ValidReturnType(int n){return n==1;}
int lcl_GetArgType(int n){return n;}
using reflection::method;
using Method=uno::Reference<reflection::XIdlMethod>;
namespace beans {
enum class MethodConcept {ALL};
struct theIntrospection {
    static inline int calls=0;
    static inline bool absent=false;
    static theIntrospection* get(int){static theIntrospection obj;++calls;return &obj;}
    uno::Reference<theIntrospection> inspect(const uno::Any& object){
        assert(object.value==&provider);return absent?nullptr:this;
    }
    uno::Sequence<Method> getMethods(MethodConcept){return {&method};}
};
}
struct ScAddInProvider251 {
    Factory* factory;
    OUString service="sheet.Analysis";
    uno::Any object;
    uno::Sequence<Method> methods;
    int slots=1;
    bool resolving=false;
};
struct ScUnoAddInFuncData {
    std::shared_ptr<ScAddInProvider251> provider251;
    OUString aOriginalName="sheet.Analysis.getFoo";
    Method xFunction;
    uno::Any aObject;
    int slot251=0,nArgCount=1,nCallerPos=0;
    struct {int eType;} pArgDescs[1]{{3}};
    void SetFunction(Method m,uno::Any a){xFunction=m;aObject=a;}
    const uno::Any& help251(OUString&) const;
    void resolve251() const;
};
""" + binding + r"""
int main(){
    using I=beans::theIntrospection;
    ScUnoAddInFuncData item;
    auto& p=*(item.provider251=std::make_shared<ScAddInProvider251>());
    p.factory=&factory;
    OUString key;
    auto reject=[&](auto operation){
        try{operation();assert(false);}catch(const uno::RuntimeException&){}
        assert(!item.xFunction.is() && !p.resolving);
    };
    auto help=[&]{assert(item.help251(key).value==&provider && key=="getFoo");};
    reject(help);
    factory.result=&provider;
    provider.impl="wrong";reject(help);
    provider.impl="sheet.AnalysisImpl";provider.fail=true;reject(help);
    assert(!p.object.hasValue() && !I::calls);
    provider.fail=false;help();help();
    assert(factory.calls==4 && provider.locales==2 && !I::calls && !item.xFunction.is());
    auto call=[&]{item.resolve251();};
    { ScAddInBinding251 locked(p,item.aOriginalName);
      try {call();assert(false);}catch(const uno::RuntimeException&){}
      assert(p.resolving && !I::calls); }
    I::absent=true;reject(call);I::absent=false;
    p.slots=2;reject(call);p.slots=1;
    method.name="other";reject(call);method.name="getFoo";
    method.result=0;reject(call);method.result=1;
    item.nArgCount=2;reject(call);item.nArgCount=1;
    method.args[1].aMode=reflection::ParamMode_OUT;reject(call);
    method.args[1].aMode=reflection::ParamMode_IN;
    method.args[0].aType=0;reject(call);method.args[0].aType=9;
    call();call();help();
    assert(item.xFunction.obj==&method && I::calls==3 && factory.calls==4);
    item.provider251.reset();
    help();
    ScUnoAddInFuncData direct;
    direct.provider251=std::make_shared<ScAddInProvider251>();
    direct.provider251->factory=&factory;
    direct.resolve251();direct.resolve251();
    assert(direct.xFunction.obj==&method && I::calls==4 && factory.calls==5);
}
"""
with tempfile.TemporaryDirectory() as folder:
    test = Path(folder)/'test'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',test],input=code,text=True,check=True)
    subprocess.run([test],check=True)
print('Help without introspection, binding, wrong providers, retry and repeat use passed')
