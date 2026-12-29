# SPDX-License-Identifier: MPL-2.0
"""Replay the exact private tables and generated lookups with small host adapters."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
ops = runpy.run_path(str(Path(__file__).with_name('desktop-formats251.py')))
cases = {}
for path, transform in ops['formats'].items():
    original = (root/path).read_text()
    cases[transform.__name__] = original, transform(original)


def section(s, start, stop):
    i = s.index(start)
    return s[i:s.index(stop, i)]


source = r'''
#include <cassert>
#include <array>
#include <map>
#include <string>
#include <stdexcept>
#include <vector>
using OUString = std::u16string;
OUString operator""_ustr(const char16_t* p, size_t n) {return {p,n};}
using sal_Int16=short;
using sal_uInt8=unsigned char;
using Bitmap=int;
using LanguageType=int;
int primary(int i){return i%1024;}
namespace MsLangId {int getRealLanguage(int i){return i;}}
enum {LANGUAGE_CHINESE=1,LANGUAGE_JAPANESE,LANGUAGE_KOREAN};
'''
old, new = cases['styles']
stop = 'SvxTableStylesImport::SvxTableStylesImport'
table = section(old, 'const std::map<OUString, sal_Int16>', stop)
indices = re.findall(r'_ustr, ([A-Z_]+) \}',table)[:16]
tokens = re.findall(r', (XML_[A-Z_]+) \}', table)
assert len(indices)==16 and len(tokens)==17
# Give every index a different value from declaration order.
source += 'enum {'+','.join(reversed(indices))+'};\n'
source += 'namespace xmloff::token {enum XMLTokenEnum {'+','.join(tokens)+'};}\n'
source += 'using namespace xmloff::token;\n'+table+section(new,'namespace {\nstruct TableField251',stop)
old,new = cases['numbers']
for scope, text in [('control',old),('trial',new)]:
    code = section(text, 'const std::map<LanguageType' if scope=='control' else
                   'sal_uInt8 SvNumberNatNum::MapDBNumToNatNum', '/**')
    source += 'namespace '+scope+' {\n'+code.replace('SvNumberNatNum::','')+'\n}\n'
old, new = cases['previews']
source += section(new,'class StylePreviewCache\n','\n};')+'\n};\n'
assert 'gJson' not in new and 'return aFound->second;' in new
try:
    ops['previews'](old.replace('SetTimeout(30000)', 'SetTimeout(50000)'))
except ValueError:
    pass
else:
    raise AssertionError('accepted new preview timer semantics')

old, new = cases['graphics']
raw = section(old,'const auto constGfxTypeToExtension','} // end anonymous ns')
labels = sorted(set(re.findall('STR_IMAGE_[A-Z]+',raw)))+['STR_IMAGE_UNKNOWN']
source += 'enum {'+','.join(labels)+'};\n'
for typ in ('GfxLinkType','VectorGraphicDataType'):
    names = sorted(set(re.findall(typ+r'::(\w+)',raw)))
    source += 'enum class '+typ+' {'+','.join(names)+',Unknown};\n'
    source += 'struct '+typ+'Value{' +typ+' type; '+typ+' GetType()const{return type;} };\n'
source += '''
using TranslateId=int;
namespace frozen { template<class K,class V> std::map<K,V> make_unordered_map(
    std::initializer_list<std::pair<const K,V>> list) {return list;} }
struct VectorData {
    VectorGraphicDataType type;
    bool empty;
    const auto& getBinaryDataContainer() const {return *this;}
    bool isEmpty()const{return empty;}
    auto getType()const{return type;}
};
struct Graphic {
    const VectorData* vec;
    const GfxLinkTypeValue* gfx;
    auto getVectorGraphicData()const{return vec;}
    auto GetGfxLink()const{return *gfx;}
    auto GetSharedGfxLink()const{return gfx;}
};
OUString SvxResId(int n){return OUString(1,n+1);}
'''
for scope, text in [('control',old),('trial',new)]:
    methods = section(text,'void GraphicHelper::GetPreferredExtension','\nnamespace {')
    source += 'namespace '+scope+' {\n'+(raw if scope=='control' else '')+methods.replace('GraphicHelper::','')+'\n}\n'

source += r'''
int main(){
    auto it=CellFieldToIndex.begin();
    for(auto& row:fields251()){
        assert(it!=CellFieldToIndex.end());
        assert(row.name==it->first && row.index==it->second);
        assert(IndexToCellField.at(row.index)==row.name);
        assert(CellStyleNameMap.at(row.name)==row.token);
        assert(findField251(row.name)==&row && &fieldAt251(row.index)==&row);
        ++it;
    }
    assert(it==CellFieldToIndex.end() && !findField251(u"") && !findField251(u"unknown"));
    try {fieldAt251(-1); assert(false);}catch(const std::out_of_range&){}
    for(int i=0;i<256;++i)for(int lang=0;lang<2048;++lang)for(bool date:{false,true}){
        assert(control::MapNatNumToDBNum(i,lang,date)==trial::MapNatNumToDBNum(i,lang,date));
        assert(control::MapDBNumToNatNum(i,lang,date)==trial::MapDBNumToNatNum(i,lang,date));
    }
    for(int i=0;i<=int(GfxLinkType::Unknown);++i)
        for(int j=0;j<=int(VectorGraphicDataType::Unknown);++j)for(int mode=0;mode<3;++mode){
            VectorData v{VectorGraphicDataType(j),mode==1};
            GfxLinkTypeValue value{GfxLinkType(i)};
            Graphic g{mode ? &v : nullptr,&value};
            OUString a,b;
            control::GetPreferredExtension(a,g);
            trial::GetPreferredExtension(b,g);
            assert(a==b && control::GetImageType(g)==trial::GetImageType(g));
            g.gfx=nullptr;
            assert(control::GetImageType(g)==trial::GetImageType(g));
        }
    using Cache=StylePreviewCache;
    for(int i=0;i<100;++i){
        Cache::RegisterClient();
        Cache::Get()[u"preview"]=i;
        Cache::RegisterClient();
        Cache::UnregisterClient();
        assert(Cache::Get().at(u"preview")==i);
        if(i%2)Cache::Get().clear();
        Cache::UnregisterClient();
        assert(Cache::Get().empty());
    }
}
'''
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'formats'
    subprocess.run(['clang++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=source,text=True,check=True)
    subprocess.run([exe],check=True)
print('16 style fields, 2097152 number conversions, 144 graphics cases and 100 preview cycles passed')
