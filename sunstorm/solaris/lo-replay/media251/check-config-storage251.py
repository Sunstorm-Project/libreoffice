"""Compare upstream and compact node lifetimes with a counting external provider."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
adapt = runpy.run_path(str(here.parent/'config-storage.py'))['adapt']
support = r'''
#include <cassert>
#include <climits>
#include <memory>
#include <string>
#include <utility>
struct OUString: std::string {
    using std::string::string;
    bool isEmpty() const { return empty(); }
};
namespace salhelper {
struct SimpleReferenceObject {
    virtual ~SimpleReferenceObject() = default;
    void staticize() {}
};
}
namespace rtl { template<class T> using Reference = T*; }
namespace css::uno { struct Any { int n; bool hasValue() const { return true; } }; }
namespace css::beans { template<class T> struct Optional { bool IsPresent; T Value; }; }
#define SAL_WARN_IF(...)
namespace configmgr {
struct Data { enum { NO_LAYER = INT_MAX }; };
enum Type { TYPE_BOOLEAN, TYPE_HEXBINARY_LIST=16 };
class Components {
public:
    int calls=0;
    bool fail=false, present=true;
    css::beans::Optional<css::uno::Any> getExternalValue(const OUString& name) {
        assert(name=="source");
        ++calls;
        if(fail) throw 42;
        return {present, {17}};
    }
};
}
'''
exercise = r'''
namespace configmgr {
NodeMap& Node::getMembers() { throw 1; }
void test() {
    Components c;
    auto p = new PropertyNode(0, TYPE_HEXBINARY_LIST, true, {9}, true);
    assert(p->getFinalized()==Data::NO_LAYER && p->getDescription().empty());
    p->setDescription("help");
    p->setFinalized(0);
    p->setExternal(1,"source");
    auto q = static_cast<PropertyNode*>(p->clone(false));
    assert(q->getDescription().empty() && q->getFinalized()==0);
    assert(q->isExtension() && q->isNillable() && !q->isModified());
    assert(q->getStaticType()==TYPE_HEXBINARY_LIST);
    q->setFinalized(Data::NO_LAYER);
    c.fail=true;
    try { q->getValue(c); assert(false); } catch(int ex) { assert(ex==42); }
    c.fail=false;
    assert(q->getValue(c).n==17 && q->getValue(c).n==17 && c.calls==2);
    c.present=false;
    assert(p->getValue(c).n==9 && p->getValue(c).n==9 && c.calls==3);
    assert(p->getFinalized()==0 && p->getDescription()=="help");
    p->setDescription("");
    assert(p->getFinalized()==0);
    p->setExternal(2,"source");
    p->setValue(3,{13},true);
    assert(p->getValue(c).n==13 && p->isModified() && c.calls==3);
    p->setFinalized(Data::NO_LAYER);
    p->setExternal(4,"source");
    p->getValuePtr(5,false)->n=23;
    assert(p->getValue(c).n==23 && !p->isModified() && c.calls==3);
    assert(p->getLayer()==5 && p->getFinalized()==Data::NO_LAYER);
    delete static_cast<salhelper::SimpleReferenceObject*>(p);
    delete static_cast<salhelper::SimpleReferenceObject*>(q);
}
}
int main() { configmgr::test(); }
'''


def run(root):
    code = support
    for file in ('node.hxx', 'propertynode.hxx', 'node.cxx', 'propertynode.cxx'):
        text = (root/file).read_text()
        text = text[text.index('namespace configmgr {'):]
        if file == 'node.cxx':
            text = text[:text.index('NodeMap & Node::getMembers')] + text[text.index('OUString Node::getTemplateName'):]
            text = text[:text.index('rtl::Reference< Node > Node::getMember')] + text[text.index('bool Node::CreateStaticizedNodes'):]
        code += text + '\n'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-x','c++','-','-o',root/'test'],
                   input=code+exercise, text=True, check=True)
    subprocess.run([root/'test'], check=True)


with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    for name in ('node.hxx','node.cxx','propertynode.hxx','propertynode.cxx','localizedpropertynode.hxx'):
        (folder/name).write_bytes(subprocess.check_output(
            ['git','show','HEAD:configmgr/source/'+name],cwd=here))
    run(folder)
    adapt(folder)
    run(folder)
    print('control and compact clones, policy, lookup, retry and overrides passed')
