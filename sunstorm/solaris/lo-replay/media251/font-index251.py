"""Split the installed DefaultFonts set without reserializing font properties."""
import re
from xml.etree import ElementTree as ET

name = 'org.openoffice.VCL.DefaultFonts'
index = name + '.font251'
original = name + '.set251'
oor = '{http://openoffice.org/2001/registry}'


def require(value, reason):
    if not value:
        raise ValueError(reason)


def split(data):
    root = ET.fromstring(data)
    require(root.tag == oor+'component-data' and root.get(oor+'name') == 'VCL'
            and root.get(oor+'package') == 'org.openoffice' and len(root) == 1
            and root[0].get(oor+'name') == 'DefaultFonts', 'wrong font set')
    prefix, mark, body = data.partition(b'<node oor:name="DefaultFonts">')
    suffix = b'</node></oor:component-data>'
    require(mark and body.endswith(suffix), 'unexpected set wrapper')
    prefix += mark
    body = body[:-len(suffix)]
    pattern = rb'(<node oor:name="([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)" oor:op="replace">)(.*?)</node>'
    files = {}
    empty = []
    pos = 0
    for match, node in zip(re.finditer(pattern, body, re.S), root[0], strict=True):
        opening, key, props = match.groups()
        locale = key.decode('ascii')
        filename = index + '.' + locale
        require(match.start() == pos and filename not in files and len(node)
                and node.get(oor+'name') == locale and all(p.tag == 'prop' for p in node),
                'invalid font group ' + locale)
        pos = match.end()
        empty.append(opening + b'</node>')
        files[filename] = (prefix + opening.replace(b'"replace"', b'"modify"')
                           + props + b'</node>' + suffix)
    require(pos == len(body) and empty, 'unprocessed font data')
    files[index] = prefix + b''.join(empty) + suffix
    verify(data, files)
    return files


def verify(data, files):
    source = ET.fromstring(data)
    skeleton = ET.fromstring(files[index])
    keys = {index}
    for src, placeholder in zip(source[0], skeleton[0], strict=True):
        require(src.attrib == placeholder.attrib and not len(placeholder), 'bad placeholder')
        path = index + '.' + src.attrib[oor+'name']
        keys.add(path)
        tree = ET.fromstring(files[path])
        require(tree.tag == source.tag and tree.attrib == source.attrib and
                len(tree) == 1 and tree[0].tag == source[0].tag and
                tree[0].attrib == source[0].attrib and len(tree[0]) == 1 and
                tree[0][0].get(oor+'op') == 'modify', 'unexpected locale operation')
        node = tree[0][0]
        node.set(oor+'op', 'replace')
        require(ET.tostring(node) == ET.tostring(src), 'changed font data ' + path)
        placeholder.extend(node)
    require(keys == files.keys() and ET.tostring(source) == ET.tostring(skeleton),
            'font set did not round trip')


def stage(registry):
    source = registry/original
    files = split(source.read_bytes())
    for filename, contents in files.items():
        with (registry/filename).open('xb') as out:
            out.write(contents)
    source.unlink()
    return files
