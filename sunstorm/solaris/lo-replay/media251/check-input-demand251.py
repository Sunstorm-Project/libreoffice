"""Exercise scanner decisions with counting language service adapters."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
m = runpy.run_path(str(here/'input-demand251.py'))


def source(name):
    return subprocess.check_output(['git','show','HEAD:'+name],cwd=here,text=True)


original = source('svl/source/numbers/zforfind.cxx')
changed = m['scanner'](original)
ac = m['autocorrect'](source('editeng/source/misc/svxacorr.cxx'))
assert ac.count(m['ordinal']) == 1
guard = m['ordinal'].split('CharClass&')[0]
cpp = r'''
#include <cassert>
#include <string>
#include <iostream>
using sal_Unicode=char16_t;
using sal_Int32=int;
using sal_Int16=short;
namespace rtl { bool isAsciiDigit(char16_t c){ return c>=u'0' && c<=u'9'; } }
struct OUString: std::u16string {
    using std::u16string::u16string;
    int getLength() const {return size();}
    int toInt32() const {return std::stoi(std::string(begin(),end()));}
};
struct Services {
    int calls=0, months=12;
    struct {struct {int n=12; int getLength() const {return n;}} Months;} names;
    bool gregorian=true;
    Services* GetLocaleData(){return this;}
    Services* GetCalendar(){++calls;return this;}
    int getNumberOfMonthsInYear(){return months;}
    Services* GetCharClass(){++calls;return this;}
    OUString uppercase(OUString s){
        for(auto& c:s) if(c>=u'a' && c<=u'z') c-=32;
        return s;
    }
} mrCurrentLanguageData;
auto scanNames251(Services* p){return p->gregorian?&p->names:nullptr;}
void TransformInput(int,Services&,OUString& s){for(auto& c:s) if(c==u'١') c=u'1';}
OUString IsNumberFormatMain(const OUString& s,int){return s;}
OUString convert(const OUString& rString){
    int rNatNum=0,pFormat=0;
    OUString res;
''' + m['numeric'] + '''
    return res;
}
bool candidate251(const OUString& rTxt,int nSttPos,int nEndPos){
''' + guard + '''
    return true;
}
'''
for name,body in [('before',original),('after',changed)]:
    start=body.index('    sal_Int32 nMonthsInYear = -1;' if name=='after' else '    const sal_Int32 nMonthsInYear =')
    first=body.index('                    sal_Int32 nMaxLen, nMaxVal;',start)
    end=body.index('                }',body.index('bOk = (1 <= nNum && nNum <= nMaxVal);',first)+50)
    cpp += 'bool '+name+'(char c,const OUString* sStrArray){int nNext=0; bool bOk=true;\n'
    cpp += body[start:body.index('\n',start)]+'\n'+body[first:end]+'\nreturn bOk;}\n'
cpp += r'''
int main(){
    auto& lang=mrCurrentLanguageData;
    for(bool greg:{false,true}) for(int months:{12,13}){
        lang.gregorian=greg; lang.months=lang.names.Months.n=months;
        for(char field:{'M','D'}) for(int n=-10;n<=1100;++n){
            auto num=std::to_string(n);
            OUString s(num.begin(),num.end());
            bool expected=before(field,&s);
            lang.calls=0;
            assert(after(field,&s)==expected);
            assert(lang.calls==(!greg && field=='M' && n>0 && n<100));
        }
    }
    int skipped=0;
    for(int i=0;i<65536;++i){
        OUString s(1,char16_t(i));
        OUString expected=lang.uppercase(s);
        TransformInput(0,lang,expected);
        lang.calls=0;
        assert(convert(s)==expected);
        skipped+=!lang.calls;
    }
    assert(skipped==18);
    for(auto s:{u"1st",u"2nd",u"3rd",u"4th",u"1ros",u"1ª",u"١a",u"1er"})
        assert(candidate251(s,0,std::char_traits<char16_t>::length(s)));
    assert(!candidate251(u"foo123",3,6));
    assert(!candidate251(u"xyz",0,0));
    int bypassed=0;
    for(int i=0;i<262144;++i){
        OUString s=u"[";
        for(int j=0;j<6;++j) s+=u"0a2B-١º."[(i>>(j*3))&7];
        s+=u"]";
        if(!candidate251(s,1,7)){
            ++bypassed;
            bool digit=false;
            for(int j=1;j<7;++j) digit|=rtl::isAsciiDigit(s[j]) || s[j]==u'١';
            assert(!digit || rtl::isAsciiDigit(s[6]));
        }
    }
    std::cout<<"Ordinal prechecks skipped "<<bypassed<<" of 262144 cases\n";
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'input'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                   input=cpp,text=True,check=True)
    subprocess.run([exe],check=True)
