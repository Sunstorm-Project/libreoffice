# SPDX-License-Identifier: MPL-2.0
"""Generate native drawing-table probes outside timed runs, or verify guest saves."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

base = 'urn:oasis:names:tc:opendocument:xmlns:'
ns = {p:base+uri+':1.0' for p,uri in [('office','office'), ('text','text'),
      ('table','table'), ('draw','drawing'), ('svg','svg-compatible'), ('style','style'),
      ('manifest','manifest')]}
for prefix,uri in ns.items():
    ET.register_namespace(prefix,uri)

types = {'odt':'text', 'ods':'spreadsheet', 'odg':'graphics'}
colors = {'Live251':('#115599','#eeb633'), 'Unused251':('#923641','#47c92f')}


def key(name):
    prefix,local = name.split(':')
    return '{'+ns[prefix]+'}'+local


def add(parent, tag, **fields):
    return ET.SubElement(parent,key(tag),{key(k.replace('__',':').replace('_','-')):v
                                         for k,v in fields.items()})


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def pair(node):
    return tuple(node.get(key('draw:'+k+'-color'),'').lower() for k in ('start','end'))


def verify(content, styles, ext, saved):
    resources = styles.findall('office:styles/draw:gradient',ns)
    by_name = {n.get(key('draw:name')):n for n in resources}
    require(len(by_name)==len(resources) and None not in by_name,'duplicate or nameless gradient')
    # A serializer can rename the live resource. Follow the actual object,
    # style and fill references instead of searching for the input style name.
    shapes = [x for x in content.iter() if x.get(key('draw:name'))=='Sample251']
    require(len(shapes)==1, 'missing or duplicated shape')
    name = shapes[0].get(key('draw:style-name'))
    records = [node for doc in (content,styles) for node in doc.iter(key('style:style'))
               if node.get(key('style:name'))==name and node.get(key('style:family'))=='graphic']
    require(name and len(records)==1,'missing or ambiguous shape style')
    props = records[0].find('style:graphic-properties',ns)
    require(props is not None and props.get(key('draw:fill'))=='gradient','lost gradient fill')
    gradient = by_name.get(props.get(key('draw:fill-gradient-name')))
    require(gradient is not None and pair(gradient)==colors['Live251'] and
            gradient.get(key('draw:style'))=='linear','broken gradient reference or colors')
    unused = [n for n in resources if pair(n)==colors['Unused251']]
    require(len(unused)==int(not saved),'unexpected unused gradient count')
    if ext=='ods':
        cells = [c for c in content.iter(key('table:table-cell'))
                 if c.get(key('office:value-type'))=='float' and
                 float(c.get(key('office:value')))==251.25]
        require(len(cells)==1,'lost fractional cell')


def build(seed,target):
    ext = seed.suffix[1:]
    with ZipFile(seed) as source:
        mime = source.read('mimetype')
        require(mime==('application/vnd.oasis.opendocument.'+types[ext]).encode(),'wrong seed')
        content = ET.fromstring(source.read('content.xml'))
        manifest = ET.fromstring(source.read('META-INF/manifest.xml'))
        require(set(source.namelist())=={'mimetype','content.xml','META-INF/manifest.xml'},
                'expected minimal native document')
    styles = ET.Element(key('office:document-styles'),{key('office:version'):'1.2'})
    shared = add(styles,'office:styles')
    for name,(a,b) in colors.items():
        add(shared,'draw:gradient',draw__name=name,draw__style='linear',draw__start_color=a,
            draw__end_color=b,draw__start_intensity='100%',draw__end_intensity='100%',
            draw__angle='0',draw__border='0%')
    auto = ET.Element(key('office:automatic-styles'))
    content.insert(0,auto)
    style = add(auto,'style:style',style__family='graphic',style__name='Probe251')
    add(style,'style:graphic-properties',draw__fill='gradient',draw__fill_gradient_name='Live251',
        draw__stroke='none')
    if ext=='odt':
        parent = content.find('office:body/office:text/text:p',ns)
        parent.text = 'Writer sample'
    elif ext=='ods':
        sheet = content.find('office:body/office:spreadsheet/table:table',ns)
        parent = ET.Element(key('table:shapes'))
        sheet.insert(0,parent)
        cell = sheet.find('table:table-row/table:table-cell',ns)
        cell.set(key('office:value-type'),'float')
        cell.set(key('office:value'),'251.25')
        add(cell,'text:p').text='251.25'
    else:
        parent = content.find('office:body/office:drawing/draw:page',ns)
    shape = add(parent,'draw:rect',draw__name='Sample251',draw__style_name='Probe251',
                svg__width='4cm',svg__height='2cm',svg__x='3cm',svg__y='3cm')
    if ext=='odt':
        shape.set(key('text:anchor-type'),'paragraph')
    add(manifest,'manifest:file-entry',manifest__full_path='styles.xml',manifest__media_type='text/xml')
    verify(content,styles,ext,False)
    with ZipFile(target,'x') as out:
        out.writestr(ZipInfo('mimetype'),mime)
        for path,root in [('META-INF/manifest.xml',manifest),('styles.xml',styles),('content.xml',content)]:
            out.writestr(ZipInfo(path),ET.tostring(root,encoding='utf-8',xml_declaration=True),ZIP_DEFLATED)


def check(path, saved):
    ext=path.suffix[1:]
    with ZipFile(path) as doc:
        require(doc.testzip() is None and len(set(doc.namelist()))==len(doc.namelist()),'invalid ZIP')
        require(doc.read('mimetype')==('application/vnd.oasis.opendocument.'+types[ext]).encode(),
                'wrong document type')
        verify(ET.fromstring(doc.read('content.xml')),ET.fromstring(doc.read('styles.xml')),ext,saved)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--seeds',type=Path)
    args=parser.parse_args()
    if args.seeds:
        args.directory.mkdir()
    for ext in types:
        target=args.directory/('drawing251.'+ext)
        if args.seeds:
            build(args.seeds/('blank.'+ext),target)
        check(target,args.seeds is None)
        print('verified', 'input' if args.seeds else 'saved document', target)
