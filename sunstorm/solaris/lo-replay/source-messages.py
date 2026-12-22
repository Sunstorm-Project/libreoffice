# SPDX-License-Identifier: MPL-2.0
"""Build empty English domains without starting the translation backend."""
from pathlib import Path
import sys

unit = Path('unotools/source/i18n/resmgr.cxx')


def render(source):
    begin = '        boost::locale::generator gen;'
    paths = '#if defined(ANDROID) || defined(__EMSCRIPTEN__)'
    add = '        gen.add_messages_path(std::string(sPath));\n'
    domain = '        gen.add_messages_domain(aPrefixName.data());'
    anchor = '#include <boost/locale/gnu_gettext.hpp>'
    for key in (begin, paths, add, domain, anchor, 'bindtextdomain(aPrefixName.data(), sPath.getStr());',
                'aCache.find(sUnique)', 'gen(std::string(sIdentifier))'):
        if source.count(key) != 1:
            raise ValueError('review locale setup at '+key)
    start = source.index(begin)
    end = source.index(paths, start)
    configure = source[start:end]
    if 'gen.categories(' not in configure or 'gen.characters(' not in configure:
        raise ValueError('review locale generator')
    if not (source.index('aCache.find(sUnique)') < start < source.index(add) < source.index(domain)
            < source.index('gen(std::string(sIdentifier))')):
        raise ValueError('review message cache order')
    # Keep the resource root, Solaris textdomain binding and cache lifetime.
    # Only install the source facet for the exact UTF-8 domain it implements.
    source = source[:start]+source[end:]
    source = source.replace(add, '')
    helper = Path(__file__).with_name('source-messages251.hxx').read_text()
    source = source.replace(anchor, anchor+'\n'+helper.replace('#pragma once\n', ''))
    return source.replace(domain, """        std::string resourceRoot(sPath);
        const bool sourceOnly = sourceOnly251(std::string_view(sIdentifier), aPrefixName, resourceRoot);
        const char* trace = std::getenv("SST251_PHASE_MARKS");
        if (trace && trace[0] == '1' && !trace[1])
            std::fprintf(stderr, "messages251 source=%d\\n", int(sourceOnly));
        if (sourceOnly)
        {
            auto result = sourceLocale251(aPrefixName);
            aCache[sUnique] = result;
            return result;
        }
""" + configure + '        gen.add_messages_path(resourceRoot);\n' + domain)


def apply(src, out):
    data = render((src/unit).read_text())
    target = out/unit
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('w' if src == out else 'x') as stream:
        stream.write(data)


def order(text):
    # Keep the source facet's two new data sections in the same position
    # in both links, before the trial-only libsupc++ type descriptors.
    obj = '  objects/'+str(unit.with_suffix('.o'))
    key = obj+'(.data.rel.ro._ZTIN5boost6locale4infoE)\n'
    selectors = [obj+'('+name+')\n' for name in ('.data.rel.ro.local', '.data.rel.ro')]
    if text.count(key) != 1 or text.count('.data.rel.ro : {\n') != 1:
        raise ValueError('review resource manager data placement')
    start = text.index('.data.rel.ro : {\n')
    if not start < text.index(key) < text.index('}\n', start) or any(s in text for s in selectors):
        raise ValueError('unexpected resource manager selectors')
    return text.replace(key, ''.join(selectors)+key)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--order':
        result = order(Path(sys.argv[2]).read_text())
        with Path(sys.argv[3]).open('x') as stream:
            stream.write(result)
    elif len(sys.argv) == 2:
        root = Path(sys.argv[1])
        apply(root, root)
    else:
        raise SystemExit('SOURCE | --order ORIGINAL_ORDER NEW_ORDER')
