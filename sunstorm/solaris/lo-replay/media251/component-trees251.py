"""Move self-contained module schemas and their ordered defaults as a unit."""
import argparse
from pathlib import Path
import re
import shutil
from xml.etree import ElementTree as ET

ns = '{http://openoffice.org/2001/registry}'
prefix = 'org.openoffice.Office.'
schema = ns+'component-schema'
data = ns+'component-data'
from_main = 'BasicIDE Calc DataAccess Draw ExtensionManager FormWizard Impress Math TableWizard Writer WriterWeb'
from_impress = 'PresentationMinimizer PresenterScreen UI.Effects'
sources = {prefix+k: file for file, keys in [('main.xcd', from_main), ('impress.xcd', from_impress)]
           for k in keys.split()}
optional = {prefix+k for k in 'BasicIDE Calc DataAccess ExtensionManager FormWizard Math TableWizard PresenterScreen UI.Effects'.split()}
overlays = {prefix+'Writer': ['main.xcd', 'cjk.xcd'], prefix+'Impress': ['main.xcd','ogltrans.xcd'],
            prefix+'PresentationMinimizer': ['impress.xcd']}
pattern = re.compile(rb'<oor:component-(schema|data)\b[^>]*?(?:/>|>.*?</oor:component-\1>)', re.S)


def key(node):
    return node.get(ns+'package','')+'.'+node.get(ns+'name','')


def root_tag(raw):
    return re.search(rb'<oor:data\b[^>]*>', raw)[0]


def xml(nodes):
    return [ET.tostring(x).strip() for x in nodes]


def stage(root, dest):
    if dest.exists() or list(root.glob('*.tree251')):
        raise ValueError('expected fresh staging destination and branch registry')
    pieces = {name: [] for name in sources}
    changed = {}
    if any(key(x) in sources for f in root.glob('*.lazy') for x in [ET.parse(f).getroot()]):
        raise ValueError('conflicting deferred component')
    for file in sorted(root.rglob('*.xcd')):
        raw = file.read_bytes()
        header = root_tag(raw)
        tree = ET.fromstring(raw)
        # References from eagerly parsed schemas must not depend on a
        # template in another delayed schema in this installation.
        for node in tree.iter():
            if node.get(ns+'component') in sources:
                raise ValueError(('cross-component reference', file))
        def move(match):
            record = match[0]
            node, = ET.fromstring(header+record+b'</oor:data>')
            name = key(node)
            if name not in sources:
                return record
            if file.parent != root:
                if (node.tag != data or len(node) or (node.text or '').strip() or
                        set(node.attrib) != {ns+'package', ns+'name'}):
                    raise ValueError(('localized override requires review', file, name))
            else:
                pieces[name].append((file.name, node, record, header))
            return b''
        result = pattern.sub(move, raw)
        expected = [x for x in tree if x.tag not in (schema, data) or key(x) not in sources]
        if xml(expected) != xml(ET.fromstring(result)):
            raise ValueError(('remaining nodes changed', file))
        if result != raw:
            changed[file.relative_to(root)] = result

    for name, entries in pieces.items():
        head, = [e for e in entries if e[1].tag == schema]
        if head[0] != sources[name]:
            raise ValueError(name)
        defaults = {e[0]: e for e in entries if e[1].tag == data}
        sequence = overlays.get(name, [])
        if set(defaults) != set(sequence) or len(entries) != 1+len(sequence):
            raise ValueError(('unexpected default layers', name))
        ordered = [head]+[defaults[f] for f in sequence]
        if any(item[3] != head[3] for item in ordered):
            raise ValueError(('namespace mismatch', name))
        path = root/(name+'.optional')
        if path.exists() != (name in optional):
            raise ValueError(('unexpected optional component', name))
        if name in optional:
            record = path.read_bytes()
            node = ET.fromstring(record)
            if node.tag != data or key(node) != name:
                raise ValueError(path)
            ordered.append((path.name, node, record, None))
        result = head[3]+b''.join(x[2] for x in ordered)+b'</oor:data>'
        if xml(x[1] for x in ordered) != xml(ET.fromstring(result)):
            raise ValueError(('reconstruction failed', name))
        changed[Path(name+'.tree251')] = result
        print(name, len(result), 'bytes', len(list(ET.fromstring(result).iter())), 'elements')
    # Copy regular files, never write through a staged symlink into the control.
    shutil.copytree(root, dest, symlinks=False)
    for name in optional:
        (dest/(name+'.optional')).unlink()
    for rel, content in changed.items():
        (dest/rel).write_bytes(content)


def generate(build):
    def edit(filename, anchor, replacement):
        path = build/filename
        s = path.read_text()
        if s.count(anchor) != 1:
            raise ValueError((filename, anchor))
        path.write_text(s.replace(anchor, replacement))

    anchor = 'parseXcuFile(url,layer,*this,nullptr,nullptr,nullptr);'
    edit('components.cxx', anchor, '''if (url.endsWith(".tree251")) {
                std::set<OUString> deps;
                rtl::Reference<ParseManager> manager(
                    new ParseManager(url, new XcdParser(layer, deps, *this)));
                if (!manager->parse(nullptr))
                    throw css::uno::RuntimeException("unexpected dependencies in "+url);
            } else {
                parseXcuFile(url,layer,*this,nullptr,nullptr,nullptr);
            }''')
    anchor = 'if (st.getFileName()=="org.openoffice.Office.UI.Controller.Registered.PopupMenu.set251")'
    edit('components.cxx', 'osl::Directory lazy(url);',
         'unsigned treeCount251 = 0;\n    osl::Directory lazy(url);')
    check = 'if (!data_.pending251.empty()) {'
    edit('components.cxx', check,
         'if (treeCount251 != 0 && treeCount251 != '+str(len(sources))+')\n'
         '            throw css::uno::RuntimeException("incomplete deferred tree set in "+url);\n        '+check)
    allowed = ' || '.join('key=="'+k+'"' for k in sorted(sources))
    edit('components.cxx', anchor, '''if (st.getFileName().endsWith(".tree251",&key)) {
                ++treeCount251;
                if (!('''+allowed+''') ||
                    !data_.pending251.emplace(key,std::make_pair(st.getFileURL(),layer)).second)
                    throw css::uno::RuntimeException("unexpected deferred tree "+key);
            } else '''+anchor)
    anchor = 'return templates.findNode(layer, fullName);'
    edit('data.cxx', anchor, '''auto colon = fullName.indexOf(':');
    if (colon > 0 && !pending251.empty()) {
        OUString component = fullName.copy(0, colon);
        auto pending = pending251.find(component);
        if (pending != pending251.end() && pending->second.first.endsWith(".tree251"))
            const_cast<Data*>(this)->ensure251(&component);
    }
    '''+anchor)
    anchor = 'componentName_ = xmlreader::Span(buf.getStr(), buf.getLength()).\n        convertFromUtf8();'
    edit('xcsparser.cxx', anchor, anchor+'''
    // A later schema layer must merge into the already loaded defaults.
    auto pending = data_.pending251.find(componentName_);
    if (pending != data_.pending251.end() && pending->second.first.endsWith(".tree251"))
        data_.ensure251(&componentName_);''')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(required=True)
    a = actions.add_parser('stage')
    a.add_argument('root', type=Path)
    a.add_argument('dest', type=Path)
    a.set_defaults(run=stage)
    b = actions.add_parser('generate')
    b.add_argument('build', type=Path)
    b.set_defaults(run=generate)
    opts = vars(parser.parse_args())
    opts.pop('run')(**opts)
