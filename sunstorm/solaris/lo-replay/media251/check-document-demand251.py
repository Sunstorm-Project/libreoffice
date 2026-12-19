"""Exercise the actual generated listener storage and Writer type initializer."""
from pathlib import Path
import runpy
import subprocess as sp
import tempfile

m = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'document-demand.py'))
s = [sp.check_output(['git', 'show', 'HEAD:' + p], text=True) for p in m['paths']]
h, c = m['calc'](*s[:2])
_, doc, _ = m['writer'](*s[2:])
storage = h[h.index('    class TableSlots'):h.index('    typedef ::std::map< SCTAB, TableSlots')]
methods = c[c.index('ScBroadcastAreaSlotMachine::TableSlots::TableSlots('):
            c.index('ScBroadcastAreaSlotMachine::ScBroadcastAreaSlotMachine(')]
init = doc[doc.index('const SwTOXTypes& SwDoc::GetTOXTypes()'):
           doc.index('void SwDoc::ReplaceDefaults')]
import re
kinds = re.findall(r'\*this, (TOX_\w+), pShellRes->(\w+)', init)
assert len(kinds) == 8
source = '''
#include <memory>
#include <vector>
#include <cassert>
using SCSIZE = unsigned;
static int live;
struct ScBroadcastAreaSlot {
    unsigned id;
    ScBroadcastAreaSlot(unsigned i): id(i) { ++live; }
    ~ScBroadcastAreaSlot() { --live; }
};
struct ScBroadcastAreaSlotMachine {
''' + storage + '};\n' + methods + '''
enum Kind {''' + ','.join(k for k, _ in kinds) + '''};
struct ShellResource { int ''' + ','.join(f for _, f in kinds) + '''; };
struct SwViewShell {
    static ShellResource* GetShellRes() { static ShellResource shell{}; return &shell; }
};
struct SwDoc;
struct SwTOXType {
    Kind kind;
    SwTOXType(SwDoc&, Kind k, int): kind(k) {}
};
using SwTOXTypes = std::vector<std::unique_ptr<SwTOXType>>;
struct SwDoc {
    std::unique_ptr<SwTOXTypes> mpTOXTypes{new SwTOXTypes};
    const SwTOXTypes& GetTOXTypes() const;
    void InitTOXTypes();
};
''' + init + '''
int main() {
    for (unsigned size : {1u, 127u, 128u, 129u, 172032u})
        for (unsigned stride : {1u, 127u, 128u, 8191u}) {
            assert(live == 0);
            ScBroadcastAreaSlotMachine::TableSlots t(size);
            for (unsigned i=0; i<size; i++) assert(!t.lookup(i));
            assert(t.nextPage(0) >= size);
            for (unsigned i=0; i<size; i+=stride)
                t.writable(i) = new ScBroadcastAreaSlot(i);
            if (!t.lookup(size-1)) t.writable(size-1) = new ScBroadcastAreaSlot(size-1);
            auto u = std::move(t);
            int seen=0;
            for (unsigned i=u.nextPage(0); i<size; i=u.nextPage(i+1)) {
                auto p=u.lookup(i);
                assert(bool(p) == (i%stride==0 || i==size-1));
                if (p) { assert(p->id==i); ++seen; }
            }
            assert(seen==live);
        }
    assert(!live);
    SwDoc doc;
    assert(doc.mpTOXTypes->empty());
    auto first=doc.GetTOXTypes().front().get();
    assert(first->kind==TOX_CONTENT);
    assert(doc.GetTOXTypes().size()==8 && doc.GetTOXTypes().front().get()==first);
    doc.InitTOXTypes();
    assert(doc.GetTOXTypes().size()==16 && doc.GetTOXTypes().front().get()==first);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'document'
    sp.run(['c++', '-std=c++17', '-x', 'c++', '-', '-o', exe], input=source, text=True, check=True)
    sp.run([exe], check=True)
