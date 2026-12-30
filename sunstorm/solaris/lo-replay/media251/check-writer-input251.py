# SPDX-License-Identifier: MPL-2.0
"""Exercise generated Writer acquisition blocks with instrumented services."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ops = runpy.run_path(str(Path(__file__).with_name('writer-input251.py')))
src = Path(sys.argv[1])
body = r"""
#include <cassert>
struct Checker {};
namespace i18n { using XExtendedInputSequenceChecker = Checker; }
namespace uno {
template<class T> struct Reference {
    T* p = nullptr;
    bool is() const { return p != nullptr; }
};
}
int created, copied, checked, lookups, comparisons;
bool required, available, fail;
Checker checker;
struct SwCheckIt {
    uno::Reference<Checker> xCheck;
    SwCheckIt() {
        ++created;
        if (fail) throw 7;
        if (available) xCheck.p = &checker;
    }
} *pCheckIt;
struct Shell { int cur; int* GetCursor() { return &cur; } } rSh;
int m_aInBuffer;
bool IsInputSequenceCheckingRequired(int,int) { ++checked; return required; }
namespace utl {
struct TransliterationWrapper {
    bool isEqual(int a,int b) const { ++comparisons; return a==b; }
};
}
const utl::TransliterationWrapper& GetAppCmpStrIgnore() {
    static utl::TransliterationWrapper wrapper;
    ++lookups;
    if (fail) throw 9;
    return wrapper;
}
"""
tests = []
for stem in ops['controls']:
    old = (src/(stem+'.cxx')).read_text()
    new = ops['transform'](stem,old)
    try:
        ops['transform'](stem,new)
    except ValueError:
        pass
    else:
        raise AssertionError(stem)
    if stem == ops['keyboard']:
        assert new.replace(ops['after'],ops['before']) == old
        body += 'void flush() {\n'+ops['after']+' ++copied;\n}\n'
    else:
        name = stem.split('/')[-1]
        start = new.index('const ::utl::TransliterationWrapper* pCompare251')
        end = new.index('};',start)+2
        assert new[:start]+ops['lookup']+new[end:].replace('compare251().isEqual(', 'rSCmp.isEqual(')==old
        body += 'int '+name+'(int count, bool eligible) {\n'+new[start:end]+"""
            int matches=0;
            for (int i=0; i<count; ++i)
                if (eligible && compare251().isEqual(i,1)) ++matches;
            return matches;
        }
        """
        tests.append('check('+name+');')
body += """
void check(int (*find)(int,bool)) {
    lookups=comparisons=0;
    fail=true;
    assert(!find(0,true) && !find(20,false) && !lookups);
    try { find(1,true); assert(false); } catch(int n) { assert(n==9); }
    fail=false;
    assert(find(20,true)==1 && lookups==2 && comparisons==20);
}
int main() {
    fail=true;
    flush();
    assert(!created && !copied);
    required=true;
    try { flush(); assert(false); } catch(int n) { assert(n==7); }
    assert(!pCheckIt);
    fail=false;
    flush();
    assert(created==2 && !copied);
    delete pCheckIt; pCheckIt=nullptr;
    available=true;
    flush(); flush();
    required=false;
    flush();
    assert(checked==6 && created==3 && copied==2);
    delete pCheckIt;
""" + '\n'.join(tests) + '\n}\n'
with tempfile.TemporaryDirectory() as folder:
    target = Path(folder)/'input'
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',target],
                   input=body,text=True,check=True)
    subprocess.run([target],check=True)
print('Writer checker policy, missing service, error propagation, retry and three glossary routes passed')
