# SPDX-License-Identifier: MPL-2.0
"""Keep read-only configuration queries out of the child access cache."""
from pathlib import Path
import runpy
import sys

edit = runpy.run_path(str(Path(__file__).with_name('schema-parser251.py')))['edit']


def apply(root):
    edit(root, 'member-directory251.hxx',
         ('    bool empty() const {return rows.empty();}', '''    bool empty() const {return rows.empty();}
    size_t count251() const {return rows.size();}'''))
    edit(root, 'nodemap.hxx',
         ('    Data* owner251 = nullptr;', '''    // Listing names must never invoke Cursor251::operator*.
    // Its write barrier detaches shared schema defaults.
    size_t count251() const {
        if (owner251) ensure251(nullptr);
        return maImpl.count251();
    }
    template<class F> void keys251(F visit) const {
        // The caller has already resolved pending rows in count251().
        for (auto const& row : maImpl) visit(row.first);
    }
    friend class Node;
    Data* owner251 = nullptr;'''))
    edit(root, 'node.hxx',
         ('    rtl::Reference< Node > getMember(OUString const & name);',
          '''    rtl::Reference< Node > getMember(OUString const & name);
    bool contains251(OUString const & name);
private:
    friend class Access;
    rtl::Reference<Node> valueMember251(OUString const & name);
    enum class Access251 { Exists, Value, Own };
    rtl::Reference<Node> lookup251(OUString const& name, Access251 mode);
public:'''))
    edit(root, 'node.cxx',
         ('''    if (kind() == KIND_SET && static_cast<SetNode*>(this)->excludesPanelKey251(name))
        return {};
    NodeMap const & members = getMembers();
    NodeMap::const_iterator i(members.find(name));
    return i == members.end() ? rtl::Reference< Node >() : i->second;''',
          '''    return lookup251(name, Access251::Own);
}

bool Node::contains251(OUString const& name) {
    return lookup251(name, Access251::Exists).is();
}

rtl::Reference<Node> Node::valueMember251(OUString const& name) {
    return lookup251(name, Access251::Value);
}

rtl::Reference<Node> Node::lookup251(OUString const& name, Access251 mode) {
    if (kind() == KIND_SET && static_cast<SetNode*>(this)->excludesPanelKey251(name))
        return {};
    auto& members = getMembers();
    if (members.owner251) members.ensure251(&name);
    auto i = members.maImpl.find(name);
    if (i == members.maImpl.end()) return {};
    auto& ref = i->second;
    // A descriptor read can call a provider and replace the value.
    // Only plain scalar reads may observe a shared frozen property.
    if (mode != Access251::Exists && ref.is() && ref->frozen251()
        && (mode != Access251::Value || ref->kind() != KIND_PROPERTY || ref->hasDescriptor()))
        NodeMap::own251(ref);
    return ref;'''))
    edit(root, 'access.hxx',
         ('    bool getByNameFast(', '''    bool hasChild251(OUString const& name);
    rtl::Reference<ChildAccess> child251(OUString const& name, rtl::Reference<Node> const& node);
    bool getByNameFast('''))
    edit(root, 'access.cxx',
         ('''    std::vector<OUString> childNames;
    forAllChildren([&childNames] (ChildAccess& rChild)
    {
        childNames.push_back(rChild.getNameInternal());
        return true;
    });
    return comphelper::containerToSequence(childNames);''',
          '''    NodeMap const& members = getNode()->getMembers();
    auto n = members.count251();
    // Match forAllChildren order, including pending removals and renames.
    // No component callbacks or child creation between sizing and copying.
    for (auto i = modifiedChildren_.begin(); i != modifiedChildren_.end(); ++i) {
        if (members.existing251(i->first)) --n;
        if (getModifiedChild(i).is()) ++n;
    }
    if (n > SAL_MAX_INT32) throw std::bad_alloc();
    css::uno::Sequence<OUString> result(static_cast<sal_Int32>(n));
    OUString* out = result.getArray();
    size_t index = 0;
    members.keys251([&](OUString const& key) {
        if (modifiedChildren_.empty() || modifiedChildren_.find(key) == modifiedChildren_.end())
            out[index++] = key;
    });
    for (auto i = modifiedChildren_.begin(); i != modifiedChildren_.end(); ++i)
        if (getModifiedChild(i).is()) out[index++] = i->first;
    assert(index == n);
    return result;'''),
         ('    return getChild(aName).is();', '    return hasChild251(aName);'),
         ('    return getChild(Name).is();', '    return hasChild251(Name);'),
         ('''    bool bGotValue = false;
    rtl::Reference< ChildAccess > child;

    if (getNode()->kind() != Node::KIND_LOCALIZED_PROPERTY)
    { // try to get it directly
        ModifiedChildren::iterator i(modifiedChildren_.find(name));
        if (i != modifiedChildren_.end())
        {
            child = getModifiedChild(i);
            if (child.is())
            {
                value = child->asValue();
                bGotValue = true;
            }
        }
        else
        {
            rtl::Reference< Node > node(getNode()->getMember(name));
            if (!node.is())
                return false;
            bGotValue = ChildAccess::asSimpleValue(node, value, components_);
        }
    }

    if (!bGotValue)
    {
        child = getChild(name);
        if (!child.is())
            return false;
        value = child->asValue();
    }
    return true;''',
          '''    rtl::Reference<ChildAccess> child;
    auto const& parent = getNode();
    if (parent->kind() == Node::KIND_LOCALIZED_PROPERTY) {
        child = getChild(name);
    } else if (auto i = modifiedChildren_.find(name); i != modifiedChildren_.end()) {
        child = getModifiedChild(i);
    } else {
        auto node = parent->valueMember251(name);
        if (!node.is()) return false;
        if (ChildAccess::asSimpleValue(node, value, components_)) return true;
        child = child251(name, node);
    }
    if (!child.is()) return false;
    value = child->asValue();
    return true;
}

bool Access::hasChild251(OUString const& name) {
    auto const& parent = getNode();
    if (parent->kind() == Node::KIND_LOCALIZED_PROPERTY && name.startsWith("*"))
        return getChild(name).is();
    auto i = modifiedChildren_.find(name);
    return i == modifiedChildren_.end() ? parent->contains251(name) : getModifiedChild(i).is();'''),
         ('    WeakChildMap::iterator i(cachedChildren_.find(name));',
          '''    return child251(name, node);
}

rtl::Reference<ChildAccess> Access::child251(
    OUString const& name, rtl::Reference<Node> const& node)
{
    WeakChildMap::iterator i(cachedChildren_.find(name));'''),
         ('''    NodeMap const & members = getNode()->getMembers();
    for (auto const& member : members)
    {
        if (modifiedChildren_.find(member.first) == modifiedChildren_.end())
            return false;
    }''',
          '''    NodeMap const & members = getNode()->getMembers();
    if (members.count251() > modifiedChildren_.size()) return false;
    bool empty = true;
    members.keys251([&](OUString const& key) {
        if (modifiedChildren_.find(key) == modifiedChildren_.end()) empty = false;
    });
    if (!empty) return false;'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
