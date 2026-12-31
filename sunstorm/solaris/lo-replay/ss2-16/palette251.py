# SPDX-License-Identifier: MPL-2.0
"""Generate the native panel's compact en-US popup records from the shipped XML."""
from pathlib import Path
from xml.etree import ElementTree as ET
import argparse
import ast
import json
import re

OOR = '{http://openoffice.org/2001/registry}name'
TOOL = '{http://openoffice.org/2001/toolbar}'
MENU = '{http://openoffice.org/2001/menu}'
HREF = '{http://www.w3.org/1999/xlink}href'
FAMILIES = {
    'swriter': ('Writer', 'InsertFieldCtrl BasicShapes'),
    'scalc': ('Calc', 'RowOperations ColumnOperations'),
    'sdraw': ('DrawImpress', 'BasicShapes SymbolShapes ArrowShapes FlowChartShapes '
              'CalloutShapes StarShapes ArrowsToolbox LineToolbox ConnectorToolbox '
              'Objects3DToolbox AdvancedMode ObjectPosition ObjectAlign DistributeSelection'),
}


def properties(node):
    return {prop.attrib[OOR]: prop.findtext('value','') for prop in node.findall('prop')}


def records(path, labels):
    sep = False
    for item in ET.parse(path).getroot():
        if item.tag in (TOOL+'toolbarbreak',TOOL+'toolbarseparator',MENU+'menuseparator'):
            sep = True
            continue
        if item.tag == TOOL+'toolbaritem':
            if item.get(TOOL+'visible')=='false':
                continue
            command = item.attrib[HREF]
        elif item.tag == MENU+'menuitem':
            command = item.attrib[MENU+'id']
        else:
            raise ValueError((path,item.tag))
        label = labels[command].replace('~','').replace('…','...').replace('°',' degrees')
        if not re.fullmatch(r'\.uno:[\w.-]+',command) or not re.fullmatch('[ -~]+',label):
            raise ValueError((path,command,label))
        yield ('|' if sep else '')+command+'\0'+label+'\0'
        sep = False


def generate(cfg, source, bars):
    ui = source/'officecfg/registry/data/org/openoffice/Office/UI'
    controllers = [properties(node) for node in ET.parse(ui/'Controller.xcu').iter('node')]
    lines = ['// Begin generated palette records (palette251.py)',
             'static const char* palette251(const Tool251* tools,const OUString& url) {']
    for module,(family,buttons) in FAMILIES.items():
        labels = {}
        for name in ('Generic',family):
            for node in ET.parse(ui/(name+'Commands.xcu')).iter('node'):
                props = properties(node)
                if props.get('Label'):
                    labels[node.attrib[OOR]] = props['Label']
        visible = {c for sections in bars[module].values() for group in sections for c in group}
        lines.append('    if(tools=='+module+'Tools) {')
        for button in buttons.split():
            url = '.uno:'+button
            if url not in visible:
                raise ValueError((module,url))
            group = [p for p in controllers if p.get('Command')==url and p.get('Value')]
            sub = [p for p in group if p.get('Controller','').endswith('.SubToolBarController')]
            names = {p['Value'].split(';')[0] for p in (sub or group)}
            if len(names)!=1: raise ValueError((url,names))
            name, = names
            folder = cfg/'modules'/module
            path, = [folder/area/(name+'.xml') for area in ('toolbar','popupmenu')
                     if (folder/area/(name+'.xml')).is_file()]
            entries = list(records(path,labels))
            if not entries:
                raise ValueError(path)
            lines.append('        if(url==u"'+url+'") return // '+str(path.relative_to(cfg)))
            for entry in entries:
                lines.append('            '+json.dumps(entry).replace('\\u0000','\\000'))
            lines[-1] += ';'
        lines.append('    }')
    lines += ['    return nullptr;', '}', '// End generated palette records']
    return '\n'.join(lines)


def packed_records(data):
    """Decode the generated C string subset. Preserve source and command order."""
    module = None
    for line in data.splitlines():
        if line.startswith('    if(tools=='):
            module = line.split('==')[1].split('Tools')[0]
        elif line.startswith('        if(url=='):
            parent = line.split('"')[1]
            path = line.split(' // ')[1]
            if not path.startswith('modules/'+module+'/'):
                raise ValueError(path)
            rows = []
        elif line.startswith('            "'):
            rows.append(ast.literal_eval(line.strip().removesuffix(';')))
            if line.endswith(';'):
                yield module,parent,path,rows,(''.join(rows)+'\0').encode('ascii')


def link_controls(rows, data, binary):
    """Link actual occurrences, including duplicate parent buttons. No live credit."""
    sources = {}
    owners = {}
    for row in rows:
        path = row['control'].split('#')[0]
        if row['area']=='toolbar' and row['detail']=='native':
            owners.setdefault((path.split('/')[1],row['command']),[]).append(row['control'])
        elif (row['area']=='toolbar' and row['detail']=='other') or (
                row['area']=='popupmenu' and row['kind']=='item'):
            sources.setdefault(path,[]).append(row)
    for module,parent,path,records,packed in packed_records(data):
        if packed not in binary:
            raise ValueError('missing staged popup '+path)
        children = sources[path]
        expected = [s.split('\0')[0].removeprefix('|') for s in records]
        if expected != [r['command'] for r in children]:
            raise ValueError('changed popup commands '+path)
        for row in children:
            row['popup_buttons'] = owners[module,parent]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('cfg','source','bars'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--check',type=Path)
    args = parser.parse_args()
    data = generate(args.cfg,args.source,json.loads(args.bars.read_text()))
    if args.check:
        if args.check.read_text().count(data)!=1:
            raise SystemExit('native toolbar palette records differ from upstream resources')
    else:
        print(data)
