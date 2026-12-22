# SPDX-License-Identifier: MPL-2.0
"""Use the existing descriptor mutex and name lifetime in the SPARC UNO runtime."""
from pathlib import Path
import runpy
import subprocess
import sys


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('review type registry: '+old[:72])
    return text.replace(old, new)


def transform(text):
    text = replace(text, '#include <unordered_map>', '#include <cstddef>')
    start = text.index('namespace {\n\nstruct equalStr_Impl')
    end = text.index('typedef std::pair< void *, typelib_typedescription_Callback', start)
    text = text[:start] + '#include "type-directory251.inc"\n\n' + text[end:]
    text = replace(text, 'typedef std::list< typelib_TypeDescription * > TypeDescriptionList_Impl;\n\n'
                         '// # of cached elements\nconstexpr auto nCacheSize = 256;\n', '')
    text = replace(text, '''    for( typelib_TypeDescription* pItem : maCache )
    {
        typelib_typedescription_release( pItem );
    }''', '    maCache.clear();')
    for spaces, copies in ((8, 2), (16, 1)):
        indent = ' '*spaces
        old = '''if( rInit.maCache.size() >= nCacheSize )
{
    typelib_typedescription_release( rInit.maCache.front() );
    rInit.maCache.pop_front();
}'''.replace('\n', '\n'+indent)
        text = replace(text, old, 'rInit.maCache.makeRoom();', copies)
    text = replace(text, '''for( const auto& rEntry : maWeakMap )
        {
            ppTDR.push_back( rEntry.second );''', '''for (const auto& slot : maWeakMap.entries())
        {
            auto* entry = slot.value;
            if (!entry)
                continue;
            ppTDR.push_back(entry);''')
    text = replace(text, '''for( const auto& rEntry : maWeakMap )
        {
            typelib_TypeDescriptionReference * pTDR = rEntry.second;''',
                   '''for (const auto& slot : maWeakMap.entries())
        {
            auto* pTDR = slot.value;''')
    text = replace(text, '''            else
            {
                SAL_INFO("cppu.typelib", "remaining null type entry!?");
            }
''', '')
    for var, match, spaces in [('pTD', 'static_cast<void *>((*aIt).second) == static_cast<void *>(pTD)', 8),
                               ('pRef', '(*aIt).second == pRef', 12)]:
        old = f'''WeakMap_Impl::iterator aIt = rInit.maWeakMap.find( {var}->pTypeName->buffer );
if( aIt != rInit.maWeakMap.end() && {match} )
{{
    // remove only if it contains the same object
    rInit.maWeakMap.erase( aIt );
}}'''.replace('\n', '\n'+' '*spaces)
        text = replace(text, old, f'rInit.maWeakMap.erase({var}->pTypeName->buffer, {var});')
    text = replace(text, 'rInit.maWeakMap[pTDR->pTypeName->buffer] = pTDR;', 'rInit.maWeakMap.put(pTDR);')
    text = replace(text, '''    // Heavy hack, the const sal_Unicode * is hold by the typedescription reference
    // not registered
    rInit.maWeakMap[ (*ppTDR)->pTypeName->buffer ] = *ppTDR;''', '    rInit.maWeakMap.put(*ppTDR);')
    text = replace(text, '''WeakMap_Impl::const_iterator aIt = rInit.maWeakMap.find( pName->buffer );
    if( aIt == rInit.maWeakMap.end() )''', '''auto* entry = rInit.maWeakMap.find(pName->buffer);
    if (!entry)''')
    text = replace(text, '(*aIt).second', 'entry', 3)
    if text.count('maWeakMap.') != 8 or text.count('maCache.') != 7:
        raise ValueError('review type library call sites')
    return runpy.run_path(str(Path(__file__).with_name('inherited-names251.py')))['apply'](text, replace)


def build(dest):
    media = Path(__file__).resolve().parent
    dest.mkdir()
    src, root = Path('/src'), Path.cwd()
    stem = 'cppu/source/typelib/typelib'
    tool = runpy.run_path(str(media/'desktop-objects251.py'))
    cmd = tool['recipes']({stem}, src, root, dest/'commands', ['cppu'])[stem]
    source = src/(stem+'.cxx')
    original = root/'workdir/CxxObject'/(stem+'.o')
    baseline = root/'workdir/LinkTarget/Library/libuno_cppu.so.3.objectlist'
    inputs = baseline.read_text().split()
    if inputs.count(str(original)) != 1:
        raise ValueError('review cppu source list')
    api = root/'workdir/UnoApiHeadersTarget/udkapi/comprehensive'
    generator = runpy.run_path(str(media/'inherited-names251.py'))['generate']
    (dest/'inherited-names251.hxx').write_text(generator(api, source.with_name('static_types.cxx')))
    trial = dest/source.name
    trial.write_text(transform(source.read_text()))
    for path in (source, trial):
        obj = dest/('control.o' if path == source else 'directory.o')
        args = cmd.copy()
        args[cmd.index('-c') + 1] = path
        args[cmd.index('-o') + 1] = obj
        if path == trial:
            args += ['-iquote', str(dest), '-iquote', str(media), '-iquote', str(source.parent)]
        subprocess.run(args, cwd=src, check=True)
        if path == source and obj.read_bytes() != original.read_bytes():
            raise ValueError('unmatched type library object')
    inputs[inputs.index(str(original))] = str(dest/'directory.o')
    (dest/'objects').write_text(' '.join(inputs)+'\n')


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve())
