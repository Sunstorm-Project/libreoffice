"""Exercise generated map access and parser snapshots with host stand-ins."""
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(sys.argv[1])


def part(file, start, stop):
    text = (src/file).read_text()
    pos = text.index(start)
    return text[pos:text.index(stop, pos)]


stub = r'''
#include <cassert>
#include <map>
#include <memory>
#include <string>
#include <iterator>
#include <type_traits>
using OUString = std::u16string;
struct Data {};
namespace rtl {
template<class T> struct Reference: std::shared_ptr<T> {
    using std::shared_ptr<T>::shared_ptr;
    bool is() const { return bool(*this); }
};
}
struct NodeMap;
using Ref = rtl::Reference<struct Node>;
static int copies;
static bool fail, permanent;
struct Node {
    enum Kind { KIND_PROPERTY, KIND_GROUP };
    int value = 0;
    bool frozen = false;
    OUString name;
    std::unique_ptr<NodeMap> children;
    bool frozen251() const { return frozen; }
    void markDefault251() { frozen = true; }
    static bool staticized251() { return permanent; }
    Kind kind() const { return children ? KIND_GROUP : KIND_PROPERTY; }
    OUString getTemplateName() const { return name; }
    NodeMap& getMembers() { return *children; }
    int getLayer() const { return 1; }
    Ref clone(bool) const;
};
using NodeMapImpl = std::map<OUString,Ref>;
'''
body = r'''
void NodeMap::ensure251(OUString const*) const { assert(false); }
Ref Node::clone(bool) const {
    Ref out(new Node);
    out->value = value;
    out->name = name;
    if (children) {
        out->children.reset(new NodeMap);
        children->cloneInto(out->children.get());
    } else {
        if (fail) throw std::bad_alloc();
        ++copies;
    }
    return out;
}
struct XcuParser {
    Ref source251_, seed251_;
    Ref instantiate251(Ref const&);
};
'''
tests = r'''
int main() {
    for (auto name : {u"org.openoffice.TypeDetection.Filter:Filter",
                      u"org.openoffice.TypeDetection.Types:Type",
                      u"org.openoffice.Office.UI.WindowState:WindowStateType",
                      u"org.openoffice.Office.UI.Commands:LabelType",
                      u"org.openoffice.Setup:Factory"}) {
        Ref t(new Node);
        t->name = name;
        t->children.reset(new NodeMap);
        for (auto k : {u"A", u"B", u"C", u"D"})
            (*t->children)[k] = Ref(new Node);
        copies = 0;
        Ref first, second;
        {
            XcuParser p;
            first = p.instantiate251(t);
            second = p.instantiate251(t);
            assert(copies == 4);
        }
        auto& m = first->getMembers();
        const auto& other = second->getMembers();
        auto a = m.findNode(1,u"A");
        assert(copies == 5 && a == m.findNode(1,u"A"));
        a->value = 7;
        assert(other.find(u"A")->second->value == 0);
        assert((*t->children)[u"A"]->value == 0 && copies == 6);
        fail = true;
        try { (void)m[u"B"]; assert(false); }
        catch (std::bad_alloc const&) {}
        fail = false;
        m[u"B"]->value = 9;
        assert((++other.begin())->second->value == 0);
        auto duplicate = m.insert({u"C",Ref(new Node)});
        assert(!duplicate.second);
        duplicate.first->second->value = 3;
        assert(other.findNode(1,u"C")->value == 0);
        Ref third = first->clone(true);
        assert(third->getMembers()[u"A"]->value == 7);
        auto last = --m.end();
        last->second->value = 8;
        assert(third->getMembers()[u"D"]->value == 0);
        m.erase(last);
        assert(m.find(u"D") == m.end());
        int count = 0;
        for (auto const& e : other) {
            assert(!e.second->frozen251() && e.second->value == 0);
            ++count;
        }
        assert(count == 4);
        XcuParser p;
        // A second schema with the same qualified name must not inherit
        // the old snapshot. Revisit the first after switching schemas.
        Ref replacement = t->clone(true);
        replacement->getMembers()[u"A"]->value = 42;
        Ref one = p.instantiate251(t);
        Ref two = p.instantiate251(replacement);
        Ref three = p.instantiate251(t);
        assert(two->getMembers()[u"A"]->value == 42);
        assert(one->getMembers()[u"A"]->value == 0);
        assert(three->getMembers()[u"A"]->value == 0);
        permanent = true;
        copies = 0;
        p.instantiate251(t);
        p.instantiate251(t);
        assert(copies == 8);
        permanent = false;
        // GroupNode sets its template name at construction. Use another
        // object for the unrelated schema while the parser retains t.
        replacement->name = u"unrelated";
        p.instantiate251(replacement);
        p.instantiate251(replacement);
        assert(copies == 16);
    }
}
'''
code = (stub + part('nodemap.hxx', 'class NodeMap\n', '\n};') + '\n};\n'
        + part('nodemap.cxx', 'void NodeMap::cloneInto', '\n}\n}\n') + '\n}\n'
        + body + part('xcuparser.cxx', 'rtl::Reference<Node> XcuParser::instantiate251',
                      'XcuParser::XcuParser(') + tests)
if sys.argv[2:] == ['--boost']:
    code = code.replace('using NodeMapImpl = std::map',
                        '#include <boost/container/map.hpp>\nusing NodeMapImpl = boost::container::map')
elif sys.argv[2:]:
    raise ValueError(sys.argv[2:])
with tempfile.TemporaryDirectory() as directory:
    exe = Path(directory)/'leaves'
    subprocess.run(['c++', '-std=c++17', '-O1', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', '-x', 'c++', '-', '-o', exe],
                   input=code, text=True, check=True)
    subprocess.run([exe], check=True)
print('Five template families passed snapshot and mutation checks')
