# SPDX-License-Identifier: MPL-2.0
"""Avoid temporary names and redundant ownership transfers in Access::resolve251."""
from pathlib import Path
import runpy
import sys

replace = runpy.run_path(str(Path(__file__).with_name('config-paths251.py')))['replace']


def transform(text):
    start = text.index('bool Access::resolve251(')
    end = text.index('\n}', start)
    body = text[start:end]
    # Data::parseSegment terminates plain names on exactly these two characters.
    # Keep the caller's string, including embedded zeros and empty names.
    body = replace(body, '    sal_Int32 i = 0;', '''    if (!node) {
        sal_Int32 end = 0;
        while (end < path.getLength() && path[end] != '/' && path[end] != '[')
            ++end;
        if (end == path.getLength())
            return value ? getByNameFast(path, *value) : hasChild251(path);
    }
    sal_Int32 i = 0;''')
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
        sal_Int32 end = i;
        if (!node && !setElement && i < path.getLength() - 1) {
            ++end;
            while (end < path.getLength() && path[end] != '/' && path[end] != '[')
                ++end;
        }
        if (end != i && end == path.getLength()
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
            {
                auto leaf = path.copy(i + 1, end - i - 1);
                if (!value)
                    return group->contains251(leaf);
                auto member = group->valueMember251(leaf);
                if (!member.is())
                    return false;
                // An external descriptor can enter UNO again. Keep the
                // parent access registered for the entire provider callback.
                if (member->hasDescriptor())
                    child = parent->child251(name, group);
                if (!ChildAccess::asSimpleValue(member, *value, components_)) {
                    // Non-scalars need the access chain, including its locale.
                    if (!child.is())
                        child = parent->child251(name, group);
                    *value = child->child251(leaf, member)->asValue();
                }
                return true;
            }
            child = parent->child251(name, group);
        } else {
            child = parent->getChild(name);
        }''')
    return text[:start]+body+text[end:]


if __name__ == '__main__':
    source = Path(sys.argv[1])/'access.cxx'
    source.write_text(transform(source.read_text()))
