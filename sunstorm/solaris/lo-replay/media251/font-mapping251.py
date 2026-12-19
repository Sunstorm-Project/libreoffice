"""Share the read-only Solaris font mapping between FreeType and HarfBuzz."""
from pathlib import Path
import sys

header = 'vcl/inc/unx/freetype_glyphcache.hxx'
unit = 'vcl/unx/generic/glyphs/freetype_glyphcache.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def span(text, first, end, required, replacement):
    a = text.index(first)
    b = text.index(end, a)
    if required not in text[a:b]:
        raise ValueError(required)
    return once(text, text[a:b], replacement)


def declarations(s):
    s = once(s, '#include <glyphid.hxx>', '''#include <glyphid.hxx>
#include <memory>
struct FontMapping251;''')
    s = span(s, '    bool                    Map();', '    const OString&',
             'GetFileSize()', '    std::shared_ptr<FontMapping251> Map();\n')
    s = span(s, '    unsigned char*   mpFileMap;', '};', 'mnHandle;',
             '''    std::weak_ptr<FontMapping251> mxMapping;
    int mnLangBoost;
''')
    return once(s, '    FontAttributes  maDevFontAttributes;', '''    FontAttributes  maDevFontAttributes;
    std::shared_ptr<FontMapping251> mxFaceMapping;''')


mapping = r'''struct FontMapping251 final
{
    unsigned char* data = nullptr;
    int size = 0;
    intptr_t handle = 0;
    ~FontMapping251()
    {
        if (data)
            wrap_munmap(data, size, handle);
    }
};

std::shared_ptr<FontMapping251> FreetypeFontFile::Map()
{
    if (auto live = mxMapping.lock())
        return live;
    auto mapping = std::make_shared<FontMapping251>();
    const char* path = maNativeFileName.getStr();
    int fd, used;
    int file = sscanf(path, "/:FD:/%d%n", &fd, &used) == 1 && !path[used]
        ? wrap_dup(fd) : wrap_open(path, O_RDONLY, 0);
    if (file < 0)
    {
        SAL_WARN("vcl.unx.freetype", "Cannot open font " << maNativeFileName);
        return {};
    }
    comphelper::ScopeGuard closeFile([file] { wrap_close(file); });
    struct stat st;
    // Both the SPARC FreeType length and the original file API are signed.
    if (wrap_fstat(file, &st) < 0 || st.st_size <= 0 || st.st_size > INT_MAX)
    {
        SAL_WARN("vcl.unx.freetype", "Invalid font length for " << maNativeFileName);
        return {};
    }
    mapping->size = static_cast<int>(st.st_size);
    auto data = wrap_mmap(mapping->size, file, &mapping->handle);
    if (data == MAP_FAILED)
    {
        SAL_WARN("vcl.unx.freetype", "Cannot map font " << maNativeFileName);
        return {};
    }
    mapping->data = static_cast<unsigned char*>(data);
    mxMapping = mapping;
    return mapping;
}

'''

blob = '''hb_blob_t* CreateHbBlob(FreetypeFontFile* pFontFile)
{
    auto mapping = pFontFile->Map();
    if (!mapping)
        return hb_blob_get_empty();
    // A referenced table can outlive the original face and the VCL manager.
    using Owner = std::shared_ptr<FontMapping251>;
    return hb_blob_create(reinterpret_cast<const char*>(mapping->data), mapping->size,
                          HB_MEMORY_MODE_READONLY, new Owner(mapping),
                          [](void* p) { delete static_cast<Owner*>(p); });
}
'''


def implementation(s):
    s = once(s, '#include <algorithm>', '''#include <algorithm>
#include <climits>
#include <comphelper/scopeguard.hxx>''')
    s = span(s, '    mpFileMap( nullptr ),', '\n{', 'mnHandle( 0 )', '    mnLangBoost( 0 )')
    s = span(s, 'bool FreetypeFontFile::Map()', 'FreetypeFontInfo::FreetypeFontInfo(',
             'wrap_munmap(', mapping)
    s = span(s, '    if (!maFaceFT && mpFontFile->Map())', '        if (maFaceFT && mnFaceVariation)',
             'FT_New_Memory_Face', '''    if (!maFaceFT)
    {
        if (auto mapping = mpFontFile->Map())
        {
            FT_Face face = nullptr;
            if (FT_New_Memory_Face(aLibFT, mapping->data, mapping->size, mnFaceNum, &face) == FT_Err_Ok)
            {
                if (face->num_glyphs > 0)
                {
                    maFaceFT = face;
                    mxFaceMapping = std::move(mapping);
                }
                else
                    FT_Done_Face(face);
            }
        }

''')
    s = once(s, '        mpFontFile->Unmap();', '        mxFaceMapping.reset();')
    s = span(s, 'hb_blob_t* CreateHbBlob(', '\n}\n\nhb_face_t* FreetypeFontFace::GetHbFace',
             'hb_blob_create_from_file', blob)
    s = once(s, '''        FT_Face aFaceFT = mpFreetypeFontInfo->GetFaceFT();
        sal_uInt32 nFaceVariation = mpFreetypeFontInfo->GetFontFaceVariation();
        if (!(aFaceFT && nFaceVariation))''', '''        sal_uInt32 nFaceVariation = mpFreetypeFontInfo->GetFontFaceVariation();
        if (!nFaceVariation)
            return *mxVariations;
        FT_Face aFaceFT = mpFreetypeFontInfo->GetFaceFT();
        comphelper::ScopeGuard release([this] { mpFreetypeFontInfo->ReleaseFaceFT(); });
        if (!aFaceFT)''')
    s = once(s, '''        if (nFaceVariation <= pFtMMVar->num_namedstyles)''',
             '''        comphelper::ScopeGuard freeAxes([pFtMMVar] { dlFT_Done_MM_Var(aLibFT, pFtMMVar); });
        if (nFaceVariation <= pFtMMVar->num_namedstyles)''')
    return once(s, '\n        dlFT_Done_MM_Var(aLibFT, pFtMMVar);\n    }', '\n    }')


def prepare(src, out):
    h = out/'unx/freetype_glyphcache.hxx'
    h.parent.mkdir()
    h.write_text(declarations((src/header).read_text()))
    (out/'freetype_glyphcache.cxx').write_text(implementation((src/unit).read_text()))


if __name__ == '__main__':
    prepare(*map(Path, sys.argv[1:]))
