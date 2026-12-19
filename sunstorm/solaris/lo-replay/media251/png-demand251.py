"""Give the Solaris native core a scoped PNG export provider."""
from pathlib import Path
import re
import sys


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def adapt(s):
    s = once(s, '#include <png.h>', '#include "png-api251.hxx"\n#include <osl/module.hxx>')
    a = s.index('static void lclWriteStream(')
    b = s.index('static void writeFctlChunk(', a)
    if 'pStream->WriteBytes(pData, pDataSize)' not in s[a:b]:
        raise ValueError('changed PNG output callback')
    s = s[:a] + '''static void pngAnchor251() {}

static bool write251(void* target, png_bytep data, png_size_t size)
{
    return static_cast<SvStream*>(target)->WriteBytes(data, size) == size;
}

''' + s[b:]
    s = once(s, 'static bool pngWrite(SvStream&', 'static bool pngWrite(const PngApi251& api, SvStream&')
    s = once(s, 'if (!pngWrite(aStream,', 'if (!pngWrite(api, aStream,')
    s = once(s, '    png_set_write_fn(pPng, &rStream, lclWriteStream, nullptr);',
             '    PngSink251 sink{ &rStream, write251 };\n    api.attach(pPng, &sink);')
    s = once(s, '    if (setjmp(png_jmpbuf(pPng)))', '''    auto* jump = api.png_set_longjmp_fn(pPng, longjmp, sizeof(jmp_buf));
    if (!jump)
    {
        api.png_destroy_write_struct(&pPng, &pInfo);
        return false;
    }
    if (setjmp(*jump))''')
    s = once(s, '                assert(false);\n                return false;',
             '                assert(false);\n                api.png_destroy_write_struct(&pPng, &pInfo);\n                return false;')
    s = once(s, '''                          bTranslucent, {}))
                return false;''', '''                          bTranslucent, {}))
            {
                api.png_destroy_write_struct(&pPng, &pInfo);
                return false;
            }''')
    s = re.sub(r'(?<![.\w])(png_\w+)\(', r'api.\1(', s)
    return once(s, '    return pngWrite(mrStream,', '''    if (rGraphic.IsNone())
        return false;
    osl::Module provider;
    if (!provider.loadRelative(pngAnchor251, "libsstpngwrite.so", SAL_LOADMODULE_NOW))
    {
        SAL_WARN("vcl.filter", "Unable to load libsstpngwrite.so");
        return false;
    }
    auto factory = reinterpret_cast<PngFactory251>(provider.getFunctionSymbol("sunstorm_png_write_v1"));
    const auto* api = factory ? factory() : nullptr;
    if (!api)
    {
        SAL_WARN("vcl.filter", "Missing PNG write interface v1");
        return false;
    }
    return pngWrite(*api, mrStream,''')

if __name__ == '__main__':
    root = Path(sys.argv[1])
    src = (root/'vcl/source/filter/png/PngImageWriter.cxx').read_text()
    if 'png_set_compression_mem_level(pPng, 5)' not in src:
        raise ValueError('apply save-memory.py first')
    Path('PngImageWriter251.cxx').write_text(adapt(src))
    p = Path('libvcllo.native')
    p.write_text(once(p.read_text(), '/tmp/check/workdir/CxxObject/vcl/source/filter/png/PngImageWriter.o',
                      str(Path('PngImageWriter251.o').resolve())))
