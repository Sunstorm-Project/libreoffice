// SPDX-License-Identifier: MPL-2.0
// Stand-ins for the model's UNO boundary, medium and unchanged geometry.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <string_view>
#include <utility>
#include <variant>
#include <vector>

using sal_Int16 = std::int16_t;
using sal_Int32 = std::int32_t;
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool operator==(const char* s) const {
        return std::equal(begin(), end(), s, s + std::char_traits<char>::length(s));
    }
    bool operator==(const OUString& s) const {return compare(s)==0;}
};
struct Any {
    std::variant<std::monostate,bool,sal_Int16,OUString> v;
    template<class T> void operator<<=(T value){v=value;}
    bool operator>>=(OUString& result) const {
        if (auto text=std::get_if<OUString>(&v)) {result=*text;return true;}
        return false;
    }
    bool operator>>=(bool& result) const {
        if (auto flag=std::get_if<bool>(&v)) {result=*flag;return true;}
        return false;
    }
    bool hasValue() const {return v.index()!=0;}
    bool operator==(const Any&) const=default;
};
static int growth, reads, transforms, inputs;
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    sal_Int32 getLength() const {return this->size();}
    bool hasElements() const {return !this->empty();}
    void realloc(sal_Int32 n){++growth; this->resize(n);}
    T* getArray(){return this->data();}
};
namespace beans {
struct PropertyValue {
    OUString Name;
    Any Value;
    int Handle=0, State=0;
    bool operator==(const PropertyValue&) const=default;
};
}
using Props=Sequence<beans::PropertyValue>;
using Names=Sequence<OUString>;
namespace comphelper {
struct SequenceAsHashMap : std::map<OUString,Any> {
    Props getAsConstPropertyValueList() const {
        Props result;
        for (auto& [key,value]:*this)result.push_back({key,value});
        return result;
    }
};
}
using sal_uInt16 = std::uint16_t;
constexpr sal_uInt16 SID_DEFAULTFILENAME=71, SID_FILTER_NAME=72;
struct SfxPoolItem {
    OUString name;
    bool convertible=true;
    bool QueryValue(Any& value) const {
        if (!convertible) return false;
        value <<= name;
        return true;
    }
};
struct FieldType {int nAttribs=0;};
struct Argument {OUString aName; sal_uInt16 nSlotId; const FieldType* pType;};
static FieldType simple;
enum class SfxItemState {SET,UNKNOWN};
struct SfxSlot {
    Argument args[2]={{u"FilterName",SID_FILTER_NAME,&simple},
                      {u"SuggestedSaveAsName",SID_DEFAULTFILENAME,&simple}};
    sal_uInt16 GetFormalArgumentCount() const {return 2;}
    const Argument& GetFormalArgument(unsigned n) const {return args[n];}
    bool method=true;
    bool IsMode(int) const {return method;}
};
namespace SfxSlotMode {constexpr int METHOD=0;}
struct Pool {
    bool present=true;
    SfxSlot slot;
    int GetWhichIDFromSlotID(int id) const {return id+100;}
    SfxSlot* GetSlot(int){return present ? &slot : nullptr;}
} pool;
#define SFX_SLOTPOOL() pool
#define SAL_CALL
#define SAL_WARN(a,b) ((void)0)
struct SfxModelGuard {template<class T> explicit SfxModelGuard(T&) {}};
struct SfxApplication {static inline bool exists=true; static bool Get(){return exists;}};
constexpr int SID_OPENDOC=0;

template<class T> struct Item {T value{}; T GetValue() const {return value;}};
using SfxBoolItem=Item<bool>;
using SfxUInt16Item=Item<std::uint16_t>;
using SfxStringItem=Item<OUString>;
template<class T> struct Slot {int n;};
@SLOTS@
constexpr Slot<SfxStringItem> SID_SUGGESTEDSAVEASNAME{99};
struct SfxItemSet {
    std::map<int,std::variant<SfxBoolItem,SfxUInt16Item,SfxStringItem>> fields;
    comphelper::SequenceAsHashMap extra;
    std::map<int,SfxPoolItem> formal;
    const Pool* GetPool() const {return &pool;}
    template<class T> const T* GetItem(int which,bool inherit) const {
        assert(!inherit);
        auto it=formal.find(which);
        return it==formal.end()?nullptr:&it->second;
    }
    SfxItemState GetItemState(int which) const {
        return formal.count(which)?SfxItemState::SET:SfxItemState::UNKNOWN;
    }
    const SfxItemSet* parent=nullptr;
    template<class T> const T* GetItemIfSet(Slot<T> slot, bool inherit) const {
        ++reads;
        auto pos=fields.find(slot.n);
        if(pos!=fields.end())return &std::get<T>(pos->second);
        return inherit && parent ? parent->GetItemIfSet(slot,false) : nullptr;
    }
};
struct SfxAllItemSet : SfxItemSet {
    explicit SfxAllItemSet(int){}
    auto Count() const {return extra.size()+fields.size()+formal.size();}
    auto GetParent() const {return parent;}
};
struct Shell {
    bool active=true;
    SfxItemSet items;
    bool is() const {return active;}
    Shell* operator->(){return this;}
    Shell* GetMedium(){return this;}
    const SfxItemSet& GetItemSet() const {return items;}
    int GetPool() const {return 0;}
};
struct Data {Shell m_pObjectShell; Props m_seqArguments;};
using Map=comphelper::SequenceAsHashMap;
void TransformParameters(int,const Props& input,SfxAllItemSet& out) {
    ++inputs;
    for(auto& arg:input) if(arg.Name=="ReadOnly") out.extra[arg.Name]=arg.Value;
}
Map TransformItems(int,const SfxItemSet& rSet) {
    ++transforms;
    if (!pool.present) return {};
    Map aSequ=rSet.extra;
    if(pool.slot.method) {
        for (const auto& arg:pool.slot.args) {
            auto it=rSet.formal.find(pool.GetWhichIDFromSlotID(arg.nSlotId));
            if(it!=rSet.formal.end()) it->second.QueryValue(aSequ[arg.aName]);
        }
@ORIGINAL@
        if(auto p=rSet.GetItemIfSet(SID_SUGGESTEDSAVEASNAME,false))
            aSequ[u"SuggestedSaveAsName"] <<= p->GetValue();
    }
    return aSequ;
}
struct Model {
    Data d;
    Data* m_pData=&d;
    Props old(const Names&);
    Props now(const Names&);
};
@METHODS@
static Map unpack(const Props& p) {
    Map result;
    for(auto& arg:p) {
        assert(!result.contains(arg.Name));
        result[arg.Name]=arg.Value;
    }
    return result;
}
namespace css::frame {
struct XModel {
    virtual ~XModel()=default;
    int full=0;
    Props values;
    Props getArgs(){++full;return values;}
};
struct XModel3 : XModel {
    Names request;
    Model* live=nullptr;
    Props getArgs2(const Names& n){request=n;return live ? live->now(n) : values;}
};
}
namespace css::uno {
enum Query { UNO_QUERY };
template<class T> struct Reference {
    T* value;
    Reference(T* p):value(p){}
    Reference(const Reference<frame::XModel>& model,Query):value(dynamic_cast<T*>(model.value)){}
    bool is() const {return value!=nullptr;}
    T* operator->() const {return value;}
};
}
@READER@
static void checkFlags() {
    css::frame::XModel legacy;
    css::frame::XModel3 current;
    Any on,off,other;
    on<<=true;off<<=false;other<<=sal_Int16(1);
    for (OUString key:{u"Hidden",u"Preview",u"ViewOnly"}) {
        for (const auto& rows:std::vector<Props>{{},{{key,on}},{{key,off}},
                 {{key,off},{key,on},{u"Other",off}},{{key,on},{key,off}},
                 {{key,on},{key,other}},{{u"Other",on}},{{key,{}}}}) {
            comphelper::SequenceAsHashMap expected;
            for(const auto& r:rows)expected[r.Name]=r.Value;
            bool want=false;
            expected[key] >>= want;
            legacy.values=current.values=rows;
            current.request.clear();
            assert(modelFlag251(&legacy,key)==want);
            assert(modelFlag251(&current,key)==want);
            assert(current.request==Names{key});
        }
    }
    assert(!current.full && legacy.full==24);

    // Drive the extracted getArgs2 through the real caller body. Compare
    // with a full getArgs on a separate model with the same changing items.
    Model live, full;
    current.live=&live;
    unsigned conversions=0;
    for (auto [key,slot] : std::vector<std::pair<OUString,int>>{
             {u"Hidden",SID_HIDDEN.n}, {u"Preview",SID_PREVIEW.n}, {u"ViewOnly",SID_VIEWONLY.n}}) {
        for (bool cached:{true,false}) for (int state:{1,0,-1,1}) {
            live.d.m_seqArguments.clear();
            if (cached)live.d.m_seqArguments.push_back({u"Extra",on});
            auto& items=live.d.m_pObjectShell.items;
            items.fields.clear();
            if (state>=0)items.fields[slot]=SfxBoolItem{state!=0};
            full.d=live.d;
            transforms=0;
            auto expected=unpack(full.now({}));
            assert(transforms==1);
            conversions+=transforms;
            bool value=false;
            expected[key] >>= value;
            inputs=transforms=reads=0;
            assert(modelFlag251(&current,key)==value);
            assert(reads==1 && !inputs && !transforms && !current.full);
        }
    }
    assert(conversions==24);
    std::cout<<"24 live framework queries: "<<conversions<<" full conversions, 0 selected, 24 item reads\n";
}
int main() {
    checkFlags();
    for (OUString key : Names{@INPUTS@}) {
        assert(needsMediaItems251({{key,Any{}}}));
        key+=u".Member";
        assert(needsMediaItems251({{u"X",Any{}},{key,Any{}}}));
    }
    Props custom={{u"",Any{}},{u"X",Any{}},{u"Ωxx",Any{}},{u"Extra",Any{}}};
    assert(!needsMediaItems251(custom));
    pool.present=false;
    assert(needsMediaItems251(custom));
    pool.present=true;pool.slot.method=false;
    assert(needsMediaItems251(custom));
    pool.slot.method=true;
    {
        Any text,enabled;
        text <<= OUString(u"saved");
        enabled <<= true;
        const Props args251={{u"Name",enabled},{u"Flag",text},{u"Unknown",enabled},
                             {u"Name",text},{u"Flag",enabled},{u"Invalid",text},{u"Invalid",enabled}};
@PAIR@
        assert(read251(OUString(u"Name"),OUString())=="saved");
        assert(read251(OUString(u"Flag"),false));
        assert(read251(OUString(u"Invalid"),OUString()).empty());
        assert(!read251(OUString(u"Absent"),false));
    }
    Names keys={@KEYS@};
    SfxItemSet inherited;
    int cases=0;
    auto test=[&](const Names& names,int mask, std::uint16_t mode, bool enabled, bool direct) {
        Model old,now;
        auto& items=old.d.m_pObjectShell.items;
        items.parent=&inherited;
        items.extra[u"Unrelated"]<<=true;
        items.formal[171]={u"formal"};
        items.formal[172]={u"filter"};
@VALUES@
        Any v; v<<=false;
        old.d.m_seqArguments={{u"ReadOnly",v,3,1},{u"Extra",v,8,1},{u"Extra",v,9,2}};
        old.d.m_seqArguments.back().Value<<=true;
        now.d=old.d;
        auto expected=old.old(names);
        reads=transforms=inputs=growth=0;
        auto observed=now.now(names);
        assert(old.d.m_seqArguments==now.d.m_seqArguments);
        if(direct) {
            assert(!transforms && !inputs && growth<=1);
            assert(reads==(names.size()==2 && names[0]!=names[1] ? 2 : 1));
            auto want=unpack(expected);
            std::erase_if(want,[&](const auto& p){
                return std::find(names.begin(),names.end(),p.first)==names.end();});
            assert(want==unpack(observed));
            for(const auto& prop:observed)assert(prop.Handle==0 && prop.State==0);
        } else {
            assert(expected==observed);
            assert(names.empty() || inputs==0);
        }
        ++cases;
    };
    for(auto key:keys){
        for(int mask:{0,1,0x555,0x2aa,0x7ff}){
            for(unsigned mode:{0u,32767u,32768u,65535u}){
                for(bool enabled:{true,false}) {
                    test({key},mask,mode,enabled,true);
                    for(auto other:keys)test({key,other},mask,mode,enabled,true);
                }
            }
        }
    }
    for(Names names:std::vector<Names>{{},{u"WinExtent"},{u"DocumentBorder",u"LockSave"},
            {u"PreusedFilterName"},{u"LockEditDoc",u"Hidden",u"ViewOnly"},
            {OUString(u"LockSave\0X",10)},{u"lockPrint"},{u"Other",u"PluginMode"}})
        test(names,2047,65535,false,false);
    for (unsigned mask=0;mask<32;++mask) {
        Model ref,live;
        auto& items=ref.d.m_pObjectShell.items;
        items.extra[u"Unrelated"] <<= true;
        if(mask&1) items.formal[171]={u"formal"};
        if(mask&2) items.formal[172]={u"writer8"};
        if(mask&4) items.fields[99]=SfxStringItem{mask&8 ? u"" : u"override"};
        if(mask&16) items.fields[SID_DOCINFO_TITLE.n]=SfxStringItem{u"title"};
        items.parent=&inherited;
        live.d=ref.d;
        for(const auto& pair : std::vector<Names>{{u"DocumentTitle",u"SuggestedSaveAsName"},
                {u"FilterName",u"NoAutoSave"},{u"SuggestedSaveAsName",u"FilterName"},
                {u"FilterName",u"FilterName"}}) {
            auto want=unpack(ref.old(pair));
            std::erase_if(want,[&](const auto& p){
                return std::find(pair.begin(),pair.end(),p.first)==pair.end();});
            transforms=inputs=0;
            assert(unpack(live.now(pair))==want);
            assert(!transforms && !inputs);
            ++cases;
        }
    }
    {
        Model ref,live;
        ref.d.m_pObjectShell.items.formal[172]={u"invalid",false};
        live.d=ref.d;
        assert(ref.old({u"FilterName"})==live.now({u"FilterName"}));
    }
    for (unsigned mask=0; mask<8; ++mask) {
        Names mixed{u"Unrelated", u"winExtent", OUString(u"DocumentBorder\0X",16)};
        unsigned bit=1;
        for (auto key : {u"WinExtent",u"PreusedFilterName",u"DocumentBorder"}) {
            if (mask & bit) {
                mixed.push_back(key);
                mixed.push_back(key);
            }
            bit <<= 1;
        }
        test(mixed,2047,65535,false,false);
    }
    pool.present=false;
    test({u"LockEditDoc"},2047,1,true,false);
    pool.present=true;pool.slot.method=false;
    test({u"PluginMode"},2047,1,true,false);
    pool.slot.method=true;SfxApplication::exists=false;
    test({u"LockPrint"},2047,1,true,false);
    SfxApplication::exists=true;
    Model a,b;
    a.d.m_pObjectShell.active=false;
    b.d.m_pObjectShell.active=false;
    assert(a.old({u"Hidden"})==b.now({u"Hidden"}));
    a.d.m_pObjectShell.active=b.d.m_pObjectShell.active=true;
    for(int i=0;i<100;i++){
        Any v; v<<=sal_Int16(i);
        a.d.m_seqArguments.push_back({i%3?u"X":u"ReadOnly",v,i,1});
    }
    b.d=a.d;
    growth=0;
    auto result=a.old({});
    int oldGrowth=growth;
    growth=0;
    assert(result==b.now({}) && growth==0 && a.d.m_seqArguments==b.d.m_seqArguments);
    auto repeat=a.old({});
    transforms=inputs=0;
    assert(repeat==b.now({}) && a.d.m_seqArguments==b.d.m_seqArguments);
    assert(inputs==0 && transforms==1);
    // A late known property after the purely custom sequence must
    // immediately re-enter conversion, even with a repeated property.
    b.d.m_seqArguments.push_back({u"ReadOnly",Any{}});
    b.d.m_seqArguments.push_back({u"ReadOnly",Any{}});
    a.d=b.d;
    auto changed=a.old({});
    transforms=inputs=0;
    assert(changed==b.now({}) && a.d.m_seqArguments==b.d.m_seqArguments);
    assert(inputs==1 && transforms==2);
    inputs=0;
    b.now({});
    assert(!inputs);
    b.d.m_seqArguments.clear();
    inputs=0;b.now({});assert(!inputs);
    for(int i=0;i<1000;i++){
        auto& fields=b.d.m_pObjectShell.items.fields;
        fields[SID_LOCK_SAVE.n]=SfxBoolItem{bool(i%2)};
        auto r=b.now({u"LockSave"});
        assert(r.size()==1 && std::get<bool>(r.front().Value.v)==bool(i%2));
        fields.clear();
        assert(b.now({u"LockSave"}).empty());
    }
    std::cout<<cases<<" descriptor cases and 2000 live changes, old cache growth calls "
             <<oldGrowth<<", new fixed-size cache, ok\n";
}
