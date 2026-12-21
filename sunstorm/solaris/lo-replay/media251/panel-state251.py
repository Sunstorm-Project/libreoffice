"""Keep toolbar and popup defaults out of unrelated window-state queries."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

oor = '{http://openoffice.org/2001/registry}'
package = 'org.openoffice.Office.UI'
prefixes = ('private:resource/toolbar/', 'private:resource/popupmenu/')


def validate(path):
    tree = ET.parse(path).getroot()
    name = oor+'name'
    if (not re.fullmatch('[A-Za-z]+WindowState', path.stem)
            or tree.tag != oor+'component-data'
            or tree.attrib != {name:path.stem, oor+'package':package}):
        raise ValueError(('unexpected state component',path))
    for key in ('UIElements','States'):
        tree, = tree
        if tree.tag != 'node' or tree.attrib != {name:key}:
            raise ValueError(('unexpected state ancestor',path,key))
    keys = set()
    for child in tree:
        url = child.get(name, '')
        if (child.tag != 'node' or not url.startswith(prefixes)
                or child.attrib != {name:url, oor+'op':'replace'} or url in keys):
            raise ValueError(('review native resource coverage',path,url))
        keys.add(url)
    if not keys:
        raise ValueError(path)
    return keys


def plan(root):
    files = sorted(root.glob('*WindowState.lazy'))
    if not {'WriterWindowState','CalcWindowState','DrawWindowState'} <= {f.stem for f in files}:
        raise ValueError('incomplete window states')
    result = {}
    for path in files:
        validate(path)
        target = path.with_suffix('.panels251')
        if target.exists() or target.is_symlink():
            raise ValueError(target)
        result[path] = target
    return result


def apply(src):
    def patch(name, old, new):
        path = src/name
        text = path.read_text()
        if text.count(old) != 1:
            raise ValueError((name,old))
        path.write_text(text.replace(old,new))

    # A pending set is empty. Any enumeration, clone, insertion or layer
    # update still obtains the real map and forces the lower layer first.
    patch('setnode.hxx', '    void deferKeys251(', '''    bool excludesPanelKey251(OUString const& key) const {
        return keys251_ && keys251_->url.endsWith(".panels251")
            && !key.startsWith("private:resource/toolbar/")
            && !key.startsWith("private:resource/popupmenu/");
    }
    void deferKeys251(''')
    patch('node.cxx', '#include "nodemap.hxx"', '#include "nodemap.hxx"\n#include "setnode.hxx"')
    anchor = 'rtl::Reference< Node > Node::getMember(OUString const & name) {'
    patch('node.cxx', anchor, anchor+'''
    if (kind() == KIND_SET && static_cast<SetNode*>(this)->excludesPanelKey251(name))
        return {};''')
    patch('components.cxx', '            if (url.endsWith(".tree251")) {', '''            if (url.endsWith(".panels251")) {
                auto root = getComponents().findNode(layer, entry.key());
                auto ui = root.is() ? root->getMember(u"UIElements"_ustr) : rtl::Reference<Node>();
                auto states = ui.is() ? ui->getMember(u"States"_ustr) : rtl::Reference<Node>();
                if (!states.is() || states->kind() != Node::KIND_SET)
                    throw css::uno::RuntimeException("missing panel schema " + url);
                static_cast<SetNode*>(states.get())->deferKeys251(this, url, layer);
            } else if (url.endsWith(".tree251")) {''')
    anchor = '''            } else if (st.getFileName().endsWith(".lazy",&key))
                data_.pending251.emplace("org.openoffice.Office.UI."+key,std::make_pair(st.getFileURL(),layer+1));'''
    patch('components.cxx', anchor, '''            } else if (st.getFileName().endsWith(".lazy",&key)
                       || st.getFileName().endsWith(".panels251",&key)) {
                if (!data_.pending251.emplace("org.openoffice.Office.UI."+key,
                                             std::make_pair(st.getFileURL(),layer+1)).second)
                    throw css::uno::RuntimeException("duplicate UI definition " + key);
            }''')
    # Only these sets are known empty at registration and contain replacements.
    # Drop partial inserts before retrying instead of exposing them after error.
    patch('components.cxx', '        keys251_=std::move(request);', '''        if (request->url.endsWith(".panels251")) {
            auto& entries = const_cast<SetNode*>(this)->members_;
            while (!entries.empty()) entries.erase(entries.begin());
        }
        keys251_=std::move(request);''')


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
