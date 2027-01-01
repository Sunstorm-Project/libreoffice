# SPDX-License-Identifier: MPL-2.0
"""Use separate numbered paragraphs or cells for native toolbar commands.

Start with a focused terminal on the private SS2 test desktop. Each toolbar
click gets its own target. Credit only after the saved file survives a
second open/close and the target's direct formatting has been checked.
"""
import argparse
from datetime import date,timedelta
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

docs=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
tools=docs['tools']
ns=dict(docs['ns'],number='urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0')
common={
    'Bold':('fo:font-weight','bold'),
    'Italic':('fo:font-style','italic'),
    'Underline':('style:text-underline-style','solid'),
}
cases={
    'writer':dict(common,Strikeout=('style:text-line-through-style','solid'),
                  SuperScript=('style:text-position','super'),
                  SubScript=('style:text-position','sub'),
                  CenterPara=('fo:text-align','center'),EndPara=('fo:text-align','end'),
                  JustifyPara=('fo:text-align','justify')),
    'calc':dict(common,AlignLeft=('fo:text-align','start'),
                AlignHorizontalCenter=('fo:text-align','center'),
                AlignRight=('fo:text-align','end'),
                AlignTop=('style:vertical-align','top'),
                AlignVCenter=('style:vertical-align','middle'),
                AlignBottom=('style:vertical-align','bottom'),
                WrapText=('fo:wrap-option','wrap'),
                NumberFormatCurrency=('number:currency-style','currency'),
                NumberFormatPercent=('number:percentage-style','percentage'),
                NumberFormatDate=('number:date-style','date')),
}
bars={'writer':'textobjectbar','calc':'formatobjectbar'}


def key(name):
    prefix,local=name.split(':')
    return '{'+ns[prefix]+'}'+local


def plan(app):
    return [None,*cases[app],None,*cases[app],None]


def number_formats(root,shared=None):
    # Cell references may name an automatic format in content.xml or
    # a common format in styles.xml. Page-layout automatic styles from
    # styles.xml do not belong to this lookup.
    formats={}
    automatic=root.find('office:automatic-styles',ns)
    if automatic is None:
        raise ValueError('missing automatic styles')
    common=shared.findall('office:styles/*',ns) if shared is not None else []
    for style in [*automatic,*common]:
        if not style.tag.startswith('{'+ns['number']+'}'):
            continue
        name=style.attrib[key('style:name')]
        if name in formats:
            raise ValueError(('ambiguous number format',name))
        formats[name]=style
    return formats


def fixture_number(i,command):
    # Give the grouping command a visible thousands digit.
    return (1301 if command=='NumberFormatThousands' else 301)+i


def verify_number(cell,i,style,command=None):
    value=fixture_number(i,command)
    kind=cell.get(key('office:value-type'))
    if kind=='time':
        # A time-only display still has to preserve every whole day.
        duration=cell.get(key('office:time-value'),'')
        match=re.fullmatch(r'P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)(?:\.0+)?S)?',duration)
        if not match or not any(match.groups()[1:]):
            raise ValueError(('invalid time',i,duration))
        days,hours,minutes,seconds=(int(v or 0) for v in match.groups())
        if ((days*24+hours)*60+minutes)*60+seconds!=value*86400:
            raise ValueError(('time changed the underlying serial',i,duration))
    elif kind=='date':
        # The blank fixture uses Calc's standard null date.
        expected=(date(1899,12,30)+timedelta(days=value)).isoformat()
        if cell.get(key('office:date-value'))!=expected:
            raise ValueError(('date changed the underlying serial',i))
    elif kind not in ('float','percentage','currency') or cell.get(key('office:value'))!=str(value):
        raise ValueError(('unexpected numeric value',i))
    if kind=='float':
        if style is not None and style.tag in {key(p) for p,_ in cases['calc'].values() if p.startswith('number:')}:
            raise ValueError(('format/type disagreement',i))
        tag=key('number:number-style')
        if style is None:
            # General also requires a demonstrated transition back to
            # the original cell pixels from a different visible format.
            return {tag:'general'} if command=='NumberFormatStandard' else {}
        if style.tag!=tag:
            raise ValueError(('unexpected numeric style',i,style.tag))
        scientific=style.find('number:scientific-number',ns)
        normal=style.find('number:number',ns)
        if scientific is not None and normal is None and int(scientific.get(key('number:min-exponent-digits'),'0'))>0:
            return {tag:'scientific'}
        if normal is not None and scientific is None:
            # Calc can explicitly restore General. Check the complete
            # definition, never infer it from a particular style name.
            if (command=='NumberFormatStandard' and len(style)==1 and
                    set(style.attrib)=={key('style:name')} and not len(normal) and
                    normal.attrib=={key('number:min-integer-digits'):'1'} and
                    not ''.join(style.itertext()).strip()):
                return {tag:'general'}
            # Calc enables grouping in both N3 and N4.
            places=normal.get(key('number:decimal-places'))
            minimum=normal.get(key('number:min-decimal-places'),places)
            rendered=cell.findtext('text:p',namespaces=ns)
            if places==minimum=='2' and rendered==f'{value}.00':
                return {tag:'decimal'}
            if (places==minimum=='0' and normal.get(key('number:grouping'))=='true'
                    and rendered==f'{value:,}'):
                return {tag:'grouped'}
        raise ValueError(('unrecognized numeric style',i))
    required={'time':('hours','minutes'),'currency':('currency-symbol','number'),'percentage':('number',),
              'date':('day','month','year')}[kind]
    if (style is None or style.tag!=key('number:'+kind+'-style')
            or any(style.find('number:'+part,ns) is None for part in required)):
        raise ValueError(('missing or inconsistent numeric style',i))
    if kind=='percentage' and '%' not in ''.join(style.itertext()):
        raise ValueError(('missing percentage sign',i))
    if kind=='currency' and (not cell.get(key('office:currency'))
                             or not style.findtext('number:currency-symbol',namespaces=ns)):
        raise ValueError(('missing currency',i))
    return {style.tag:kind}


def read_styles(app,data,*,row_count=None,commands=None):
    with ZipFile(io.BytesIO(data)) as archive:
        mime='text' if app=='writer' else 'spreadsheet'
        if (archive.testzip() or len(archive.namelist())!=len(set(archive.namelist()))
                or archive.read('mimetype')!=('application/vnd.oasis.opendocument.'+mime).encode()):
            raise ValueError('invalid format fixture')
        root=ET.fromstring(archive.read('content.xml'))
        shared=None
        if app=='calc' and 'styles.xml' in archive.namelist():
            shared=ET.fromstring(archive.read('styles.xml'))
            if shared.tag!=key('office:document-styles'):
                raise ValueError('invalid shared styles')
    styles={}
    formats=number_formats(root,shared)
    links={}
    for style in root.findall('office:automatic-styles/style:style',ns):
        name=(style.get(key('style:family')),style.get(key('style:name')))
        if name in styles:
            raise ValueError(('duplicate style',name))
        props={}
        for child in style:
            if child.tag in map(key,('style:text-properties','style:paragraph-properties',
                                     'style:table-cell-properties')):
                props.update(child.attrib)
        links[name]=style.get(key('style:data-style-name'))
        styles[name]=props
    def properties(element,family,attr):
        return styles.get((family,element.get(key(attr))),{})
    values=[]
    if app=='writer':
        paragraphs=root.findall('office:body/office:text/text:p',ns)
        for i,p in enumerate(paragraphs):
            label=str(301+i)
            if ''.join(p.itertext())!=label:
                raise ValueError(('unexpected paragraph',i))
            props=properties(p,'paragraph','text:style-name').copy()
            # A partial span does not prove that the full selection changed.
            if len(p):
                if len(p)!=1 or p[0].tag!=key('text:span') or len(p[0]) or p[0].text!=label:
                    raise ValueError(('partial or mixed formatting',i))
                props.update(properties(p[0],'text','text:style-name'))
            # XML_RSID and XML_PARRSID in xmloff's txtprmap.cxx identify
            # revisions, not formatting. A paragraph may lack either ID.
            for attr in ('rsid','paragraph-rsid'):
                stamp=props.pop('{http://openoffice.org/2009/office}'+attr,None)
                if stamp is not None and not re.fullmatch(r'[0-9a-fA-F]{8}',stamp):
                    raise ValueError(('malformed Writer revision identifier',i,attr))
            pos=key('style:text-position')
            if pos in props:
                props[pos]=props[pos].split()[0]
            values.append(props)
    else:
        tables=root.findall('office:body/office:spreadsheet/table:table',ns)
        if len(tables)!=1:
            raise ValueError('expected one sheet')
        # Calc can choose the most common style as the column default,
        # then explicitly assign Default to the unformatted guard cells.
        column=tables[0].find('table:table-column',ns)
        default=key('table:default-cell-style-name')
        column_style=column.get(default) if column is not None else None
        for i,r in enumerate(tables[0].findall('table:table-row',ns)):
            cell=r.find('table:table-cell',ns)
            if (cell is None or r.get(key('table:number-rows-repeated'),'1')!='1'
                    or cell.get(key('table:number-columns-repeated'),'1')!='1'
                    or cell.get(key('table:formula')) is not None):
                raise ValueError(('unexpected A column',i))
            name=cell.get(key('table:style-name'),r.get(default,column_style))
            style_id=('table-cell',name)
            if name not in (None,'Default') and style_id not in styles:
                raise ValueError(('unresolved cell style',i,name))
            props=styles.get(style_id,{}).copy()
            link=links.get(style_id)
            if link is not None and link not in formats:
                raise ValueError(('unresolved number style',i,link))
            if commands is not None and i>=len(commands):
                raise ValueError(('unexpected extra row',i))
            props.update(verify_number(cell,i,formats.get(link),commands[i] if commands else None))
            values.append(props)
    if len(values)!=(len(plan(app)) if row_count is None else row_count):
        raise ValueError(('wrong row count',len(values)))
    return values


def effects(app,data,*,commands=None,extra=None):
    if commands is None:
        commands=plan(app)
    rows=read_styles(app,data,row_count=len(commands),commands=commands)
    properties={**cases[app],**(extra or {})}
    result={}
    for i,cmd in enumerate(commands):
        matches={c for c,(prop,value) in properties.items() if rows[i].get(key(prop))==value}
        # Both single and double underline use the solid stroke style.
        if rows[i].get(key('style:text-underline-type'))=='double':
            if 'Underline' not in matches:
                raise ValueError(('double underline missing solid stroke',i))
            matches.remove('Underline')
            matches.add('UnderlineDouble')
        if not cmd and matches:
            raise ValueError(('format leaked into control',i,sorted(matches)))
        if cmd:
            result[i]=sorted(matches)
    return result


class Formatting(docs['Documents']):
    extra_properties=None

    def commands(self):
        return plan(self.app)

    def routing_evidence(self,case):
        return ()

    def verify_rendering(self,attempts,commands):
        pass

    def select(self,i):
        self.send('sendkey ctrl-home',.4)
        for _ in range(i):
            self.send('sendkey down',.18)
        if self.app=='writer':
            self.send('sendkey home')
            self.send('sendkey shift-end',.4)

    def apply(self,i,cmd,attempts):
        self.select(i)
        case=cmd+'-'+str(301+i)
        bar='standardbar' if self.app=='calc' and cmd=='ResetAttributes' else bars[self.app]
        source='modules/s'+self.app+'/toolbar/'+bar+'.xml'
        entry=self.evidence.resolve(source,'.uno:'+cmd,'native')
        before,rows=self.scan(case+'-before')
        attempts[i]=entry,case
        row,=[r for r in rows if r['source']==source and r['command']=='.uno:'+cmd]
        center,=row['centers']
        self.click(*center,trace=case)
        time.sleep(1)
        self.editor(case+'-after')

    def run(self):
        ext=docs['exts'][self.app]
        launch=self.fixture_command()
        self.open_file('initial',launch('saved',initial=True))
        commands=self.commands()
        for i in range(len(commands)):
            if i:
                self.send('sendkey ret',.55)
            for digit in str(fixture_number(i,commands[i])):
                self.send('sendkey '+digit,.18)
        if self.app=='calc':
            self.send('sendkey ret',1)
        self.editor('numbered')
        attempts={}
        observed={}
        try:
            for i,cmd in enumerate(commands):
                if cmd:
                    self.apply(i,cmd,attempts)
            self.send('sendkey ctrl-home',1)
            self.editor('formatted')
            self.send('sendkey ctrl-s',12)
            saved=self.close_file('saved')
            self.open_file('reopen',launch('returned'))
            self.send('sendkey ctrl-home',1)
            self.editor('restored')
            returned=self.close_file('returned')
            if saved!=returned:
                raise ValueError('saved formatting changed on reopen')
            verified=effects(self.app,returned,commands=commands,extra=self.extra_properties)
            self.verify_rendering(attempts,commands)
            (self.folder/'format.json').write_text(json.dumps(dict(
                app=self.app,package=self.evidence.package,sha256=sha256(saved).hexdigest(),
                effects=verified),sort_keys=True)+'\n')
            observed=verified
        finally:
            for i,(entry,case) in attempts.items():
                seen=observed.get(i)
                outcome='blocked' if seen is None else 'effect' if seen==[commands[i]] else 'failed'
                if not (self.folder/(case+'-after.png')).exists():
                    self.shot(case+'-after')
                files=('saved.'+ext,'returned.'+ext,'format.json','formatted.png','restored.png')
                self.evidence.record(entry,case,commands[i],','.join(seen or []) or 'no verified style',
                                     case+'-before.png',case+'-after.png',outcome,
                                     artifacts=self.routing_evidence(case)+(files if seen is not None else ()))
        if any(observed[i]!=[commands[i]] for i in attempts):
            raise ValueError(('formatting mismatch',observed))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=cases)
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Formatting(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.run()
