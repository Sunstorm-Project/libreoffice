# SPDX-License-Identifier: MPL-2.0
"""Classify mapped registry records once and narrow bounded tag comparisons."""
from pathlib import Path
import re
import sys


def change(text, old, new, n=1):
    if text.count(old) != n:
        raise ValueError(('review mapped registry parser', old))
    return text.replace(old, new)


def reader(h):
    start = h.index('            if (tag.starts_with("<group "))')
    end = h.index('        }\n        if (depth)', start)
    old = h[start:end]
    # Keep the exact whitelist, including the distinction between open
    # and close tags and the slash in empty value and item elements.
    new = '''            if (tag.size() < 4) return {};
            switch (tag[1]) {
            case 'g':
                if (!tag.starts_with("<group ")) return {};
                ++depth;
                break;
            case 'p':
                if (!tag.starts_with("<prop ")) return {};
                break;
            case 'v':
                if (!tag.starts_with("<value>") && !tag.starts_with("<value/>")) return {};
                break;
            case 'i':
                if (!tag.starts_with("<it>") && !tag.starts_with("<it/>")) return {};
                break;
            case '/':
                if (tag[2] == 'g') {
                    if (!depth || !tag.starts_with("</group>")) return {};
                    --depth;
                } else if (!(tag.starts_with("</prop>") || tag.starts_with("</value>")
                             || tag.starts_with("</it>"))) return {};
                break;
            default:
                return {};
            }
'''
    if sorted(re.findall('starts_with[(](".*?")[)]', old)) != sorted(re.findall('starts_with[(](".*?")[)]', new)):
        raise ValueError('review schema tag set')
    h = change(h, old, new)
    h = change(h, 'Span record251(sal_Int32 size, bool nested = false)',
               'Span record251(sal_Int32 size, bool nested = false, bool* label = nullptr)')
    h = change(h, '        if (std::string_view(pos_ + size, 7) != "</node>")\n            return {};',
               r'''        if (std::string_view(pos_ + size, 7) != "</node>")
            return {};
        if (label) *label = *label && body.starts_with("<prop oor:name=\"UIName\"");''')
    return change(h, '''            if (nested && tag.starts_with("<node "))
                ++depth;
            else if (nested && tag.starts_with("</node>")) {
                if (!depth) return {};
                --depth;
            } else if (tag.starts_with("<node") || tag.starts_with("</node")
                       || tag.starts_with("<!") || tag.starts_with("<?"))
                return {};''', '''            if (tag.size() < 2) continue;
            if (tag[1] == 'p' && i && label && tag.starts_with("<prop")) *label = false;
            if (tag[1] == '!' || tag[1] == '?') return {};
            if (tag[1] == 'n' && tag.starts_with("<node")) {
                if (!nested || tag.size() < 6 || tag[5] != ' ') return {};
                ++depth;
            } else if (tag[1] == '/' && tag.starts_with("</node")) {
                if (!nested || !depth || tag.size() < 7 || tag[6] != '>') return {};
                --depth;
            }''')


def parser(x):
    # The record admission scan already visits every tag boundary.
    start = x.index('    // Only a verified, single UIName update')
    end = x.index('    group.state251_.fields = indexed;', start)
    x = change(x, x[start:end], '')
    x = change(x, '    auto span = reader.record251(size);',
               '''    indexed = indexed && fields;
    auto span = reader.record251(size, false, &indexed);''')
    # Move the marker checks alongside source validation so both use
    # the same resolved name, even for an explicit schema reference.
    start = x.index('    if (size251 && (factory251 != ')
    end = x.index('    if (size251 && deferRecord251', start)
    guard = x[start:end]
    x = change(x, guard, '')
    x = change(x, 'deferRecord251(reader, size251, fields251, tmpl,',
               'deferRecord251(reader, size251, fields251, factory251, mode251, tmpl,')
    guard = change(guard, 'if (size251 && (factory251', 'if ((factory251')
    x = change(x, 'sal_Int32 size, bool fields,\n                             rtl::Reference<Node> const& tmpl,',
               'sal_Int32 size, bool fields,\n                             bool factory251, bool mode251, rtl::Reference<Node> const& tmpl,')
    start = x.index('    if (!sourceFile251', x.index('bool XcuParser::deferRecord251'))
    end = x.index('    if (op != OPERATION_MODIFY)', start)
    code = change(guard + x[start:end], 'tmpl->getTemplateName()', 'recordName251', 7)
    for flag, name in [('factory251', 'org.openoffice.Setup:Factory'),
                       ('mode251', 'org.openoffice.Office.UI.ToolbarMode:ModeEntry')]:
        # The preceding guard proved equivalence to the marker bit.
        code = change(code, f'recordName251 != u"{name}"', '!'+flag)
    x = x[:start] + '    const auto recordName251 = tmpl->getTemplateName();\n' + code + x[end:]
    for view, key in [('xml','tag'), ('body','key')]:
        x = change(x, f'while (!{view}.empty() && !{view}.starts_with({key}))',
                   f'while (!{view}.empty() && ({view}.front() != {key}.front() || !{view}.starts_with({key})))')
    return change(x, r'!xml.substr(end).starts_with("\">")', '''(xml[end] != '"' || xml[end+1] != '>')''')


def apply(root):
    source = root/'xcuparser.cxx'
    header = root/'xcuparser.hxx'
    xml = root/'xmlreader/xmlreader.hxx'
    x = parser(source.read_text())
    h = change(header.read_text(), 'bool deferRecord251(xmlreader::XmlReader&, sal_Int32, bool,',
               'bool deferRecord251(xmlreader::XmlReader&, sal_Int32, bool, bool, bool,')
    r = reader(xml.read_text())
    for file, text in ((source,x), (header,h), (xml,r)):
        file.write_text(text)


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
