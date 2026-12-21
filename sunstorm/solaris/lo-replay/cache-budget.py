"""Set SS2 schema defaults and charge retained storage in the VCL layout caches."""
from pathlib import Path
from xml.parsers import expat
import sys

schema = 'officecfg/registry/schema/org/openoffice/Office/Common.xcs'
glyphs = 'vcl/source/gdi/impglyphitem.cxx'
runs = 'vcl/source/text/TextLayoutCache.cxx'
fonts = 'vcl/source/font/fontcache.cxx'
lru = 'include/o3tl/lru_map.hxx'
glyph_header = 'include/vcl/glyphitemcache.hxx'
# Keyed by schema path, never by property name alone. A policy override in
# component-data can have exactly the same group and property names.
settings = {
    'Cache/Font/GlyphsCacheSize': ('long', '20000000', '262144'),
    'Cache/Font/TextRunsCacheSize': ('long', '100000', '24576'),
    'Cache/GraphicManager/GraphicMemoryLimit': ('int', '300000000', '1048576'),
    'Cache/DrawingEngine/OLE_Objects': ('int', '200', '2'),
    'Cache/Writer/OLE_Objects': ('int', '20', '2'),
    'Drawinglayer/PaintBuffer': ('boolean', 'true', 'false'),
    'Drawinglayer/OverlayBuffer': ('boolean', 'true', 'false'),
}


def defaults(xml, *, staged=False):
    # Patch only the value spans. Serializing a whole XCD would change the
    # byte layout used later when separating on-demand configuration trees.
    data = xml.encode('utf-8')
    parser = expat.ParserCreate()
    stack, seen, edits = [], set(), {}
    schema_root = ['oor:data'] if staged else []
    component = schema_root + ['Common', 'component']

    def start(tag, attrs):
        if (stack == schema_root and tag == 'oor:component-schema'
                and attrs.get('oor:package') == 'org.openoffice.Office'
                and attrs.get('oor:name') == 'Common'):
            stack.append('Common')
        elif stack[:len(component)] == component and tag in ('group', 'prop'):
            stack.append(attrs.get('oor:name', ''))
            key = '/'.join(stack[len(component):])
            if key in settings:
                if (key in seen or tag != 'prop' or attrs.get('oor:type') != 'xs:'+settings[key][0]
                        or attrs.get('oor:nillable') != 'false'):
                    raise ValueError('unexpected cache property '+key)
                seen.add(key)
        else:
            if tag == 'value' and stack[:len(component)] == component:
                key = '/'.join(stack[len(component):])
                if key in seen:
                    _, old, new = settings[key]
                    offset = parser.CurrentByteIndex
                    prior = new if staged and data.startswith(f'<value>{new}</value>'.encode(), offset) else old
                    if key in edits or not data.startswith(f'<value>{prior}</value>'.encode(), offset):
                        raise ValueError('unexpected cache default '+key)
                    edits[key] = (offset+len('<value>'), len(prior), new.encode())
            stack.append(tag)

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda tag: stack.pop()
    try:
        parser.Parse(data, True)
    finally:
        parser.StartElementHandler = parser.EndElementHandler = None
    if edits.keys() != settings.keys():
        raise ValueError(('missing cache defaults', sorted(settings.keys()-edits.keys())))
    # Preserve the original fixed-extent registry padding from the three
    # memory limits, including when a preconfigured registry is restaged.
    padding = sum(n-len(value) for name, (_, n, value) in edits.items()
                  if settings[name][0] == 'long' or name.endswith('/GraphicMemoryLimit'))
    result = bytearray(data)
    for offset, size, replacement in reversed(edits.values()):
        result[offset:offset+size] = replacement
    return result.decode('utf-8') + (' '*padding if staged else '')


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def charge_keys(source):
    # Keep the upstream list, map and size invariant. A replacement retains
    # the original key even for comparators equating distinct representations.
    source = once(source, '    void addSize(const Value& value)', """    static size_t keyBytes(const Key& key)
    {
        if constexpr (requires { ValueSize::keyBytes(key); })
            return ValueSize::keyBytes(key);
        else
            return 0;
    }

    void addSize(const Key& key, const Value& value)""")
    source = once(source, 'this->mCurrentSize += ValueSize()(value);',
                  'this->mCurrentSize += ValueSize()(value) + keyBytes(key);')
    source = once(source, 'void removeSize(const Value& value)',
                  'void removeSize(const key_value_pair_t& item)')
    source = once(source, 'size_t itemSize = ValueSize()(value);',
                  'size_t itemSize = ValueSize()(item.second) + keyBytes(item.first);')
    for expr in ('mLruList.back()', 'item'):
        source = once(source, f'removeSize({expr}.second);', f'removeSize({expr});')
    source = once(source, 'removeSize(it->second);', 'removeSize(*it);')
    old = 'removeSize(i->second->second);\n            addSize(rPair.second);'
    if source.count(old) != 2 or source.count('addSize(rPair.second);') != 4:
        raise ValueError('Review LRU insertion and update paths')
    source = source.replace(old, 'removeSize(*i->second);\n            addSize(i->second->first, rPair.second);')
    return source.replace('addSize(rPair.second);', 'addSize(rPair.first, rPair.second);')


def adapt(root):
    sources = {f: (root/f).read_text() for f in (schema, glyphs, runs, fonts, lru, glyph_header)}
    sources[lru] = charge_keys(sources[lru])
    # Both copies share one immutable UTF-16 backing string. Count it once
    # per entry, including negative results and keys for paragraph slices.
    sources[glyph_header] = once(sources[glyph_header],
        '        size_t operator()(const SalLayoutGlyphs&) const;', '''
        static size_t keyBytes(const CachedGlyphsKey& key)
        {
            return size_t(key.text.getLength()) * sizeof(sal_Unicode);
        }
        size_t operator()(const SalLayoutGlyphs&) const;''')
    sources[runs] = once(sources[runs], 'struct TextLayoutCacheCost\n{', '''struct TextLayoutCacheCost
{
    static size_t keyBytes(const OUString& key)
    {
        return size_t(key.getLength()) * sizeof(sal_Unicode);
    }
''')
    sources[runs] = once(sources[runs], 'nTotalCost += cost(it->second);',
                         'nTotalCost += cost(it->second) + cost.keyBytes(it->first);')
    sources[schema] = defaults(sources[schema])
    sources[glyphs] = once(sources[glyphs], '    size_t cost = 0;', '''    // Both the LRU list and its lookup map own a key. Cached failures
    // retain both keys even when they have no glyph implementation.
    size_t cost = 2 * sizeof(CachedGlyphsKey) + sizeof(SalLayoutGlyphs);''')
    sources[glyphs] = once(sources[glyphs], 'impl->size() * sizeof(impl->front())',
                            'impl->capacity() * sizeof(impl->front())')
    sources[runs] = once(sources[runs], 'return item->runs.size() * sizeof(item->runs.front());',
                         '''return 2 * sizeof(OUString) + sizeof(item) + sizeof(*item)
               + item->runs.capacity() * sizeof(item->runs.front());''')
    sources[fonts] = once(sources[fonts], 'm_aBoundRectCache(3000)', 'm_aBoundRectCache(768)')
    sources[fonts] = once(sources[fonts], 'o3tl::IsRunningUnitTest() ? 1 : 50;',
                          'o3tl::IsRunningUnitTest() ? 1 : 24;')
    sources[fonts] = once(sources[fonts],
                          '// The cache limit is set by the rough number of characters needed to read your average Asian newspaper.',
                          '// Recompute older glyph bounds on demand on the small-memory port.')
    for file, source in sources.items():
        (root/file).write_text(source)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
