# SPDX-License-Identifier: MPL-2.0
"""Exercise the real Calc slot and tip paths with counted catalogue fixtures."""
from pathlib import Path
import subprocess
import sys
import tempfile

catalog, completion = map(Path,sys.argv[1:])
source = (catalog/'funcdesc.cxx').read_text()
handler = (completion/'formula-inputhdl251.cxx').read_text()
addin = (catalog/'addincol.cxx').read_text()


def block(text, start, end):
    a = text.index(start)
    return text[a:text.index(end,a)]


def function(text, marker):
    return block(text,marker,'\n}')+'\n}\n'


# Include the actual generated builtin loop and constructor publication.
# Substitute a tiny external provider for the external UNO and binary loops.
helpers = block(source,'// Like ScGlobal', 'ScFunctionList::ScFunctionList(')
body = block(source,'    auto names251 = std::make_unique<Builtins251>', '    // legacy binary AddIn functions')
finish = block(source,'    aFunctionList.swap(tmpFuncVector);','sal_uInt32 ScFunctionCategory::getCount()')
tip = function(handler,'static bool simpleTip251(')
update = function(addin,'static void lcl_UpdateFunctionList(')
assert 'scName251(rFunctionList,nPos,nullptr)' in update
assert 'scName251(*pFuncList,j,&id251)' in handler
code = r'''
#include <algorithm>
#include <cassert>
#include <memory>
#include <optional>
#include <string>
#include <stdexcept>
#include <vector>
#include <cstdint>
#include <cctype>
using sal_uInt16 = uint16_t;
using sal_uInt32 = unsigned;
using sal_Int32 = int;
using sal_uLong = unsigned long;
using OpCode = int;
struct OUString : std::string {
    using std::string::string;
    OUString(std::string v) : std::string(std::move(v)) {}
    bool endsWith(const char16_t*) const {return ends_with("()");}
    int getLength()const{return size();}
    OUString copy(int i,int n)const{return substr(i,n);}
    bool equalsIgnoreAsciiCase(const OUString& rhs) const {
        return std::equal(begin(),end(),rhs.begin(),rhs.end(),[](unsigned char a,unsigned char b){
            return std::toupper(a)==std::toupper(b);
        });
    }
};
using OUStringBuffer = std::string;
constexpr unsigned VAR_ARGS=100,MAX_FUNCCAT=12,ocLastOpcodeId=600;
struct ScFuncDescCore {
    sal_uInt16 nOpCode;
    int nFunctionFlags=0;
    unsigned nArgs=2;
    bool aOptionalArgs[2]{};
    bool pResource=true;
};
static ScFuncDescCore rows[501];
const auto& functionTable251(){return rows;}
static int created,alive,resources,help;
static bool fail,localized;
struct ScCompiler {
    static OUString GetNativeSymbol(OpCode id) {
        if (id==2) return localized?"SOMME":"SUM";
        return "NAME"+std::to_string(id);
    }
};
struct ScFuncDesc {
    std::optional<OUString> mxFuncName;
    sal_uInt16 nFIndex=0,nCategory=1;
    ScFuncDesc(){++created; ++alive;}
    ~ScFuncDesc(){--alive;}
    void initArgumentInfo() const {++help;}
    OUString getDescription()const{return *mxFuncName;}
};
static void ScFuncRes(const ScFuncDescCore& r,ScFuncDesc* d,bool& suppressed,const OUString* stored) {
    ++resources;
    if (fail) throw std::runtime_error("injected failure");
    suppressed=r.nFunctionFlags&1;
    d->mxFuncName=*stored;
}
struct ScFunctionList {
    std::vector<const ScFuncDesc*> aFunctionList;
    decltype(aFunctionList)::iterator aFunctionListIter;
    ScFunctionList();
    ~ScFunctionList();
    unsigned GetCount()const{return aFunctionList.size();}
    const ScFuncDesc* GetFunction(unsigned)const;
    const ScFuncDesc* First();
    const ScFuncDesc* Next();
};
''' + helpers + r'''
ScFunctionList::ScFunctionList(){
    const auto& aDescs=functionTable251();
    std::vector<const ScFuncDesc*> tmpFuncVector;
''' + body + r'''
    auto* extra=new ScFuncDesc;
    extra->nFIndex=700;
    extra->mxFuncName="EXT";
    tmpFuncVector.push_back(extra);
''' + finish + r'''
struct ScGlobal {
    static inline ScFunctionList* active;
    static auto GetStarCalcFunctionList(){return active;}
};
struct ScUnoAddInFuncData {
    OUString name="EXT";
    const auto& GetUpperEnglish()const{return name;}
    const auto& GetUpperLocal()const{return name;}
};
struct ScUnoAddInCollection {
    static void FillFunctionDescFromData(const ScUnoAddInFuncData&,ScFuncDesc& d,bool){
        d.mxFuncName="SUM";
    }
};
''' + update + tip + r'''
int main() {
    for(unsigned i=0;i<std::size(rows);++i) rows[i].nOpCode=i+1;
    rows[2].nFunctionFlags=1;
    rows[3].nFunctionFlags=2;
    rows[4].pResource=false;
    rows[5].nOpCode=rows[4].nOpCode;
    rows[6].nArgs=VAR_ARGS;
    rows[6].aOptionalArgs[0]=true;
    rows[500].nOpCode=601;
    {
        auto a = std::make_unique<ScFunctionList>();
        assert(resources==1 && alive==2 && a->GetCount()==498);
        for(unsigned k=0;k<3;++k)
            for(unsigned i=0;i<a->GetCount();++i) {
                sal_uInt16 id=0;
                const auto* name=scName251(*a,i,&id);
                assert(id!=3 && id!=5 && id!=601 && name);
                assert(*name==(id==700 ? OUString("EXT") : ScCompiler::GetNativeSymbol(id)));
            }
        assert(created==2);
        localized=true;
        ScFunctionList b;
        assert(*scName251(b,1,nullptr)=="SOMME");
        ScGlobal::active=a.get();
        OUStringBuffer tip;
        assert(!simpleTip251("SUM(X)",tip) && !simpleTip251("A B()",tip));
        assert(simpleTip251("A1()",tip) && tip.empty() && resources==2);
        fail=true;
        try {simpleTip251("SUM()",tip);assert(false);} catch(const std::runtime_error&){}
        assert(alive==4 && tip.empty());
        fail=false;
        assert(simpleTip251("sum()",tip) && tip==" : SUM" && help==1);
        auto* saved=a->GetFunction(1);
        assert(saved->nFIndex==2 && *saved->mxFuncName=="SUM");
        assert(simpleTip251("SUM()",tip) && resources==4 && a->GetFunction(1)==saved);
        lcl_UpdateFunctionList(*a,ScUnoAddInFuncData(),true);
        assert(!simpleTip251("SUM()",tip) && resources==4);
        assert(a->GetFunction(a->GetCount())==nullptr);
        a.reset();
        assert(alive==2 && resources==4 && Builtins251::head->next==nullptr);
        unsigned count=0;
        for (auto* d=b.First();d;d=b.Next()) {
            assert(d==b.GetFunction(count++));
        }
        assert(count==b.GetCount() && b.Next()==nullptr && alive==int(count));
    }
    assert(!alive && !Builtins251::head);
}
'''
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder)/'catalogue'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('498 slots, concurrent locale lifetimes, rare eager rows, ordering, retry, tips, updates and teardown passed')
