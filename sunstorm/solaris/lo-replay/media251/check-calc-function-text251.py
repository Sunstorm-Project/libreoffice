"""Exercise generated Calc resource loading against upstream with simulated translations."""
from pathlib import Path
import sys
import tempfile
import subprocess

original, candidate = [Path(p).read_text() for p in sys.argv[1:]]


def resource(src, name):
    start = src.rindex('static void ScFuncRes(')
    return src[start:src.index('\n}', start)+2].replace('ScFuncRes(',name+'(',1)


def walk(src, marker, name):
    begin = src.index(marker)
    body = ('            if (entry.nFunctionFlags & 1)' if 'Builtins251' in src
            else '            pDesc = new ScFuncDesc;')
    end = src.index('        {\n'+body, begin)
    return ('std::vector<int> '+name+'(const ScFuncDescCore (&aDescs)[9]) {\n'
            '    std::vector<int> rows;\n' + src[begin:end] +
            '            rows.push_back(pEntry-aDescs);\n    }\n    return rows;\n}\n')


start = candidate.index('static void ensureText251(const ScFuncDesc& desc)\n{')
code = r'''
#include <algorithm>
#include <cassert>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>
using sal_uInt16 = unsigned short;
using OpCode = int;
constexpr int ocLastOpcodeId=500, VAR_ARGS=100, PAIRED_VAR_ARGS=200;
struct OUString : std::string {
    using std::string::string;
    bool isEmpty() const { return empty(); }
};
struct ScFuncDescCore {
    int nOpCode, nFunctionFlags, nCategory, pHelpId;
    sal_uInt16 nArgs, nVarArgsLimit;
    bool aOptionalArgs[12];
    const char** pResource;
    size_t nResourceLen;
};
struct ScFuncDesc {
    struct ParameterFlags { bool bOptional; };
    ParameterFlags* pDefArgFlags=nullptr;
    ~ScFuncDesc() { delete[] pDefArgFlags; }
    bool mbHidden=false;
    int nCategory=0, sHelpId=0;
    sal_uInt16 nFIndex=1, nArgCount=0,nVarArgsStart=0,nVarArgsLimit=0;
    std::optional<OUString> mxFuncName,mxFuncDesc;
    std::vector<OUString> maDefArgNames,maDefArgDescs;
};
struct ScCompiler { static OUString GetNativeSymbol(int) { return "FUNC"; } };
int calls, fail, addInCalls;
// Exercise dispatch here. The full provider and retry cases live in
// check-calc-addin-text251.py.
static void addInText251(const ScFuncDesc& desc) {
    assert(desc.nFIndex > ocLastOpcodeId);
    ++addInCalls;
}
OUString ScResId(const char* key) {
    if (++calls==fail) throw std::runtime_error("translation");
    return key;
}
ScFuncDescCore entries[1]{};
const auto& functionTable251(){return entries;}
''' + candidate[start:candidate.index('\n}',start)+2] + '\n' + resource(original,'eager') + '\n' + resource(candidate,'lazy').replace('const OUString* name251)', 'const OUString* name251=nullptr)') + r'''
#define SAL_N_ELEMENTS(a) std::size(a)
''' + walk(original,'    // Browse for all possible OpCodes.', 'before') + walk(
    candidate,'    // Iterate the sorted built-in catalogue once.', 'after') + r'''
int main(){
    const char* strings[]={"description","one","first","two","second","","","four","fourth"};
    ScFuncDescCore rows[9]{};
    int keys[]={0,1,1,7,7,8,499,500,501};
    for (int i=0;i<9;++i){
        rows[i].nOpCode=keys[i];
        rows[i].pResource=i==1 ? nullptr : strings;
    }
    assert(before(rows)==after(rows));
    assert((after(rows)==std::vector<int>{0,3,5,6,7}));
    int cases=0;
    for (unsigned mask=0; mask<16; ++mask)
    for (int count: {0,1,2,3,4,100,101,102,200,201,202}) {
        for(size_t len=1;len<=std::size(strings);++len) {
            auto& e=entries[0];
            e={1,2,5,7,sal_uInt16(count),8,{},strings,len};
            for (int i=0;i<4;++i) e.aOptionalArgs[i]=(mask>>i)&1;
            ScFuncDesc ref, test;
            bool a=false,b=false;
            fail=calls=0;
            eager(e,&ref,a);
            int expected=calls;
            calls=0;
            lazy(e,&test,b);
            assert(a==b && ref.mbHidden==test.mbHidden);
            assert(ref.nArgCount==test.nArgCount && ref.nVarArgsStart==test.nVarArgsStart);
            assert(ref.nVarArgsLimit==test.nVarArgsLimit && ref.mxFuncName==test.mxFuncName);
            int slots=ref.maDefArgNames.size();
            bool optional=false;
            for(int i=0;i<slots;++i){
                assert(ref.pDefArgFlags[i].bOptional==test.pDefArgFlags[i].bOptional);
                optional |= ref.pDefArgFlags[i].bOptional;
            }
            if(count<VAR_ARGS || !optional){
                assert(!calls && !test.mxFuncDesc && test.maDefArgNames.empty());
                fail=expected;
                try { ensureText251(test); assert(false); }
                catch(const std::runtime_error&) {}
                assert(!test.mxFuncDesc && test.maDefArgNames.empty() && test.maDefArgDescs.empty());
                assert(ref.nVarArgsStart==test.nVarArgsStart);
                fail=calls=0;
            } else assert(calls==expected);
            ensureText251(test);
            ensureText251(test);
            assert(calls==expected && ref.mxFuncDesc==test.mxFuncDesc);
            assert(ref.maDefArgNames==test.maDefArgNames && ref.maDefArgDescs==test.maDefArgDescs);
            assert(ref.nVarArgsStart==test.nVarArgsStart && ref.nVarArgsLimit==test.nVarArgsLimit);
            ++cases;
        }
    }
    assert(cases==1584);
    ScFuncDesc addon;
    addon.mxFuncName="external";
    addon.nFIndex=ocLastOpcodeId+1;
    calls=0;
    ensureText251(addon);
    assert(!calls && !addon.mxFuncDesc && addInCalls==EXPECTED_ADDIN_CALLS);
    addon.nFIndex=2;
    try { ensureText251(addon); assert(false); }
    catch(const std::logic_error&) {}
}
'''
code = code.replace('EXPECTED_ADDIN_CALLS', '1' if 'static void addInText251(' in candidate else '0')
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder)/'test'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-x','c++','-','-o',str(exe)],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('1584 resource comparisons, add-in isolation and missing entry checks passed')
