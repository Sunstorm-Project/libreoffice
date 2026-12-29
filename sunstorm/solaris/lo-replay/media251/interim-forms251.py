# SPDX-License-Identifier: MPL-2.0
"""Lower the fixed, untranslated editor strips to native Weld parts."""
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET

# Review changes to these inputs against FormModel251::parse before extending
# the projection. Other resources still use the localized Motif XML reader.
resources = {
    'svt/ui/scrollbars.ui': '824312c6f1ee585c1b588d01343180576ae917ede0bb51c5d91c1e6c35675231',
    'svt/ui/tabbuttons.ui': '913ef1ce910ac6b3219344b64a68c6d8111bdd713fd8f71631115a5ab2f9ebe8',
    'svt/ui/tabbuttonsmirrored.ui': '069f19245e5598924ad7eaec9f0d46ca7c03492fb48a9a18d11b5bebeccb4d94',
    'modules/scalc/ui/posbox.ui': '1c9083abb65809e71d048c5805c6866d1fbb1abeadc035e953ebe649ac44d89b',
    'modules/scalc/ui/inputbar.ui': 'a2e87921de415b9ba0a4ee6ce4968a61ac8532706282c7c4c4471511bb78cb35',
}


def source(root, name):
    folder = 'svtools/uiconfig/ui' if name.startswith('svt/') else 'sc/uiconfig/scalc/ui'
    return root/folder/name.split('/')[-1]


def properties(node):
    return {p.attrib['name'].replace('_', '-'):p.text for p in node.findall('property')}


def generate(root):
    out = ['static bool interimParts251(FormModel251& m, const OUString& root) {']
    # Share literal XML pieces across forms. No hash collision or full
    # expanded copy is needed when checking a runtime resource.
    dictionary = {}
    icons = ['go-first','media-skip-backward','media-skip-forward','go-last',
             'document-new','pan-down-symbolic','pan-up-symbolic']
    for name, digest in resources.items():
        raw = source(root,name).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(('review interim Motif resource', name))
        tree = ET.fromstring(raw)
        if tree.findall('.//*[@translatable="yes"]'):
            raise ValueError(name)
        aux = {o.attrib['id']:properties(o) for o in tree.findall('object')
               if o.attrib['class'] in ('GtkAdjustment','GtkImage')}
        top, = [o for o in tree.findall('object') if o.attrib['id'] not in aux]
        out.append(f'    if (m.file == u"{name}") {{')
        chunks = re.findall(rb' +|<property name="|</property>\n|">|[^ <\n][^<>"]*|<[^>]+>|\n',raw)
        if b''.join(chunks)!=raw or b'\0' in raw:
            raise ValueError(('unsupported XML encoding',name))
        ids = [dictionary.setdefault(chunk,len(dictionary)) for chunk in chunks]
        out.append('        static constexpr unsigned char pieces[] = {' + ','.join(map(str,ids)) + '};')
        out.append(f'        if (!sameInterim251(root, m.file, {len(raw)}, pieces, sizeof(pieces), '
                   'interimOffsets251, interimBytes251)) return false;')
        out.append('        m.embedded = m.interimHost = true;')
        out.append('        m.window.modal = m.window.resizable = 1;')
        out.append(f'        m.dialogId = u"{top.attrib["id"]}"_ustr;')
        for edge in ('start','end'):
            if 'margin-'+edge in properties(top):
                out.append(f'        m.strip{edge.title()} = {int(properties(top)["margin-"+edge])};')
        count = 0

        def emit(node, parent=-1, left=0):
            nonlocal count
            kind = node.attrib['class']
            if kind == 'GtkEntry':
                # The internal entry is the editable portion of the combo.
                return
            identifier = node.get('id','')
            props = properties(node)
            index = count
            count += 1
            focus = int(props['can-focus']=='True')
            visible = int(props.get('visible')=='True')
            vertical = int(props.get('orientation')=='vertical')
            out.append('        {')
            if parent < 0:
                out.append('            auto& p = m.parts.emplace_back();')
                out.append(f'            p.id = m.dialogId; p.type = u"{kind}"_ustr;')
            else:
                out.append(f'            auto& p = interimChild251(m, {parent}, u"{kind}"_ustr, '
                           f'u"{identifier}"_ustr, {focus}, {visible}, {left});')
                if kind == 'GtkScrollbar':
                    adj = aux[props['adjustment']]
                    if adj != {'upper':'100','step-increment':'1','page-increment':'10'}:
                        raise ValueError(adj)
                    out.append('            if (!m.rangeHook251()) fail251(m.file,p.id,"rangeHook251");')
                    out.append(f'            p.kind = SCROLL251; p.rangeState251().vertical = {vertical};')
                elif kind == 'GtkButton':
                    icon = icons.index(aux[props['image']]['icon-name'])+1
                    out.append(f'            p.kind = PUSH251; p.stripIcon = {icon};')
                elif kind == 'GtkComboBoxText':
                    out.append('            interimCombo251(p);')
                elif kind in ('GtkBox','GtkViewport'):
                    out.append(f'            p.layout.vertical = {vertical};')
                elif kind == 'GtkScrolledWindow':
                    out.append('            p.kind = VIEW251; p.layout.width = p.layout.height = 0; m.stripView = &p;')
                elif kind == 'GtkDrawingArea':
                    out.append('            p.kind = CANVAS251; p.layout.width = p.layout.height = 0;')
                    out.append('            p.surface = std::make_unique<Surface251>(); m.stripCanvas = &p;')
                else:
                    raise ValueError(kind)
            out.append('        }')
            for child in node.findall('child'):
                obj, = child.findall('object')
                packing = child.find('packing')
                cell = int(properties(packing).get('left-attach',0)) if packing is not None else 0
                emit(obj,index,cell)
        emit(top)
        out.append('        m.indexParsed251(); return true;')
        out.append('    }')
    out.extend(['    return false;', '}'])
    offsets = []
    data = []
    length = 0
    for chunk in dictionary:
        offsets.append(length)
        data.append(json.dumps(chunk.decode('ascii'))[:-1]+r'\000"')
        length += len(chunk)+1
    if length>65535 or len(offsets)>256:
        raise ValueError('interim resource dictionary overflow')
    return ('static constexpr char interimBytes251[] =\n' + '\n'.join(data) + ';\n'
            'static constexpr unsigned short interimOffsets251[] = {' +
            ','.join(map(str,offsets)) + '};\n' + '\n'.join(out))
