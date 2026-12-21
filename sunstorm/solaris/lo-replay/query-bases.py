"""Keep component queries independent of the reflection member tables."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
declarations = '''#include <typelib/typedescription.h>
#include <com/sun/star/container/XHierarchicalNameAccess.hpp>

namespace sst_query251 {
enum class Result { Registered, Absent, Found };
Result lookup(typelib_TypeDescriptionReference const* top,
              typelib_TypeDescriptionReference const* wanted, sal_IntPtr& offset);
void install(css::container::XHierarchicalNameAccess* key);
void revoke(css::container::XHierarchicalNameAccess* key);
}
'''
query = '''        sal_IntPtr baseOffset = pEntries[n].m_offset;
        switch (sst_query251::lookup(pEntries[n].m_type.typeRef, pDemandedTDR, baseOffset))
        {
            case sst_query251::Result::Found:
                return makeInterface(baseOffset, that);
            case sst_query251::Result::Absent:
                continue;
            case sst_query251::Result::Registered:
                break;
        }
'''


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review query path: ' + old)
    return text.replace(old, new)


def apply(root):
    base = root/'cppuhelper/source'
    changed = {}
    for name in ('compbase', 'implbase_ex'):
        path = base/(name+'.cxx')
        text = path.read_text()
        start = text.index('    // query deep getting td')
        deep = text.index('        typelib_TypeDescription', start)
        if 'TYPELIB_DANGER_GET' not in text[deep:deep+160]:
            raise ValueError(name)
        anchor = '#include "type_entries.hxx"'
        changed[path] = once(text[:deep]+query+text[deep:], anchor,
                             anchor+'\n#include "query-api251.hxx"')
    path = base/'tdmgr.cxx'
    text = once(path.read_text(), '#include <memory>',
                '#include <memory>\n#include "query-api251.hxx"')
    for old, new in (
        ('        ::typelib_typedescription_registerCallback( xTDMgr.get(), typelib_callback );',
         '        sst_query251::install(xTDMgr.get());'),
        ('    ::typelib_typedescription_revokeCallback( m_xTDMgr.get(), typelib_callback );',
         '    sst_query251::revoke(m_xTDMgr.get());')):
        text = once(text, old, old+'\n'+new)
    changed[path] = text
    path = base/'typemanager.hxx'
    anchor = '    TypeManager();'
    changed[path] = once(path.read_text(), anchor, anchor+'''
    unoidl::Manager* queryRegistry251() const { return manager_.get(); }''')
    path = base/'typemanager.cxx'
    anchor = '#include "typemanager.hxx"'
    changed[path] = once(path.read_text(), anchor,
                         anchor+'\n#include "query-api251.hxx"\n#include "query-local251.inc"')
    for name, data in [('query-api251.hxx', declarations),
                       *((n, (here/n).read_text()) for n in
                         ('query-bases251.hxx', 'query-local251.inc'))]:
        if (base/name).exists():
            raise ValueError('already present: '+name)
        changed[base/name] = data
    for path, data in changed.items():
        path.write_text(data)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
