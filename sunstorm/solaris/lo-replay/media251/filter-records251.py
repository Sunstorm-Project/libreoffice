"""Index packaged property records without replacing XML values."""
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.parsers import expat
import re

oor = '{http://openoffice.org/2001/registry}'
name = oor+'name'


def index(raw, factories=False, *, modes=False):
    marker = 'sst-factory251' if factories else 'sst-record251'
    if modes:
        marker = 'sst-mode251'
    tree = ET.fromstring(raw)
    parser = expat.ParserCreate()
    starts, ends, stack = [], {}, []
    def begin(tag, attrs):
        stack.append(parser.CurrentByteIndex)
        starts.append(stack[-1])
    def end(tag):
        ends[stack.pop()] = parser.CurrentByteIndex
    parser.StartElementHandler = begin
    parser.EndElementHandler = end
    parser.Parse(raw, True)
    positions = dict(zip(tree.iter(), starts, strict=True))
    if any(marker in x.attrib for x in tree.iter()):
        raise ValueError('already indexed')
    edits = []
    for component in ([tree] if modes else tree):
        kind = component.get(name)
        if component.tag != oor+'component-data':
            continue
        if modes:
            if kind != 'ToolbarMode' or component.get(oor+'package') != 'org.openoffice.Office.UI':
                raise ValueError('unexpected toolbar root')
            groups = component.findall(f"node[@{name}='Applications']/node/node[@{name}='Modes']")
            if [len(g) for g in groups] != [9,8,8,5,1,1]:
                raise ValueError('review packaged toolbar modes')
        elif factories:
            if kind != 'Setup' or component.get(oor+'package') != 'org.openoffice':
                continue
            groups = component.findall(f"node[@{name}='Office']/node[@{name}='Factories']")
        else:
            if kind not in ('Filter','Types') or component.get(oor+'package') != 'org.openoffice.TypeDetection':
                continue
            groups = list(component)
            collection = 'Filters' if kind == 'Filter' else 'Types'
            if any(g.tag != 'node' or g.get(name) != collection for g in groups):
                raise ValueError('unexpected type detection set')
        for group in groups:
            for item in group:
                op = item.get(oor+'op', 'modify')
                if (item.tag != 'node' or not item.get(name) or not len(item)
                        or op not in ('replace', 'modify') or ((factories or modes) and op != 'replace')
                        or set(item.attrib)-{name,oor+'op',oor+'mandatory',oor+'finalized'}
                        or any(x.tag != 'prop' for x in item)):
                    raise ValueError(('unexpected registry record', item.attrib))
                start = positions[item]
                pos = raw.index(b'>', start)
                stop = ends[start]
                body = raw[start:stop+7]
                if (not body.startswith(b'<node ') or not body.endswith(b'</node>')
                        or b'<!' in body or b'<?' in body or b'xmlns' in body
                        or body.count(b'</node>') != 1 or not 0 < stop-pos-1 <= 65535):
                    raise ValueError('non-local XML in record')
                # The borrowed reader supplies exactly these namespace bindings.
                copy = ET.fromstring(b'<root xmlns:oor="http://openoffice.org/2001/registry">'
                                     + body + b'</root>')[0]
                copy.tail = item.tail
                if ET.tostring(copy) != ET.tostring(item):
                    raise ValueError('inherited record namespace changed')
                edits.append((pos, stop-pos-1, kind, item.get(name), op))
    result = bytearray()
    last = 0
    for pos, size, *_ in edits:
        result.extend(raw[last:pos])
        result.extend((' '+marker+'="'+str(size)+'"').encode())
        last = pos
    result.extend(raw[last:])
    if re.sub(b' '+marker.encode()+rb'="[0-9]+"', b'', result) != raw:
        raise ValueError('unexpected data outside record markers')
    return bytes(result), edits


def stage(root, factories=False):
    changes = {}
    counts = {}
    for path in sorted(Path(root).rglob('*.xcd')):
        data, entries = index(path.read_bytes(), factories)
        if entries:
            changes[path] = data
            for _, _, kind, key, op in entries:
                counts[kind,key,op] = counts.get((kind,key,op),0)+1
    if not counts or any(v != 1 or (kind,key,'replace') not in counts
                         for (kind,key,op),v in counts.items()):
        raise ValueError('missing or conflicting registry records')
    print(len(counts), 'indexed factories' if factories else 'indexed type detection records and updates')
    return changes


def factory_reader(root):
    # Reuse record replay, but keep filter field offsets and updates out
    # of the factory path. Normal override layers use ordinary XCU parsing.
    path = root/'xcuparser.cxx'
    text = path.read_text()
    for old, new in [
        ('bool fields251 = false;', 'bool fields251 = false, factory251 = false;'),
        ('''|| attrLn == "sst-fields251")) {
            fields251 =''', '''|| attrLn == "sst-fields251" || attrLn == "sst-factory251")) {
            factory251 = attrLn == "sst-factory251";
            fields251 ='''),
        ('    if (size251 && deferRecord251(', '''    if (size251 && (factory251 != (tmpl->getTemplateName() == u"org.openoffice.Setup:Factory")
                    || (factory251 && op != OPERATION_REPLACE)))
        throw css::uno::RuntimeException(u"unexpected registry record template"_ustr);
    if (size251 && deferRecord251('''),
        ('&& tmpl->getTemplateName() != u"org.openoffice.TypeDetection.Types:Type"))',
         '''&& tmpl->getTemplateName() != u"org.openoffice.TypeDetection.Types:Type"
            && tmpl->getTemplateName() != u"org.openoffice.Setup:Factory"))'''),
    ]:
        if text.count(old) != 1:
            raise ValueError(('review factory record reader', old))
        text = text.replace(old, new)
    path.write_text(text)


if __name__ == '__main__':
    import sys
    factory_reader(Path(sys.argv[1]))
