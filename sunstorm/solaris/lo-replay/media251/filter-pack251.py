# SPDX-License-Identifier: MPL-2.0
"""Generate the package's compact TypeDetection value rows and their SPARC reader."""
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
# Uppercase codes carry a value (possibly empty). Lowercase codes are
# self-closing properties. The order of the first ten is the UNO projection.
names = ('Type','FilterService','DocumentService','Flags',
         'PreferredFilter','DetectService','URLPattern','Extensions','Preferred','ClipboardFormat',
         'MediaType','UIName','UIComponent','UserData','FileFormatVersion','ExportExtension',
         'TemplateName','Extensions','UIName','UserData')
attrs = (b'',)*17 + (b' oor:separator=";"', b' xml:lang="en-US"', b' oor:separator=","')
entries = [(n.encode(),a) for n,a in zip(names,attrs,strict=True)]
magic = b'|sst251|'


def compact(body, count, prop):
    packed = bytearray(magic)
    positions = {}
    end = 0
    for hit in prop.finditer(body):
        if hit.start()!=end:
            raise ValueError('unrecognized property markup')
        end = hit.end()
        key,attr,value = hit.groups()
        code = entries.index((key,attr or b''))
        if key in positions:
            raise ValueError('duplicate property')
        packed.append((97 if value is None else 65)+code)
        if value is None:
            positions[key] = b'0,0'
        else:
            if b'|' in value:
                raise ValueError('reserved packed delimiter')
            positions[key] = b'%d%s%d' % (len(packed), b';' if code==17 else b',', len(value))
            packed.extend(value)
        packed.append(124)
    if end!=len(body) or len(body)>1024 or count not in (4,6):
        raise ValueError('unsupported record size or shape')
    start = 0 if count==4 else 4
    return bytes(packed),b''.join(b':'+positions.get(k,b'0,0') for k,_ in entries[start:start+count])


def expand(body):
    if not body.startswith(magic) or not body.endswith(b'|'):
        raise ValueError('invalid packed header')
    xml = bytearray()
    for value in body[len(magic):-1].split(b'|'):
        if not value or not 65 <= (value[0] & ~32) < 65+len(entries):
            raise ValueError('invalid property code')
        key,attr = entries[(value[0]&~32)-65]
        xml.extend(b'<prop oor:name="'+key+b'"')
        if value[0]>=97:
            if len(value)>1 or attr:
                raise ValueError('invalid empty property')
            xml.extend(b'/>')
        else:
            xml.extend(b'><value'+attr+b'>'+value[1:]+b'</value></prop>')
    return bytes(xml)


def convert(raw, api, backwards=False):
    last = 0
    result = bytearray()
    for hit in api['field'].finditer(raw):
        if not hit[2]:  # Localized updates can also apply to live, modified nodes.
            continue
        end = hit.end()+int(hit[1])
        body = raw[hit.end():end]
        if raw[end:end+7]!=b'</node>':
            raise ValueError('invalid packed length')
        result.extend(raw[last:hit.start()])
        if backwards:
            original = expand(body)
            payload,index = compact(original,hit[2].count(b':'),api['prop'])
            if (payload,index)!=(body,hit[2]):
                raise ValueError('packed property mismatch')
            # Recompute the original offsets from the restored property spans.
            values = {p[1]:b'0,0' if p[3] is None else
                      b'%d%s%d' % (p.start(3),b';' if p[2] else b',',len(p[3]))
                      for p in api['prop'].finditer(original)}
            keys = api['keys']['Filter' if hit[2].count(b':')==4 else 'Types']
            index = b''.join(b':'+values.get(k.encode(),b'0,0') for k in keys)
            payload = original
        else:
            payload,index = compact(body,hit[2].count(b':'),api['prop'])
        result.extend(b' sst-fields251="%d'%len(payload)+index+b'">'+payload)
        last = end
    result.extend(raw[last:])
    return bytes(result)


def apply(root):
    p = root/'xcuparser.cxx'
    s = p.read_text()
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1:
            raise ValueError(('review packed field reader',a))
        s = s.replace(a,b)
    cases = []
    for i,(name,attr) in enumerate(entries):
        cases.append(f"""        case '{chr(i+65)}': put("{name.decode()}"); break;""")
    marker = 'static css::uno::Sequence<css::uno::Any> standardFields251('
    helper = (here/'filter-pack251.inc').read_text().replace('// PROPERTY_NAMES', '\n'.join(cases))
    edit(marker,helper+'\n'+marker)
    edit('''            std::string_view prefix = separator == ';' ?''','''            if (xml.starts_with(packedHeader251)) {
                char code = separator == ';' ? 'R' : 'A' + (keys.getLength()==4 ? 0 : 4) + i;
                if (start < packedHeader251.size()+1 || start + size >= length ||
                    xml[start-2] != '|' || xml[start-1] != code || xml[start+size] != '|')
                    badFields251();
                for (char c : xml.substr(start,size))
                    if (c=='|' || c=='<' || c=='&' || c=='\\r' || c=='\\n' || c=='\\t') badFields251();
            } else {
            std::string_view prefix = separator == ';' ?''')
    edit('        }\n        // Validate all six boundaries', '            }\n        }\n        // Validate all six boundaries')
    start = s.index('    constexpr std::string_view key = R"(<prop oor:name="MediaType")";')
    end = s.index('    auto layer =',start)
    edit(s[start:end],'''    bool packed = packedBody251(body);
    if (packed) {
        while (!body.empty() && !body.starts_with("|K")) body.remove_prefix(1);
        if (!body.empty()) body.remove_prefix(2);
    } else {
''' + ''.join('    '+line for line in s[start:end].splitlines(keepends=True))+'    }\n')
    edit('if (body.empty() || body.starts_with("/>")','if (body.empty() || (!packed && body.starts_with("/>"))')
    edit('''        if (!body.starts_with(prefix)) badFields251();
        body.remove_prefix(prefix.size());''','''        if (!packed) {
            if (!body.starts_with(prefix)) badFields251();
            body.remove_prefix(prefix.size());
        }''')
    edit("while (size < body.size() && body[size] != '<')", "while (size < body.size() && body[size] != (packed ? '|' : '<'))")
    edit('if (size > 65535 || !body.substr(size).starts_with("</value></prop>"))',
         'if (size > 65535 || !body.substr(size).starts_with(packed ? "|" : "</value></prop>"))')
    edit('''            rtl::Reference<ParseManager> manager(
                new ParseManager(*part->context->source, part->span, parser));''','''            // The borrowed reader must die before its local backing storage.
            char buffer251[1024+13];
            auto span = unpackFields251(part->span,buffer251);
            rtl::Reference<ParseManager> manager(
                new ParseManager(*part->context->source, span, parser));''')
    p.write_text(s)


if __name__=='__main__':
    apply(Path(sys.argv[1]))
