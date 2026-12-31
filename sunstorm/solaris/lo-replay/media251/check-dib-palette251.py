# SPDX-License-Identifier: MPL-2.0
"""Compare the actual indexed DIB loops with their pinned originals."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile

api=runpy.run_path(str(Path(__file__).with_name('dib-palette251.py')))
original=Path(sys.argv[1]).read_text()
trial=api['transform'](original)


def extract(source,ns):
    begin=source.index('BitmapColor SanitizePaletteIndex(')
    reader=source.index('bool ImplReadDIBBits(',begin)
    body=source.index('        if (bRLE)',reader) if ns=='old' else source.index('        // The source palette',reader)
    stop=source.index('                case 16:',body)
    return 'namespace '+ns+' {\n'+source[begin:reader]+'''
bool decode(Stream& rIStm,DIBV5Header rHeader,BitmapWriteAccess& rAcc,
            const BitmapPalette& rPalette,bool bTopDown,bool bRLE,sal_uInt64 nAlignedWidth) {
    const int nWidth=rAcc.Width(),nHeight=rHeader.nHeight;
''' + source[body:stop] + '''
            }
        }
        return true;
    }
}
'''


code=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <vector>
#include <array>
using sal_uInt8=uint8_t;
using sal_uInt16=uint16_t;
using sal_uInt64=uint64_t;
using sal_uLong=uint32_t;
using Scanline=uint8_t*;
using BitmapColor=uint8_t;
namespace tools {using Long=int;}
constexpr int RLE_4=2;
static int warnings;
#define SAL_WARN_IF(test,tag,msg) do { if(test) ++warnings; } while(false)
struct DIBV5Header {int nHeight,nBitCount,nCompression; unsigned nSizeImage;};
struct BitmapPalette {
    sal_uInt16 size;
    mutable int calls=0;
    sal_uInt16 GetEntryCount() const {++calls;return size;}
    int operator[](int i) const {assert(!i);return 0;}
};
struct Stream {
    std::vector<uint8_t> bytes;
    unsigned pos=0;
    unsigned remainingSize() const {return bytes.size()-pos;}
    unsigned ReadBytes(Scanline p,unsigned size){
        size=std::min(size,remainingSize());
        std::copy_n(bytes.data()+pos,size,p);
        pos+=size;
        return size;
    }
};
enum class ScanlineFormat { N8BitPal, Other };
struct BitmapWriteAccess {
    std::array<uint8_t,520> pixels;
    bool indexed;
    unsigned writes=0;
    explicit BitmapWriteAccess(bool b):indexed(b){pixels.fill(99);}
    int Width() const {return 257;}
    unsigned GetScanlineSize() const {return 260;}
    auto GetScanlineFormat() const {return indexed?ScanlineFormat::N8BitPal:ScanlineFormat::Other;}
    Scanline GetScanline(int y){assert(y>=0 && y<2);return pixels.data()+260*y;}
    void Erase(int i){pixels.fill(i);}
    void SetPixelOnData(Scanline p,int x,int i){assert(x>=0 && x<Width());p[x]=i;++writes;}
};
''' + extract(original,'old') + extract(trial,'next251') + r'''
int main(){
    for(int bits:{1,4,8}) for(int n:{0,1,2,7,16,255,256}) for(bool indexed:{false,true})
    for(bool top:{false,true}) for(bool rle:{false,true}){
        if(rle && (bits==1 || !n))continue;
        unsigned stride=((257*bits+31)/32)*4;
        Stream original;
        if(rle) original.bytes={9,254,0,0,0,4,255,0,32,5,0,1};
        else for(unsigned i=0;i<stride*2;i++)original.bytes.push_back(uint8_t(i));
        for(unsigned cut=0;cut<=(rle?11u:1u);++cut){
            Stream a=original;
            a.bytes.resize(a.bytes.size()-cut);
            Stream b=a;
            DIBV5Header header{2,bits,bits==4?2:1,a.remainingSize()};
            BitmapPalette x{sal_uInt16(n)},y=x;
            BitmapWriteAccess left(indexed),right(indexed);
            warnings=0;
            bool ok=old::decode(a,header,left,x,top,rle,stride);
            int oldWarnings=warnings;
            warnings=0;
            assert(next251::decode(b,header,right,y,top,rle,stride)==ok);
            assert(a.pos==b.pos && warnings==oldWarnings && left.pixels==right.pixels);
            assert(y.calls==1);
            if(!rle && bits==8 && n==256 && indexed && !cut)
                assert(x.calls==514 && left.writes==514 && right.writes==0);
        }
    }
}
'''
with tempfile.TemporaryDirectory() as temp:
    exe=Path(temp)/'check'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Indexed DIB output, warnings, padding, row order, RLE, truncation and lookup counts matched')
