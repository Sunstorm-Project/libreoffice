# SPDX-License-Identifier: MPL-2.0
"""Use offsets for Calc's private translation table, forming TranslateIds only on lookup."""
import ast
import re

array = re.compile(r'const TranslateId (\w+)\[\]\s*=\s*\{(.*?)\};',re.S)
entry = re.compile(r'NC_\(("[^"]*"), ("(?:[^"\\]|\\.)*")\)')


def read(header):
    if header.count('#define NC_(Context, String) TranslateId(Context, u8##String)')!=1:
        raise ValueError('review resource macro')
    rows = {}
    for key,body in array.findall(header):
        pairs = entry.findall(body)
        if (not pairs or key in rows or re.sub(r'\s+','',re.sub(r'/\*.*?\*/','',entry.sub('@',body),flags=re.S)).rstrip(',')!=','.join('@' for _ in pairs)):
            raise ValueError('review Calc resource '+key)
        rows[key] = pairs
    if (not rows or len(rows)!=header.count('const TranslateId ')
            or sum(map(len,rows.values()))!=header.count('NC_(')-1):
        raise ValueError('unaccounted Calc resource')
    return rows


def pool(out, key, strings, utf8):
    prefix = 'u8' if utf8 else ''
    width = 0
    offsets = {}
    out.append('constexpr '+('char8_t' if utf8 else 'char')+' '+key+'[] =')
    for literal in strings:
        if literal in offsets:
            continue
        value = ast.literal_eval(literal)
        if '\0' in value or (not utf8 and not value.isascii()):
            raise ValueError('unexpected translation key')
        offsets[literal] = width
        width += len(value.encode())+1
        out.append('    '+prefix+literal+' '+prefix+'"\\0"')
    if width>65536:
        raise ValueError('review Calc string pool width')
    out.append(';\nstatic_assert(sizeof('+key+')=='+str(width+1)+');')
    return offsets


def generate(rows):
    out = ['#include <unotools/resmgr.hxx>', 'namespace {']
    pairs = [pair for values in rows.values() for pair in values]
    contexts = pool(out,'contexts251',(c for c,_ in pairs),False)
    messages = pool(out,'messages251',(m for _,m in pairs),True)
    out.append('constexpr struct { sal_uInt16 context, message; } ids251[] = {')
    out.extend('    {%d,%d},'%(contexts[c],messages[m]) for c,m in pairs)
    out.append('''};
struct Resources251
{
    sal_uInt16 first, count;
    constexpr explicit operator bool() const { return count != 0; }
    TranslateId operator[](size_t pos) const
    {
        assert(pos < count);
        const auto& id = ids251[first+pos];
        return TranslateId(contexts251+id.context,messages251+id.message);
    }
};''')
    start = 0
    for name,values in rows.items():
        out.append('constexpr Resources251 %s{%d,%d};'%(name,start,len(values)))
        start += len(values)
    if start>65535:
        raise ValueError('review Calc directory width')
    out.append('}')
    return '\n'.join(out)


def apply(s, src):
    rows = read((src/'sc/inc/scfuncs.hrc').read_text())
    if set(re.findall(r'ENTRY\((\w+)\)',s))!={'CODE',*rows}:
        raise ValueError('review catalogue resource references')
    for old,new in [('#include <scfuncs.hrc>',generate(rows)),
                    ('    const TranslateId* pResource;', '    Resources251 pResource;'),
                    ('#define ENTRY(CODE) CODE, std::size(CODE)',
                     '#define ENTRY(CODE) CODE, CODE.count')]:
        if s.count(old)!=1:
            raise ValueError('review '+old)
        s=s.replace(old,new)
    return s
