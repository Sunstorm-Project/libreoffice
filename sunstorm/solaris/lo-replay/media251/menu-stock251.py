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
        count = len(children) if item.tag==ns+'menu' else 255
        if len(children)>=255:
            raise ValueError('oversize submenu')
        bits = ' | '.join('css::ui::ItemStyle::'+styles[s] for s in style.split('+')) if style else '0'
        rows.append((add(command.encode()),count,flags.setdefault(bits,len(flags))))
        for child in children:
            visit(child)
    for project,module in [('sw','swriter'),('sc','scalc'),('sd','sdraw')]:
        data = (src/project/'uiconfig'/module/'menubar/menubar.xml').read_bytes()
        root = ET.fromstring(data)
        if (root.tag!=ns+'menubar' or root.attrib!={ns+'id':'menubar'} or not len(root)
                or any(item.tag!=ns+'menu' for item in root)):
            raise ValueError(('review menubar',module))
        first, start = len(rows), len(tokens)
        for child in root:
            visit(child)
        # Reuse command spellings while retaining exact XML including escapes.
        for part in re.split(rb'(?<=menu:id=")([^"]*)',data):
            if part:
                tokens.append(add(part))
        if b''.join(pool[i:pool.index(0,i)] for i in tokens[start:])!=data:
            raise ValueError('menu replay differs')
        bars.append((len(data),start,len(tokens),first,len(root)))
    if (len({b[0] for b in bars})!=len(bars) or
            max(len(pool),len(tokens),len(rows),*(b[0] for b in bars))>=65533):
        raise ValueError('review menu table bounds')
    lines = ['constexpr char stockText251[] =']
    lines.extend('    '+json.dumps(k.decode())[:-1]+r'\000"' for k in offsets)
    lines += [';', 'constexpr sal_uInt16 stockTokens251[] = {']
    lines.extend('    '+','.join(map(str,tokens[i:i+20]))+',' for i in range(0,len(tokens),20))
    lines += ['};','constexpr sal_Int16 stockStyles251[] = {'+', '.join(flags)+'};',
              'struct StockRow251 { sal_uInt16 command; unsigned char children, style; };',
              'constexpr StockRow251 stockRows251[] = {']
    lines.extend('    {%s,%s,%s},'%row for row in rows)
    lines += ['};','struct StockBar251 { sal_uInt16 bytes, begin, end, first, count; };',
              'constexpr StockBar251 stockBars251[] = {']
    lines.extend('    {%d,%d,%d,%d,%d},'%bar for bar in bars)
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
    text = once(text,'        std::string ids;', '''        std::string ids;
        bool installed = false;
        const char* commands() const { return installed ? stockText251 : ids.c_str(); }''')
    text = once(text,'const std::string& ids','const char* ids',3)
    text = once(text,'ids.c_str() +','ids +',2)
    text = once(text,'rows->ids)', 'rows->commands())',3)
    text = once(text,'            auto& ids = rows->ids;', '''            assert(!rows->installed);
            auto& ids = rows->ids;''')
    build, match = Path(__file__).with_suffix('.inc').read_text().split('// Stream reader\n')
    text = once(text,'    bool compact()',build+'    bool compact()')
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
