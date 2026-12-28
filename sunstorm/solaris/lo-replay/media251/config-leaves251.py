# SPDX-License-Identifier: MPL-2.0
"""Avoid temporary names and redundant ownership transfers in Access::resolve251."""
from pathlib import Path
import runpy
import sys

replace = runpy.run_path(str(Path(__file__).with_name('config-paths251.py')))['replace']


scan = '''    sal_Int32 i = index;
    while (i < path.getLength() && path[i] != '/' && path[i] != '[') {
        ++i;
    }'''
signature = 'bool * setElement, OUString * templateName)'


def parser(header, source):
    # Carry the delimiter found during lookahead into the full parser.
    # Keep the grammar and handling of escapes in Data.
    helper = '''    static sal_Int32 scan251(OUString const& path, sal_Int32 index) {
''' + '\n'.join('    '+line for line in scan.splitlines()) + '''
        return i;
    }
'''
    header = replace(header, '    static sal_Int32 parseSegment(',
                     helper+'    static sal_Int32 parseSegment(')
    header = replace(header, signature+';', signature[:-1]+', sal_Int32 scanned = -1);')
    source = replace(source, signature+'\n{', signature[:-1]+', sal_Int32 scanned)\n{')
    source = replace(source, scan, '''    sal_Int32 i = scanned < 0 ? scan251(path, index) : scanned;
    assert(index <= i && i <= path.getLength());''')
    return header, source


def transform(text):
    start = text.index('bool Access::resolve251(')
    end = text.index('\n}', start)
    body = text[start:end]
    body = replace(body, '    sal_Int32 i = 0;', '''    sal_Int32 scanned = -1;
    if (!node && !path.startsWith("/")) {
        scanned = Data::scan251(path, 0);
        if (scanned == path.getLength())
            return value ? getByNameFast(path, *value) : hasChild251(path);
    }
    sal_Int32 i = 0;''')
    body = replace(body, '        i = Data::parseSegment(path, i, &name, &setElement, &templateName);',
                   '''        i = Data::parseSegment(path, i, &name, &setElement, &templateName, scanned);
        scanned = -1;''')
    # rtl::Reference only has same-type moves. Keep the owning cursor typed
    # as ChildAccess and borrow its Access base for one loop iteration.
    body = replace(body, '    for (rtl::Reference< Access > parent(this);;) {',
                   '''    rtl::Reference<ChildAccess> cursor;
    for (;;) {
        Access* parent = cursor.is() ? static_cast<Access*>(cursor.get()) : this;''')
    body = replace(body, '        parent = child.get();', '        cursor = std::move(child);')
    body = replace(body, '                *node = child;', '                *node = std::move(child);')
    # getChild -> getUnmodifiedChild would allocate, register and release
    # an Access just to reach a single scalar in a previously unopened group.
    # Resolve one segment ahead. Never retain a path or a value across calls.
    anchor = '        rtl::Reference< ChildAccess > child(parent->getChild(name));'
    body = replace(body, anchor, '''        rtl::Reference<ChildAccess> child;
        if (!node && !setElement && i < path.getLength() - 1
            && parent->getNode()->kind() != Node::KIND_LOCALIZED_PROPERTY
            && parent->modifiedChildren_.find(name) == parent->modifiedChildren_.end())
        {
            auto group = parent->getNode()->getMember(name);
            if (!group.is())
                return false;
            // Keep the weak cache's setNode and pending child semantics for
            // live accessors. Only unopened groups have no access-local state.
            if (group->kind() == Node::KIND_GROUP
                && parent->cachedChildren_.find(name) == parent->cachedChildren_.end())
                scanned = Data::scan251(path, i + 1);
            if (scanned == path.getLength()) {
                auto leaf = std::u16string_view(path).substr(i + 1);
                auto member = group->groupLeaf251(leaf, value != nullptr);
                if (!value || !member.is())
                    return member.is();
                // An external descriptor can enter UNO again. Keep the
                // parent access registered for the entire provider callback.
                if (member->hasDescriptor())
                    child = parent->child251(name, group);
                if (!ChildAccess::asSimpleValue(member, *value, components_)) {
                    // Non-scalars need the access chain, including its locale.
                    if (!child.is())
                        child = parent->child251(name, group);
                    *value = child->child251(OUString(leaf), member)->asValue();
                }
                return true;
            }
            child = parent->child251(name, group);
        } else {
            child = parent->getChild(name);
        }''')
    return text[:start]+body+text[end:]


def apply(root):
    access = root/'access.cxx'
    header = root/'node.hxx'
    node = root/'node.cxx'
    directory = root/'member-directory251.hxx'
    h = replace(header.read_text(), '#include <memory>', '#include <memory>\n#include <string_view>')
    decl = '    rtl::Reference<Node> lookup251(OUString const& name, Access251 mode);'
    h = replace(h, decl, decl+'''
    rtl::Reference<Node> groupLeaf251(std::u16string_view name, bool value);
    static rtl::Reference<Node> member251(NodeMap& members, std::u16string_view name, Access251 mode);''')
    # Keep the set exclusions and deferred directory handling before lookup.
    # Both call sites use the same ownership policy for frozen defaults.
    n = replace(node.read_text(), '''    if (members.owner251) members.ensure251(&name);
    auto i = members.maImpl.find(name);''', '''    if (members.owner251) members.ensure251(&name);
    return member251(members, name, mode);
}

rtl::Reference<Node> Node::groupLeaf251(std::u16string_view name, bool value) {
    assert(kind() == KIND_GROUP);
    auto& members = getMembers();
    if (members.owner251) {
        OUString key(name);
        members.ensure251(&key);
    }
    return member251(members, name, value ? Access251::Value : Access251::Exists);
}

rtl::Reference<Node> Node::member251(NodeMap& members, std::u16string_view name, Access251 mode) {
    auto i = members.maImpl.find(name);''')
    d = replace(directory.read_text(), '    iterator find(const Key& key) {',
                '    template<class Query = Key> iterator find(const Query& key) {')
    data, unit = root/'data.hxx', root/'data.cxx'
    declaration, definition = parser(data.read_text(), unit.read_text())
    access.write_text(transform(access.read_text()))
    data.write_text(declaration)
    unit.write_text(definition)
    header.write_text(h)
    node.write_text(n)
    directory.write_text(d)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
