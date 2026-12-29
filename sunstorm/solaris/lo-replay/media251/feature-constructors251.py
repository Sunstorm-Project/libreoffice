# SPDX-License-Identifier: MPL-2.0
"""Defer desktop constructors until the feature first reads its table."""
import re
from textwrap import indent

# Keep each original initializer intact, including array bounds inferred
# by C++, map comparison order, and the original empty regex semantics.
tables = {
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


def transform(text, spec):
    declaration, name, count = spec
    if text.count(declaration) != 1:
        raise ValueError(('review static declaration',name))
    start = text.index(declaration)
    end = text.index(';', start)+1
    value = text[start:end].removeprefix('static ')
    if not value.endswith(('};','("");')):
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
    for path, spec in tables.items():
        data = (src/path).read_text()
        dest = out/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as stream:
            stream.write(data if control else transform(data,spec))
