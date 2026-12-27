# SPDX-License-Identifier: MPL-2.0
"""Pack adjacent scalar declarations inside private, deferred schema groups."""
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
# Accept only exact generated records. Leave localized fields, list syntax,
# descriptions, nonempty strings and all profile/extension data to XcsParser.
prop = re.compile(
    rb'<prop oor:name="([A-Za-z0-9_.-]{1,128})" oor:type="xs:(boolean|short|int|string)"'
    rb'( oor:nillable="false")?>(<value/>|<value>(true|false|-?[0-9]{1,10})</value>)?</prop>')
marker = b'sst-scalars251'
members_marker = b'sst-members251'
child = re.compile(rb'<group oor:name="([A-Za-z0-9_.-]{1,128})">')


def encode(match):
    name, kind, required, body, val = match.groups()
    code = {b'boolean': b'b', b'int': b'i', b'short': b'h', b'string': b's'}[kind]
    if required:
        code = code.upper()
    if body is None:
        return code + name
    if kind == b'boolean' and val in (b'true', b'false'):
        value = b'1' if val == b'true' else b'0'
    elif kind == b'string' and body == b'<value/>':
        value = b''
    elif kind in (b'int', b'short') and val and re.fullmatch(rb'0|-?[1-9][0-9]*', val):
        top = 32768 if kind == b'short' else 2147483648
        if not -top <= int(val) < top:
            return None
        value = val
    else:
        return None
    return code + name + b'=' + value


def runs(raw, group, positions, grouped=False):
    # Never join across whitespace or a different declaration shape.
    attribute = members_marker if grouped else marker
    first = end = 0
    tokens = []
    for node in [*group, None]:
        offset = positions.get(node, -1)
        prefix = child.match(raw, offset) if grouped and offset >= 0 else None
        if grouped:
            offset_prop = prefix.end() if prefix else -1
        else:
            offset_prop = offset
        match = prop.match(raw, offset_prop) if offset_prop >= 0 else None
        if grouped and match and not raw.startswith(b'</group>', match.end()):
            match = None
        value = encode(match) if match else None
        if tokens and (value is None or offset != end or len(tokens) == 64):
            yield first, end, b'<prop ' + attribute + b'="' + b' '.join(tokens) + b'"/>'
            tokens.clear()
        if value:
            if not tokens:
                first = offset
            end = match.end()
            if grouped:
                end += len(b'</group>')
                value = prefix[1] + b'/' + value
            tokens.append(value)


def apply(root):
    edit = runpy.run_path(str(here/'schema-parser251.py'))['edit']
    edit(root, 'xmlreader/xmlreader.hxx',
         ('    SAL_DLLPRIVATE Span schema251(', '''    SAL_DLLPRIVATE bool scalarRun251() const {
        return !fileHandle_ && state_ == State::EmptyElementTag && attributes_.size() == 1;
    }
    SAL_DLLPRIVATE Span schema251('''))
    edit(root, 'xcsparser.hxx',
         ('    void handleProp(xmlreader::XmlReader & reader);',
          '''    void handleProp(xmlreader::XmlReader & reader);
    void scalars251(xmlreader::XmlReader& reader);'''))
    # Only publish the parser's frozen defaults after a successful replay.
    # A second group may reuse a value at the same layer. Edits still detach.
    edit(root, 'data.hxx', ('    RecordText251 recordText251;', '''    RecordText251 recordText251;
    rtl::Reference<Node> schemaDefaults251[2 * (TYPE_STRING_LIST + 1 + 6)];'''))
    edit(root, 'xcsparser.cxx', ('    auto& slot = defaults251_[2 * key + prop.isNillable()];',
          '''    auto index = 2 * key + prop.isNillable();
    auto const& shared = data_.schemaDefaults251[index];
    if (shared.is() && shared->getLayer() == ref->getLayer()) {
        ref = shared;
        return;
    }
    auto& slot = defaults251_[index];'''),
         ('    publish251(group->getMembers());', '''    auto& shared = parser->data_.schemaDefaults251;
    static_assert(sizeof(shared) == sizeof(parser->defaults251_));
    for (unsigned i = 0; i < std::size(shared); ++i)
        if (!shared[i].is() && parser->defaults251_[i].is())
            shared[i] = parser->defaults251_[i];
    publish251(group->getMembers());'''))
    start = 'void XcsParser::handleProp(xmlreader::XmlReader & reader) {'
    guard = '''        if (attrNsId == ParseManager::NAMESPACE_OOR && attrLn == "name") {'''
    text = (root/'xcsparser.cxx').read_text()
    section = text[text.index(start):text.index('void XcsParser::handlePropValue(')]
    if section.count(guard) != 1:
        raise ValueError('review schema attribute handling')
    edit(root, 'xcsparser.cxx',
         (section, (here/'schema-scalars251.inc').read_text() + '\n' +
          section.replace(guard, '''        if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-scalars251") {
            scalars251(reader);
            return;
        }
''' + guard)))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
