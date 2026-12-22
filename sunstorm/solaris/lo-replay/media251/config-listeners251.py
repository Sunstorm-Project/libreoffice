# SPDX-License-Identifier: MPL-2.0
"""Allocate the five configuration observer collections only on registration."""
from pathlib import Path
import re
import sys
from textwrap import indent


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review configuration observer source', old, count))
    return text.replace(old, new)


def header(text):
    text = change(text, '#include <vector>', '#include <memory>\n#include <vector>')
    members = '''    DisposeListeners disposeListeners_;
    ContainerListeners containerListeners_;
    PropertyChangeListeners propertyChangeListeners_;
    VetoableChangeListeners vetoableChangeListeners_;
    PropertiesChangeListeners propertiesChangeListeners_;'''
    text = change(text, members, '''    struct Listeners251 {
''' + indent(members, '    ') + '''
        bool empty() const {
            return disposeListeners_.empty() && containerListeners_.empty()
                && propertyChangeListeners_.empty() && vetoableChangeListeners_.empty()
                && propertiesChangeListeners_.empty();
        }
    };
    std::unique_ptr<Listeners251> listeners251_;
    Listeners251& register251();
    void releaseEmpty251() noexcept;''')
    # RootAccess and ChildAccess take identical shared references to lock().
    # The base outlives both derived destructors, including at library exit.
    mutex = '    std::shared_ptr<osl::Mutex> lock_;'
    return change(text, mutex, 'protected:\n' + mutex)


def implementation(text):
    if text.count('lock_( lock() )') != 1:
        raise ValueError('check mutex ownership')
    destructor = 'Access::~Access() {}'
    text = change(text, destructor, destructor + '''

Access::Listeners251& Access::register251() {
    if (!listeners251_)
        listeners251_ = std::make_unique<Listeners251>();
    return *listeners251_;
}

void Access::releaseEmpty251() noexcept {
    if (listeners251_ && listeners251_->empty())
        listeners251_.reset();
}''')
    fields = ('dispose', 'container', 'propertyChange', 'vetoableChange', 'propertiesChange')
    for prefix in fields:
        name = prefix+'Listeners_'
        # Validate first, including when removing a missing property on an
        # access with no observers. Preserve post-disposal callbacks.
        pattern = r'^            '+name+r'(?=(?:\[\w+\])?\.insert\()'
        text, n = re.subn(pattern, '            register251().'+name, text, flags=re.M)
        if n != 1:
            raise ValueError(('registration', name))
        lookup = text.index(name+'.find(')
        first = text.rindex('\n    ', 0, lookup)+1
        if prefix in ('propertyChange', 'vetoableChange'):
            first = text.rindex('\n    ', 0, first-1)+1
        last = text.index('\n}', lookup)
        body = text[first:last]
        if '.erase(' not in body or 'checkKnownProperty' in body:
            raise ValueError(('removal', name))
        text = change(text, body, '    if (!listeners251_) return;\n'
                      + body.replace(name, 'listeners251_->'+name)
                      + '\n    releaseEmpty251();')

    def qualify(block, owner='listeners251_->'):
        for prefix in fields:
            block = block.replace(prefix+'Listeners_', owner+prefix+'Listeners_')
        return block

    # Guard local notifications only. Children and root change lists must
    # still be visited when this access has no observers of its own.
    for method, anchor in [('initDisposeBroadcaster', '    // make copies'),
                           ('clearListeners', '    disposeListeners_.clear();')]:
        start = text.index(anchor, text.index('void Access::'+method+'('))
        end = text.index('    //TODO: iterate over children', start)
        section = text[start:end]
        if method == 'clearListeners':
            body = '    if (auto removed = std::move(listeners251_)) {\n'
            body += indent(qualify(section, 'removed->'), '    ')
        else:
            body = '    if (listeners251_) {\n' + indent(qualify(section), '    ')
        text = change(text, section, body+'    }\n')

    begin = text.index('void Access::initBroadcasterAndChanges(')
    end = text.index('\n}', begin)
    code = text[begin:end]
    def guard(match):
        block = match[0]
        if ('allChanges' in block or 'collectPropChanges' in block or
                block.count('{') != block.count('}') or block.count('containerListeners_') != 1):
            raise ValueError('review change collection')
        return match[1]+'if (listeners251_) {\n'+indent(qualify(block), '    ')+match[1]+'}\n'
    code, n = re.subn(r'^( +)for \(auto const& containerListener : containerListeners_\).*?'
                      r'(?=^\1if \(allChanges != nullptr\))', guard, code, flags=re.M | re.S)
    if n != 7:
        raise ValueError(('observer paths', n))
    code = change(code, '= !propertiesChangeListeners_.empty();',
                  '= listeners251_ && !listeners251_->propertiesChangeListeners_.empty();')
    code = change(code, 'if (!propChanges.empty()) {', 'if (listeners251_ && !propChanges.empty()) {')
    code = change(code, ' : propertiesChangeListeners_)', ' : listeners251_->propertiesChangeListeners_)')
    text = text[:begin]+code+text[end:]
    for prefix in fields:
        if re.search(r'(?<![.>])\b'+prefix+r'Listeners_\b', re.sub(r'//.*', '', text)):
            raise ValueError(('unguarded listener reference', prefix))
    return text


def apply(root):
    source = {name: (root/name).read_text() for name in
              ('access.hxx','access.cxx','childaccess.hxx','childaccess.cxx',
               'rootaccess.hxx','rootaccess.cxx')}
    source['access.hxx'] = header(source['access.hxx'])
    source['access.cxx'] = implementation(source['access.cxx'])
    for kind in ('rootaccess', 'childaccess'):
        name = kind+'.hxx'
        source[name] = change(source[name], '    std::shared_ptr<osl::Mutex> lock_;\n', '')
    source['rootaccess.cxx'] = change(source['rootaccess.cxx'], '    lock_( lock() ),\n', '')
    source['childaccess.cxx'] = change(source['childaccess.cxx'],
                                       'inTransaction_(false),\n    lock_( lock() )', 'inTransaction_(false)', 2)
    for name, value in source.items():
        (root/name).write_text(value)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
