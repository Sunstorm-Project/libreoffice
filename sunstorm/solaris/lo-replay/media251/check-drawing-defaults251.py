# SPDX-License-Identifier: MPL-2.0
"""Exercise the actual default registry, lookup, clone and release methods with counted values."""
from pathlib import Path
import os
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parents[1]
d = runpy.run_path(str(here/'drawing-defaults.py'))
src, changed = map(Path, sys.argv[1:])
drawing, pool, editor, fonts = d['units']
original = (src/drawing).read_text()
items = d['rows'](original)[2]
sdr = (changed/drawing).read_text()
engine = (changed/editor).read_text()
source = (src/editor).read_text()
edit_rows = d['rows'](source, True)[2]
svl = (changed/pool).read_text()
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    d['apply'](src, root)
    for file in d['units']:
        if (root/file).read_bytes() != (changed/file).read_bytes():
            raise ValueError(('different source', file))

# Check each case against its original constructor, substituting the typed ID
# in a group back into each expression. Keep dynamic and border setup separate.
def check_table(sdr, items):
    block = sdr[sdr.index('switch (which)'):sdr.index('default: std::abort();')]
    pending, calls = [], {}
    for line in block.splitlines()[2:]:
        line = line.strip()
        if line.startswith('case '):
            pending.append(line[5:-1])
        elif line.startswith('return '):
            for k in pending:
                calls[k] = re.sub(r'std::remove_cv_t<decltype\(\w+\)>\(which\)', k, line[7:-1])
            pending.clear()
        elif line and not line.startswith('static_assert'):
            raise ValueError(line)
    if pending or calls != {k:v for k,v,_,_ in items if v != 'nullptr'}:
        raise ValueError('changed default factory')
    triples = re.findall(r'^ +\{ ([A-Z_0-9]+), ([A-Z_0-9]+), (SFX_ITEMINFOFLAG_\w+) \},$',sdr,re.M)
    if triples != [(k,s,f) for k,_,s,f in items]:
        raise ValueError('changed attribute, slot or flags')


check_table(sdr, items)
expected = {'EE_PARA_BULLET': 'new SvxBulletItem(EE_PARA_BULLET)',
            'EE_CHAR_FONTINFO': 'font(EE_CHAR_FONTINFO, 0)',
            'EE_CHAR_FONTINFO_CJK': 'font(EE_CHAR_FONTINFO_CJK, 1)',
            'EE_CHAR_FONTINFO_CTL': 'font(EE_CHAR_FONTINFO_CTL, 2)'}
check_table(engine, [(k, expected.get(k, v), slot, flag) for k,v,slot,flag in edit_rows])


def part(text, a, b):
    i = text.index(a)
    return text[i:text.index(b, i)]


def method(text, sig):
    return part(text, sig, '\n}')+'\n}\n'


for begin,end in [('            SvxBoxItem* pboxItem','maItemInfos[SDRATTR_TABLE_BORDER_INNER - SDRATTR_START]);'),
                  ('            if (XATTRSET_LINE ==','            // return in any case')]:
    if part(original, begin, end)!=part(sdr,begin,end):
        raise ValueError('changed pool-specific or border construction')

begin, end = '            if (EE_PARA_NUMBULLET ==', '            // return in any case'
assert part(source, begin, end) == part(engine, begin, end)
old_fonts = (src/fonts).read_text()
new_fonts = (changed/fonts).read_text()
for begin, end in [('    const sal_uInt16 nItemCnt = 3;', '    };'),
                   ('        vcl::Font aFont( OutputDevice::GetDefaultFont( aOutTypeArr', '        SvxFontItem* pItem'),
                   ('        pItem->SetFamily( aFont.GetFamilyTypeMaybeAskConfig()', '    }')]:
    assert part(old_fonts, begin, end) == part(new_fonts, begin, end)
assert re.findall(r'sstDefaultFont251\((r\w+), (\d)\);', new_fonts) == [
    ('rLatin','0'), ('rAsian','1'), ('rComplex','2')]

header = (src/'include/svl/itempool.hxx').read_text()
types = part(header, 'class SVL_DLLPUBLIC ItemInfo\n', 'typedef std::unordered_set<SfxItemSet*>')
methods = part(svl, 'ItemInfoUser::ItemInfoUser(', 'void SfxItemPool::registerItemSet(')
for sig in ('void SfxItemPool::SetUserDefaultItem(', 'void SfxItemPool::ResetUserDefaultItem(',
            'const SfxPoolItem& SfxItemPool::GetUserOrPoolDefaultItem(',
            'const SfxPoolItem* SfxItemPool::GetPoolDefaultItem('):
    methods += method(svl,sig)
package = method(sdr, d['owner'])
package = re.sub(r'^ +return new .*;$', '                    return makeValue(which);', package, flags=re.M)
package = re.sub(r'^ +return \*new ItemInfoDynamic\(.*;$',
                 '                return *new ItemInfoDynamic(rRetval,new SfxPoolItem(rRetval.getWhich()));',
                 package, flags=re.M)
package = package.replace('SfxItemPool& rPool)', 'SfxItemPool&)')
package = package.replace(part(package,'            SvxBoxItem* pboxItem','            sstItemDefaults251('),
                          ''.join('            setItemAtItemInfoStatic(new SfxPoolItem('+k+'), maItemInfos['+
                                  k+'-SDRATTR_START]);\n' for k in sorted(d['borders'])))
ids = ['constexpr sal_uInt16 '+k+' = '+str(i)+';' for i,(k,_,_,_) in enumerate(items,100)]
ids += ['constexpr sal_uInt16 '+k+' = '+str(i)+';' for i,(k,_,_,_) in enumerate(edit_rows,800)]
slots = sorted({s for _,_,s,_ in items+edit_rows if s!='0'})
edit_package = method(engine, d['edit_owner'])
edit_package = re.sub(r'^ +return new .*;$', '                    return makeValue(which);', edit_package, flags=re.M)
edit_package = re.sub(r' +return \*new ItemInfoDynamic\(\s*rRetval,\s*new SvxNumBulletItem\(.*?;',
                      '                return *new ItemInfoDynamic(rRetval, new SfxPoolItem(EE_PARA_NUMBULLET));',
                      edit_package)
ids += ['constexpr sal_uInt16 '+s+' = '+str(i)+';' for i,s in enumerate(slots,400)]
pre = r"""
#include <cassert>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <unordered_map>
#include <vector>
#define SVL_DLLPUBLIC
#define UNLESS_MERGELIBS(x)
#define SFX_ITEMINFOFLAG_NONE 0
#define SFX_ITEMINFOFLAG_SUPPORT_SURROGATE 1
using sal_uInt16=unsigned short;
constexpr sal_uInt16 SDRATTR_START=100, SDRATTR_END=353;
constexpr sal_uInt16 EE_ITEMS_START=800, EE_ITEMS_END=860;
std::recursive_mutex device;
struct SolarMutexGuard : std::lock_guard<std::recursive_mutex> {
    SolarMutexGuard():std::lock_guard<std::recursive_mutex>(device){}
};
class SfxItemPool;
int live=0, calls=0, fail=0;
struct SfxPoolItem {
    sal_uInt16 id;
    bool fixed=false, dynamic=false;
    explicit SfxPoolItem(sal_uInt16 i):id(i) {++live;}
    ~SfxPoolItem() {--live;}
    sal_uInt16 Which() const {return id;}
    void setStaticDefault() {fixed=true;}
    void setDynamicDefault() {dynamic=true;}
    bool isStaticDefault() const {return fixed;}
    bool isDynamicDefault() const {return dynamic;}
    SfxPoolItem* Clone(const SfxItemPool*) const {return new SfxPoolItem(id);}
    static bool areSame(const SfxPoolItem* a,const SfxPoolItem* b) {return a==b;}
};
SfxPoolItem* makeValue(sal_uInt16 key) {
    if (fail) {--fail; throw std::bad_alloc();}
    ++calls;
    return new SfxPoolItem(key);
}
using SvxFontItem=SfxPoolItem;
unsigned mask=0;
void sstDefaultFont251(SvxFontItem& font, sal_uInt16 n) {
    assert(n<3 && !(mask & (1u<<n)));
    assert(font.Which()>=EE_ITEMS_START);
    if(fail){--fail; throw std::bad_alloc();}
    mask |= 1u<<n;
    ++calls;
}
const SfxPoolItem* implCreateItemEntry(const SfxItemPool& p,const SfxPoolItem* v,bool) {return v->Clone(&p);}
void implCleanupItemEntry(const SfxPoolItem* p) {delete p;}
struct FinalCheck {~FinalCheck(){assert(!live);}} check;
"""
model = r"""
using userItemInfos=std::unordered_map<sal_uInt16,const ItemInfo*>;
class SfxItemPool {
public:
    std::vector<const ItemInfo*> maItemInfos;
    userItemInfos maUserItemInfos;
    const SlotIDToWhichIDMap* mpSlotIDToWhichIDMap=nullptr;
    sal_uInt16 mnStart=0,mnEnd=0;
    SfxItemPool()=default;
    SfxItemPool(const SfxItemPool& src):maItemInfos(src.maItemInfos),maUserItemInfos(src.maUserItemInfos),
        mpSlotIDToWhichIDMap(src.mpSlotIDToWhichIDMap),mnStart(src.mnStart),mnEnd(src.mnEnd) {
        for (auto& p:maItemInfos) p=impCheckItemInfoForClone(p);
        for (auto& p:maUserItemInfos) p.second=impCheckItemInfoForClone(p.second);
    }
    ~SfxItemPool(){cleanupItemInfos();}
    sal_uInt16 GetIndex_Impl(sal_uInt16 k) const {assert(k>=mnStart && k<=mnEnd); return k-mnStart;}
    SfxItemPool* getTargetPool(sal_uInt16) const {return const_cast<SfxItemPool*>(this);}
    void registerItemInfoPackage(ItemInfoPackage&,const std::function<SfxPoolItem*(sal_uInt16)>& = {});
    const ItemInfo* impCheckItemInfoForClone(const ItemInfo*);
    void impClearUserDefault(const userItemInfos::iterator&);
    void impCreateUserDefault(const SfxPoolItem&);
    void cleanupItemInfos();
    void SetUserDefaultItem(const SfxPoolItem&);
    void ResetUserDefaultItem(sal_uInt16);
    const SfxPoolItem& GetUserOrPoolDefaultItem(sal_uInt16) const;
    const SfxPoolItem* GetPoolDefaultItem(sal_uInt16) const;
};
"""
cases = r"""
class OtherPackage final : public ItemInfoPackage {
    ItemInfoStatic entry{XATTR_LINESTYLE,nullptr,1,1};
    const ItemInfoStatic& getItemInfoStatic(size_t) const override {return entry;}
    const ItemInfo& getItemInfo(size_t,SfxItemPool&) override {return entry;}
    size_t size() const override {return 1;}
};
int main(int argc,char**){
    if (argc==4) return 0;
    if (argc==5) { getItemInfoPackageSdr(); return 0; }
    if (argc==6) { getItemInfoPackageEditEngine(); return 0; }
    if (argc==3) {
        OtherPackage other;
        SfxItemPool first, second;
        auto cb=[](sal_uInt16 id){return new SfxPoolItem(id);};
        first.registerItemInfoPackage(other,cb);
        second.registerItemInfoPackage(other,cb);
        assert(!calls && live==2);
        return 0;
    }
    auto& owner=getItemInfoPackageSdr();
    auto& text=getItemInfoPackageEditEngine();
    {
        SfxItemPool a;
        a.registerItemInfoPackage(text);
        SfxItemPool b(a);
        assert(!calls && !mask && live==4 && a.maItemInfos.size()==61);
        assert(a.GetPoolDefaultItem(EE_PARA_NUMBULLET)->isDynamicDefault());
        assert(a.GetPoolDefaultItem(EE_PARA_NUMBULLET)!=b.GetPoolDefaultItem(EE_PARA_NUMBULLET));
        SfxPoolItem user(EE_CHAR_FONTINFO_CJK);
        a.SetUserDefaultItem(user);
        SfxItemPool copy(a);
        assert(!copy.GetUserOrPoolDefaultItem(user.Which()).fixed && !mask && !calls);
        if (argc==1) {
            int before=live;
            fail=1;
            try {b.GetPoolDefaultItem(EE_CHAR_FONTINFO);assert(false);} catch(const std::bad_alloc&) {}
            assert(!calls && !mask && live==before);
            auto latin=a.GetPoolDefaultItem(EE_CHAR_FONTINFO);
            assert(latin && latin->fixed && mask==1 && calls==1);
            assert(b.GetPoolDefaultItem(EE_CHAR_FONTINFO)==latin);
            const SfxPoolItem* result[8]{};
            std::vector<std::thread> threads;
            for(int i=0;i<8;++i)
                threads.emplace_back([&,i]{result[i]=b.GetPoolDefaultItem(EE_CHAR_FONTINFO_CTL);});
            for(auto& t:threads)t.join();
            for(auto* p:result)assert(p && p==result[0] && p->Which()==EE_CHAR_FONTINFO_CTL);
            assert(mask==5 && calls==2);
            const auto* cjk=copy.GetPoolDefaultItem(user.Which());
            assert(cjk->fixed && calls==3 && mask==7);
            a.ResetUserDefaultItem(user.Which());
            assert(&a.GetUserOrPoolDefaultItem(user.Which())==cjk);
            for(sal_uInt16 i=EE_ITEMS_START;i<=EE_ITEMS_END;++i) {
                const auto* v=a.GetPoolDefaultItem(i);
                assert(v->Which()==i && v==&a.GetUserOrPoolDefaultItem(i));
                if(i!=EE_PARA_NUMBULLET) assert(v==b.GetPoolDefaultItem(i));
            }
            assert(calls==60);
        }
    }
    int textLive=argc==1?60:0;
    assert(live==2+textLive);
    calls=0;
    {
        // Same ID in an unrelated package must still use its own callback.
        OtherPackage other;
        SfxItemPool target;
        int callbacks=0;
        target.registerItemInfoPackage(other,[&](sal_uInt16 id){
            ++callbacks;
            return new SfxPoolItem(id);
        });
        assert(callbacks==1 && target.GetPoolDefaultItem(XATTR_LINESTYLE)->dynamic);
    }
    {
        SfxItemPool a;
        a.registerItemInfoPackage(owner);
        assert(!calls && live==5+textLive && a.maItemInfos.size()==254);
        SfxItemPool b(a);
        assert(!calls && live==8+textLive);
        for (auto key:{XATTRSET_LINE,XATTRSET_FILL,XATTR_FILLBITMAP}) {
            assert(a.GetPoolDefaultItem(key)->isDynamicDefault());
            assert(a.GetPoolDefaultItem(key)!=b.GetPoolDefaultItem(key));
        }
        for (auto key:{SDRATTR_TABLE_BORDER,SDRATTR_TABLE_BORDER_INNER}) {
            assert(a.GetPoolDefaultItem(key)->isStaticDefault());
            assert(a.GetPoolDefaultItem(key)==b.GetPoolDefaultItem(key));
        }
        SfxPoolItem user(XATTR_LINESTYLE);
        a.SetUserDefaultItem(user);
        SfxItemPool copy(a);
        assert(!a.GetUserOrPoolDefaultItem(user.Which()).fixed && !calls);
        if (argc>1) return 0;
        {
            SfxPoolItem line(XATTRSET_LINE);
            a.SetUserDefaultItem(line);
            SfxItemPool cloned(a);
            assert(a.GetPoolDefaultItem(XATTRSET_LINE)!=cloned.GetPoolDefaultItem(XATTRSET_LINE));
            assert(cloned.GetPoolDefaultItem(XATTRSET_LINE)->dynamic);
            assert(!cloned.GetUserOrPoolDefaultItem(XATTRSET_LINE).dynamic);
            a.ResetUserDefaultItem(XATTRSET_LINE);
            assert(a.GetUserOrPoolDefaultItem(XATTRSET_LINE).dynamic);
        }
        fail=1;
        try {copy.GetPoolDefaultItem(user.Which());assert(false);} catch(const std::bad_alloc&) {}
        assert(!calls);
        auto fixed=a.GetPoolDefaultItem(user.Which());
        assert(calls==1 && fixed->fixed && fixed==copy.GetPoolDefaultItem(user.Which()));
        a.ResetUserDefaultItem(user.Which());
        assert(&a.GetUserOrPoolDefaultItem(user.Which())==fixed);
        const SfxPoolItem* results[8]{};
        std::vector<std::thread> threads;
        for (int i=0;i<8;++i)
            threads.emplace_back([&,i]{results[i]=b.GetPoolDefaultItem(XATTR_LINEWIDTH);});
        for(auto& thread:threads) thread.join();
        for(auto p:results) assert(p && p==results[0]);
        assert(calls==2);
        for (sal_uInt16 i=SDRATTR_START;i<=SDRATTR_END;++i) {
            const auto* v=b.GetPoolDefaultItem(i);
            assert(v->Which()==i && v==&b.GetUserOrPoolDefaultItem(i));
        }
        assert(calls==249);
    }
    assert(calls==249 && live==251+textLive);
}
"""
with TemporaryDirectory() as work:
    exe=Path(work)/'test'
    subprocess.run([os.getenv('CXX','c++'), '-std=c++20', '-Wall', '-Wextra', '-Werror',
                    '-pthread', '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],check=True,text=True,
                   input='\n'.join([pre, *ids, types, model, methods, package, edit_package, cases]))
    absent, empty = 'unregistered', 'created=0'
    for args,drawing,text in [(['no','item','pool'],absent,absent),
                              (['other','only'],absent,absent),
                              (['drawing']*4,empty,absent),
                              (['text']*5,absent,empty),
                              (['unused'],empty,empty),
                              ([],'created=249','created=60')]:
        for marks in ('1','0'):
            result=subprocess.run([exe,*args],env=dict(os.environ,SST251_PHASE_MARKS=marks),
                                  check=True,stderr=subprocess.PIPE,text=True)
            expected=[]
            if marks=='1':
                expected=[f'drawing251 {drawing} possible=249',
                          f'editdefaults251 {text} possible=60']
            expected.sort()
            if sorted(result.stderr.splitlines()) != expected:
                raise ValueError((args,marks,result.stderr))
print('315 descriptors, 309 factories, three independent fonts, overrides, clones, retry, concurrent use and cleanup passed')
