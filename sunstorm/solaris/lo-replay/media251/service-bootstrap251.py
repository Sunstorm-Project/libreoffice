# SPDX-License-Identifier: MPL-2.0
"""Compile the canonical XML grammar using the installed service and constructor dictionaries."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
shared = 'com.sun.star.loader.SharedLibrary'
namespace = 'http://openoffice.org/2010/uno-components'


def encode(program, keys, locations):
    def tag(node, empty=False):
        if not node.tag.startswith('{'+namespace+'}') or node.text or node.tail:
            raise ValueError('review registry namespace or whitespace')
        if not all(re.fullmatch(r'[a-zA-Z0-9_.$:/+ ()-]+',v) for v in node.attrib.values()):
            raise ValueError('review installed XML escaping')
        return '<'+node.tag.split('}')[1]+''.join(f' {k}="{v}"' for k,v in node.items())+('/>' if empty else '>')

    rows, groups, records = [],0,0
    limits, special = [],[]
    for part in ('services.rdb','services/services.rdb'):
        path = program/part
        root = ET.parse(path).getroot()
        if root.tag!='{'+namespace+'}components' or root.attrib:
            raise ValueError('review service registry root')
        body = ['<?xml version="1.0"?>\n<components xmlns="'+namespace+'">']
        for component in root:
            header = tag(component)
            body.append(header)
            attrs = component.attrib
            if not len(component) or not component.tag.endswith('}component'):
                raise ValueError('review installed component')
            if (list(attrs)!=['loader','environment','uri'] or attrs['loader']!=shared
                    or attrs['environment']!='gcc3' or not locations[groups]):
                if not ((attrs.get('prefix') in ('svt','i18npool') and attrs['loader']==shared
                         and attrs['environment']=='gcc3' and locations[groups] and len(attrs)==4)
                        or (attrs['loader']=='com.sun.star.loader.Python' and len(attrs)==2
                            and attrs['uri'].startswith('vnd.openoffice.pymodule:'))):
                    raise ValueError(('review special origin',attrs))
                special.append((groups,header,attrs))
            for impl in component:
                a = impl.attrib
                if (list(a) not in (['name'],['name','constructor'],['name','constructor','single-instance'],
                                    ['name','single-instance','constructor'])
                        or a.get('single-instance','true')!='true' or not impl.tag.endswith('}implementation')
                        or ('constructor' in a and 'environment' not in attrs)):
                    raise ValueError(('review installed implementation',a))
                key = keys[len(rows)]
                rows.append(key | (0x2000 if 'single-instance' in a else 0)
                            | (0x4000 if list(a)[-1]=='constructor' and len(a)==3 else 0)
                            | (0x8000 if impl is component[-1] else 0))
                body.append(tag(impl,not len(impl)))
                for child in impl:
                    if len(child) or list(child.attrib)!=['name'] or not child.tag.endswith(('}service','}singleton')):
                        raise ValueError('review installed alias')
                    body.append(tag(child,True))
                records += len(impl)+1
                if len(impl):
                    body.append('</implementation>')
            groups += 1
            body.append('</component>')
        body.append('</components>\n')
        raw = ''.join(body).encode('ascii')
        if raw!=path.read_bytes() or records>=4095:
            raise ValueError(('review canonical registry',part))
        limits.append((len(raw),len(rows),records,groups))
    if len(rows)!=len(keys) or groups!=len(locations):
        raise ValueError('inconsistent registry inventory')
    return rows,limits,special


def generate(program,keys,locations):
    rows,limits,special = encode(program,keys,locations)
    text = (here/'service-bootstrap251.inc').read_text()
    def cases(origin):
        for i,header,a in special:
            if origin:
                args = ', '.join('u"'+a.get(k,'')+'"_ustr' for k in ('loader','uri','environment','prefix'))
                yield f'case {i}: return new Implementation::Registration({args}, {{}}, file);'
            else:
                yield f'case {i}: return R"({header})";'
    for key,value in {
        'ROWS':',\n        '.join(','.join(map(str,rows[i:i+16])) for i in range(0,len(rows),16)),
        'HEADERS':'\n            '.join(cases(False)), 'ORIGINS':'\n            '.join(cases(True)),
        'LIMITS':', '.join('{'+','.join(map(str,row))+'}' for row in limits)
    }.items():
        text=text.replace('@'+key+'@',value)
    return text


def apply(text,program,keys,locations):
    start = '    int ucNsId = reader_.registerNamespaceIri('
    marker = '    void publish251(Kind kind, Index length) {'
    if text.count(marker)!=1 or text.count(start)!=1:
        raise ValueError('review service catalog publication')
    text = text.replace(start, """    // Inspect only the initial view of this reader's mapping. A
    // different XML serialization continues from the untouched cursor.
    if (!alienContext_.is() && data_->catalog251 && data_->catalog251->installedFile251(reader_))
        return;
"""+start)
    return text.replace(marker, generate(program,keys,locations)+'\n'+marker).replace(
        '// XML still passes the normal registry parser. Own the decoded names in a',
        '// Validate installed XML in place. Keep its registration order in a')
