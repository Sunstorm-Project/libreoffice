# SPDX-License-Identifier: MPL-2.0
"""Mark independent default branches without rewriting any XML content."""
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from xml.parsers import expat

oor = '{http://openoffice.org/2001/registry}'
name = oor+'name'
office = 'org.openoffice.Office.'
# Only single-layer branches of private, separately mapped component
# files. No shared components, user files, extension XML or providers.
defaults = {
    'Writer': {'Wizards':158, 'MailMergeWizard':10, 'Insert':33},
    'Calc': {'UnitConversion':63},
    'Impress': {'MultiPaneGUI':11},
    'DataAccess': {'DriverSettings':33, 'Bibliography':70, 'ConnectionPool':24},
    'BasicIDE': {'IDEColorSchemes':60},
    'Math': {'FontFormatList':12, 'SymbolList':636},
    'Canvas': {'CanvasServiceList':12},
    'PresenterScreen': {'PresenterScreenSettings':210, 'Presenter':224},
}
marker = b'sst-default251'


def require(ok, key):
    if not ok:
        raise ValueError(('review component defaults', key))


def index(raw, component):
    expected = defaults[component]
    require(marker not in raw, component)
    root = ET.fromstring(raw)
    parser = expat.ParserCreate()
    starts, stack, ends = [], [], {}
    def start(tag, attrs):
        starts.append(parser.CurrentByteIndex)
        stack.append(starts[-1])
    def finish(tag):
        ends[stack.pop()] = parser.CurrentByteIndex
    parser.StartElementHandler = start
    parser.EndElementHandler = finish
    parser.Parse(raw, True)
    positions = dict(zip(root.iter(), starts, strict=True))
    schema, = root.findall(oor+'component-schema')
    require(schema.get(name) == component and schema.get(oor+'package') == office[:-1], component)
    root_tags = {x.get(name):x.tag for x in schema.find('component')}
    edits = {}
    for data in root.findall(oor+'component-data'):
        require(data.get(name) == component and data.get(oor+'package') == office[:-1], component)
        for item in data:
            key = item.get(name)
            if key not in expected:
                continue
            require(root_tags.get(key) in ('group','set') and item.tag == 'node'
                    and item.attrib == {name:key} and key not in edits
                    and len(item.findall('.//prop')) == expected[key], key)
            for node in item.iter():
                require(node.tag in ('node', 'prop', 'value', 'it')
                        and not ({oor+'external', oor+'component', oor+'node-type',
                                  oor+'finalized', oor+'mandatory'} & node.attrib.keys())
                        and node.get(oor+'op') in (None,'replace'), key)
            start = positions[item]
            pos = raw.index(b'>', start)
            end = ends[start]
            size = end-pos-1
            fragment = raw[start:end+7]
            require(0 < size <= 65535 and fragment.startswith(b'<node ')
                    and fragment.endswith(b'</node>') and b'xmlns' not in fragment
                    and not re.search(rb'<node [^>]+/>|<!|<\?', fragment), key)
            edits[key] = pos, b' '+marker+b'="'+str(size).encode()+b'"'
    require(edits.keys() == expected.keys(), component)
    for pos, token in sorted(edits.values(), reverse=True):
        raw = raw[:pos]+token+raw[pos:]
    return raw


def stage(root):
    for component in defaults:
        path = root/(office+component+'.tree251')
        yield path,index(path.read_bytes(),component)
