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
using OUString=std::string;
using sal_Int32=int;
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
        for(auto prefix:{"s","Su","SUM","sumif","s","A","A1","A12","Ä","Q","","S"}){
            matchFunctions251(sparse,shared,prefix);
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
