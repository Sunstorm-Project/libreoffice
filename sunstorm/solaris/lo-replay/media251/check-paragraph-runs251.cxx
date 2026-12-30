// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <iostream>
#include <memory>
#include <string>
#include <tuple>
#include <vector>
#include <unicode/ubidi.h>
#include <unicode/uchar.h>
#include <unicode/uscript.h>

using sal_Int32 = int32_t;
using sal_Int16 = int16_t;
using sal_uInt8 = uint8_t;
using sal_uInt16 = uint16_t;
using sal_uInt32 = uint32_t;
namespace css::text::ScriptHintType {
enum { AUTOMATIC, IGNORE, LATIN, ASIAN, COMPLEX };
}
namespace css::i18n {
namespace ScriptType { constexpr sal_Int16 WEAK=0, LATIN=1, ASIAN=2, COMPLEX=3; }
namespace UnicodeType {
enum { NON_SPACING_MARK=U_NON_SPACING_MARK, ENCLOSING_MARK=U_ENCLOSING_MARK,
       COMBINING_SPACING_MARK=U_COMBINING_SPACING_MARK };
}
struct XBreakIterator {
    short getScriptType(const std::u16string& s, int n) {
        return s[n]==u' ' ? 0 : s[n]==u'中' ? 2 : s[n]==u'א' ? 3 : 1;
    }
};
}
namespace i18n = css::i18n;
using namespace css::i18n;
namespace unicode {
int getUnicodeType(int n) { return u_charType(n); }
int getScriptClassFromUScriptCode(UScriptCode code) {
    return code==USCRIPT_ARABIC ? 3 : code==USCRIPT_HAN ? 2 : 0;
}
}
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const { return empty(); }
    int getLength() const { return size(); }
    const char16_t* getStr() const { return data(); }
    std::u16string_view subView(int n,int len) const { return std::u16string_view(*this).substr(n,len); }
    OUString replaceAt(int n,int len,std::u16string_view part) const {
        OUString result=*this; result.replace(n,len,part); return result;
    }
    int iterateCodePoints(int* pos,int step=1) const {
        int c;
        if (step<0) { U16_PREV(data(),0,*pos,c); }
        else if (!step) { U16_GET(data(),0,*pos,getLength(),c); }
        else { U16_NEXT(data(),*pos,getLength(),c); }
        return c;
    }
};
namespace uno {
template<class T> struct Reference {
    T* p=nullptr;
    bool is() const { return p; }
    T* operator->() const { return p; }
};
}
namespace SvtLanguageOptions {
short GetI18NScriptTypeOfLanguage(short n) { return n; }
}
using ScriptTypePosInfos=std::vector<std::tuple<int,int,int>>;
using WritingDirectionInfos=ScriptTypePosInfos;
enum { EE_FEATURE_FIELD, EE_CHAR_SCRIPT_HINT };
#define ENGINE(NS) namespace NS { \
    sal_Int16 GetScriptClass(sal_uInt32); \
    enum class ScriptHintType : sal_uInt16; \
    struct SvxScriptHintItem { ScriptHintType GetValue() const {return ScriptHintType(3);} }; \
    struct EditCharAttrib : SvxScriptHintItem { \
        OUString value; int GetStart() const {return 0;} int GetEnd() const {return 1;} \
        const OUString& GetFieldValue() const {return value;} \
        const SvxScriptHintItem* GetItem() const {return this;} \
    }; \
    using EditCharAttribField=EditCharAttrib; \
    struct ContentNode { \
        OUString text; EditCharAttrib field; bool fields=false, hints=false; \
        int Len() const {return text.getLength();} OUString GetString() const {return text;} \
        ContentNode& GetCharAttribs(){return *this;} \
        EditCharAttrib* FindNextAttrib(int type,int n){return !n && (type ? hints : fields) ? &field : nullptr;} \
        EditCharAttrib* FindAttribRightOpen(int,int){return nullptr;} \
    }; \
    struct ParaPortion { \
        ContentNode node; ScriptTypePosInfos types,dirs; \
        ContentNode* GetNode(){return &node;} \
        auto& getScriptTypePosInfos(){return types;} auto& getWritingDirectionInfos(){return dirs;} \
    }; \
    struct Engine { \
        ParaPortion para; int calls=0; bool rtl=false; short lang=1; XBreakIterator bi; \
        Engine& GetParaPortions(){return *this;} ParaPortion* SafeGetObject(int){return &para;} \
        short GetDefaultLanguage(){return lang;} bool IsRightToLeft(int){return rtl;} \
        uno::Reference<XBreakIterator> ImplGetBreakIterator(){++calls;return {&bi};} \
        void InitWritingDirections(int) { \
            UErrorCode err=U_ZERO_ERROR; UBiDi* b=ubidi_open(); auto& t=para.node.text; \
            ubidi_setPara(b,t.data(),t.getLength(),rtl,nullptr,&err);assert(U_SUCCESS(err)); \
            for(int p=0,end;p<t.getLength();p=end){UBiDiLevel l;ubidi_getLogicalRun(b,p,&end,&l);para.dirs.emplace_back(l,p,end);} \
            ubidi_close(b); \
        } \
        void init(int); \
    }; \
}
ENGINE(before)
ENGINE(after)
// SCANNERS

int main() {
    unsigned cases=0;
    auto compare=[&](OUString s,bool rtl,short lang,bool hint,const char16_t* field){
        before::Engine a;
        after::Engine b;
        auto setup=[&](auto& e){
            e.lang=lang;e.rtl=rtl;e.para.node.text=s;e.para.node.hints=hint;
            if(field){e.para.node.fields=true;e.para.node.field.value=field;}
            e.init(0);
        };
        setup(a);setup(b);
        assert(a.para.types==b.para.types && a.para.dirs==b.para.dirs);
        assert(a.calls==!s.empty() && b.calls==bool(field && *field));
        auto x=before::MakeDirectionChangeScanner(s,rtl);
        auto y=after::MakeDirectionChangeScanner(s,rtl);
        for(int j=0;j<2;++j) {
            x->Reset();y->Reset();
            for(;;) {
                assert(x->AtEnd()==y->AtEnd());
                auto p=x->Peek();auto q=y->Peek();
                assert(p.m_nStartIndex==q.m_nStartIndex && p.m_nEndIndex==q.m_nEndIndex
                    && p.m_nLevel==q.m_nLevel && p.m_bHasEmbeddedStrongLTR==q.m_bHasEmbeddedStrongLTR);
                if(x->AtEnd())break;
                x->Advance();y->Advance();
            }
            for(int i=0;i<s.getLength();++i)assert(x->GetLevelAt(i)==y->GetLevelAt(i));
        }
        ++cases;
    };
    for(char16_t a=32;a<=126;++a)
        for(char16_t b=32;b<=126;++b)
            compare({a,b},false,3,false,nullptr);
    for(bool rtl:{false,true})for(short lang:{1,2,3})for(bool hint:{false,true}) {
        for(auto s:{u"",u"    ",u"  123",u" +-* !",u"abc",u"abc\t123",u"abc\u0300",u"中あ",u"א12 abc",
                    u"\u200fA\u200e",u"abc\u202b123\u202c",u"\U0001F680 ok",u"\u202f\u1820"})
            compare(s,rtl,lang,hint,nullptr);
        for(auto value:{u"",u" ",u"abc",u" abc中",u"א"})compare(u"\1z",rtl,lang,hint,value);
    }
    std::cout<<cases<<" matching script and direction cases including field demand and resets\n";
}
