from pathlib import Path
import sys
root=Path(sys.argv[1])
(root/'compact251.hxx').write_bytes(Path('compact251.hxx').read_bytes())
def change(unit,key,value):
    path=root/(unit+'.hxx')
    text=path.read_text()
    assert text.count(key)==1,unit
    path.write_text('#include "compact251.hxx"\n'+text.replace(key,value))
# Restrict the allocator to NodeMap, not unrelated configuration maps.
change('nodemap','typedef config_map< rtl::Reference< Node > > NodeMapImpl;', '''using NodeMapImpl=std::map<OUString,rtl::Reference<Node>,LengthContentsCompare,
    Compact251<std::pair<const OUString,rtl::Reference<Node>>>>;''')
for name in ('PropertyNode','LocalizedPropertyNode','GroupNode','LocalizedValueNode','SetNode'):
    key='class '+name+': public Node {\npublic:'
    if name not in ('PropertyNode','SetNode'):
        key='class '+name+' : public Node\n{\npublic:'
    change(name.lower(),key,key+'''
    static void* operator new(std::size_t n) {
        if(n!=sizeof('''+name+'''))throw std::bad_alloc();
        return Pages251<'''+name+'''>::pool().get();
    }
    static void operator delete(void *p) noexcept {
        Pages251<'''+name+'''>::pool().put(p);
    }''')
