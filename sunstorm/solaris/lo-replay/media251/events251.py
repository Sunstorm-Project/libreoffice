"""Instrument private build copies only. No document arguments or URLs."""
from pathlib import Path
import sys
out = Path(sys.argv[1])
header = r'''
#include <cstdlib>
#include <cstdio>
#include <osl/time.h>
#include <osl/thread.h>
#include <osl/interlck.h>
namespace {
void event251(char const* kind, char const* label) {
    static oslInterlockedCount records = 0;
    static bool const enabled = std::getenv("SST251_EVENTS") != nullptr;
    if (!enabled) return;
    auto n = osl_atomic_increment(&records);
    if (n > 4096) return;
    std::fprintf(stderr,"event251 %lu %lu %s %.150s\n",
        static_cast<unsigned long>(osl_getGlobalTimer()),
        static_cast<unsigned long>(osl_getThreadIdentifier(nullptr)),
        kind, n == 4096 ? "[limit]" : label ? label : "[unnamed]");
}
}
'''
def patch(unit, anchor, replacement):
    p=Path('/src')/unit
    text=p.read_text()
    assert text.count(anchor)==1
    (out/p.name).write_text(header+text.replace(anchor,replacement))
anchor='        loadImplementation(context, impl);'
patch('cppuhelper/source/servicemanager.cxx',anchor,
      '''        auto label251 = OUStringToOString(impl->name, RTL_TEXTENCODING_UTF8);
        event251("request",label251.getStr());
''' + anchor + '''
        event251("loaded",label251.getStr());''')
anchor='    comphelper::ProfileZone aZone( pTask->GetDebugName() );'
patch('vcl/source/app/scheduler.cxx',anchor,anchor+'''
    event251("task",pTask->GetDebugName());
    struct End251 {
        ~End251() { event251("return","-"); }
    } end251;''')
