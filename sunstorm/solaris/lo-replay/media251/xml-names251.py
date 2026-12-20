"""Generate compact read-only ODF token tables from this checkout's two vocabularies."""
import ast
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

src = Path('/src/xmloff/source')
generated = Path('/tmp/check/workdir/CustomTarget/xmloff/generated')


def array(name, values):
    return 'constexpr unsigned short '+name+'[] = {\n'+''.join(
        '    '+','.join(map(str, values[i:i+16]))+',\n'
        for i in range(0, len(values), 16))+'};\n'


def tables(xml):
    fast = (src/'token/tokens.txt').read_text().splitlines()
    enum = (generated/'xmloff/token/tokens.hxx').read_text()
    ids = {k:int(v) for k,v in re.findall(r'const sal_Int32 (\w+) = (\d+);', enum)}
    # Verify the generated parser independently. DUMMY tokens deliberately
    # have different legacy spellings. Never substitute one for the other.
    parser = (generated/'tokenhash.inc').read_text()
    pool = parser.split('stringpool_contents =',1)[1].split('};',1)[0]
    spellings = re.findall(r'"([^"\\]*)"', pool)
    pairs = re.findall(r'->stringpool_str(\d+),\s*(\w+)\}', parser)
    if (ids['XML_TOKEN_COUNT'] != len(fast) or len(set(fast)) != len(fast)
            or len(pairs) != len(fast) or sorted((ids[k],spellings[int(i)]) for i,k in pairs)
            != list(enumerate(fast))):
        raise ValueError('Review upstream fast parser vocabulary')
    entries = re.findall(r'^\s*TOKEN\(\s*("(?:[^"\\]|\\.)*")\s*,\s*(\w+)\s*(?:/\*.*?\*/\s*)?\),', xml, re.M)
    legacy = ['']+[ast.literal_eval(v) for v,k in entries]+['']
    if len(legacy) != len(fast) or len(entries)!=len(re.findall(r'^\s*TOKEN\(',xml,re.M)):
        raise ValueError('Review XML token table')
    checks = ''.join('static_assert('+k+' == '+str(i)+');\n' for i,(_,k) in enumerate(entries,1))
    offsets = {}
    size = 0
    for s in fast+legacy:
        if s not in offsets:
            if '\0' in s or not s.isascii():
                raise ValueError(s)
            offsets[s] = size
            size += len(s)+1
    if size >= 65536 or len(fast) >= 4096:
        raise ValueError('Review offset width or table load')
    slots = [0]*8192
    for i,s in enumerate(fast):
        h = 0
        for c in s.encode('ascii'):
            h = (h*33+c)&8191
        while slots[h]:
            h = (h+1)&8191
        slots[h] = i+1
    text = ''.join(json.dumps(s)+' "\\000"\n' for s in offsets)
    common = 'namespace sstxml {\nextern const char pool[];\n'
    Path('legacy.inc').write_text(common+'const char pool[] =\n'+text+';\n'
        +array('legacy',[offsets[s] for s in legacy])+'}\n')
    Path('fast.inc').write_text(common+array('fast',[offsets[s] for s in fast])
        +array('slots',slots)+'''
int find(std::string_view key)
{
    if (key.empty() || key.size() > '''+str(max(map(len,fast)))+''') return -1;
    unsigned h = 0;
    for (unsigned char c : key) h = (33*h+c)&8191;
    while (slots[h]) {
        int n = slots[h]-1;
        if (key == pool+fast[n]) return n;
        h = (h+1)&8191;
    }
    return -1;
}
}
''')
    # Let the host C++ compiler interpret the original literals independently.
    Path('legacy-source.inc').write_text(''.join(
        line for line in xml.splitlines(True) if line.lstrip().startswith('TOKEN(')))
    print(len(fast), 'tokens, shared bytes', size, flush=True)
    return checks


def legacy_source(xml, checks):
    body = xml[xml.index('    // does rString represent eToken?'):]
    old = 'const XMLTokenEntry* pToken = &aTokenList[static_cast<sal_uInt16>(eToken)];'
    if body.count(old)!=3:
        raise ValueError('Review legacy consumers')
    body = body.replace(old,'const char* name = sstxml::pool + sstxml::legacy[eToken];')
    body = body.replace('pToken->pChar','name').replace('pToken->nLength','sal_Int32(std::strlen(name))')
    return xml[:xml.index('namespace xmloff::token')]+'''
#include "xml-cache251.hxx"
#include "legacy.inc"
namespace xmloff::token {
'''+checks+'''
    static_assert(XML_TOKEN_END+1 == std::size(sstxml::legacy));
    const OUString& GetXMLToken(enum XMLTokenEnum eToken)
    {
        assert(XML_TOKEN_INVALID < eToken && eToken < XML_TOKEN_END);
        static TokenCache251<OUString, XML_TOKEN_END+1> cache;
        return cache.get(eToken, [](unsigned i) {
            const char* s = sstxml::pool + sstxml::legacy[i];
            return OUString(s, std::strlen(s), RTL_TEXTENCODING_ASCII_US);
        });
    }
'''+body


def fast_source(xml):
    body = xml[xml.index('// XFastTokenHandler'):]
    if body.count('return getNames(nToken).second;')!=1:
        raise ValueError('Review fast consumers')
    return xml[:xml.index('namespace xmloff {')]+'''
#include "xml-cache251.hxx"
#include "fast.inc"
namespace xmloff::token {
using namespace css;
static_assert(std::size(sstxml::fast) == XML_TOKEN_COUNT);
template<class T, class Factory>
static const T& name251(sal_Int32 n, Factory make)
{
    if (n < 0 || n >= XML_TOKEN_COUNT) {
        SAL_WARN("xmloff", "Wrong nToken parameter");
        static const T empty;
        return empty;
    }
    static TokenCache251<T, XML_TOKEN_COUNT> cache;
    return cache.get(n, [&](unsigned i) {
        return make(std::string_view(sstxml::pool + sstxml::fast[i]));
    });
}
const uno::Sequence<sal_Int8>& TokenMap::getUtf8TokenName(sal_Int32 nToken)
{
    return name251<uno::Sequence<sal_Int8>>(nToken, [](std::string_view s) {
        return uno::Sequence<sal_Int8>(reinterpret_cast<const sal_Int8*>(s.data()),s.size());
    });
}
sal_Int32 TokenMap::getTokenFromUtf8(std::string_view token)
{
    int n = sstxml::find(token);
    return n < 0 ? xmloff::XML_TOKEN_INVALID : n;
}
'''+body.replace('return getNames(nToken).second;', '''return name251<OUString>(nToken, [](std::string_view s) {
        return OStringToOUString(s, RTL_TEXTENCODING_UTF8);
    });''').replace('} // namespace xmloff\n','')

def build(base, commands):
    items = (base/'inputs').read_text().split()
    order = (base/'order.ld').read_text()
    xml = (src/'core/xmltoken.cxx').read_text()
    fast = (src/'core/fasttokenhandler.cxx').read_text()
    for name, source in [('xmltoken', legacy_source(xml, tables(xml))),
                         ('fasttokenhandler', fast_source(fast))]:
        unit = 'xmloff/source/core/'+name
        old, = [x for x in items if x.endswith('/'+unit+'.o')]
        local = Path('/src')/(unit+'.cxx')
        line, = [s for s in commands.read_text().splitlines() if ' -c $S/'+unit+'.cxx ' in s]
        cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
        for key, val in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                         ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
            cmd = cmd.replace(key, val)
        args = shlex.split(cmd)
        if '-fPIC' not in args or set(args) & {'&&', '-MF', '-MD', '-MMD'}:
            raise ValueError('Review XML compile command')
        out = Path.cwd()
        new = out/(name+'.o')
        args[args.index('-o')+1] = str(out/'control.o')
        args += ['-ffunction-sections', '-Os']
        subprocess.run(args, cwd='/src', check=True)
        subprocess.run(['cmp', old, out/'control.o'], check=True)
        target = out/(name+'.cxx')
        target.write_text(source)
        args[args.index(str(local))] = str(target)
        args[args.index('-o')+1] = str(new)
        subprocess.run(args+['-I'+str(local.parent)], cwd='/src', check=True)
        items[items.index(old)] = str(new)
        if old+'(' not in order:
            raise ValueError('Missing XML input')
        order = order.replace(old+'(',str(new)+'(')
    (out/'order.ld').write_text(order)
    (out/'inputs').write_text('\n'.join(items)+'\n')
    for name in ('libsclo.so.list','libsclo.so.order','desktop251.py','language-link251.py'):
        (out/name).write_bytes((base/name).read_bytes())


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
