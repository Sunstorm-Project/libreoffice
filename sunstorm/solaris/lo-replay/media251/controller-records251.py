# SPDX-License-Identifier: MPL-2.0
"""Store installed UI controller rows as four ordered strings on demand."""
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

prefix = 'org.openoffice.Office.UI.Controller.Registered.'
# StatusBar has one row. Its backing reader costs more than three values.
sizes = {'PopupMenu':49, 'ToolBar':122}
fields = ('Command','Module','Controller','Value')
oor = '{http://openoffice.org/2001/registry}'


def pack(raw, kind):
    tree = ET.fromstring(raw)
    key = oor+'name'
    if (tree.tag!=oor+'component-data' or tree.get(key)!='Controller'
            or tree.get(oor+'package')!='org.openoffice.Office.UI'
            or len(tree)!=1 or tree[0].get(key)!='Registered'
            or len(tree[0])!=1 or tree[0][0].get(key)!=kind):
        raise ValueError('unexpected controller directory')
    rows = tree[0][0]
    if len(rows)!=sizes[kind] or len({r.get(key) for r in rows})!=len(rows):
        raise ValueError('review controller inventory')
    result = raw
    for row in rows:
        name = row.get(key)
        if (not name or row.tag!='node' or row.attrib!={key:name,oor+'op':'replace'}
                or len(row) not in (3,4) or tuple(p.get(key) for p in row)!=fields[:len(row)]):
            raise ValueError(('unexpected controller row',name))
        tag = b'<node oor:name="'+name.encode()+b'" oor:op="replace"'
        original = bytearray()
        body = bytearray(b'|sst251|')
        for i,prop in enumerate(row):
            value = (prop[0].text or '').encode()
            if (not value and i!=1) or re.search(rb'[^ -~]|[|<&>]',value) or value.strip()!=value:
                raise ValueError(('unsupported controller value',name))
            original.extend(b'<prop oor:name="'+fields[i].encode()+b'">')
            original.extend(b'<value>'+value+b'</value>' if value else b'<value/>')
            original.extend(b'</prop>')
            body.append(ord('U')+i)
            body.extend(value+b'|')
        plain = tag+b'>'+original+b'</node>'
        if result.count(plain)!=1 or len(original)+7>1024 or len(body)>768:
            raise ValueError(('review controller markup',name))
        result = result.replace(plain,tag+b' sst-controller251="%d">'%len(body)+body+b'</node>')
    return result


def stage(root):
    for kind in sizes:
        path = root/(prefix+kind+'.set251')
        yield path,pack(path.read_bytes(),kind)


def verify_packed(root):
    for kind,count in sizes.items():
        path = root/(prefix+kind+'.set251')
        data = ET.parse(path).getroot()
        rows = data.findall("node/node/node")
        if len(rows)!=count or len({item.get(oor+'name') for item in rows})!=count:
            raise ValueError(('incomplete controller directory',path))
        for item in rows:
            body = (item.text or '').encode()
            if (len(item) or item.get(oor+'op')!='replace'
                    or item.get('sst-controller251')!=str(len(body))
                    or not re.fullmatch(rb'[|]sst251[|]U[^|]+[|]V[^|]*[|]W[^|]+[|](X[^|]+[|])?',body)
                    or re.search(rb'[^ -~]|[<&>]',body) or len(body)>768):
                raise ValueError(('bad controller record',path,item.get(oor+'name')))


def apply(root):
    def edit(file, *pairs):
        path = root/file
        s = path.read_text()
        for a,b in pairs:
            if s.count(a)!=1:
                raise ValueError(('review controller reader',file,a))
            s = s.replace(a,b)
        path.write_text(s)

    files = ' ||\n        '.join('request->url.endsWith("/'+prefix+k+'.set251")' for k in sizes)
    parse = 'parseXcuFile(request->url,request->layer,*request->data,nullptr,nullptr,nullptr);'
    edit('components.cxx',
         ('    auto request=std::move(keys251_);', '    auto request=std::move(keys251_);\n    const bool controllers = '+files+';'),
         (parse,'''if (controllers) {
            rtl::Reference<XcuParser> parser(new XcuParser(
                request->layer,*request->data,nullptr,nullptr,nullptr));
            rtl::Reference<ParseManager> manager(new ParseManager(request->url,parser));
            parser->sourceFile251 = manager->source251();
            parser->controllers251 = true;
            if (!manager->parse(nullptr))
                throw css::uno::RuntimeException("incomplete controller set " + request->url);
        } else {
            '''+parse+'''
        }'''),
         ('if (request->url.endsWith(".panels251"))', 'if (controllers || request->url.endsWith(".panels251"))'))
    edit('xcuparser.hxx',
         ('    RecordSource251* sourceFile251', '    bool controllers251 = false;\n    RecordSource251* sourceFile251'))
    edit('groupnode.hxx',
         ('    void loadFont251();','''    void loadFont251();
    bool controllerValue251(OUString const& key, css::uno::Any& value) {
        return pending251() && readController251(key,value);
    }
    bool readController251(OUString const& key, css::uno::Any& value);'''))
    edit('access.cxx', ('        auto node = parent->valueMember251(name);','''        if (parent->kind()==Node::KIND_GROUP && (!modifiedChildren_ || modifiedChildren_->empty())
            && static_cast<GroupNode*>(parent.get())->controllerValue251(name,value))
            return true;
        auto node = parent->valueMember251(name);'''))
    helper = Path(__file__).with_name('controller-records251.inc').read_text()
    marker = 'static xmlreader::Span unpackFields251('
    edit('xcuparser.cxx',
         (marker, helper+'\n'+marker),
         ('char (&buffer)[1024+13])','char (&buffer)[1024+13], bool controller)'),
         ("if (code<'A' || code>'T') badFields251();",
          "if (controller ? (code<'U' || code>'X') : (code<'A' || code>'T')) badFields251();"),
         ("""        case 'T': put("UserData"); break;""",
          """        case 'T': put("UserData"); break;
        case 'U': put("Command"); break;
        case 'V': put("Module"); break;
        case 'W': put("Controller"); break;
        case 'X': put("Value"); break;"""),
         ('unpackFields251(part->span,buffer251)', 'unpackFields251(part->span,buffer251,templateName_==controllerType251)'),
         ('|| attrLn == "sst-mode251")) {','''|| attrLn == "sst-mode251" || attrLn == "sst-controller251")) {
            if ((attrLn == "sst-controller251") != controllers251)
                badFields251();'''),
         ('if ((factory251 != (recordName251', '''if ((controllers251 != (recordName251 == controllerType251)
                    || (controllers251 && op != OPERATION_REPLACE)
                    || factory251 != (recordName251'''),
         ('            && !mode251))','            && !mode251 && !controllers251))'),
         ('        // Snapshot the schema at its original layer, once per parser.',
          '''        if (controllers251) validateController251(span);
        // Snapshot the schema at its original layer, once per parser.'''))


if __name__=='__main__':
    apply(Path(sys.argv[1]))
