# SPDX-License-Identifier: MPL-2.0
"""Compare original and shared mapper scans with instrumented UNO adapters."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('locale-discovery251.py')))
raw = (Path(sys.argv[1])/api['wrapper']).read_text()
trial = api['data'](raw)


def scans(text, original):
    start = text.index('void LocaleDataWrapper::loadData()')
    currency = text.index('    loadCurrencyFormats();' if original else '    css::uno::Reference< css::i18n::XNumberFormatCode > xNFC',start)
    cal = text.index('    {\n        xDefaultCalendar.reset();',currency)
    date = text.index('\n    }',cal)+6
    end = text.index('    loadDateOrders();' if original else '    xNFC.clear();',date)
    end = text.index(';',end)+1
    return text[currency:cal]+'    calendar();'+text[date:end]


def method(name):
    start = raw.index('void LocaleDataWrapper::'+name+'()')
    return raw[start:raw.index('\n}',start)+2].replace('LocaleDataWrapper::'+name+'()', name+'()')


code = r"""
#include <cassert>
#include <memory>
#include <stdexcept>
#include <tuple>
#include <vector>
using sal_Int32=int;
struct OUString { int id; int indexOf(char) const {return id%2 ? 4 : -1;} };
enum class DateOrder { DMY, MDY };
enum class LongDateOrder { DMY, MDY };
DateOrder getDateOrderFromLongDateOrder(LongDateOrder x){return DateOrder(int(x));}
namespace KNumberFormatUsage { enum { CURRENCY=1, DATE=3 }; }
namespace KNumberFormatType { enum { MEDIUM=1, LONG=2 }; }
namespace NumberFormatIndex { constexpr int DATE_SYS_DDMMYYYY=3; }
struct NumberFormatCode { int Type,Index; bool Default; OUString Code; };
namespace uno {
template<class T> struct Sequence : std::vector<T> {
    int getLength() const {return this->size();}
    T* getArray(){return this->data();}
};
template<class T> struct Reference : std::shared_ptr<T> {
    Reference(std::shared_ptr<T> x):std::shared_ptr<T>(x){}
    void clear(){this->reset();}
};
}
int builds,active,events,fail,mask;
void event(int n){ events=events*10+n; if(fail==n)throw n; }
void calendar(){event(2);}
namespace i18n {
struct XNumberFormatCode {
    XNumberFormatCode(){++builds;++active;}
    ~XNumberFormatCode(){--active;}
    uno::Sequence<NumberFormatCode> getAllFormatCode(int usage,int locale) {
        assert(locale==77);
        event(usage);
        uno::Sequence<NumberFormatCode> rows;
        for(int i=0;i<4;++i) if(mask & (1<<(i+(usage==3?4:0))))
            rows.push_back({i%3,i,i==1,{i}});
        return rows;
    }
};
struct NumberFormatMapper {
    static auto create(int context){
        assert(context==33);
        if(fail==4)throw 4;
        return std::make_shared<XNumberFormatCode>();
    }
};
}
namespace css { namespace uno=::uno; namespace i18n=::i18n; }
struct Wrapper {
    int nCurrPositiveFormat=-1,nCurrNegativeFormat=-1,nCurrFormatDefault=0,m_xContext=33;
    DateOrder nDateOrder{};
    LongDateOrder nLongDateOrder{};
    struct Tag { int getLocale(){return 77;} } maLanguageTag;
    bool areChecksEnabled(){return false;}
    template<class T> void outputCheckMessage(T){}
    int appendLocaleInfo(const char16_t*){return 1;}
    LongDateOrder scanDateOrderImpl(OUString code){return LongDateOrder(code.id%2);}
    void scanCurrFormatImpl(OUString code,int start,int& sign,int& par,int& num,int& blank,int& sym){
        sign=start;par=-1;num=code.id;blank=-1;sym=2;
    }
""" + method('loadCurrencyFormats') + method('loadDateOrders') + '''
    void before(){
''' + scans(raw,True) + '''
    }
    void after(){
''' + scans(trial,False) + '''
    }
};
auto run(bool old) {
    Wrapper w;
    builds=events=0;
    int error=0;
    try {if(old)w.before();else w.after();}catch(int n){error=n;}
    assert(!active && error==fail);
    assert(builds==(fail==4 ? 0 : (old && (!fail || fail==3) ? 2 : 1)));
    return std::make_tuple(events,error,w.nCurrPositiveFormat,w.nCurrNegativeFormat,w.nDateOrder,w.nLongDateOrder);
}
int main(){
    for(mask=0;mask<256;++mask)for(fail=0;fail<=4;++fail){
        auto expected=run(true);
        assert(expected==run(false));
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'formats'
    subprocess.run(['c++','-std=c++17','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('1280 currency, calendar and date scenarios matched with a single operation-local mapper')
