"""Build the UNO module boundary for a statically located shared desktop core."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-program251.py'))
require, Image = audit['require'], audit['Image']
core = 'libsofficeapp.so'
prefix = 'vnd.sun.star.expand:$LO_LIB_DIR/'
factory = 'svt_component_getFactory'
wrapper = 'CreateUnoWrapper'


def interface(registry):
    names = set()
    legacy = set()
    for c in ET.parse(registry).getroot():
        uri = c.get('uri')
        if uri not in (prefix+core, prefix+'libsvtlo.so'):
            continue
        attrs = dict(loader='com.sun.star.loader.SharedLibrary', environment='gcc3', uri=uri)
        if uri.endswith('/libsvtlo.so'):
            attrs['prefix'] = 'svt'
        require(c.attrib == attrs, c.attrib)
        for impl in c:
            name = impl.get('constructor')
            if not name:
                require('prefix' in attrs and impl.get('name') not in legacy, impl.attrib)
                legacy.add(impl.get('name'))
            else:
                require(re.fullmatch('[a-zA-Z_][a-zA-Z0-9_]*', name)
                        and name not in names and name not in (factory, wrapper), name)
                names.add(name)
    require(legacy == {'com.sun.star.comp.svt.FilePicker', 'com.sun.star.comp.svt.FolderPicker'}
            and names, 'review service factory contract')
    return sorted(names)


def binding(names):
    return 'sst_bind_core_v2_'+sha256('\n'.join([wrapper, factory, *names]).encode()).hexdigest()[:20]


def generate(names, dest):
    # Match cppuhelper/source/servicemanager.hxx ImplementationConstructorFn
    # and include/cppuhelper/factory.hxx component_getFactoryFunc. No UNO
    # objects are constructed, copied or released at the module boundary.
    # Application::GetUnoWrapper also uses dlsym through the libtklo.so
    # handle. This factory does not appear in the UNO registry.
    bind = binding(names)
    (dest/'core.hxx').write_text('''namespace com::sun::star::uno {
class XComponentContext;
class XInterface;
class Any;
template<typename T> class Sequence;
}
using namespace com::sun::star::uno;
class UnoWrapperBase;
extern "C" {
using Wrapper = UnoWrapperBase *();
using Constructor = XInterface *(XComponentContext *, Sequence<Any> const &);
using Factory = void *(char const *, void *, void *);
struct Services {
    Wrapper *wrapper;
    Factory *factory;
    Constructor *constructors['''+str(len(names))+'''];
};
void '''+bind+'''(Services const *);
}
''')
    (dest/'dispatch.cxx').write_text('''#include "core.hxx"
extern "C" {
static Services const *services;
void '''+bind+'''(Services const *s) { services = s; }
UnoWrapperBase *CreateUnoWrapper() { return services->wrapper(); }
void *svt_component_getFactory(char const *name, void *manager, void *key) {
    return services->factory(name, manager, key);
}
'''+''.join(f'''XInterface *{name}(XComponentContext *context, Sequence<Any> const &args) {{
    return services->constructors[{i}](context, args);
}}
''' for i,name in enumerate(names))+'}\n')
    (dest/'bind.cxx').write_text('''#include "core.hxx"
extern "C" {
extern Factory svt_component_getFactory;
extern Wrapper CreateUnoWrapper;
'''+''.join('extern Constructor '+name+';\n' for name in names)+'''
static const Services table = {CreateUnoWrapper, svt_component_getFactory, {
'''+',\n'.join(names)+'''
}};
void sst_register_core251() {
    '''+bind+'''(&table);
}
}
''')


def layout(source, dest):
    # Keep the existing placement of text and literals. External C++ ABI
    # type pointers still require relocation. Keep those writes together.
    text = source.read_text()
    anchor = '.data.rel.ro : {\n'
    require(text.count(anchor) == 1, 'missing table placement')
    head, rest = text.split(anchor)
    fields, tail = rest.split('\n}', 1)
    rows = fields.splitlines()
    def rtti(row):
        return '(.data.rel.ro._ZTI' in row or '(.data.rel.ro.local._ZTI' in row
    require(any(map(rtti, rows)), 'no individual type info sections')
    rows.sort(key=lambda row: not rtti(row))
    dest.write_text(head+anchor+'\n'.join(rows)+'\n}'+tail)


if __name__ == '__main__':
    registry, order, output = sys.argv[1:]
    output = Path(output)
    names = interface(registry)
    generate(names, output)
    if order != '--bindings':
        layout(Path(order), output/'order.ld')
    print(len(names), 'constructors,', factory, binding(names))
