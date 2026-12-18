from pathlib import Path as P
src=P('/src/vcl')
s=(src/'source/window/dialog.cxx').read_text()
key='short Dialog::Execute()\n{'
assert s.count(key)==1
s=s.replace(key,'#include <vcl/stdtext.hxx>\n#include "form251.h"\n#include <vcl/toolkit/edit.hxx>\n#include <dlfcn.h>\n#include <osl/thread.h>\n#include <vcl/sysdata.hxx>\n'+key+'\n#include "dialog251.inc"')
P('dialog251.cxx').write_text(s)
l=P('text-read251.list').read_text()
old='/tmp/check/workdir/CxxObject/vcl/source/window/dialog.o'
assert l.count(old)==1
P('dialog251.list').write_text(l.replace(old,'/out/media251/dialog251.o'))
