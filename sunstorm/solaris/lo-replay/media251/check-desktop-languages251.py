# SPDX-License-Identifier: MPL-2.0
"""Compare language IDs and translated label lifetimes with upstream resources."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

ops = runpy.run_path(str(Path(__file__).with_name('desktop-languages251.py')))
src = Path(sys.argv[1])
original = (src/ops['unit']).read_text()
header = (src/'svtools/inc/langtab.hrc').read_text()
candidate = ops['adapt'](original, header)
keys = re.findall(r', (LANGUAGE_[A-Z0-9_]+) \}',header)
if len(keys)!=425:
    raise ValueError('review packaged language inventory')
for bad in (header.replace('[None]', r'\x20',1), header.replace('STR_ARR_SVT_LANGUAGE_TABLE",','Other",',1),
            header.replace('Afrikaans (South Africa)','x'*65536)):
    try:
        ops['catalog'](bad)
    except ValueError:
        continue
    raise AssertionError('accepted unrepresentable language input')


def section(text, start, stop):
    i = text.index(start)
    return text[i:text.index(stop,i)]


def method(s, name):
    return section(s, name, '\n}')+'\n}\n'


preamble = r'''
#include <array>
#include <cassert>
#include <cstring>
#include <functional>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>
using OUString=std::u16string;
using LanguageType=unsigned short;
using sal_uInt16=unsigned short;
using sal_uInt32=unsigned;
constexpr sal_uInt32 RESARRAY_INDEX_NOTFOUND=~0u;
#define SAL_WARN(...)
struct TranslateId { const char* context; const char8_t* label; };
static int calls, locale=1;
static bool fail;
static std::function<void()> hook;
static int SvtResLocale(){ return locale; }
namespace Translate {
OUString get(TranslateId id,int stamp){
    ++calls;
    assert(std::strcmp(id.context,"STR_ARR_SVT_LANGUAGE_TABLE")==0);
    if(fail)throw std::runtime_error("translation failed");
    if(hook){auto action=std::move(hook);hook={};action();}
    OUString value(1,static_cast<char16_t>(stamp));
    for(auto p=id.label;*p;++p)value+=static_cast<char16_t>(*p);
    return value;
}
}
OUString SvtResId(TranslateId id){return Translate::get(id,SvtResLocale());}
using LanguageTag=LanguageType;
OUString lcl_getDescription(LanguageTag){return u"dynamic";}
namespace MsLangId {LanguageType getReplacementForObsoleteLanguage(LanguageType n){return n;}}
'''
code = preamble+'\nenum : LanguageType {' + ','.join(dict.fromkeys(keys+['LANGUAGE_PROCESS_OR_USER_DEFAULT']))+'};\n'
for name, text in [('control',original),('trial',candidate)]:
    code += 'namespace '+name+' {\n'
    if name=='control':
        code += section(header,'#define NC_', '/* vim:')+'\n#undef NC_\n'
    else:
        code += section(text,'namespace {\n// Generated in resource order','using namespace ::com::sun::star;')
    cls = section(text,'class SvtLanguageTableImpl','SvtLanguageTableImpl& theLanguageTable()')
    code += cls.replace('std::locale locale251;', 'int locale251;')
    code += method(text,'SvtLanguageTableImpl::SvtLanguageTableImpl()')
    code += section(text,'void SvtLanguageTableImpl::Build()', '    auto xNA =')+'}\n'
    code += '''
void SvtLanguageTableImpl::RebuildIfNeeded(){Build();}
const OUString& SvtLanguageTableImpl::AddEntry(const OUString& name,LanguageType id){
    return AddItem(name,id);
}
'''
    for m in ('bool HasType','const OUString& GetString','LanguageType GetType',
              'sal_uInt32 GetEntryCount','LanguageType GetTypeAtIndex'):
        kind, func = m.rsplit(' ',1)
        code += method(text,kind+' SvtLanguageTableImpl::'+func+'(')
    code += '}\n'

code += r'''
int main(){
    control::SvtLanguageTableImpl a;
    const unsigned count=a.GetEntryCount();
    assert(count==425 && calls==425);
    calls=0;
    trial::SvtLanguageTableImpl b;
    for(unsigned i=0;i<count+3;++i){
        auto id=a.GetTypeAtIndex(i);
        assert(id==b.GetTypeAtIndex(i));
        assert(a.FindIndex(id)==b.FindIndex(id));
        assert(a.HasType(id)==b.HasType(id));
    }
    assert(!b.HasType(60000) && calls==0);
    a.AddEntry(u"extra",60001);
    b.AddEntry(u"extra",60001);
    assert(b.GetEntryCount()==count+1 && b.GetString(60001)==u"extra" && !calls);
    fail=true;
    try{b.GetString(LANGUAGE_SYSTEM);assert(false);}catch(std::runtime_error const&){}
    fail=false;
    locale=2;
    auto* first=&b.GetString(LANGUAGE_SYSTEM);
    assert(*first==a.GetString(LANGUAGE_SYSTEM));
    assert(&b.GetString(LANGUAGE_PROCESS_OR_USER_DEFAULT)==first && calls==2);
    for(unsigned i=0;i<count;++i){
        auto id=a.GetValue(i);
        assert(a.GetString(id)==b.GetString(id));
        assert(a.GetType(a.GetString(id))==b.GetType(a.GetString(id)));
    }
    assert(b.GetType(u"extra")==60001 && b.GetType(u"absent")==LANGUAGE_DONTKNOW);
    assert(calls==426 && &b.GetString(LANGUAGE_SYSTEM)==first);
    assert(b.GetString(60000)==u"dynamic" && b.GetEntryCount()==count+2);
    b.RebuildIfNeeded();
    assert(b.GetEntryCount()==count && calls==426 && !b.HasType(60000));
    hook=[&]{locale=3; b.RebuildIfNeeded();};
    assert(b.GetString(LANGUAGE_SYSTEM).front()==3 && calls==428);
    assert(b.GetString(LANGUAGE_SYSTEM).front()==3 && calls==428);
}
'''
with tempfile.TemporaryDirectory() as folder:
    exe=Path(folder)/'languages'
    subprocess.run(['clang++','-std=c++20','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('425 built-in names, ID-only translations 425 -> 0, repeat access, additions, failed translation and reentrant rebuild passed')
