"""Index full registry members without relocating node references."""
from pathlib import Path
import sys

def apply(src):
    def change(text, old, new):
        if text.count(old)!=1:
            raise ValueError('review NodeMap: '+old)
        return text.replace(old,new)
    header=src/'nodemap.hxx'
    unit=src/'nodemap.cxx'
    h=header.read_text()
    c=unit.read_text()
    h=change(h,'''#include <boost/container/map.hpp>
#include <boost/container/options.hpp>''', '#include "member-directory251.hxx"')
    h=change(h,'''using NodeMapOptions251 = boost::container::tree_assoc_options<
    boost::container::optimize_size<true>>::type;
using NodeMapImpl=boost::container::map<OUString,rtl::Reference<Node>,LengthContentsCompare,
    Compact251<std::pair<const OUString,rtl::Reference<Node>>>, NodeMapOptions251>;''',
             'using NodeMapImpl=MemberDirectory251<OUString,rtl::Reference<Node>,LengthContentsCompare>;')
    h=change(h,'''    mutable const_iterator maCache;
    void clearCache() { maCache = maImpl.end(); }''','''    mutable NodeMapImpl::value_type* maCache;
    void clearCache() { maCache = nullptr; }''')
    c=change(c,'    std::swap(clone, target->maImpl);','    clone.swap(target->maImpl);')
    c=change(c,'''    const_iterator i;
    if (maCache == end() || maCache->first != name)
        maCache = const_cast<NodeMap*>(this)->maImpl.find(name);
    i = maCache;
    return i == end() || i->second->getLayer() > layer ? rtl::Reference<Node>() : i->second;''',
             '''    if (!maCache || maCache->first != name)
    {
        auto it = maImpl.find(name);
        maCache = it == maImpl.end() ? nullptr : &*it;
    }
    if (!maCache) return {};
    auto& ref = maCache->second;
    own251(ref);
    return ref->getLayer() > layer ? rtl::Reference<Node>() : ref;''')
    member=src/'member-directory251.hxx'
    if member.exists(): raise ValueError('unexpected prior directory')
    member.write_bytes(Path(__file__).with_name(member.name).read_bytes())
    header.write_text(h)
    unit.write_text(c)

if __name__=='__main__':
    apply(Path(sys.argv[1]))
