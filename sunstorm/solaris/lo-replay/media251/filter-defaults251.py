"""Elide explicit template defaults only in fresh XCU set replacements."""
from xml.etree import ElementTree as ET
from xml.parsers import expat

oor = '{http://openoffice.org/2001/registry}'
name = oor+'name'
package = 'org.openoffice.TypeDetection'
sets = {'Filter': ('Filters', 'Filter'), 'Types': ('Types', 'Type')}


def schemas(files):
    result = {}
    for path, raw in files.items():
        for component in ET.fromstring(raw):
            key = component.get(name)
            if (component.tag != oor+'component-schema' or key not in sets or
                    component.get(oor+'package') != package):
                continue
            if key in result or path.name != 'main.xcd':
                raise ValueError(('unexpected schema layer', path, key))
            collection, template = sets[key]
            group, = component.findall('templates/group')
            target, = component.findall('component/set')
            if (group.get(name) != template or target.get(name) != collection or
                    target.get(oor+'node-type') != template or oor+'component' in target.attrib):
                raise ValueError(('unexpected template', key))
            defaults = {}
            for prop in group.findall('prop'):
                if (prop.get(oor+'nillable') == 'false' and
                        set(prop.attrib) == {name, oor+'nillable', oor+'type'} and
                        len(prop) == 1 and prop[0].tag == 'value' and
                        not prop[0].attrib and not len(prop[0])):
                    defaults[prop.get(name)] = prop[0].text
            result[key] = defaults
    if result.keys() != sets.keys():
        raise ValueError('missing type detection schemas')
    return result


def compact(raw, defaults):
    tree = ET.fromstring(raw)
    # Index original byte ranges so namespace prefixes and XML outside the
    # removed properties remain byte-identical, including QName values.
    parser = expat.ParserCreate()
    starts = []
    def start(tag, attrs):
        starts.append(parser.CurrentByteIndex)
    parser.StartElementHandler = start
    parser.Parse(raw, True)
    positions = dict(zip(tree.iter(), starts, strict=True))
    spans = []
    for component in tree:
        key = component.get(name)
        if (component.tag != oor+'component-data' or key not in sets or
                component.get(oor+'package') != package):
            continue
        for group in component.findall('node'):
            if group.attrib != {name: sets[key][0]}:
                continue
            for node in group.findall('node'):
                if (node.get(oor+'op') != 'replace' or name not in node.attrib or
                        set(node.attrib) - {name, oor+'op', oor+'mandatory', oor+'finalized'}):
                    continue
                keys = [p.get(name) for p in node]
                if len(keys) != len(set(keys)):
                    continue
                for p in list(node):
                    field = p.get(name)
                    if (p.tag != 'prop' or field not in defaults[key] or p.attrib != {name: field}
                            or len(p) != 1 or p[0].tag != 'value' or p[0].attrib or len(p[0])
                            or p[0].text != defaults[key][field] or p.text or p.tail or p[0].tail):
                        continue
                    value = p[0].text
                    xml = '<value/>' if value is None else '<value>'+value+'</value>'
                    literal = ('<prop oor:name="'+field+'">'+xml+'</prop>').encode()
                    pos = positions[p]
                    if raw.startswith(literal, pos):
                        spans.append((pos, pos+len(literal)))
                        node.remove(p)
    chunks = []
    end = 0
    for pos, stop in spans:
        chunks.append(raw[end:pos])
        end = stop
    result = b''.join(chunks+[raw[end:]])
    if ET.tostring(ET.fromstring(result)) != ET.tostring(tree):
        raise ValueError('unexpected registry changes')
    return result, len(spans)


def stage(root):
    files = {p: p.read_bytes() for p in root.glob('*.xcd')}
    defaults = schemas(files)
    changed = {}
    for path, raw in files.items():
        data, count = compact(raw, defaults)
        if count:
            print(path.name, count, 'defaults', len(raw)-len(data), 'bytes removed')
            changed[path] = data
    if not changed:
        raise ValueError('no redundant filter defaults')
    return changed
