"""Compare original and overlaid font deduplication using real Fontconfig."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

ops = runpy.run_path(str(Path(__file__).resolve().parent.parent/'font-demand.py'))
old = (Path(sys.argv[1])/ops['fonts']).read_text()
new = ops['discover'](old)


def extract(source):
    start = source.index('    int compareFontNames(')
    return source[start:source.index('\n}', source.index('    bool isPreviouslyDuplicateOrObsoleted(', start))]


code = r'''
#include <fontconfig/fontconfig.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <vector>
static unsigned copies;
static FcPattern* counted(FcPattern const* pattern) {
    ++copies;
    return FcPatternDuplicate(pattern);
}
static unsigned probes;
#define FcPatternGetInteger(...) (++probes, FcPatternGetInteger(__VA_ARGS__))
#define FcPatternGetString(...) (++probes, FcPatternGetString(__VA_ARGS__))
#define FcPatternDuplicate counted
namespace original {
''' + extract(old) + '''
}
namespace candidate {
''' + extract(new) + r'''
}
#undef FcPatternDuplicate
#undef FcPatternGetString
#undef FcPatternGetInteger
static void order(FcFontSet* set) {
    if (set->nfont == 0) {
        candidate::sortFaces251(set);
        return;
    }
    std::vector<FcPattern*> expected(set->fonts, set->fonts+set->nfont);
    probes = 0;
    std::stable_sort(expected.begin(), expected.end(), original::SortFont());
    const unsigned baseline = probes;
    probes = 0;
    candidate::sortFaces251(set);
    assert(probes == (set->nfont < 2 ? 0u : unsigned(2*set->nfont)));
    assert(std::equal(expected.begin(), expected.end(), set->fonts));
    std::printf("%d entries, %u original and %u candidate ordering probes\n",
                set->nfont, baseline, probes);
}
static FcPattern* make(int mask, int style) {
    auto* p = FcPatternCreate();
    assert(p);
    auto str = [&](const char* key, const char* value) {
        assert(FcPatternAddString(p, key, reinterpret_cast<const FcChar8*>(value)));
    };
    str(FC_FAMILY, "Test");
    if (style & 1) str(FC_STYLE, "Italic");
    if (style & 2) str(FC_FAMILY, "Other");
    if (style & 4) assert(FcPatternAddInteger(p, FC_WEIGHT, 140));
    if (mask & 1) str(FC_FILE, style ? "fileA" : "fileB");
    if (mask & 2) {
        FcCharSet* chars = FcCharSetCreate();
        assert(FcCharSetAddChar(chars, 65+style));
        assert(FcPatternAddCharSet(p, FC_CHARSET, chars));
        FcCharSetDestroy(chars);
    }
    if (mask & 4) str(FC_CAPABILITY, "caps");
    if (mask & 8) assert(FcPatternAddInteger(p, FC_FONTVERSION, 100+style));
    if (mask & 16) assert(FcPatternAddInteger(p, FC_INDEX, style));
    if (mask & 32) {
        FcLangSet* langs = FcLangSetCreate();
        assert(FcLangSetAdd(langs, reinterpret_cast<const FcChar8*>("en")));
        assert(FcPatternAddLangSet(p, FC_LANG, langs));
        FcLangSetDestroy(langs);
    }
    if (mask & 64) str(FC_POSTSCRIPT_NAME, "name");
    return p;
}
static unsigned trials;
static void compare(FcFontSet* set, int i) {
    bool expected = original::isPreviouslyDuplicateOrObsoleted(set, i);
    auto before = copies;
    bool result = candidate::isPreviouslyDuplicateOrObsoleted(set, i);
    assert(result == expected && copies == before);
    ++trials;
}
int main(int argc, char** argv) {
    assert(argc > 1);
    FcFontSet* fonts = FcFontSetCreate();
    for (int i=1; i<argc; ++i) {
        int count = 0;
        auto* face = FcFreeTypeQuery(reinterpret_cast<const FcChar8*>(argv[i]), 0, nullptr, &count);
        assert(face && count == 1 && FcFontSetAdd(fonts, face));
    }
    // Exercise the app and system sets, including equal versions.
    for (int i=0; i<argc-1; ++i)
        assert(FcFontSetAdd(fonts, FcPatternDuplicate(fonts->fonts[i])));
    order(fonts);
    for (int i=0; i<fonts->nfont; ++i) compare(fonts, i);
    std::printf("%d real entries, %u original temporary copies, zero candidate copies\n",
                fonts->nfont, copies);
    FcFontSetDestroy(fonts);
    // Query faces again through a serialized directory cache. FcCacheCopySet
    // keeps the cache-backed patterns, unlike a deep pattern copy.
    FcConfig* config = FcConfigCreate();
    assert(FcConfigParseAndLoad(config, reinterpret_cast<const FcChar8*>(getenv("TEST_CONF")), FcTrue));
    const auto* dir = reinterpret_cast<const FcChar8*>(getenv("TEST_FONT_DIR"));
    auto* cache = FcDirCacheRead(dir, FcTrue, config);
    assert(cache);
    FcDirCacheUnload(cache);
    FcChar8* filename = nullptr;
    cache = FcDirCacheLoad(dir, config, &filename);
    assert(cache && filename && FcCacheNumFont(cache) == argc-1);
    FcStrFree(filename);
    auto* disk = FcCacheCopySet(cache);
    assert(disk && disk->nfont == argc-1);
    order(disk);
    for (int i=0; i<disk->nfont; ++i) {
        compare(disk, i);
        FcPattern* pair[] = {disk->fonts[i], FcPatternDuplicate(disk->fonts[i])};
        FcFontSet mixed{2,2,pair};
        compare(&mixed, 1);
        std::swap(pair[0],pair[1]);
        compare(&mixed, 1);
        FcPatternDestroy(pair[0]);
    }
    FcFontSetDestroy(disk);
    FcDirCacheUnload(cache);
    FcConfigDestroy(config);
    for (int i=0; i<128; ++i) {
        FcPattern* pair[2] = {make(i, 0), nullptr};
        FcFontSet set{2,2,pair};
        for (int j=0; j<128; ++j) {
            for (int style : {0, 1+(i+j)%7}) {
                pair[1] = make(j, style);
                compare(&set, 1);
                std::swap(pair[0], pair[1]);
                compare(&set, 1);
                std::swap(pair[0], pair[1]);
                FcPatternDestroy(pair[1]);
            }
        }
        FcPatternDestroy(pair[0]);
    }
    auto* varied = FcFontSetCreate();
    order(varied);
    for (int i=0; i<513; ++i) {
        auto* face = FcPatternCreate();
        if (i%5) assert(FcPatternAddString(face, FC_FAMILY,
            reinterpret_cast<const FcChar8*>(i%3 ? "A" : "a")));
        if (i%7) assert(FcPatternAddInteger(face, FC_FONTVERSION, (i%11)-5));
        assert(FcFontSetAdd(varied, face));
        if (i==0) order(varied);
    }
    order(varied);
    FcFontSetDestroy(varied);
    FcFini();
    std::printf("%u comparisons passed\n", trials);
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'test'
    flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'fontconfig'], text=True))
    subprocess.run(['c++', '-std=c++17', '-O2', '-x', 'c++', '-', '-o', exe, *flags],
                   input=code, text=True, check=True)
    import os
    import shutil
    fonts = Path(d)/'fonts'
    fonts.mkdir()
    for path in Path(sys.argv[2]).glob('*.ttf'):
        shutil.copyfile(path, fonts/path.name)
    (Path(d)/'test.conf').write_text('<fontconfig><cachedir>' + escape(d) +
                                     '/cache</cachedir></fontconfig>')
    subprocess.run([exe, *sorted(fonts.glob('*.ttf'))], check=True, cwd=d,
                   env=dict(os.environ, TEST_FONT_DIR=str(fonts), TEST_CONF=str(Path(d)/'test.conf')))
