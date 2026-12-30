# SPDX-License-Identifier: MPL-2.0
"""Keep drawing, editing and spelling state out of the ELF initializer list."""
from hashlib import sha256
import re


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review desktop initializer', old))
    return text.replace(old, new)


def cairo(text):
    # The only ostream expression is a commented-out debugging line.
    text = once(text, '#include <iostream>', '#include <cstdlib>')
    text = once(text, """const char* pDisableDownScale(getenv("SAL_DISABLE_CAIRO_DOWNSCALE"));
const bool bDisableDownScale(nullptr != pDisableDownScale);""", """static bool disableDownScale251()
{
    static const bool disabled = std::getenv("SAL_DISABLE_CAIRO_DOWNSCALE") != nullptr;
    return disabled;
}""")
    if text.count('bDisableDownScale')!=2:
        raise ValueError('review bitmap scaling policy')
    text = text.replace('bDisableDownScale','disableDownScale251()')
    text = once(text, """// global static helper instance
CairoContextHolder globalStaticCairoContext;""", """static cairo_t* pathContext251()
{
    static CairoContextHolder holder;
    return holder.getContext();
}""")
    ref = 'globalStaticCairoContext.getContext()'
    first = 'cairo_new_path('+ref+');'
    if text.count(first)!=2 or text.count(ref)!=6:
        raise ValueError('review path context users')
    return text.replace(first, 'auto* context = pathContext251();\n        cairo_new_path(context);').replace(ref,'context')


def fonts(text):
    text = once(text,'static ImplFontCharMapRef g_pDefaultImplFontCharMap;', '#include <iterator>')
    for kind in ('Unicode','Symbol'):
        name = 'aDefault'+kind+'Ranges'
        text = once(text,'const std::vector<sal_uInt32> '+name,'constexpr sal_uInt32 '+name+'[]')
        text = once(text, 'maRangeCodes == '+name,
                    'std::equal(maRangeCodes.begin(), maRangeCodes.end(), std::begin('+name+'), std::end('+name+'))')
    # Range data is immutable after construction. Keep each reference stable
    # across requests for the other encoding.
    return once(text, """    const auto& rRanges = bMicrosoftSymbolMap ? aDefaultSymbolRanges : aDefaultUnicodeRanges;
    g_pDefaultImplFontCharMap = ImplFontCharMapRef(new ImplFontCharMap(rRanges));
    return g_pDefaultImplFontCharMap;""", """    if (bMicrosoftSymbolMap)
    {
        static const ImplFontCharMapRef symbol(new ImplFontCharMap(
            std::vector<sal_uInt32>(std::begin(aDefaultSymbolRanges), std::end(aDefaultSymbolRanges))));
        return symbol;
    }
    static const ImplFontCharMapRef unicode(new ImplFontCharMap(
        std::vector<sal_uInt32>(std::begin(aDefaultUnicodeRanges), std::end(aDefaultUnicodeRanges))));
    return unicode;""")


def spelling(text):
    begin = text.index('const struct\n{\n    OUString        aPropName;')
    end = text.index('\n};',begin)+3
    text = once(text, """    WordList_t &rList = aWordLists[ nLang ];
    const WordList_t::const_iterator aIt = rList.find( rWord );
    return aIt != rList.end();""", """    const auto language = aWordLists.find(nLang);
    if (language == aWordLists.end())
        return false;
    const auto& words = language->second;
    return words.find(rWord) != words.end();""")
    if text.count('aFlushProperties')!=4:
        raise ValueError('review spelling listeners')
    return (text[:begin]+'static const auto& flushProperties251()\n{\n    static '+text[begin:end]+
            '\n    return aFlushProperties;\n}'+text[end:].replace('aFlushProperties','flushProperties251()'))


def pointer(text):
    start = text.index('#ifdef _MSC_VER')
    end = text.index('ITiledRenderable::~')
    if sha256(text[start:end].encode()).hexdigest()!='2c72ed1aaee45db9aa96708de61c550d70862d9493cef31994f29183ad85b8a5':
        raise ValueError('review cursor declarations before replacing the map')
    items = re.findall(r'{ (PointerStyle::\w+), ("[a-z-]+") }', text[start:end])
    if len(dict(items))!=25 or text.count('{ PointerStyle::')!=25:
        raise ValueError('review cursor mapping')
    cases = ''.join(f'        case {key}: return {name}_ostr;\n' for key,name in items)
    return text[:start]+"""OString pointerName251(PointerStyle style)
{
    switch (style)
    {
"""+cases+"""        default: return "default"_ostr;
    }
}

"""+text[end:]


def window(text):
    text = once(text,'void DocWindow::SetPointer', 'OString pointerName251(PointerStyle);\n\nvoid DocWindow::SetPointer')
    return once(text, """    OString aPointerString = "default"_ostr;
    auto aIt = vcl::gaLOKPointerMap.find(aPointer);
    if (aIt != vcl::gaLOKPointerMap.end())
    {
        aPointerString = aIt->second;
    }""", '    OString aPointerString = pointerName251(aPointer);')


def contexts(text):
    # Preserve constant-time ID lookup and empty slots for aggregate IDs.
    # Reverse lookup needs only a sorted permutation of the IDs.
    begin = text.index('namespace {')
    end = text.index('const sal_Int32 EnumContext::NoMatch')
    start = text.index('void EnumContext::AddEntry')
    tail = text.index('} // end of namespace vcl')
    result = once(text[:begin], '#include <map>', '#include <algorithm>\n#include <iterator>')+text[end:start]
    if (sha256(text[begin:end].encode()).hexdigest()!='5764ff6d13a8823158b7903633c91069decf05725fe9e2734f8ee8c00f3dbcc9'
            or sha256(text[start:tail].encode()).hexdigest()!='68faa164de88cde1d31bd34b5ab50b14d49b7bce70a884719b49cab3b2e2e6ef'
            or text.count('AddEntry(')!=55):
        raise ValueError('review context registrations')
    for kind, count, missing in [('Application',14,'NONE'),('Context',41,'Unknown')]:
        items = re.findall(r'AddEntry\(u"([.\w]+)"_ustr, (?:EnumContext::)?'+kind+r'::(\w+)\);',text)
        if len(dict(items))!=count or len({v for _,v in items})!=count:
            raise ValueError(('review context names',kind))
        init = ''.join(f'        values[Id::{v}] = u"{k}"_ustr;\n' for k,v in items)
        order = ', '.join(kind+'::'+v for _,v in sorted(items))
        result += f"""static const auto& names{kind}251()
{{
    using Id = EnumContext::{kind};
    static const auto names = [] {{
        o3tl::enumarray<Id, OUString> values;
{init}        return values;
    }}();
    return names;
}}

EnumContext::{kind} EnumContext::Get{kind}Enum(const OUString& name)
{{
    static constexpr {kind} ids[] = {{ {order} }};
    const auto& names = names{kind}251();
    auto it = std::lower_bound(std::begin(ids), std::end(ids), name,
        [&names]({kind} id, const OUString& key) {{ return names[id] < key; }});
    return it != std::end(ids) && names[*it] == name ? *it : {kind}::{missing};
}}

const OUString& EnumContext::Get{kind}Name({kind} id)
{{
    return names{kind}251()[id];
}}

"""
    return result+text[tail:]


drawing = {
    'drawinglayer/source/processor2d/cairopixelprocessor2d.cxx': cairo,
    'vcl/source/font/fontcharmap.cxx': fonts,
    'linguistic/source/iprcache.cxx': spelling,
    'vcl/source/window/EnumContext.cxx': contexts,
    'vcl/source/app/ITiledRenderable.cxx': pointer,
    'vcl/source/window/DocWindow.cxx': window,
}
