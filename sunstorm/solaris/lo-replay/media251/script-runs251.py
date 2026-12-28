# SPDX-License-Identifier: MPL-2.0
"""Share script analysis, retain actual text for shaping and bound per-run work."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review text layout near '+old[:72])
    return text.replace(old,new)


def scripts(text):
    # The cache contains only the run list. No glyphs, offsets into the
    # original buffer, language, font or shaping decisions are shared.
    anchor = 'TextLayoutCache::TextLayoutCache('
    text = replace(text,anchor,'''// Only Latin can be strong in these ranges. ScriptRun treats nonspacing
// marks as inherited and leaves a run without a strong script Common.
// A zero result means that the full ScriptRun analysis is required.
static int singleRun251(const sal_Unicode* p, int length)
{
    bool latin = false;
    for (int i = 0; i < length; ++i)
    {
        const auto c = p[i];
        if (c < 128)
            latin |= (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
        else if (c <= 0x17f)
            latin |= c == 0xaa || c == 0xba || (c >= 0xc0 && c != 0xd7 && c != 0xf7);
        else if (!(c >= 0x300 && c <= 0x36f) && !(c >= 0x2010 && c <= 0x2027)
                 && c != 0x20ac)
            return 0;
    }
    return length > 0 ? 1 + latin : 0;
}

'''+anchor)
    anchor = '    vcl::ScriptRun aScriptRun'
    text = replace(text,anchor,'''    if (int simple = singleRun251(pStr, nEnd))
    {
        runs.emplace_back(0, nEnd, simple == 2 ? USCRIPT_LATIN : USCRIPT_COMMON);
        return;
    }
'''+anchor)
    key = '''// Bound classification on cache hits. Long strings keep their original
// hash and full comparison even when a miss needs only a single run.
struct ScriptKey251
{
    OUString text;
    int run = 0;

    explicit ScriptKey251(const OUString& value)
    {
        const int length = value.getLength();
        if (length <= 64)
            if (int simple = singleRun251(value.getStr(), length))
                run = 2 * length + (simple - 1);
        if (!run)
            text = value;
    }

    struct Hash
    {
        size_t operator()(const ScriptKey251& key) const
        {
            return key.run ? size_t(key.run) : FirstCharsStringHash{}(key.text);
        }
    };

    bool operator==(const ScriptKey251& rhs) const
    {
        return run == rhs.run && (run || FastStringCompareEqual{}(text, rhs.text));
    }
};

'''
    text = replace(text,'struct TextLayoutCacheCost',key+'struct TextLayoutCacheCost')
    text = replace(text,'keyBytes(const OUString& key)','keyBytes(const ScriptKey251& key)')
    text = replace(text,'size_t(key.getLength())','size_t(key.text.getLength())')
    text = replace(text,'2 * sizeof(OUString)','2 * sizeof(ScriptKey251)')
    text = replace(text,'''o3tl::lru_map<OUString, std::shared_ptr<const TextLayoutCache>, FirstCharsStringHash,
                          FastStringCompareEqual, TextLayoutCacheCost>''',
                   '''o3tl::lru_map<ScriptKey251, std::shared_ptr<const TextLayoutCache>,
                          ScriptKey251::Hash, std::equal_to<ScriptKey251>, TextLayoutCacheCost>''')
    text = replace(text,'auto it = cache.find(rString);',
                   'ScriptKey251 key(rString);\n        auto it = cache.find(key);')
    return replace(text,'cache.insert({ rString, ret });','cache.admitLayout251({ std::move(key), ret });')


def fonts(text):
    text = replace(text,'''    if ((rA.maTargetName.indexOf(vcl::font::FontSelectPattern::FEAT_PREFIX)
         != -1 ||
         rB.maTargetName.indexOf(vcl::font::FontSelectPattern::FEAT_PREFIX)
         != -1) && rA.maTargetName != rB.maTargetName)''',
                   '''    if (rA.maTargetName != rB.maTargetName &&
        (rA.maTargetName.indexOf(vcl::font::FontSelectPattern::FEAT_PREFIX) != -1 ||
         rB.maTargetName.indexOf(vcl::font::FontSelectPattern::FEAT_PREFIX) != -1))''')
    first = text.index('            struct limit_exception : public std::exception {};')
    stop = text.index('            catch (limit_exception&) {}', first)
    body = text[text.index('                maFontInstanceList.remove_if',first):stop]
    if not body.endswith('            }\n'):
        raise ValueError('review font eviction loop')
    body = replace(body.removesuffix('            }\n'), 'throw limit_exception();', 'return false;')
    # Continue walking the LRU after reaching the limit without touching
    # any more instances. Preserve the order of removal and bound cleanup.
    return (text[:first]+'            // Avoid unwinding through the font cache on normal eviction.\n'
            + '\n'.join(row[4:] for row in body.splitlines())
            + text[stop+len('            catch (limit_exception&) {}'):])


def directions(text):
    # Preserve the original state machine. Its only distinction among
    # weak and neutral characters is that none change the direction.
    return replace(text, '        switch (u_charDirection(o3tl::iterateCodePoints(text, &index)))',
                   """        UCharDirection property;
        const auto c = text[index];
        if (c < 128)
        {
            ++index;
            if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')))
                continue;
            property = U_LEFT_TO_RIGHT;
        }
        else
            property = u_charDirection(o3tl::iterateCodePoints(text, &index));
        switch (property)""")


def layout(text):
    # Keep shaping and character positions intact. These decisions are
    # per glyph, including glyphs returned from a previous layout.
    text = replace(text, """                sal_UCS4 aChar
                    = rArgs.mrStr.iterateCodePoints(&o3tl::temporary(sal_Int32(nCharPos)), 0);

                if (u_isUWhiteSpace(aChar))""",
                   "                if (spacing251(rArgs.mrStr, nCharPos))")
    check = 'u_charType(aCurrChar) != U_PRIVATE_USE_CHAR'
    if text.count(check) != 2:
        raise ValueError('review missing glyph paths')
    text = text.replace(check, '!privateUse251(aCurrChar)')
    text = replace(text, 'struct SubRun', """static bool spacing251(const OUString& text, sal_Int32 index)
{
    const auto unit = text[index];
    if (unit <= 0xff)
        return unit == 0x20 || (unit >= 9 && unit <= 13) || unit == 0x85 || unit == 0xa0;
    return u_isUWhiteSpace(text.iterateCodePoints(&index, 0));
}

static bool privateUse251(sal_UCS4 c)
{
    return c >= 0xe000 && u_charType(c) == U_PRIVATE_USE_CHAR;
}

struct SubRun""")
    text = replace(text,'#include <set>','#include <set>\n#include <span>')
    text = replace(text,'    ParseFeatures(rFontSelData.maTargetName);',
                   '''    if (rFontSelData.maTargetName.indexOf(vcl::font::FeaturePrefix) != -1)
        ParseFeatures(rFontSelData.maTargetName);''')
    a = text.index('            hb_language_t oHbLanguage = nullptr;')
    b = text.index('            hb_buffer_set_language(pHbBuffer, oHbLanguage);',a)
    body = text[text.index('            if (!msLanguage.isEmpty())',a):b].rstrip()
    text = text[:a]+'''            if (!languageReady)
            {
                languageReady = true;
'''+ '\n'.join('    '+line for line in body.splitlines())+'''
            }
'''+text[b:]
    text = replace(text,'    std::vector<SubRun> aSubRuns;', '''    std::vector<SubRun> aSubRuns;
    hb_language_t oHbLanguage = nullptr;
    bool languageReady = false;''')
    text = replace(text,'''        if (isGraphite)
        {
            hb_script_t aScript = hb_icu_script_to_script(pTextLayout->runs[k].nCode);
            aSubRuns.push_back({ nBidiMinRunPos, nBidiEndRunPos, aScript, bRightToLeft ? HB_DIRECTION_RTL : HB_DIRECTION_LTR });
        }''',
                   '''        SubRun aSingleRun;
        std::span<SubRun> active;
        // A horizontal run contained in a single script needs no vector.
        // Graphite already shapes the entire bidi range as a single run.
        if (isGraphite || (!(rArgs.mnFlags & SalLayoutFlags::Vertical)
                           && nCurrentPos < nBidiEndRunPos && k < pTextLayout->runs.size()
                           && nBidiEndRunPos <= pTextLayout->runs[k].nEnd))
        {
            hb_script_t aScript = hb_icu_script_to_script(pTextLayout->runs[k].nCode);
            aSingleRun = { nBidiMinRunPos, nBidiEndRunPos, aScript,
                       bRightToLeft ? HB_DIRECTION_RTL : HB_DIRECTION_LTR };
            active = { &aSingleRun, 1 };
        }''')
    text = replace(text,'''        }

        // RTL subruns should be reversed to ensure that final glyph order is
        // correct.
        if (bRightToLeft)
            std::reverse(aSubRuns.begin(), aSubRuns.end());

        for (const auto& aSubRun : aSubRuns)''',
                   '''            if (bRightToLeft)
                std::reverse(aSubRuns.begin(), aSubRuns.end());
            active = aSubRuns;
        }

        for (const auto& aSubRun : active)''')
    conversion = 'hb_icu_script_to_script(pTextLayout->runs[k].nCode)'
    if text.count(conversion) != 2:
        raise ValueError('review script conversions')
    text = text.replace(conversion, 'scriptTag251(pTextLayout->runs[k].nCode)')
    text = replace(text, 'struct SubRun', '''static hb_script_t scriptTag251(UScriptCode code)
{
    if (code == USCRIPT_LATIN)
        return HB_SCRIPT_LATIN;
    if (code == USCRIPT_COMMON)
        return HB_SCRIPT_COMMON;
    return hb_icu_script_to_script(code);
}

struct SubRun''')
    return replace(text,'''(hb_glyph_info_get_glyph_flags(&pHbGlyphInfos[i])
                        & HB_GLYPH_FLAG_SAFE_TO_INSERT_TATWEEL)''',
                   '(eHbGlyphFlags & HB_GLYPH_FLAG_SAFE_TO_INSERT_TATWEEL)')


def apply(src, generated):
    here = Path(__file__).resolve().parent
    budget = runpy.run_path(str(here.parent/'cache-budget.py'))
    storage = runpy.run_path(str(here/'layout-storage251.py'))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for key in ('schema','runs','fonts','glyphs','lru','glyph_header'):
            name = budget[key]
            (root/name).parent.mkdir(parents=True,exist_ok=True)
            (root/name).write_bytes((src/name).read_bytes())
        budget['adapt'](root)
        index = runpy.run_path(str(here/'layout-index251.py'))
        font = runpy.run_path(str(here.parent/'font-demand.py'))
        index['install'](root,generated,budget,font,True)
        glyphs = generated/'impglyphitem.cxx'
        glyphs.write_text(directions(glyphs.read_text()))
        for key,edit in (('runs',scripts),('fonts',fonts)):
            name = budget[key]
            (generated/Path(name).name).write_text(edit((root/name).read_text()))
    upstream = (src/'vcl/source/gdi/CommonSalLayout.cxx').read_text()
    (generated/'CommonSalLayout.cxx').write_text(storage['share'](layout(storage['transform'](upstream))))


if __name__ == '__main__':
    apply(*map(Path,sys.argv[1:]))
