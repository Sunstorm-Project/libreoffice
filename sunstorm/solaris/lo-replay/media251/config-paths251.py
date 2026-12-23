# SPDX-License-Identifier: MPL-2.0
"""Use the provider's existing scalar and existence queries at a path's leaf."""
from pathlib import Path
import sys


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review hierarchical access', old))
    return text.replace(old, new)


def apply(root):
    header = root/'access.hxx'
    source = root/'access.cxx'
    decl = '    rtl::Reference< ChildAccess > getSubChild(OUString const & path);'
    h = replace(header.read_text(), decl, decl+'''
    // A node request is used by setters and metadata. With neither output
    // the caller is performing an existence test. The caller holds lock_.
    bool resolve251(OUString const& path, rtl::Reference<ChildAccess>* node,
                    css::uno::Any* value);''')
    s = source.read_text()
    start = 'rtl::Reference< ChildAccess > Access::getSubChild(OUString const & path) {'
    pos = s.index(start)
    end = s.index('\n}', pos)
    body = s[pos+len(start):end]
    # Keep absolute paths, template names, locale selectors, malformed segments
    # and the trailing-slash rule in exactly one parser.
    body = replace(body, '''        if (child->isValue()) {
            return i == path.getLength()
                ? child : rtl::Reference< ChildAccess >();
        } else if (i >= path.getLength() - 1) {
            return child;
        }''', '''        if (child->isValue() && i != path.getLength())
            return false;
        if (i >= path.getLength() - 1) {
            if (node)
                *node = child;
            else if (value)
                *value = child->asValue();
            return true;
        }''')
    body = body.replace('return rtl::Reference< ChildAccess >();', 'return false;')
    anchor = '        rtl::Reference< ChildAccess > child(parent->getChild(name));'
    body = replace(body, anchor, '''        if (!node && !setElement && i == path.getLength()) {
            // These paths already handle uncommitted edits, frozen defaults,
            // descriptors, localized members and missing names.
            return value ? parent->getByNameFast(name, *value) : parent->hasChild251(name);
        }
'''+anchor)
    s = s[:pos]+start+'''
    rtl::Reference<ChildAccess> node;
    resolve251(path, &node, nullptr);
    return node;
}

bool Access::resolve251(OUString const& path, rtl::Reference<ChildAccess>* node,
                        css::uno::Any* value) {'''+body+s[end:]
    for method, key in (('getByHierarchicalName', 'aName'),
                        ('getHierarchicalPropertyValue', 'aHierarchicalPropertyName')):
        i = s.index('css::uno::Any Access::'+method+'(')
        j = s.index('\n}', i)
        part = replace(s[i:j], f'''    rtl::Reference< ChildAccess > child(getSubChild({key}));
    if (!child.is()) {{''',f'''    css::uno::Any value;
    if (!resolve251({key}, nullptr, &value)) {{''')
        s = s[:i]+replace(part, 'return child->asValue();', 'return value;')+s[j:]
    for key in ('aName', 'aHierarchicalName'):
        s = replace(s, f'return getSubChild({key}).is();',
                    f'return resolve251({key}, nullptr, nullptr);')
    i = s.index('Access::getHierarchicalPropertyValues(')
    j = s.index('\n}', i)
    part = replace(s[i:j], '''        rtl::Reference< ChildAccess > child(
            getSubChild(aHierarchicalPropertyNames[i]));
        if (!child.is()) {''','''        if (!resolve251(aHierarchicalPropertyNames[i], nullptr, &aValsRange[i])) {''')
    s = s[:i]+replace(part, '        aValsRange[i] = child->asValue();\n', '')+s[j:]
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
