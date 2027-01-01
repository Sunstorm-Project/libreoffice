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
# Tokens starting with @ remain inside the plugin. Only the typed handler
# constructs UNO arguments. More opens the editor's full property dialog.
PRESETS = {
    'swriter': {
        'LineSpacing': [('SpacePara1','Single'),('SpacePara115','1.15 lines'),
                        ('SpacePara15','1.5 lines'),('SpacePara2','Double'),
                        ('ParagraphDialog','Paragraph...')],
        'InsertTable': [('@table'+str(c)+'x'+str(r),f'{c} columns by {r} rows')
                        for c,r in ((2,2),(2,3),(3,2),(3,3),(4,3),(4,4),(5,5))]+
                       [('InsertTable','Insert Table...')],
    },
    'scalc': {
        'SetBorderStyle': [('@border'+str(i),text) for i,text in enumerate((
            'No Borders','Outer Borders','All Borders','Both Diagonals',
            'Left Border','Right Border','Top Border','Bottom Border',
            'Diagonal Down','Diagonal Up','Top and Bottom','Left and Right'))],
        'LineStyle': [('@stroke'+str(i),text) for i,text in enumerate((
            'None','Solid','Dotted','Dashed','Double','Thin Thick Small Gap',
            'Thin Thick Medium Gap','Thin Thick Large Gap','Thick Thin Small Gap',
            'Thick Thin Medium Gap','Thick Thin Large Gap','Embossed','Engraved',
            'Outset','Inset','Fine Dashed','Double Thin','Dash Dot','Dash Dot Dot'))],
    },
    'sdraw': {
        'XLineStyle': [('@line0','No Line'),('@line1','Solid'),('@line2','Dashed'),
                       ('@dashList','Dash Pattern...'),
                       ('FormatLine','Line Properties...')],
        'LineEndStyle': [('@startList','Start Marker...'),('@endList','End Marker...'),
                        ('@removeStart','Remove Start Marker'),('@removeEnd','Remove End Marker'),
                        ('FormatLine','Line and Arrow Styles...')],
        'FillStyle': [('@fill0','None'),('@fill1','Solid'),('@fill2','Gradient'),
                      ('@fill3','Hatch'),('@fill4','Bitmap'),('FormatArea','Area Properties...')],
    },
}

# These slots share the same argument contract across document types.
# Diagonal cell borders remain Calc-only.
for module in ('swriter','scalc'):
    for slot in ('XLineStyle','LineEndStyle'):
        PRESETS[module][slot] = PRESETS['sdraw'][slot]
for module in ('scalc','sdraw'):
    PRESETS[module]['LineSpacing'] = PRESETS['swriter']['LineSpacing']
for module in ('swriter','sdraw'):
    PRESETS[module]['LineStyle'] = PRESETS['scalc']['LineStyle']
    PRESETS[module]['SetBorderStyle'] = [
        (('@tableClear' if key=='@border0' else key),label)
        for key,label in PRESETS['scalc']['SetBorderStyle']
        if key not in ('@border3','@border8','@border9')]

# Commands and argument values follow svx/source/tbxctrls/{extrusioncontrols,
# fontworkgallery}.cxx. Both sets of physical depth presets are explicit.
COMPASS = ['Top left','Top','Top right','Left','Center','Right','Bottom left','Bottom','Bottom right']
for menus in PRESETS.values():
    menus.update({
        'FontworkAlignmentFloater': [('@align'+str(i),s) for i,s in
                                    ((0,'Left'),(1,'Center'),(2,'Right'),(4,'Stretch Justify'))],
        'FontworkCharacterSpacingFloater': [('@space'+str(i),s) for i,s in enumerate(
            ['Very Tight','Tight','Normal','Loose','Very Loose','Custom...',
             'Enable Pair Kerning','Disable Pair Kerning'])],
        'ExtrusionDirectionFloater': [('@direction'+str(i),s) for i,s in enumerate(
            COMPASS[:4]+['None']+COMPASS[5:]+['Perspective','Parallel'])],
        'ExtrusionLightingFloater': [('@lighting'+str(i),s) for i,s in enumerate(
            COMPASS+['Bright','Normal','Dim'])],
        'ExtrusionSurfaceFloater': [('@surface'+str(i),s) for i,s in enumerate(
            ['Wire Frame','Matte','Plastic','Metal','Metal (MS compatible)'])],
        'ExtrusionDepthFloater': [('@depth'+str(i),s) for i,s in enumerate(
            ['0','10 mm','25 mm','50 mm','100 mm','0.5 in','1 in','2 in','4 in','Infinity','Custom...'])],
    })

# Preserve one-click toggles and use a separate arrow for style choices.
STYLE_SPLIT = {'Underline','DefaultBullet','DefaultNumbering'}
for module,menus in PRESETS.items():
    menus['SaveAsMenu'] = [('SaveAs','Save As...'),('ExportTo','Export...'),
                           ('SaveACopy','Save a Copy...'),('SaveAsTemplate','Save as Template...'),
                           ('SaveAsRemote','Save Remote...')]
    menus['Underline'] = [('@underline'+str(i),name) for i,name in enumerate((
        'None','Single','Double','Bold','Dotted','Bold Dotted','Dash','Long Dash',
        'Dash Dot','Dash Dot Dot','Wave'))]+[('FontEffectsDialog','More Options...')]
    if module!='scalc':
        for action in ('DefaultBullet','DefaultNumbering'):
            menus[action]=[('@list'+str(i),'Preset '+str(i)) for i in range(1,9)]
            if action=='DefaultBullet' and module=='swriter':
                # The menu can skip this leading row without copying the
                # rest when Writer has no document-specific symbols.
                menus[action].insert(0,('@documentBullets','Document Bullets...'))
            menus[action].append(('@customList','Customize...'))
PRESETS['sdraw']['InsertTable']=PRESETS['swriter']['InsertTable']
PRESETS['swriter']['ShowMultiplePages']=[
    ('@table'+str(c)+'x'+str(r),f'{c} columns by {r} rows')
    for c,r in ((1,1),(2,1),(3,1),(2,2),(3,2),(3,3),(4,4))]+[
    ('ShowMultiplePages','More Pages...')]
for action in ('InsertSection','InsertFrameInteract'):
    PRESETS['swriter'][action]=[('@columns'+str(n),str(n)+(' column' if n==1 else ' columns'))
                                for n in range(1,7)]
    if action=='InsertSection':
        PRESETS['swriter'][action].append(('InsertSection','Insert Section...'))
    else:
        PRESETS['swriter'][action].append(('InsertFrame','Frame Properties...'))

SHARED_SHAPES = ('SymbolShapes ArrowShapes FlowChartShapes CalloutShapes StarShapes '
                 'ArrowsToolbox LineToolbox ConnectorToolbox ObjectAlign ')
SHARED_ART = 'FontworkShapeType GraphicFilterToolbox'
SPLIT = {'TrackChanges':'RecordTrackedChangesMenu','ShowTrackedChanges':'ShowTrackedChangesMenu'}
FAMILIES = {
    'swriter': ('Writer', 'InsertFieldCtrl BasicShapes AnchorMenu InsertCtrl OptimizeTable RecordTrackedChangesMenu ShowTrackedChangesMenu ' +
                SHARED_SHAPES + SHARED_ART),
    'scalc': ('Calc', 'RowOperations ColumnOperations ConditionalFormatMenu ConditionalFormatConditionMenu '
              'AnchorMenu InsertCtrl InsCellsCtrl Config BasicShapes ' + SHARED_SHAPES + SHARED_ART),
    'sdraw': ('DrawImpress', 'BasicShapes SymbolShapes ArrowShapes FlowChartShapes '
              'CalloutShapes StarShapes ArrowsToolbox LineToolbox ConnectorToolbox '
              'Objects3DToolbox AdvancedMode ObjectPosition ObjectAlign DistributeSelection OptimizeTable ' + SHARED_ART),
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
        if not re.fullmatch(r'\.uno:[\w.-]+(?:\?FormatRule:short=\d+)?',command) or not re.fullmatch('[ -~]+',label):
            raise ValueError((path,command,label))
        yield ('|' if sep else '')+command+'\0'+label+'\0'
        sep = False


def preset_records(module,button):
    return [('|' if button=='SaveAsMenu' and cmd=='SaveAsRemote' else '')+
            (cmd if cmd.startswith('@') else '.uno:'+cmd)+'\0'+label+'\0'
            for cmd,label in PRESETS[module][button]]


def generate(cfg, source, bars):
    ui = source/'officecfg/registry/data/org/openoffice/Office/UI'
    save=(source/'framework/source/uielement/resourcemenucontroller.cxx').read_text()
    save=save.split('void SaveAsMenuController::impl_setPopupMenu(',1)[1].split('\n}',1)[0]
    if re.findall(r'InsertItem\(m_xPopupMenu, u"\.uno:(\w+)"',save)!=[
            command for command,_ in PRESETS['swriter']['SaveAsMenu']]:
        raise ValueError('review Save As menu commands')
    controllers = [properties(node) for node in ET.parse(ui/'Controller.xcu').iter('node')]
    lines = ['// Begin generated palette records (palette251.py)',
             'static const char* palette251(const Tool251* tools,const OUString& url) {']
    for module,(family,buttons) in FAMILIES.items():
        labels = {}
        for name in ('Generic',family):
            for node in ET.parse(ui/(name+'Commands.xcu')).iter('node'):
                props = properties(node)
                if props.get('Label'):
                    cmd = node.attrib[OOR]
                    labels[cmd] = (props.get('ContextLabel') or props['Label']) if (
                        cmd.startswith('.uno:ConditionalFormatEasy?')) else props['Label']
        visible = {c for sections in bars[module].values() for group in sections for c in group}
        for bar in (cfg/'modules'/module/'toolbar').glob('*.xml'):
            if bar.stem not in bars[module]:
                visible.update(item.attrib[HREF] for item in ET.parse(bar).getroot()
                               if item.tag==TOOL+'toolbaritem' and item.get(TOOL+'visible')!='false')
        if '.uno:Save' in visible:
            visible.add('.uno:SaveAsMenu')
        if module=='swriter':
            for action,menu in SPLIT.items():
                if '.uno:'+action not in visible or not any(
                        prop.get('Command')=='.uno:'+action and prop.get('Value')=='.uno:'+menu
                        for prop in controllers):
                    raise ValueError(('review split menu',action,menu))
                visible.add('.uno:'+menu)
        lines.append('    if(tools=='+module+'Tools) {')
        nested = set()
        for button in buttons.split()+list(PRESETS[module]):
            url = '.uno:'+button
            if url not in visible and url not in nested:
                raise ValueError((module,url))
            if button in PRESETS[module]:
                path=cfg/'native'/module/button
                entries=preset_records(module,button)
            else:
                group = [p for p in controllers if p.get('Command')==url and p.get('Value')]
                sub = [p for p in group if p.get('Controller','').endswith('.SubToolBarController')]
                names = {p['Value'].split(';')[0] for p in (sub or group)}
                if len(names)!=1: raise ValueError((url,names))
                name, = names
                folder = cfg/'modules'/module
                path, = [folder/area/(name+'.xml') for area in ('toolbar','popupmenu')
                         if (folder/area/(name+'.xml')).is_file()]
                entries = list(records(path,labels))
                nested.update(entry.split('\0')[0].removeprefix('|') for entry in entries)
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
            if not path.startswith(('modules/'+module+'/','native/'+module+'/')):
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
        if row['kind']=='XmArrowButtonGadget' and row['detail']=='split':
            owners.setdefault((path.split('/')[1],row['command']),[]).append(row['control'])
        if (row['area']=='toolbar' and row['detail'] in ('native','other') and
                row['command'].removeprefix('.uno:') not in STYLE_SPLIT):
            owners.setdefault((path.split('/')[1],row['command']),[]).append(row['control'])
        if row['kind']=='XmPushButtonGadget' or (row['area']=='toolbar' and row['detail']=='other') or (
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
            if row['command']=='.uno:ConditionalFormatConditionMenu':
                owners[module,row['command']] = [row['control']]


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
