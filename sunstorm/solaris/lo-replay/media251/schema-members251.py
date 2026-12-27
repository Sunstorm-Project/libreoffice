# SPDX-License-Identifier: MPL-2.0
"""Reuse the scalar decoder for adjacent one-property schema groups."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent


def apply(root):
    edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']
    signature = 'scalars251(xmlreader::XmlReader& reader)'
    extended = 'scalars251(xmlreader::XmlReader& reader, bool grouped)'
    edit(root, 'xcsparser.hxx', (signature, extended))
    # Keep exactly the ordinary scalar name validation and name pool.
    source = (here/'schema-scalars251.inc').read_text()
    scan = source[source.index('        auto start = p;'):source.index('        css::uno::Any value;')]
    read = scan.replace('auto name = valueParser_', 'return valueParser_')
    edit(root, 'xcsparser.cxx',
         (signature, extended),
         ('''        if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-scalars251") {
            scalars251(reader);''', '''        if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE
            && (attrLn == "sst-scalars251" || attrLn == "sst-members251")) {
            scalars251(reader, attrLn == "sst-members251");'''),
         ('text.length > 64 * 142', 'text.length > 64 * (grouped ? 271 : 142)'),
         (scan, '        auto name = readName();\n'),
         ('    auto& members = elements_.top().node->getMembers();\n    unsigned count = 0;',
          '''    auto& members = elements_.top().node->getMembers();
    auto readName = [&]() {
''' + read + '''    };
    unsigned count = 0;'''),
         ('        // Lower case means nillable.', '''        OUString groupName;
        if (grouped) {
            groupName = readName();
            if (p == end || *p++ != '/' || p == end) invalid();
        }
        // Lower case means nillable.'''),
         ('        if (!members.insert(NodeMap::value_type(name, node)).second) invalid();',
          '''        if (grouped) {
            // Plain child groups have no template name and are not extensible.
            // Only the immutable scalar is shared. Each group owns its map.
            rtl::Reference<Node> child(new GroupNode(valueParser_.getLayer(), false, u""_ustr));
            if (!child->getMembers().insert(NodeMap::value_type(name, node)).second)
                invalid();
            node = std::move(child);
            name = std::move(groupName);
        }
        if (!members.insert(NodeMap::value_type(name, node)).second) invalid();'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
