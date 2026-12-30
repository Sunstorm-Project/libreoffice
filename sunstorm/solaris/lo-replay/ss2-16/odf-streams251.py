# SPDX-License-Identifier: MPL-2.0
"""Untimed native ODF side-stream fixtures for Writer, Calc and Draw."""
import argparse
from pathlib import Path
import re
import runpy
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

drawing = runpy.run_path(str(Path(__file__).with_name('odf-drawing251.py')))
add,key,ns,require,types = (drawing[k] for k in ('add','key','ns','require','types'))
for prefix,part in [('config','config'),('fo','xsl-fo-compatible'),('meta','meta')]:
    ns[prefix] = drawing['base']+part+':1.0'
ns['dc'] = 'http://purl.org/dc/elements/1.1/'
for prefix,uri in ns.items():
    ET.register_namespace(prefix,uri)


def root(name):
    return ET.Element(key('office:document-'+name),{key('office:version'):'1.2'})


def generate(seed, target):
    ext = seed.suffix[1:]
    with ZipFile(seed) as doc:
        mime = doc.read('mimetype')
        content = ET.fromstring(doc.read('content.xml'))
        manifest = ET.fromstring(doc.read('META-INF/manifest.xml'))
    settings,meta = root('settings'),root('meta')
    group = add(add(settings,'office:settings'),'config:config-item-set',
                config__name='ooo:configuration-settings')
    settings.set('xmlns:ooo','http://openoffice.org/2004/office')
    add(group,'config:config-item',config__name='ApplyUserData',config__type='boolean').text='false'
    props = add(meta,'office:meta')
    add(props,'dc:title').text='Streams251 '+ext
    # Wrong on purpose. A successful save must recompute the statistics.
    add(props,'meta:document-statistic',meta__object_count='91')
    if ext=='odt':
        auto = ET.Element(key('office:automatic-styles'))
        content.insert(0,auto)
        for family,name,attrs in [('table','Grid251',dict(style__width='8cm',table__align='left')),
                                  ('table-column','Col251',dict(style__column_width='4cm')),
                                  ('table-cell','Fill251',dict(fo__background_color='#c0d8f0'))]:
            style = add(auto,'style:style',style__family=family,style__name=name)
            add(style,'style:'+family+'-properties',**attrs)
        text = content.find('office:body/office:text',ns)
        table = add(text,'table:table',table__name='Sample251',table__style_name='Grid251')
        add(table,'table:table-column',table__style_name='Col251',table__number_columns_repeated='2')
        row = add(table,'table:table-row')
        for value in ['Left251','Right251']:
            cell = add(row,'table:table-cell',table__style_name='Fill251',office__value_type='string')
            add(cell,'text:p').text=value
    elif ext=='ods':
        cell = content.find('.//table:table-cell',ns)
        cell.set(key('office:value-type'),'float')
        cell.set(key('office:value'),'251.25')
        add(cell,'text:p').text='251.25'
    else:
        group = add(content.find('.//draw:page',ns),'draw:g',draw__name='Pair251')
        for name,x in [('Left251','2cm'),('Right251','5cm')]:
            add(group,'draw:rect',draw__name=name,svg__x=x,svg__y='4cm',svg__width='2cm',svg__height='1cm')
    for name in ('settings.xml','meta.xml'):
        add(manifest,'manifest:file-entry',manifest__full_path=name,manifest__media_type='text/xml')
    with ZipFile(target,'x') as doc:
        doc.writestr(ZipInfo('mimetype'),mime)
        for name,node in [('META-INF/manifest',manifest),('content',content),('settings',settings),('meta',meta)]:
            doc.writestr(ZipInfo(name+'.xml'),ET.tostring(node,encoding='utf-8',xml_declaration=True),ZIP_DEFLATED)


def check(path,saved):
    ext = path.suffix[1:]
    with ZipFile(path) as doc:
        require(doc.testzip() is None and len(set(doc.namelist()))==len(doc.namelist()),'invalid ZIP')
        require(doc.read('mimetype')==('application/vnd.oasis.opendocument.'+types[ext]).encode(),'wrong type')
        content,settings,meta = [ET.fromstring(doc.read(n+'.xml')) for n in ('content','settings','meta')]
        styles = ET.fromstring(doc.read('styles.xml')) if saved else root('styles')
    require(meta.findtext('office:meta/dc:title',namespaces=ns)=='Streams251 '+ext,'lost title')
    items = settings.findall('office:settings/config:config-item-set[@config:name="ooo:configuration-settings"]/config:config-item[@config:name="ApplyUserData"]',ns)
    require(len(items)==1 and items[0].text=='false','lost document setting')
    stats = meta.find('office:meta/meta:document-statistic',ns)
    require(stats is not None,'missing document statistics')
    count = stats.get(key('meta:object-count'))
    if not saved:
        require(count=='91','fixture requires stale statistics')
    if ext=='odg':
        group = content.find('.//draw:page/draw:g[@draw:name="Pair251"]',ns)
        require(group is not None and [c.get(key('draw:name')) for c in group]==['Left251','Right251'],'lost group or children')
        if saved:
            require(count=='3','expected a group and two children')
    elif ext=='ods':
        cells = content.findall('.//table:table-cell[@office:value="251.25"]',ns)
        require(len(cells)==1 and content.find('.//table:shapes',ns) is None,'changed shape-free sheet')
        if saved:
            require(count=='0' and stats.get(key('meta:table-count'))=='1' and stats.get(key('meta:cell-count'))=='1','wrong sheet statistics')
    else:
        def properties(item,family):
            name = item.get(key('table:style-name'))
            nodes = [n for tree in (content,styles) for n in tree.iter(key('style:style'))
                     if n.get(key('style:name'))==name and n.get(key('style:family'))==family]
            require(name and len(nodes)==1,'style reference '+family)
            return nodes[0].find('style:'+family+'-properties',ns)
        table = content.find('.//table:table[@table:name="Sample251"]',ns)
        require(table is not None,'lost table')
        width = properties(table,'table').get(key('style:width'),'')
        match = re.fullmatch(r'([0-9]+(?:[.][0-9]+)?)(mm|cm|in|pt)',width)
        millimeters = {'mm':1,'cm':10,'pt':25.4/72,'in':25.4}
        require(match and abs(float(match[1])*millimeters[match[2]]-80)<0.2,
                'changed absolute table width')
        cells = table.findall('table:table-row/table:table-cell',ns)
        require([c.findtext('text:p',namespaces=ns) for c in cells]==['Left251','Right251'],'changed cells')
        for cell in cells:
            props = properties(cell,'table-cell')
            require(props.get(key('fo:background-color'),'').lower()=='#c0d8f0','lost cell background')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--seeds',type=Path)
    args = parser.parse_args()
    if args.seeds:
        args.directory.mkdir()
    for ext in types:
        target = args.directory/('streams251.'+ext)
        if args.seeds:
            generate(args.seeds/('blank.'+ext),target)
        check(target,args.seeds is None)
        print('verified','input' if args.seeds else 'saved document',target)
