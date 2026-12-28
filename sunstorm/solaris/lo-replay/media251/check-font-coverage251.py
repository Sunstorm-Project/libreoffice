# SPDX-License-Identifier: MPL-2.0
"""Compare generated missing-glyph handling against host Fontconfig and ICU."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).resolve().parent.parent/'font-demand.py'))
src = (Path(sys.argv[1])/api['fonts']).read_text()
base = api['match_queries'](src)
new = api['discover'](src)


def part(text, first, stop):
    i = text.index(first)
    return text[i:text.index(stop,i)]


def method(text, first):
    return part(text,first,'\n    }')+'\n    }\n'


old = part(base,'            std::unique_ptr<sal_uInt32[]> const pRemainingCodes',
           '            if (!Application::IsHeadlessModeEnabled()')
fresh = part(new,'            FcCharSet* codePoints;\n            OUString sStillMissing;',
             '            {\n                if (unchanged)')
code = r'''
#include <fontconfig/fontconfig.h>
#include <unicode/uchar.h>
#include <unicode/uscript.h>
#include <unicode/utf16.h>
#include <cassert>
#include <cstdio>
#include <memory>
#include <optional>
#include <string>
#include <vector>
using sal_Int32=int32_t;
using sal_uInt32=uint32_t;
struct OUString {
    std::u16string s;
    OUString()=default;
    OUString(std::u16string x):s(std::move(x)){}
    OUString(const sal_uInt32* p,int n) {
        while(n--) {
            auto c=*p++;
            if(c>65535) {s.push_back(U16_LEAD(c));s.push_back(U16_TRAIL(c));}
            else s.push_back(c);
        }
    }
    int getLength() const {return s.size();}
    auto getStr() const {return s.data();}
    OUString copy(int i,int n) const {return s.substr(i,n);}
    sal_uInt32 iterateCodePoints(int* i) const {
        UChar32 c;
        U16_NEXT(s.data(),*i,getLength(),c);
        return c;
    }
    bool operator==(const OUString&) const = default;
};
unsigned buffers, checks, lookups;
struct OUStringBuffer {
    std::u16string s;
    explicit OUStringBuffer(int n){++buffers;s.reserve(n);}
    void append(const char16_t* p,int n){s.append(p,n);}
    OUString makeStringAndClear(){return std::move(s);}
};
struct Application {static bool IsHeadlessModeEnabled(){return false;}};
namespace officecfg::Office::Common::PackageKit::EnableFontInstallation {
bool get(){++lookups;return true;}
}
using Match=std::unique_ptr<FcPattern, decltype(&FcPatternDestroy)>;
''' + method(new,'    OUString remaining251(')+method(new,'    bool isEmoji(')+r'''
OUString original(const Match& match251,const OUString& rMissingCodes) {
''' + old + r'''
    return sStillMissing;
}
OUString trial(const Match& match251,const OUString& rMissingCodes,
               std::vector<int> m_aCurrentRequests) {
''' + fresh + r'''
    {
        assert(unchanged || !m_aCurrentRequests.empty());
    }
    return sStillMissing;
}
int main() {
    for(unsigned c=0;c<=0x10ffff;++c) {
        assert(isEmoji(c)==bool(u_hasBinaryProperty(c,UCHAR_EMOJI)));
        if(c<0x980) {
            auto sc=u_getIntPropertyValue(c,UCHAR_SCRIPT);
            assert(sc!=USCRIPT_BENGALI && sc!=USCRIPT_TELUGU && sc!=USCRIPT_ORIYA);
        }
    }
    std::vector<unsigned> alphabet={0,65,0x0301,0x0985,0x0b05,0x0c05,0x1f609,0x20000};
    for(unsigned mask=0;mask<=256;++mask) {
        Match match251(FcPatternCreate(),FcPatternDestroy);
        if(mask!=256) {
            auto set=FcCharSetCreate();
            for(unsigned i=0;i<alphabet.size();++i)
                if(mask&(1u<<i)) assert(FcCharSetAddChar(set,alphabet[i]));
            assert(FcPatternAddCharSet(match251.get(),FC_CHARSET,set));
            FcCharSetDestroy(set);
        }
        for(unsigned i=0;i<alphabet.size();++i) {
            std::rotate(alphabet.begin(),alphabet.begin()+1,alphabet.end());
            auto codes=alphabet;
            codes.insert(codes.end(),alphabet.rbegin(),alphabet.rend());
            OUString input(codes.data(),codes.size());
            auto expected=original(match251,input);
            for(int queued=0;queued<2;++queued) {
                auto start=buffers;
                lookups=0;
                auto after=trial(match251,input,std::vector<int>(queued));
                assert(after==expected);
                assert(lookups==unsigned(queued || input==expected));
                if(input==expected || !expected.getLength()) assert(start==buffers);
                ++checks;
            }
        }
    }
    std::printf("%u coverage and pending-request checks, all emoji values matched\n",checks);
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'compare'
    flags = shlex.split(subprocess.check_output(
        ['pkg-config','--cflags','--libs','fontconfig','icu-uc'], text=True))
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe,*flags],input='#include <algorithm>\n'+code,text=True,check=True)
    subprocess.run([exe],check=True)
