# SPDX-License-Identifier: MPL-2.0
"""Build a relocation-free toolbar index for the Solaris Motif plugin."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image

OOR = '{http://openoffice.org/2001/registry}name'
TOOL = '{http://openoffice.org/2001/toolbar}'
HREF = '{http://www.w3.org/1999/xlink}href'
MODULES = (('swriter','Writer'), ('scalc','Calc'), ('sdraw','DrawImpress'))
# These controls have no packaged small image. Each needs its own native
# representation. Never replace a missing image with an unrelated command.
CUSTOM = set("""AVMediaToolBox AlignOnPage BorderDialog-label ClassificationApply ClassificationDialog
FindAll FindText FormFilterExit FormatArea-label FormatLine-label JumpToSpecificPage
MailMergeCurrentEntry MatchCase MatchDiacritics ParagraphClassificationDialog
RecFromText RecText RecTotal ScalingFactor SearchFormattedDisplayString SearchLabel""".split())


def labels(root, module):
    doc = ET.parse(root/'registry'/(module+'Commands.lazy'))
    return {node.get(OOR):prop.findtext('value') for node in doc.findall('node/node/node')
            for prop in node if prop.get(OOR)=='Label' and prop.findtext('value')}


def compiler(theme, inks):
    links = dict(line.split() for line in theme.read('links.txt').decode().splitlines()
                 if line.startswith('cmd/') and len(line.split())==2)
    @lru_cache(maxsize=32768)
    def ink(pixel):
        r,g,b,a = pixel
        if a<96:
            return 0
        return 1+min(range(15),key=lambda i:sum((c-d)**2 for c,d in zip((r,g,b),inks[i])))

    @lru_cache(maxsize=None)
    def pack(name):
        with Image.open(BytesIO(theme.read(name))) as im:
            if im.size==(14,16) and name=='sfx2/res/symphony/open_more.png':
                canvas = Image.new('RGBA',(16,16))
                canvas.paste(im.convert('RGBA'),(1,0))
                im = canvas
            if im.size!=(16,16):
                raise ValueError(('toolbar icon dimensions',name,im.size))
            data = im.convert('RGBA')
            pixels = list(map(ink,data.get_flattened_data() if hasattr(data,'get_flattened_data')
                              else data.getdata()))
        return bytes(16*a+b for a,b in zip(pixels[::2],pixels[1::2]))

    def image(command):
        key = command.removeprefix('.uno:').split('?',1)[0]
        name = 'cmd/sc_'+key.lower()+'.png'
        visited = set()
        while name in links:
            if name in visited:
                raise ValueError(('cyclic Colibre alias',name))
            visited.add(name)
            name = links[name]
        if name not in theme.NameToInfo and key in CUSTOM:
            return None
        return pack(name)
    return image


def generate(package, icons):
    root = package/'share'
    fixed = json.loads((icons/'toolbar251.json').read_text())
    # Keep the fixed palette's IDs and reuse their already cached pixmaps.
    # -1 denotes a custom control, -2-id a shared icon, >=0 an optional one.
    shared = {}
    for line in (icons/'toolbar251.hxx').read_text().splitlines():
        if line.startswith('{".uno:'):
            command,_,_,icon = json.loads('['+line[1:-2]+']')
            if icon<0 or shared.setdefault(command,icon)!=icon:
                raise ValueError(('inconsistent shared icon',command))
    if not shared:
        raise ValueError('no default toolbar icons')
    colors = (icons/'icons251.h').read_text().split('rgb251[15][3]=',1)[1].split(';',1)[0]
    inks = json.loads(colors.replace('{','[').replace('}',']'))
    if len(inks)!=15 or any(len(c)!=3 for c in inks):
        raise ValueError('unexpected palette')
    strings, pool, art = {}, bytearray(), {}
    def offset(value):
        if value not in strings:
            if not value or '\0' in value:
                raise ValueError(('invalid toolbar string',value))
            strings[value] = len(pool)
            pool.extend(value.encode()+b'\0')
        return strings[value]

    generic = labels(root,'Generic')
    bars, items = [], []
    with zipfile.ZipFile(root/'config/images_colibre.zip') as theme:
        image = compiler(theme,inks)
        for index,(module,commands) in enumerate(MODULES):
            names = {**generic, **labels(root,commands)}
            folder = root/'config/soffice.cfg/modules'/module/'toolbar'
            for file in sorted(folder.glob('*.xml')):
                if file.stem in fixed[module]:
                    continue
                first = len(items)
                boundary = 2
                for node in ET.parse(file).getroot():
                    if node.tag in (TOOL+'toolbarseparator',TOOL+'toolbarspace',TOOL+'toolbarbreak'):
                        if boundary!=2:
                            boundary = 2 if node.tag==TOOL+'toolbarbreak' else 1
                        continue
                    if node.tag!=TOOL+'toolbaritem':
                        raise ValueError((file,node.tag))
                    if node.get(TOOL+'visible')=='false':
                        continue
                    cmd = node.attrib[HREF]
                    if not cmd.startswith('.uno:') or not cmd.isascii():
                        raise ValueError((file,cmd))
                    title = 'Media Playback' if cmd=='.uno:AVMediaToolBox' else names[cmd]
                    label = title.replace('~~','\x01').replace('~','').replace('\x01','~')
                    # An existing artwork file does not make a record
                    # position field into a push button.
                    if cmd in ('.uno:AbsoluteRecord','.uno:ScalingFactor','.uno:RecTotal',
                               '.uno:JumpToSpecificPage','.uno:MailMergeCurrentEntry','.uno:MailMergeExcludeEntry'):
                        icon = -1
                    elif cmd in shared:
                        icon = -2-shared[cmd]
                    else:
                        packed = image(cmd)
                        icon = -1 if packed is None else art.setdefault(packed,len(art))
                    items.append((offset(cmd),offset(label),icon,boundary))
                    boundary = 0
                if len(items)!=first:
                    bars.append((index,offset(file.stem),first,len(items)-first))
    if not bars or len(pool)>65535 or len(items)>65535 or len(art)>32767:
        raise ValueError(('toolbar catalog overflow or empty',len(pool),len(items),len(art)))
    yield '// Generated by toolbar-catalog251.py. All strings are UTF-8.'
    yield 'struct ExtraBar251 { unsigned short module,name,first,count; };'
    yield 'struct ExtraItem251 { unsigned short command,label; short icon,boundary; };'
    for kind,name,rows in [('ExtraBar251','extraBars251',bars), ('ExtraItem251','extraItems251',items),
                           ('unsigned char','extraBits251',art)]:
        yield 'static const '+kind+' '+name+'[]'+('[128]' if rows is art else '')+'={'
        for row in rows:
            yield '{'+','.join(map(str,row))+'},'
        yield '};'
    yield 'static const char extraText251[]='
    for i in range(0,len(pool),48):
        yield '"'+''.join(chr(b) if 32<=b<127 and b not in (34,63,92) else '\\%03o'%b
                           for b in pool[i:i+48])+'"'
    yield ';'


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    parser.add_argument('icons',type=Path)
    args = parser.parse_args()
    print('\n'.join(generate(args.package,args.icons)))
