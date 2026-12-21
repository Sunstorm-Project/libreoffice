"""Share untouched filter-template leaves until first map access."""
from pathlib import Path
import sys


def patch(path, old, new, count=1):
    text = path.read_text()
    if text.count(old) != count:
        raise ValueError((path, old))
    path.write_text(text.replace(old, new))


# The node copy constructor deliberately leaves the marker at its default.
# Only private copies of simple property leaves may be marked.
iterator = r'''    template<bool ReadOnly> class Cursor251 {
        friend class NodeMap;
        template<bool> friend class Cursor251;
        NodeMapImpl::iterator pos;
    public:
        using value_type = NodeMapImpl::value_type;
        using difference_type = NodeMapImpl::difference_type;
        using iterator_category = std::bidirectional_iterator_tag;
        using reference = std::conditional_t<ReadOnly, value_type const&, value_type&>;
        using pointer = std::conditional_t<ReadOnly, value_type const*, value_type*>;
        Cursor251() = default;
        Cursor251(NodeMapImpl::iterator it): pos(it) {}
        template<bool B, typename = std::enable_if_t<ReadOnly && !B>>
        Cursor251(Cursor251<B> const& it): pos(it.pos) {}
        template<bool B> bool operator==(Cursor251<B> const& b) const { return pos == b.pos; }
        template<bool B> bool operator!=(Cursor251<B> const& b) const { return pos != b.pos; }
        Cursor251& operator++() { ++pos; return *this; }
        Cursor251& operator--() { --pos; return *this; }
        Cursor251 operator++(int) { auto old = *this; ++pos; return old; }
        Cursor251 operator--(int) { auto old = *this; --pos; return old; }
        reference operator*() const {
            own251(pos->second);
            return *pos;
        }
        pointer operator->() const { return &**this; }
    };
    using iterator = Cursor251<false>;
    using const_iterator = Cursor251<true>;'''

seed = r'''rtl::Reference<Node> XcuParser::instantiate251(rtl::Reference<Node> const& tmpl)
{
    // Sparse registry and UI entries omit many properties. Snapshot only
    // the active schema for this parser. No shared state across input files.
    if (Node::staticized251())
        return tmpl->clone(true);
    if (source251_ != tmpl)
    {
        auto name = tmpl->getTemplateName();
        if (name != u"org.openoffice.TypeDetection.Filter:Filter"
            && name != u"org.openoffice.TypeDetection.Types:Type"
            && name != u"org.openoffice.Office.UI.WindowState:WindowStateType"
            && name != u"org.openoffice.Office.UI.Commands:LabelType"
            && name != u"org.openoffice.Setup:Factory")
            return tmpl->clone(true);
        auto snapshot = tmpl->clone(true);
        for (auto const& entry : snapshot->getMembers())
            if (entry.second->kind() == Node::KIND_PROPERTY)
                entry.second->markDefault251();
        seed251_ = snapshot;
        source251_ = tmpl;
    }
    return seed251_->clone(true);
}

'''


def generate(src):
    patch(src/'node.hxx', '    bool extensible_ : 1 = false;',
          '''    bool extensible_ : 1 = false;
    bool frozen251_ : 1 = false;
public:
    static bool staticized251() { return CreateStaticizedNodes; }
    bool frozen251() const { return frozen251_; }
    void markDefault251() { frozen251_ = true; }''')
    h = src/'nodemap.hxx'
    patch(h, '#include <sal/config.h>', '#include <sal/config.h>\n#include <iterator>\n#include <type_traits>')
    patch(h, '    NodeMapImpl maImpl;', '''    mutable NodeMapImpl maImpl;
    static void own251(rtl::Reference<Node>& ref) {
        if (ref.is() && ref->frozen251())
            ref = ref->clone(true);
    }''')
    patch(h, '''    typedef NodeMapImpl::iterator iterator;
    typedef NodeMapImpl::const_iterator const_iterator;''', iterator)
    patch(h, 'return maImpl[aStr];', 'auto& ref = maImpl[aStr]; own251(ref); return ref;')
    patch(h, 'maImpl.erase(it);', 'maImpl.erase(it.pos);')
    patch(src/'nodemap.cxx', '        elem.second = elem.second->clone(true);',
          '''        if (!elem.second->frozen251())
            elem.second = elem.second->clone(true);''')
    patch(src/'xcuparser.hxx', '    ValueParser valueParser_;',
          '''    rtl::Reference<Node> source251_, seed251_;
    rtl::Reference<Node> instantiate251(rtl::Reference<Node> const& tmpl);
    ValueParser valueParser_;''')
    unit = src/'xcuparser.cxx'
    patch(unit, 'member(tmpl->clone(true))', 'member(instantiate251(tmpl))', 2)
    patch(unit, 'XcuParser::XcuParser(', seed + 'XcuParser::XcuParser(')


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
