"""Defer self-contained schemas and independent default sets in the SS2 registry."""
from pathlib import Path
import re
import runpy
import sys
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
trees = runpy.run_path(str(here/'component-trees251.py'))
ns, schema, data = (trees[k] for k in ('ns', 'schema', 'data'))
name = ns+'name'
office = 'org.openoffice.Office.'
embedding = office+'Embedding'
deferred = {office+k for k in (
    'Addons', 'Canvas', 'Compatibility', 'Embedding', 'OptionsDialog',
    'Recovery', 'TypeDetection', 'UI.Infobar', 'Update', 'ExtendedColorScheme',
    'CalcAddIns', 'DataAccess.Drivers', 'Logging',
)} | {'org.openoffice.Inet', 'org.openoffice.LDAP', 'org.openoffice.UserProfile'}
branches = {
    ('org.openoffice.Setup', 'Migration', 'SupportedVersions'): 1,
    (office+'UI', 'ColorScheme', 'ColorSchemes'): 3,
    (office+'UI', 'FilterClassification', 'GlobalFilters', 'Classes'): 8,
    (office+'UI', 'FilterClassification', 'LocalFilters', 'Classes'): 5,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def filename(path):
    return '.'.join(path)+'.set251'


def patch(src):
    file = src/'components.cxx'
    text = file.read_text()
    old = ' || '.join('key=="'+k+'"' for k in sorted(trees['sources']))
    allowed = ' || '.join('key=="'+k+'"' for k in sorted(deferred))
    count = len(trees['sources'])
    anchor = '            if (st.getFileName().endsWith(".tree251",&key)) {'
    added = ''
    for path in branches:
        added += '''            if (st.getFileName()=="%s") {
                auto node=data_.resolvePathRepresentation(
                    u"/%s"_ustr,nullptr,nullptr,nullptr);
                if (!node.is() || node->kind()!=Node::KIND_SET)
                    throw css::uno::RuntimeException("missing set "+st.getFileName());
                static_cast<SetNode*>(node.get())->deferKeys251(&data_,st.getFileURL(),layer+1);
                ++sets322;
                continue;
            }
''' % (filename(path), '/'.join(path))
    for before, after in [
        (old, old+' || '+allowed),
        ('unsigned treeCount251 = 0;', 'unsigned treeCount251 = 0, sets322 = 0;'),
        (anchor, added+anchor),
        (f'if (treeCount251 != 0 && treeCount251 != {count})',
         f'if ((treeCount251 || sets322) && (treeCount251 != {count+len(deferred)} || '
         f'sets322 != {len(branches)}))')]:
        require(text.count(before) == 1, before)
        text = text.replace(before, after)
    file.write_text(text)



def xml_header(header):
    require(header.startswith(b'<oor:data ') and header.endswith(b'>'), header)
    return header[len(b'<oor:data'):-1]


def project(node, raw, header, output):
    """Move only whole default sets. Keep scalar siblings and ancestor nodes."""
    component = trees['key'](node)
    for path, count in branches.items():
        if component != path[0]:
            continue
        current = node
        wrapper = b''
        for item in path[1:]:
            matches = [x for x in current if x.get(name) == item]
            if not matches:
                break
            child, = matches
            require(child.tag == 'node' and child.attrib == {name: item}, path)
            current = child
            wrapper += b'<node oor:name="'+item.encode()+b'">'
        else:
            require(len(current) == count and len({x.get(name) for x in current}) == count
                    and all(x.tag == 'node' and x.get(ns+'op') == 'replace'
                            and x.get(name) for x in current), path)
            # Use the exact XML tokens so typed values, namespaces, spacing
            # and whitespace-sensitive sequences survive the split.
            token = wrapper[wrapper.index(b'>')+1:]
            require(raw.count(token) == 1, path)
            start = raw.index(token)+len(token)
            depth = 1
            for token in re.finditer(rb'</?node\b[^>]*>', raw[start:]):
                if token[0].startswith(b'</'):
                    depth -= 1
                elif not token[0].endswith(b'/>'):
                    depth += 1
                if depth == 0:
                    end = start+token.start()
                    break
            else:
                raise ValueError(path)
            opening = raw[:raw.index(b'>')]+xml_header(header)+b'>'
            body = opening+wrapper+raw[start:end]+b'</node>'*(len(path)-1)+b'</oor:component-data>'
            check = ET.fromstring(body)
            require(trees['key'](check) == component, path)
            for item in path[1:]:
                check, = check
            require(trees['xml'](check) == trees['xml'](current), path)
            key = filename(path)
            require(key not in output, key)
            output[key] = body
            raw = raw[:start]+raw[end:]
            current[:] = []
    return raw


# Private trees with no outside template consumers. The linguistic
# overlay has a single explicit dependency on the main registry.
linguistic = office+'Linguistic'
services = {office+k for k in (
    'Chart', 'Events', 'ExtensionDependencies', 'Java', 'Labels',
    'Scripting', 'UI.GlobalSettings', 'UI.WindowContentFactories', 'Views',
)} | {linguistic, 'org.openoffice.TypeDetection.UISort',
     'org.openoffice.ucb.Hierarchy', 'org.openoffice.ucb.Store'}


def extend(src):
    path = src/'components.cxx'
    text = path.read_text()
    count = len(trees['sources'])+len(deferred)
    allowed = ' || '.join('key=="'+k+'"' for k in sorted(deferred))
    extra = ' || '.join('key=="'+k+'"' for k in sorted(services))
    for old,new in [(allowed,allowed+' || '+extra),
                    (f'treeCount251 != {count} ||',f'treeCount251 != {count+len(services)} ||')]:
        require(text.count(old) == 1, old)
        text = text.replace(old,new)
    path.write_text(text)


def plan(root, *, service_trees=False):
    selected = deferred | services if service_trees else deferred
    pieces = {k: [] for k in sorted(selected)}
    result = {}
    existing = {f.name for f in root.glob('*.tree251')}
    require(existing == {k+'.tree251' for k in trees['sources']}, 'review input component set')
    for x in root.iterdir():
        if x.suffix in ('.optional', '.lazy', '.tree251', '.panels251', '.set251'):
            require(x.stem not in selected, x)
            for node in ET.parse(x).iter():
                require(node.get(ns+'component') not in selected, x)
    for f in sorted(root.rglob('*.xcd'), key=lambda x: (x.name != 'main.xcd', x)):
        raw = f.read_bytes()
        tree = ET.fromstring(raw)
        header = trees['root_tag'](raw)
        for node in tree.iter():
            require(node.get(ns+'component') not in selected, ('cross-component', f))

        def move(match):
            rec = match[0]
            node, = ET.fromstring(header+rec+b'</oor:data>')
            key = trees['key'](node)
            if key in selected:
                if f.parent != root:
                    require(node.tag == data and not len(node) and not (node.text or '').strip()
                            and set(node.attrib) == {name, ns+'package'}, ('localized data', key))
                else:
                    if key == linguistic:
                        require(f.name in ('main.xcd','lingucomponent.xcd'), ('linguistic layer',f))
                        if f.name == 'lingucomponent.xcd':
                            require([d.attrib for d in tree.findall('dependency')] == [{'file':'main'}],
                                    'linguistic dependencies')
                    else:
                        require(f.name == 'main.xcd' or key == embedding, ('changed layers', key))
                    pieces[key].append((f.name, header, rec, node))
                return b''
            if node.tag == data and key in {k[0] for k in branches}:
                extracted = {}
                revised = project(node, rec, header, extracted)
                require(not extracted or f.name == 'main.xcd', ('unexpected layer', key))
                for path, body in extracted.items():
                    require(path not in result, path)
                    result[path] = body
                return revised
            return rec

        remaining = trees['pattern'].sub(move, raw)
        expected = []
        for node in tree:
            key = trees['key'](node)
            if key in selected:
                continue
            if node.tag == data:
                for path in branches:
                    if key == path[0]:
                        for item in node.findall(''.join(
                                '/node[@'+name+'="'+part+'"]' for part in path[1:]).lstrip('/')):
                            item[:] = []
            expected.append(node)
        require(trees['xml'](expected) == trees['xml'](ET.fromstring(remaining)), f)
        if remaining != raw:
            result[str(f.relative_to(root))] = remaining

    for k, rows in pieces.items():
        require(rows and rows[0][0] == 'main.xcd' and rows[0][3].tag == schema
                and all(n.tag == data for _, _, _, n in rows[1:]), k)
        if k == linguistic:
            require([row[0] for row in rows] == ['main.xcd']+['lingucomponent.xcd']*4,
                    'linguistic layer order')
        if k == embedding:
            # Cross-module order is irrelevant only for disjoint replacements.
            used = set()
            for _, _, _, record in rows[1:]:
                for group in record:
                    require(group.tag == 'node' and set(group.attrib) == {name}, k)
                    for item in group:
                        pair = (group.get(name), item.get(name))
                        require(item.tag == 'node' and item.get(ns+'op') == 'replace'
                                and pair[1] and pair not in used, pair)
                        used.add(pair)
            require(len(used) == 24, len(used))
        head = rows[0][1]
        body = head + b''.join(rec for _, _, rec, _ in rows) + b'</oor:data>'
        require(trees['xml'](n for _, _, _, n in rows) == trees['xml'](ET.fromstring(body)), k)
        result[k+'.tree251'] = body
    for path in branches:
        require(filename(path) in result, path)
    for rel in result:
        if not rel.endswith('.xcd'):
            require(not (root/rel).exists(), rel)
    return result


if __name__ == '__main__':
    if sys.argv[1:] and sys.argv[1] == '--services':
        extend(Path(sys.argv[2]))
    else:
        patch(Path(sys.argv[1]))
