"""Exercise Writer preference loading and explicit edits from a pristine tree."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

clean = runpy.run_path(str(Path(__file__).resolve().parents[1]/'writer-web.py'))['clean_loads']
source = Path('sw/source/uibase/config/usrpref.cxx')
header = (Path(sys.argv[1])/'sw/source/uibase/inc/usrpref.hxx').read_text()
names = ('SetDefaultZoom', 'SetEncloseWithCharactersOn')
methods = []
for name in names:
    start = header.index('    void '+name+'(')
    methods.append(header[start:header.index('\n    }', start)+6])


def fixture(text, dirty):
    calls = []
    for name in names:
        call, = re.findall(r'm_rParent\.'+name+r'\(bSet(?:, true)?\);', text)
        calls.append(call)
    return '''
#include <cassert>
struct SwViewOption {
    bool enclosed = false;
    void SetEncloseWithCharactersOn(bool value) { enclosed = value; }
};
struct Settings : SwViewOption {
    bool m_bUseDefaultZoom = false;
    struct Group {
        int changes = 0;
        void SetModified() { ++changes; }
    } m_aContentConfig, m_aFmtAidsAutoComplConfig;
''' + '\n'.join(methods) + '''
};
void load(Settings& m_rParent, bool bSet) {
''' + '\n'.join(calls) + '''
}
int main() {
    Settings s;
    load(s, true);
    assert(s.m_bUseDefaultZoom && s.enclosed);
    load(s, false);
    assert(!s.m_bUseDefaultZoom && !s.enclosed);
    assert(s.m_aContentConfig.changes == DIRTY);
    assert(s.m_aFmtAidsAutoComplConfig.changes == DIRTY);
    s.SetDefaultZoom(true);
    s.SetEncloseWithCharactersOn(true);
    load(s, true);
    assert(s.m_aContentConfig.changes == DIRTY + 1 + DIRTY/2);
    assert(s.m_aFmtAidsAutoComplConfig.changes == DIRTY + 1 + DIRTY/2);
}
'''.replace('DIRTY',str(dirty))


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/source).parent.mkdir(parents=True)
    (root/source).write_bytes((Path(sys.argv[1])/source).read_bytes())
    for dirty in (2, 0):
        if not dirty:
            clean(root)
        code = fixture((root/source).read_text(), dirty)
        subprocess.run(['c++','-std=c++17','-Wall','-Werror','-x','c++','-','-o',root/'test'],
                       input=code, text=True, check=True)
        subprocess.run([root/'test'], check=True)
        print('load writes per group after two reads',dirty,'explicit edit retained')
