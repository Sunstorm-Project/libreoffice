# SPDX-License-Identifier: MPL-2.0
"""Isolated Writer document for the ODF mapper and frame paths, outside timing runs."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

base = 'urn:oasis:names:tc:opendocument:xmlns:'
ns = {key:base+part+':1.0' for key,part in [
    ('office','office'),('text','text'),('style','style'),('draw','drawing'),
    ('fo','xsl-fo-compatible'),('svg','svg-compatible')]}
mime = b'application/vnd.oasis.opendocument.text'
styles = b'''<office:automatic-styles>
<style:style style:name="P1" style:family="paragraph">
<style:paragraph-properties fo:text-align="center"/></style:style>
<style:style style:name="T1" style:family="text">
<style:text-properties fo:font-weight="bold"/></style:style>
<style:style style:name="S1" style:family="section">
<style:section-properties fo:background-color="#ffffcc"/></style:style>
<style:style style:name="R1" style:family="ruby">
<style:ruby-properties style:ruby-position="above"/></style:style>
</office:automatic-styles>'''
body = b'''<text:p>Writer sample</text:p>
<text:section text:name="TestSection" text:style-name="S1">
<text:p text:style-name="P1"><text:span text:style-name="T1">Bold sample</text:span>
<text:alphabetical-index-mark text:string-value="Index sample"/></text:p>
<text:p><text:ruby text:style-name="R1"><text:ruby-base>Base</text:ruby-base>
<text:ruby-text>Reading</text:ruby-text></text:ruby></text:p>
</text:section>
<text:p><draw:frame draw:name="InlineSample" text:anchor-type="as-char"
svg:width="5cm" svg:height="1cm"><draw:text-box>
<text:p>Inline frame</text:p></draw:text-box></draw:frame></text:p>
<text:p><draw:frame draw:name="PageSample" text:anchor-type="page" text:anchor-page-number="1"
svg:x="3cm" svg:y="18cm" svg:width="5cm" svg:height="1cm"><draw:text-box>
<text:p>Page frame</text:p></draw:text-box></draw:frame></text:p>'''


def require(test, reason):
    if not test:
        raise ValueError(reason)


def attr(node, key):
    prefix,name = key.split(':')
    return node.get('{'+ns[prefix]+'}'+name)


def verify(xml, edited):
    root = ET.fromstring(xml)
    def one(query, match=lambda item:True):
        results = [x for x in root.findall(query,ns) if match(x)]
        require(len(results)==1,(query,len(results)))
        return results[0]

    def styled(node, family, prop, key, expected):
        name = attr(node,'text:style-name')
        require(name, family)
        record = one('office:automatic-styles/style:style',lambda x:
                     attr(x,'style:name')==name and attr(x,'style:family')==family)
        values = record.find('style:'+prop+'-properties',ns)
        require(values is not None and attr(values,key)==expected,(family,key,expected))

    section = one('.//text:section',lambda n:attr(n,'text:name')=='TestSection')
    styled(section,'section','section','fo:background-color','#ffffcc')
    para = one('.//text:section/text:p',lambda n:'Bold sample' in ''.join(n.itertext()))
    styled(para,'paragraph','paragraph','fo:text-align','center')
    span = one('.//text:section/text:p/text:span',lambda n:n.text=='Bold sample')
    styled(span,'text','text','fo:font-weight','bold')
    one('.//text:alphabetical-index-mark',lambda n:attr(n,'text:string-value')=='Index sample')
    ruby = one('.//text:ruby')
    require(ruby.findtext('text:ruby-base',namespaces=ns)=='Base'
            and ruby.findtext('text:ruby-text',namespaces=ns)=='Reading','ruby content')
    for name,anchor,label in [('InlineSample','as-char','Inline frame'),
                              ('PageSample','page','Page frame')]:
        frame = one('.//draw:frame',lambda n:attr(n,'draw:name')==name)
        require(attr(frame,'text:anchor-type')==anchor and
                frame.findtext('draw:text-box/text:p',namespaces=ns)==label,name)
        if anchor=='page':
            require(attr(frame,'text:anchor-page-number')=='1','wrong page')
    first = one('office:body/office:text/text:p',lambda n:'Writer sample' in ''.join(n.itertext()))
    require(('Edited251' in ''.join(first.itertext()))==edited,'edit marker')


def generate(blank, target):
    with ZipFile(blank) as source:
        require(source.namelist()==['mimetype','META-INF/manifest.xml','content.xml']
                and source.read('mimetype')==mime,'expected the paired Writer seed')
        xml = source.read('content.xml')
        for key in ('style','fo'):
            require(b'xmlns:'+key.encode()+b'=' not in xml,'namespace already present')
            xml = xml.replace(b'<office:document-content ',
                              f'<office:document-content xmlns:{key}="{ns[key]}" '.encode(),1)
        xml = xml.replace(b'<office:body>',styles+b'<office:body>').replace(b'<text:p/>',body)
        verify(xml,False)
        with ZipFile(target,'x') as out:
            for item in source.infolist():
                out.writestr(item,xml if item.filename=='content.xml' else source.read(item))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document',type=Path)
    parser.add_argument('--from-blank',type=Path)
    args=parser.parse_args()
    if args.from_blank:
        generate(args.from_blank,args.document)
    with ZipFile(args.document) as z:
        require(z.read('mimetype')==mime and z.testzip() is None and
                z.namelist().count('content.xml')==1,'invalid document')
        verify(z.read('content.xml'),args.from_blank is None)
    print('Writer input verified' if args.from_blank else 'Writer saved edit and ODF structures verified')
