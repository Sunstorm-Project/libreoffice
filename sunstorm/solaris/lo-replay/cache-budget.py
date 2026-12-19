"""Set SS2 schema defaults and charge retained storage in the VCL layout caches."""
from pathlib import Path
import re
import sys

schema = 'officecfg/registry/schema/org/openoffice/Office/Common.xcs'
glyphs = 'vcl/source/gdi/impglyphitem.cxx'
runs = 'vcl/source/text/TextLayoutCache.cxx'
fonts = 'vcl/source/font/fontcache.cxx'
limits = {'GlyphsCacheSize': (20000000, 262144), 'TextRunsCacheSize': (100000, 24576),
          'GraphicMemoryLimit': (300000000, 1048576)}


def defaults(xml):
    # Patch only schema defaults. Keep policy, user and installation updates intact.
    for name, (old, new) in limits.items():
        pattern = r'(<prop oor:name="'+name+r'"[^>]*>(?:(?!</prop>).)*?<value>)'+str(old)+r'(?=</value>)'
        xml, count = re.subn(pattern, lambda match: match[1]+str(new), xml, flags=re.S)
        if count != 1:
            raise ValueError((name, count))
    return xml


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def adapt(root):
    sources = {f: (root/f).read_text() for f in (schema, glyphs, runs, fonts)}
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
