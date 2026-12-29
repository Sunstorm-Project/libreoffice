"""Compare full and sparse Calc search rings using the compiled source's search code."""
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]).read_text()
def function(marker):
    start = src.index(marker)
    return src[start:src.index('\n}', start)+2]


code = r'''
#include <vector>
#include <set>
#include <string>
#include <algorithm>
#include <cassert>
#include <iostream>
#include <optional>
using sal_uInt32=unsigned;
constexpr char cParenthesesReplacement='(';
struct OUString: std::string {
    using std::string::string;
    OUString(std::string s):std::string(std::move(s)){}
    explicit OUString(char c):std::string(1,c){}
    int indexOf(char c) const {return static_cast<int>(find(c));}
};
struct Descriptor {std::optional<OUString> mxFuncName;};
struct ScFunctionList {
    std::vector<Descriptor> entries;
    unsigned GetCount() const {return entries.size();}
    const Descriptor* GetFunction(unsigned i) const {return &entries.at(i);}
};
using sal_Int32=int;
const OUString* scName251(const ScFunctionList& list,unsigned i,void*){
    const auto& name=list.GetFunction(i)->mxFuncName;
    return name ? &*name : nullptr;
}
struct ScTypedStrData {
    enum StringType { Value, MRU, Standard, Name, DbName, Header };
    StringType type;
    OUString text;
    ScTypedStrData(OUString s,double,double,StringType t):type(t),text(s){}
    const OUString& GetString() const {return text;}
    StringType GetStringType() const {return type;}
    auto operator<=>(const ScTypedStrData&) const =default;
};
using ScTypedCaseStrSet=std::set<ScTypedStrData>;
struct ScGlobal {
    static ScGlobal& GetTransliteration(){static ScGlobal g;return g;}
    bool isMatch(const OUString& prefix,const OUString& item) const {
        return item.size()>=prefix.size() && std::equal(prefix.begin(),prefix.end(),item.begin(),
            [](unsigned char a,unsigned char b){return std::toupper(a)==std::toupper(b);});
    }
};
int getLongestCommonPrefixLength(const std::vector<OUString>&,const OUString&,int) {
    std::abort();
}
''' + function('ScTypedCaseStrSet::const_iterator findTextAll(') + '\n' + function('static void matchFunctions251(') + r'''
int main(){
    using T=ScTypedStrData;
    ScTypedCaseStrSet shared;
    for(auto s:{"SUM(","SUMIF(","SUBTOTAL(","STDEV(","SIN(","AVERAGE(","A1X(","ÄNDERUNG("})
        shared.emplace(s,0,0,T::Standard);
    ScFunctionList functions;
    for(auto it=shared.rbegin();it!=shared.rend();++it)
        functions.entries.push_back({it->text.substr(0,it->text.size()-1)});
    functions.entries.push_back({});
    functions.entries.push_back({OUString("SUM")});
    unsigned tests=0;
    for(unsigned mask=0;mask<32;++mask){
        auto full=shared;
        ScTypedCaseStrSet sparse;
        if(mask&1){
            full.erase(T("SUM(",0,0,T::Standard));
            for(auto p:{&full,&sparse})p->emplace("SUM(",0,0,T::MRU);
        }
        if(mask&2) for(auto p:{&full,&sparse})p->emplace("SUM(",0,0,T::Name);
        if(mask&4) for(auto p:{&full,&sparse})p->emplace("Summary",0,0,T::Header);
        if(mask&8) for(auto p:{&full,&sparse})p->emplace("SUB",0,0,T::DbName);
        if(mask&16) for(auto p:{&full,&sparse})p->emplace("Unused",0,0,T::MRU);
        for(auto prefix:{"s","Su","SUM","sumif","s","A","A1","A12","SUM(","(","Ä","Q","","S"}){
            matchFunctions251(sparse,functions,prefix);
            for(auto& e:sparse)
                assert(e.type!=T::Standard || ScGlobal::GetTransliteration().isMatch(prefix,e.text));
            auto i=full.cend(), j=sparse.cend();
            for(int turn=0;turn<32;++turn){
                std::vector<OUString> x,y;
                i=findTextAll(full,i,prefix,x,turn>=16);
                j=findTextAll(sparse,j,prefix,y,turn>=16);
                assert(x==y && (i==full.end())==(j==sparse.end()));
                if(i!=full.end())assert(*i==*j);
                ++tests;
            }
        }
    }
    std::cout<<tests<<" ring comparisons passed\n";
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'test'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-x','c++','-','-o',str(exe)],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)

# Exercise the matching global translation unit using its real cache loop.
global_source = Path(sys.argv[1]).with_name('formula-global251.cxx').read_text()
start = global_source.index('    const bool sparse = deferSignatures251();')
end = global_source.index('    if (traceSignatures251())', start)
def lookup(name):
    pos = global_source.index('    if (auto list = xStarCalcFunction'+name+'.find(lang)')
    return global_source[pos:global_source.index('\n}', pos)]

slot = global_source.index('    auto& currentInputHandlerFunctionNames = maInputHandlerFunctionNames.')
cache = r'''
#include <cassert>
#include <cstdio>
#include <set>
#include <string>
#include <stdexcept>
#include <map>
#include <memory>
#include <optional>
#include <vector>
using sal_Int32=int;
using sal_uInt32=unsigned;
struct OUString:std::string {
    using std::string::string;
    OUString(std::string s):std::string(std::move(s)){}
    explicit OUString(char c):std::string(1,c){}
    int getLength()const{return size();}
};
constexpr char cParenthesesReplacement='(';
struct ScTypedStrData {
    enum Type {Standard};
    OUString value;
    ScTypedStrData(OUString s,double,double,Type):value(s){}
    bool operator<(const ScTypedStrData& r) const {return value<r.value;}
};
static unsigned conversions, signatures, services;
static bool sparseMode=true, fail=false;
bool deferSignatures251(){return sparseMode;}
struct CharClass {
    char tag;
    OUString uppercase(const OUString& s) const {
        ++conversions;
        if(fail && s=="Sum") throw std::runtime_error("unavailable");
        return s+tag;
    }
};
struct ScCompiler {
    static const CharClass* GetCharClassEnglish(){++services;static CharClass c{'E'};return &c;}
    static const CharClass* GetCharClassLocalized(){++services;static CharClass c{'L'};return &c;}
};
struct ScFuncDesc {
    std::optional<OUString> mxFuncName;
    void initArgumentInfo()const{++signatures;}
    OUString getSignature()const{return *mxFuncName+"()";}
};
struct ScFunctionList {
    bool english=true;
    std::vector<ScFuncDesc> data{{OUString("ABS")},{},{OUString("SUM")}};
    bool IsEnglishFunctionNames()const{return english;}
    unsigned GetCount()const{return data.size();}
    const ScFuncDesc* GetFunction(unsigned i)const{return &data.at(i);}
} functions;
const auto* GetStarCalcFunctionList(){return &functions;}
const OUString* scName251(const ScFunctionList& list,unsigned i,void*){
    const auto& name=list.GetFunction(i)->mxFuncName;
    return name ? &*name : nullptr;
}
struct Names {
    std::set<char> maFunctionChar;
    std::set<ScTypedStrData> maFunctionData,maFunctionDataPara;
};
namespace localeCache {
struct ScFunctionMgr {};
struct ScFunctionList {
    bool english;
    explicit ScFunctionList(bool b):english(b){}
};
struct Options {
    Options& GetFormulaOptions(){return *this;}
    bool GetUseEnglishFuncName(){return true;}
} options;
std::map<std::string,std::unique_ptr<ScFunctionList>> xStarCalcFunctionList;
std::map<std::string,std::unique_ptr<ScFunctionMgr>> xStarCalcFunctionMgr;
std::map<std::string,Names> maInputHandlerFunctionNames;
ScFunctionList* listFor(std::string lang){
    auto* mod=&options;
''' + lookup('List') + r'''
}
ScFunctionMgr* managerFor(std::string lang){
''' + lookup('Mgr') + r'''
}
Names& slotFor(std::string lang){
''' + global_source[slot:start] + r'''
    return currentInputHandlerFunctionNames;
}
void check(){
    assert(listFor("en")->english && listFor("en")==listFor("en"));
    assert(listFor("en")!=listFor("de"));
    assert(managerFor("en")==managerFor("en") && managerFor("en")!=managerFor("de"));
    slotFor("en").maFunctionChar.insert('F');
    assert(slotFor("en").maFunctionChar.contains('F') && slotFor("de").maFunctionChar.empty());
}
}
void load(Names& currentInputHandlerFunctionNames){
''' + global_source[start:end] + r'''
}
int main(){
    localeCache::check();
    Names en, local;
    Names plain;
    functions.data.push_back({OUString("A.A_9")});
    load(plain);
    assert(!services && !conversions && plain.maFunctionChar==std::set<char>({'A','B','S','U','M','.','_','9'}));
    functions.data.pop_back();
    functions.data.back().mxFuncName=OUString("Sum");
    fail=true;
    try {load(en);assert(false);} catch(const std::runtime_error&) {}
    assert(en.maFunctionChar.empty() && en.maFunctionData.empty());
    fail=false;
    load(en);
    assert(en.maFunctionChar.contains('E') && en.maFunctionChar.contains('m'));
    assert(conversions==2 && services==2);
    auto before=conversions;
    load(en);
    assert(conversions==before && signatures==0);
    assert(en.maFunctionData.empty() && en.maFunctionDataPara.empty());
    functions.english=false;
    load(local);
    assert(local.maFunctionChar.contains('L') && !local.maFunctionChar.contains('E'));
    assert(!en.maFunctionChar.contains('L'));
    sparseMode=false;
    load(local);
    load(local);
    assert(signatures==2 && local.maFunctionData.size()==2 && local.maFunctionDataPara.size()==2);
    local={};
    sparseMode=true;
    load(local);
    assert(local.maFunctionData.empty() && local.maFunctionDataPara.empty() && signatures==2);
    functions.data.push_back({OUString("Å")});
    local={};
    before=conversions;
    unsigned acquired=services;
    load(local);
    assert(conversions==before+2 && services==acquired+1);
    puts("alphabet, warm reuse, reset, eager index and failure/retry passed");
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'cache'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',str(exe)], input=cache, text=True, check=True)
    subprocess.run([exe],check=True)
