# SPDX-License-Identifier: MPL-2.0
"""Compare both media dispatch paths using opaque values and instrumented item sets."""
from pathlib import Path
import os
import re
import runpy
import subprocess
import sys
import tempfile

recipe = runpy.run_path(str(Path(__file__).resolve().parents[1]/'media-arguments.py'))
unit, = recipe['units']
old, new = [(Path(folder)/unit).read_text() for folder in sys.argv[1:]]
assert recipe['outgoing'](recipe['count'](recipe['incoming'](old))) == new


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


# Inspect the upstream conditions independently of the generated index.
names = dict(re.findall(r'OUString (\w+) = u"(\w+)"_ustr;', old))
formal = re.findall(r'^    \{ .+?, u"(\w+)"_ustr,', old, re.M)
original = between(old, '            if ( aName == sModel )', '#ifdef DBG_UTIL')
branches = re.split(r'^            (?:else )?if\s*\(\s*aName == (.*?)\s*\)\n', original, flags=re.M)
cases = between(new, '                case 1: // ', '                default:\n#ifdef DBG_UTIL')
# Reverse the shared calls before comparing all 62 branches. This covers
# every diagnostic, destination, value test and unchanged special case.
helpers = dict(re.findall(
    r'            auto (put\w+251) = \[&\]\(sal_uInt16 slot, \[\[maybe_unused\]\] const char\* reason\)\n'
    r'(            \{\n.*?\n            \});\n', new, re.S))
assert set(helpers) == {'putBool251', 'putString251'}


def expand_call(match):
    name, slot, reason = match.groups()
    return helpers[name].replace('slot', slot).replace('reason', reason)+'\n'


cases, calls = re.subn(r'^                    (put\w+251)\((SID_\w+), ("[^"\n]+")\);\n',
                       expand_call, cases, flags=re.M)
assert calls == 32
special = []
for i, (key, action) in enumerate(zip(branches[1::2], branches[2::2]), 1):
    special.append(key.strip('"') if key.startswith('"') else names[key])
    body = f'                case {i}: // {special[-1]}\n'+action+'                    break;\n'
    assert cases.startswith(body)
    cases = cases[len(body):]
assert not cases and len(special) == 62 and len(formal) == 29
assert len(set(special) & set(formal)) == 3


# Expand the typed output tables and compare the complete ordered conversion
# stream, including special handlers and whether to consult a parent set.
def expand(match):
    kind, rows, expression = match.groups()
    fields = re.findall(r'\{(SID_\w+), &(s\w+)\}', rows)
    assert len(fields) >= 2
    return ''.join('if (const '+kind+' *pItem = rSet.GetItemIfSet('+slot+', false))'
                   '{aSequ['+name+'] '+expression+';}' for slot, name in fields)


def output(text):
    start = text.index('    if ( nSlotId == SID_OPENDOC ||', text.index('comphelper::SequenceAsHashMap aSequ;'))
    end = text.index('    return aSequ;', start)
    section = text[start:end]
    section, n = re.subn(
        r'\{\s*struct Field \{ TypedWhichId<(\w+)> id; OUString const\* key; \};\s*'
        r'static constexpr Field fields\[\] = \{([^;]+)\};\s*'
        r'for \(auto const& field : fields\)\s*if \(auto pItem = rSet.GetItemIfSet\(field.id, false\)\)\s*'
        r'aSequ\[\*field.key\] ([^;]+);\s*\}', expand, section)
    assert n == (10 if text == new else 0)
    return ''.join(section.split())


assert output(old) == output(new)
assert output(new).count('GetItemIfSet(') == 59


def slice_code(text):
    formal_loop = between(text, '    sal_uInt16 nMaxArgs =', '            // complex argument, could')
    formal_loop = formal_loop[:formal_loop.rindex('        else\n')]
    validate = ""
    if 'additional251[at251++]' in text:
        validate = """
    if (bIsMediaDescriptor) {
        bool hadExtra=false;
        sal_Int32 at251 = 0;
        for (auto const& arg : rArgs) {
            unsigned expected=0;
            for(unsigned k=0;k<std::size(extra);++k) if(arg.Name==extra[k]) expected=k+1;
            assert(additional251[at251++]==expected);
            hadExtra |= expected!=0;
        }
        assert(hadExtra==hasAdditional251);
    }
"""
    counts = between(text, '        sal_uInt16 nFormalArgs =', '            // consider additional arguments')
    return '''
static void input(Args const& rArgs, Set& rSet, bool bIsMediaDescriptor) {
    unsigned nFoundArgs=0;
    Slot slot;
    auto pSlot = &slot;
''' + formal_loop + '''
    }
''' + validate + '''
}
static int probe(Set& rSet, bool bIsMediaDescriptor) {
    Slot slot;
    auto pSlot = &slot;
    int nProps=0, nItems=0;
''' + counts + '''
            nProps += nAdditional;
        }
    return nProps;
}
'''


ids = re.findall(r'rSet\.(?:GetItemState|HasItem)\(\s*(SID_\w+)', slice_code(old))
assert len(ids) == len(set(ids)) == 60
code = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <memory>
#include <random>
#include <string>
#include <vector>
using sal_uInt8 = uint8_t;
using sal_uInt16 = uint16_t;
using sal_Int32 = int32_t;
struct OUString : std::u16string {
    using std::u16string::u16string;
    int getLength() const {return int(size());}
};
namespace beans { struct PropertyValue { OUString Name; int Value; }; }
struct Args : std::vector<beans::PropertyValue> {
    int getLength() const {return int(size());}
    auto begin() const {return data();}
    auto end() const {return data() + size();}
};
enum class SfxItemState { SET, DEFAULT };
enum class MapUnit { MapTwip };
struct SfxType { unsigned nAttribs=0; };
struct SfxPoolItem {
    int id=0, value=0;
    void SetWhich(int n){id=n;}
    bool PutValue(int n, int){value=n;return n>=0;}
};
static unsigned created;
struct SfxFormalArgument {
    OUString aName;
    unsigned nSlotId;
    SfxType const* pType;
    SfxPoolItem* CreateItem() const {++created;return new SfxPoolItem;}
};
static const SfxType simple{};
static const SfxFormalArgument aFormalArgs[] = {
''' + ''.join(f'{{u"{name}", {i}, &simple}},\n' for i, name in enumerate(formal)) + '''
};
constexpr int nMediaArgsCount=std::size(aFormalArgs);
enum { sentinel=28, ''' + ','.join(ids) + ''' };
static const OUString extra[] = {''' + ','.join(f'u"{s}"' for s in special) + r'''};
struct Slot {
    int nArgDefCount=nMediaArgsCount;
    int GetFormalArgumentCount() const {return nArgDefCount;}
    auto const& GetFormalArgument(unsigned i) const {return aFormalArgs[i];}
};
struct Set {
    unsigned char state[89]{};
    unsigned calls=0;
    std::vector<std::pair<int,int>> values;
    Set* GetPool(){return this;}
    int GetWhichIDFromSlotID(int id){return id;}
    MapUnit GetMetric(int){return MapUnit::MapTwip;}
    void Put(std::unique_ptr<SfxPoolItem> p){values.emplace_back(p->id,p->value);}
    SfxItemState GetItemState(int i,bool parent=true) {
        ++calls;
        return (state[i] & (parent?3:1)) ? SfxItemState::SET : SfxItemState::DEFAULT;
    }
    bool HasItem(int i){++calls;return (state[i]&4)!=0;}
};
#define SAL_WARN(...)
''' + between(new, 'namespace {\nstruct MediaName251', 'static bool isMediaDescriptor(') + '''
namespace original {
''' + slice_code(old) + '''
}
namespace trial {
''' + slice_code(new) + r'''
}
int main(){
    unsigned tests=0, oldCalls=0, newCalls=0;
    auto verify = [&](OUString const& name) {
        auto x=mediaName251(name);
        unsigned i=0, j=0;
        for(auto const& f:aFormalArgs) if(name==f.aName) i=f.nSlotId+1;
        for(unsigned k=0;k<std::size(extra);++k) if(name==extra[k]) j=k+1;
        assert(x.formal==i && x.additional==j);
        ++tests;
    };
    auto mutations = [&](OUString key) {
        verify(key);
        for(auto& ch:key){
            auto saved=ch;
            for(char16_t c:{u'\0',u'X',u'\u0394'}){ch=c;verify(key);}
            ch=saved;
        }
        key+=u'x';
        while(!key.empty()){verify(key);key.pop_back();}
        verify(key);
    };
    for(auto const& f:aFormalArgs)mutations(f.aName);
    for(auto const& s:extra)mutations(s);
    verify(OUString(65537,u'x'));
    // Exact singleton positions, late duplicates and entirely opaque input.
    for(int n=-1;n<nMediaArgsCount;++n) {
        Args args;
        for(int i=0;i<33;++i)args.push_back({u"Unknown251",i});
        if(n>=0){
            args.push_back({aFormalArgs[n].aName,42});
            args.push_back({aFormalArgs[n].aName,43});
        }
        Set before,after;
        original::input(args,before,true);
        created=0;
        trial::input(args,after,true);
        assert(before.values==after.values && created==unsigned(n>=0));
    }
    std::mt19937 rng(251);
    for(unsigned k=0;k<4096;++k) {
        Args args;
        for(unsigned i=0,n=1+rng()%40;i<n;++i) {
            unsigned idx=rng()%91;
            OUString key=idx<29?aFormalArgs[idx].aName:extra[idx-29];
            args.push_back({key,i%3?int(i):-1});
            if (i%5==0)args.push_back({key,456});
        }
        for(bool media:{false,true}){
            Set a,b;
            original::input(args,a,media);
            trial::input(args,b,media);
            assert(a.values==b.values);
            for(unsigned i=0;i<89;++i)
                a.state[i]=b.state[i]=k<623?((i==k/7)?k%7+1:0):(rng()%16?0:rng()%8);
            int left=original::probe(a,media),right=trial::probe(b,media);
#ifdef DBG_UTIL
            assert(left==right && a.calls==b.calls);
#else
            assert(bool(left)==bool(right) && a.calls>=b.calls);
#endif
            oldCalls+=a.calls;
            newCalls+=b.calls;
        }
    }
    Args example;
    example.push_back({u"URL",10});
    example.push_back({u"FilterName",11});
    example.push_back({u"InputStream",12});
    example.push_back({u"Hidden",13});
    Set a,b;
    created=0;original::input(example,a,true);auto first=created;
    created=0;trial::input(example,b,true);
    assert(first==29 && created==2 && a.values==b.values);
    std::cout<<tests<<" names, 8192 request pairs, probes "<<oldCalls<<" -> "<<newCalls
             <<", example factories "<<first<<" -> "<<created<<"\n";
}
'''
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root/'test.cxx').write_text(code)
    for flags in ([], ['-DDBG_UTIL']):
        subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O1',
                        '-fsanitize=address,undefined', '-fno-sanitize-recover=all', *flags,
                        'test.cxx', '-o', 'test'], cwd=root, check=True)
        subprocess.run(['./test'], cwd=root, check=True)
