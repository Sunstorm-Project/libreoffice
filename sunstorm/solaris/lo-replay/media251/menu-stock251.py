# SPDX-License-Identifier: MPL-2.0
"""Compile shipped menubars and a lossless comparison against the actual UNO input."""
from pathlib import Path
import json
import re
import sys
from xml.etree import ElementTree as ET

ns = '{http://openoffice.org/2001/menu}'
styles = {'text':'TEXT', 'radio':'RADIO_CHECK', 'image':'ICON'}


def once(text, old, new, n=1):
    if text.count(old)!=n:
        raise ValueError(('review menu reader',old))
    return text.replace(old,new)


def tables(src):
    pool = bytearray()
    offsets = {}
    def add(word):
        if not word.isascii() or b'\0' in word:
            raise ValueError('review menu encoding')
        if word not in offsets:
            offsets[word] = len(pool)
            pool.extend(word+b'\0')
        return offsets[word]
    add(b'')
    tokens, rows, bars = [], [], []
    flags = {}
    # Keep siblings contiguous for indexed UNO access. A zero branch
    # means a leaf. An empty popup still has its own nonzero branch.
    ranges = [(0,0)]
    def group(items):
        start = len(rows)
        branch = len(ranges)
        ranges.append((start,len(items)))
        rows.extend([None]*len(items))
        for i,item in enumerate(items):
            rows[start+i] = visit(item)
        return branch

    def visit(item):
        command = item.get(ns+'id','')
        style = item.get(ns+'style','')
        if (item.attrib.keys()-{ns+'id',ns+'style'} or item.tag not in
                (ns+'menu',ns+'menuitem',ns+'menuseparator') or
                bool(command) != (item.tag != ns+'menuseparator') or
                (not command and style)):
            raise ValueError(('unexpected menu row',item.tag,item.attrib))
        children = []
        if len(item):
            if (item.tag!=ns+'menu' or len(item)!=1 or item[0].tag!=ns+'menupopup'
                    or item[0].attrib):
                raise ValueError('unexpected popup')
            children = item[0]
        bits = ' | '.join('css::ui::ItemStyle::'+styles[s] for s in style.split('+')) if style else '0'
        return (add(command.encode()), group(children) if item.tag==ns+'menu' else 0,
                flags.setdefault(bits,len(flags)))
    for project,module in [('sw','swriter'),('sc','scalc'),('sd','sdraw')]:
        data = (src/project/'uiconfig'/module/'menubar/menubar.xml').read_bytes()
        root = ET.fromstring(data)
        if (root.tag!=ns+'menubar' or root.attrib!={ns+'id':'menubar'} or not len(root)
                or any(item.tag!=ns+'menu' for item in root)):
            raise ValueError(('review menubar',module))
        start = len(tokens)
        first = group(root)
        # Reuse command spellings while retaining exact XML including escapes.
        for part in re.split(rb'(?<=menu:id=")([^"]*)',data):
            if part:
                tokens.append(add(part))
        if b''.join(pool[i:pool.index(0,i)] for i in tokens[start:])!=data:
            raise ValueError('menu replay differs')
        bars.append((len(data),start,len(tokens),first))
    if (max(len(ranges),len(flags))>256 or len({b[0] for b in bars})!=len(bars) or
            max(len(pool),len(tokens),len(rows),*(b[0] for b in bars))>=65533):
        raise ValueError('review menu table bounds')
    lines = ['constexpr char stockText251[] =']
    lines.extend('    '+json.dumps(k.decode())[:-1]+r'\000"' for k in offsets)
    lines += [';', 'constexpr sal_uInt16 stockTokens251[] = {']
    lines.extend('    '+','.join(map(str,tokens[i:i+20]))+',' for i in range(0,len(tokens),20))
    lines += ['};','constexpr sal_Int16 stockStyles251[] = {'+', '.join(flags)+'};',
              'constexpr MenuSource251::Item stockRows251[] = {']
    lines.extend('    {%s,%s,%s},'%row for row in rows)
    lines += ['};','constexpr MenuSource251::Range stockRanges251[] = {']
    lines.extend('    {%s,%s},'%entry for entry in ranges)
    lines += ['};','constexpr MenuSource251 stockSource251{stockText251,stockStyles251,stockRows251,stockRanges251};',
              'struct StockBar251 { sal_uInt16 bytes, begin, end, branch; };',
              'constexpr StockBar251 stockBars251[] = {']
    lines.extend('    {%d,%d,%d,%d},'%bar for bar in bars)
    print('stock menus',len(rows),'rows',len(pool),'text bytes',len(tokens),'verification tokens')
    return '\n'.join(lines+['};',''])


def apply(src, reader, configuration):
    text = reader.read_text()
    text = once(text,'#include <xml/menudocumenthandler.hxx>', '''#include <xml/menudocumenthandler.hxx>
#include <com/sun/star/io/XInputStream.hpp>
#include <com/sun/star/io/XSeekable.hpp>
#include <com/sun/star/io/IOException.hpp>
#include <cstring>
#include <cstdio>
#include <cstdlib>''')
    text = once(text,'class MenuRows251 final',tables(src)+'class MenuRows251 final')
    text = once(text, 'static constexpr MenuSource251 source{};',
                'static constexpr MenuSource251 source{stockText251,stockStyles251,stockRows251,stockRanges251};')
    match = Path(__file__).with_suffix('.inc').read_text()
    text = once(text,'// Only the Solaris menubar',match+'\n// Only the Solaris menubar')
    reader.write_text(text)
    if configuration:
        code = configuration.read_text()
        code = once(code,'MenuConfiguration::MenuConfiguration(','''Reference<XIndexAccess> stockMenu251(const Reference<XInputStream>&);

MenuConfiguration::MenuConfiguration(''')
        marker = '    Reference< XParser > xParser = Parser::create( m_xContext );'
        code = once(code,marker,'''    try
    {
        auto root = stockMenu251(rInputStream);
        if (root.is())
            return root;
    }
    catch (const css::io::IOException& e)
    {
        throw WrappedTargetException(e.Message, Reference<XInterface>(), cppu::getCaughtException());
    }
    catch (const RuntimeException& e)
    {
        throw WrappedTargetException(e.Message, Reference<XInterface>(), cppu::getCaughtException());
    }
'''+marker)
        configuration.write_text(code)


if __name__=='__main__':
    apply(*map(Path,sys.argv[1:]))
