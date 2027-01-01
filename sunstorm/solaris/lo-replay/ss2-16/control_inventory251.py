# SPDX-License-Identifier: MPL-2.0
"""List individual control occurrences in the installed SS2 UI, including hidden ones."""
from collections import Counter
from pathlib import Path
import json
import runpy
import sys
import xml.etree.ElementTree as ET

MENU = '{http://openoffice.org/2001/menu}'
TOOL = '{http://openoffice.org/2001/toolbar}'
HREF = '{http://www.w3.org/1999/xlink}href'
EDITORS = {'swriter': 'writer', 'scalc': 'calc', 'sdraw': 'draw'}


def menu(node, path=()):
    for child in node:
        if child.tag == MENU+'menuseparator':
            continue
        if child.tag == MENU+'menupopup':
            yield from menu(child, path)
            continue
        command = child.attrib[MENU+'id']
        if child.tag == MENU+'menu':
            yield 'cascade', command, path, ''
            yield from menu(child, path+(command,))
        elif child.tag == MENU+'menuitem':
            yield 'item', command, path, ''
        else:
            raise ValueError(child.tag)


def toolbar(root, compiled):
    visible = []
    for node in root:
        if node.tag in (TOOL+'toolbarseparator', TOOL+'toolbarbreak', TOOL+'toolbarspace'):
            continue
        if node.tag != TOOL+'toolbaritem':
            raise ValueError(node.tag)
        command = node.attrib[HREF]
        hidden = node.get(TOOL+'visible') == 'false'
        if not hidden:
            visible.append(command)
        yield 'tool', command, (), 'hidden' if hidden else 'native' if compiled else 'other'
    if compiled is not None and visible != [cmd for group in compiled for cmd in group]:
        raise ValueError('staged toolbar differs from native command list')


def form(root, parents=()):
    # Keep the original document-order occurrence numbers. Anonymous
    # submenu panes inherit the cascade ID instead of losing the parent.
    for node in root:
        path=parents
        if node.tag=='object':
            kind=node.attrib['class']
            ident=node.get('id','')
            if kind!='GtkSeparatorMenuItem' and kind.endswith(('Button','MenuItem')):
                command=node.findtext("property[@name='action-name']", None)
                if command is None:
                    command=node.findtext("property[@name='action_name']", '')
                yield kind,command,parents,ident
            if kind=='GtkMenu' and not parents:
                path=(ident,)
            elif kind.endswith('MenuItem') and node.find('./child/object[@class="GtkMenu"]') is not None:
                path=parents+(ident,)
        yield from form(node,path)


def controls(cfg, bars):
    for module, app in EDITORS.items():
        directory = cfg/'modules'/module
        if not (directory/'menubar/menubar.xml').is_file():
            raise ValueError(module)
        for name in bars[module]:
            if not (directory/'toolbar'/(name+'.xml')).is_file():
                raise ValueError((module, name))
        for area in ('menubar', 'popupmenu', 'toolbar'):
            for file in sorted((directory/area).glob('*.xml')):
                root = ET.parse(file).getroot()
                rows = toolbar(root, bars[module].get(file.stem)) if area == 'toolbar' else menu(root)
                yield from occurrences(cfg, app, area, file, rows)
    # These controls are created in the native toolbar callback, without
    # .ui files. Count only builds containing the complete selector form.
    plugin=cfg.parents[2]/'program/libvclplug_genlo.so'
    binary=plugin.read_bytes() if plugin.is_file() else b''
    selectors=set()
    if b'Size in points (2 - 999.9)\0' in binary:
        selectors.update(('.uno:FontHeight','.uno:CharFontName','.uno:StyleApply'))
    if b'Width in mm (0 - 50.00)\0' in binary:
        selectors.add('.uno:LineWidth')
    if b'Document color (#RRGGBB)\0' in binary:
        selectors.update(('.uno:CharBackColor','.uno:BackgroundColor','.uno:FrameLineColor',
                          '.uno:XLineColor','.uno:FillColor'))
    if b'Text Color\0' in binary and b'Document color (#RRGGBB)\0' in binary:
        selectors.update(('.uno:Color','.uno:FontColor'))
    if b'Document color (#RRGGBB)\0' in binary:
        if b'Table Cell Background Color\0' in binary:
            selectors.add('.uno:TableCellBackgroundColor')
        if b'Extrusion Color\0' in binary:
            selectors.add('.uno:Extrusion3DColor')
    if b'Classification\0' in binary and b'sst251_ui_v4\0' in binary:
        selectors.add('.uno:ClassificationApply')
    if selectors:
        for module in EDITORS:
            visible=dict(bars[module])
            if b'sst251_ui_v4\0' in binary:
                folder=cfg/'modules'/module/'toolbar'
                for file in sorted(folder.glob('*.xml')):
                    if file.stem not in visible:
                        visible[file.stem]=[[cmd for _,cmd,_,detail in toolbar(ET.parse(file).getroot(),None)
                                             if detail=='other']]
            for bar,sections in visible.items():
                seen=set()
                for section in sections:
                    for command in section:
                        if command not in selectors or command in seen:
                            continue
                        seen.add(command)
                        source=cfg/'native'/module/bar/command[5:]
                        yield from occurrences(cfg,EDITORS[module],'form',source,
                            [('XmPushButton','',(command,),name) for name in ('Apply','Cancel')])
    # Presets have no XML child rows. Keep the plugin's parameter token
    # distinct from the public command, and count only installed panels.
    palettes=runpy.run_path(str(Path(__file__).with_name('palette251.py')))
    if b'sst251_ui_v4\0' in binary:
        shared={'Save':'SaveAsMenu','Open':'RecentFileList','OpenFromWriter':'RecentFileList',
                'OpenFromCalc':'RecentFileList','Undo':'GetUndoStrings','Redo':'GetRedoStrings'}
        shared.update({name:name for name in palettes['STYLE_SPLIT']})
        for module,app in EDITORS.items():
            split={**shared,**(palettes['SPLIT'] if module=='swriter' else {})}
            for file in sorted((cfg/'modules'/module/'toolbar').glob('*.xml')):
                arrows=[]
                for _,cmd,_,detail in toolbar(ET.parse(file).getroot(),None):
                    split_command=split.get(cmd.removeprefix('.uno:'))
                    if detail=='hidden' or not split_command:
                        continue
                    source=cfg/'native'/module/file.stem
                    arrows.append(('XmArrowButtonGadget','.uno:'+split_command,(cmd,),'split'))
                    if split_command in ('GetUndoStrings','GetRedoStrings'):
                        action=cmd.removeprefix('.uno:')
                        yield from occurrences(cfg,app,'form',source/split_command,
                            [('XmPushButton','',(cmd,),label) for label in (action,'Cancel')])
                if arrows:
                    yield from occurrences(cfg,app,'form',cfg/'native'/module/file.stem/'arrows',arrows)
    for module,menus in palettes['PRESETS'].items():
        for parent in menus:
            entries=palettes['preset_records'](module,parent)
            if (''.join(entries)+'\0').encode('ascii') not in binary:
                continue
            source=cfg/'native'/module/parent
            rows=[]
            for entry in entries:
                token,label,_=entry.removeprefix('|').split('\0')
                rows.append(('XmPushButtonGadget',token,('.uno:'+parent,),label))
                if token in ('@startList','@endList','@dashList','@documentBullets'):
                    yield from occurrences(cfg,EDITORS[module],'form',source/token[1:],
                        [('XmPushButton','',('.uno:'+parent,token),name) for name in ('Apply','Cancel')])
            yield from occurrences(cfg,EDITORS[module],'popupmenu',source,rows)
    # Include shared dialogs and optional forms once. Presence does not prove reachability.
    for file in sorted(cfg.rglob('*.ui')):
        parts = file.relative_to(cfg).parts
        app = EDITORS.get(parts[1], 'optional') if parts[0] == 'modules' else 'shared'
        if file.relative_to(cfg).as_posix()=='modules/BasicIDE/ui/sortmenu.ui':
            # Also opened by cui/source/customize/cfgutil.cxx.
            app='shared'
        root=ET.parse(file).getroot()
        def installed():
            yield from form(root)
            # Append combo arrows after the original controls to keep
            # all existing occurrence IDs stable, including hidden forms.
            for obj in root.iter('object'):
                if obj.get('class') in ('GtkComboBox','GtkComboBoxText'):
                    yield obj.get('class'),'',(),obj.get('id','')
        yield from occurrences(cfg, app, 'form', file, installed())


def occurrences(cfg, app, area, file, rows):
    for index, (kind, command, path, detail) in enumerate(rows, 1):
        yield dict(control=f'{file.relative_to(cfg)}#{index}', app=app, area=area,
                   kind=kind, command=command, parents=path, detail=detail)


if __name__ == '__main__':
    package, compiled = map(Path, sys.argv[1:])
    counts = Counter()
    for row in controls(package/'share/config/soffice.cfg', json.loads(compiled.read_text())):
        counts[row['app'], row['area']] += 1
        print(json.dumps(row, ensure_ascii=False))
    for key, total in sorted(counts.items()):
        print(*key, total, file=sys.stderr)
