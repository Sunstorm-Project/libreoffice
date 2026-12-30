# SPDX-License-Identifier: MPL-2.0
"""Defer desktop constructors until the feature first reads its table."""
import re
from pathlib import Path
import runpy
from textwrap import indent

drawing = runpy.run_path(str(Path(__file__).with_name('desktop-drawing251.py')))['drawing']
formats = runpy.run_path(str(Path(__file__).with_name('desktop-formats251.py')))['formats']

# Keep each original initializer intact, including array bounds inferred
# by C++, map comparison order, and the original empty regex semantics.
tables = {
    'xmloff/source/core/xmlexp.cxx':
        ('const std::pair<OUString, OUString> aServiceMap[] = {','aServiceMap',1),
    'tools/source/inet/hostfilter.cxx':
        ('static std::regex g_AllowedHostsRegex("");', 'g_AllowedHostsRegex', 3),
    'svtools/source/misc/sampletext.cxx':
        ('const std::map<UScriptCode, std::vector<OUString>> distCjkMap =', 'distCjkMap', 2),
    'framework/source/uiconfiguration/CommandImageResolver.cxx':
        ('std::map<std::tuple<ImageType, ImageWritingDirection>, OUString> const ImageType_Prefixes{',
         'ImageType_Prefixes', 1),
    'xmloff/source/forms/controlpropertymap.cxx':
        ('XMLPropertyMapEntry const aControlStyleProperties[] =', 'aControlStyleProperties', 3),
    'svx/source/unodraw/SvxXTextColumns.cxx':
        ('SfxItemPropertyMapEntry const saTextColumns_Impl[] = {', 'saTextColumns_Impl', 1),
    'xmloff/source/chart/SchXMLSeries2Context.cxx':
        ('const std::pair<OUString, OUString> aApiToLabelFooPairs[]', 'aApiToLabelFooPairs', 2),
}



# External access is through the original functions. Keep local statics
# independent so a timezone lookup cannot construct language or logging data.
optional = {
    'sfx2/source/view/lokhelper.cxx': (
        ('LanguageTag g_defaultLanguageTag(u"en-US"_ustr, true);','g_defaultLanguageTag',2),
        ('LanguageTag g_loadLanguageTag(u"en-US"_ustr, true);','g_loadLanguageTag',2),
        ('OUString g_DefaultTimezone;','g_DefaultTimezone',2),
        ('::std::list<::std::string> g_logNotifierCache;','g_logNotifierCache',6)),
    'comphelper/source/misc/lok.cxx': (
        ('static LanguageAndLocale g_aLanguageAndLocale;','g_aLanguageAndLocale',4),
        ('static std::function<bool(void*, int)> g_pAnyInputCallback;','g_pAnyInputCallback',3),
        ('static std::function<int()> g_pMostUrgentPriorityGetter;','g_pMostUrgentPriorityGetter',2),
        ('static std::function<void(const char*, char*, size_t)> g_pFileSaveDialogCallback;',
         'g_pFileSaveDialogCallback',3),
        ('static std::function<void(int)> g_pViewSetter;','g_pViewSetter',3),
        ('static std::function<int()> g_pViewGetter;','g_pViewGetter',3)),
}
mime = 'tools/source/inet/inetmsg.cxx'
pairs = 'vcl/source/gdi/scrptrun.cxx'
sources = (*drawing, *formats, *tables, *optional, mime, pairs)


def specialize(path, text):
    if path in drawing:
        return drawing[path](text)
    if path in formats:
        return formats[path](text)
    if path == 'xmloff/source/core/xmlexp.cxx':
        services = runpy.run_path(str(Path(__file__).resolve().parent.parent/'odf-services.py'))
        text = services['export'](text)
    if path in tables:
        return transform(text,tables[path])
    if path in optional:
        for spec in optional[path]:
            text = transform(text,spec,local=True)
        return text
    if path == pairs:
        for key in ('    PairIndices()\n', 'const PairIndices gPairIndices;'):
            if text.count(key)!=1:
                raise ValueError('review paired punctuation lookup')
            text = text.replace(key, '    constexpr PairIndices()\n' if key.startswith(' ')
                                else 'constexpr PairIndices gPairIndices;')
        return text
    if path != mime:
        raise ValueError(path)
    # All four keys are literals. Bind the original string at its sole use.
    name = 'ImplINetMIMEMessageHeaderData'
    start = text.index('const std::map<InetMessageMime, const char*> '+name+' =\n{\n')
    end = text.index('\n};',start)+3
    rows = text[start:end].splitlines()[2:-1]
    if len(rows)!=4 or text.count(name)!=5 or text.count('std::map')!=1:
        raise ValueError('review MIME header table')
    text = text[:start]+text[end:]
    for row in rows:
        match = re.fullmatch(r'    \{ (InetMessageMime::[A-Z_]+), ("[A-Za-z-]+")\},?',row)
        if not match or text.count(name+'.at('+match[1]+')')!=1:
            raise ValueError(('review MIME field',row))
        text = text.replace(name+'.at('+match[1]+')',match[2])
    return text.replace('#include <map>\n','')


def transform(text, spec, *, local=False):
    declaration, name, count = spec
    if text.count(declaration) != 1:
        raise ValueError(('review static declaration',name))
    start = text.index(declaration)
    end = text.index(';', start)+1
    value = text[start:end].removeprefix('static ')
    if local and value!=declaration.removeprefix("static "):
        raise ValueError(("review local state",name))
    if not local and not value.endswith(('};','("");')):
        raise ValueError(('review initializer',name))
    token = r'\b'+name+r'\b'
    getter = 'get'+name.removeprefix('g_')+'251()'
    head, tail = text[:start], text[end:]
    tail, n = re.subn(token, getter, tail)
    if n != count or re.search(token,head) or getter in text:
        raise ValueError(('review static consumers',name,n))
    # auto& preserves array extents for range-for and span constructors.
    body = ('static auto& '+getter+'\n{\n'+indent('static '+value,'    ')+
            '\n    return '+name+';\n}')
    return head+body+tail


def apply(src, out, control):
    for path in sources:
        data = (src/path).read_text()
        dest = out/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as stream:
            stream.write(data if control else specialize(path,data))


def verify_links(previous, current):
    """Check unstripped SPARC constructor names, owners and execution order."""
    ops = runpy.run_path(str(Path(__file__).with_name('stream-init251.py')))
    omitted = {('objects/'+path[:-4]+'.o','_GLOBAL__sub_I_'+Path(path).name)
               for path in sources if path not in optional and path not in ('tools/source/inet/hostfilter.cxx','vcl/source/window/DocWindow.cxx')}
    # locale-discovery251 builds the installed language set on first lookup.
    omitted.add(('objects/svl/source/numbers/zforlist.o', '_GLOBAL__sub_I_zforlist.cxx'))

    def read(root,mode):
        folder = root/'linked'/mode
        initial,final,*_ = ops['tables'](folder/'exec')
        owners = ops['owners'](folder/'exec.map')
        prefix = str(root/'desktop/profile')+'/'
        return list(zip((s.removeprefix(prefix) for s in owners),initial,strict=True)),final

    for mode in ('control','trial'):
        before, old_final = read(previous,mode)
        after, new_final = read(current,mode)
        if (len(before)!=108 or len(after)!=90 or len(omitted)!=18
                or set(before)-set(after)!=omitted or old_final!=new_final
                or after!=[entry for entry in before if entry not in omitted]):
            raise ValueError(('review deferred desktop constructors', mode,
                              sorted(set(before)-set(after)-omitted)[:7],
                              sorted(omitted-(set(before)-set(after)))[:7],sorted(set(after)-set(before))[:7]))
        print(mode,'eighteen startup constructors removed, retained order and destructors verified')
