"""Exercise the generated resolver with a counting host module double."""
from pathlib import Path
import runpy
import subprocess
import tempfile

recipe = runpy.run_path(str(Path(__file__).with_name('tag-demand251.py')))
calls = recipe['calls']
fragment = recipe['transform']('''#include <liblangtag/langtag.h>
void LiblangtagDataRef::setup()
{
    lt_tag_unref(oldTag);
}''')
code = fragment[fragment.index('#include <stdexcept>'):fragment.index('void LiblangtagDataRef')]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root/'resolver.cxx'
    source.write_text('''
#include <cassert>
#include <cstring>
constexpr int SAL_LOADMODULE_NOW = 1;
int loads, resolves, releases, unloads, runs;
const char* missing;
bool available;
void impl() { ++runs; }
namespace osl {
struct Module {
    bool loaded = false;
    ~Module() { if (loaded) ++unloads; }
    bool loadRelative(void(*)(),const char* name,int flags) {
        assert(!strcmp(name,"liblangtag-lo.so.1") && flags==SAL_LOADMODULE_NOW);
        ++loads;
        return loaded = available;
    }
    auto getFunctionSymbol(const char* name) {
        ++resolves;
        return missing && !strcmp(missing,name) ? nullptr : &impl;
    }
    void release() { loaded=false; ++releases; }
};
}
''' + ''.join('void '+n+'();\n' for n in calls) + code + '''
int main() {
    assert(!loads);
    try { lt_tag_new(); return 1; }
    catch (const std::runtime_error& e) { assert(strstr(e.what(),"liblangtag")); }
    available = true;
    const char* all[] = {''' + ','.join('"'+n+'"' for n in calls) + '''};
    for (auto name:all) {
        missing = name;
        try { lt_tag_new(); return 2; }
        catch (const std::runtime_error& e) { assert(strstr(e.what(),name)); }
    }
    assert(unloads==22 && !releases && !runs);
    missing = nullptr;
    lt_tag_new();
    int count = resolves;
    lt_tag_parse();
    lt_db_finalize();
    assert(loads==24 && releases==1 && runs==3 && resolves==count);
}
''')
    subprocess.run(['c++','-std=c++17',source,'-o',root/'resolver'],check=True)
    subprocess.run([root/'resolver'],check=True)
