"""Check SS2 scale admission and actual kernel scanline boundaries without X."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
patch = runpy.run_path(str(here.parent/'graphics-storage.py'))


def read(path):
    return subprocess.check_output(['git', 'show', 'HEAD:'+path], cwd=here, text=True)


original = read(patch['unit'])
source = patch['transform'](original)
assert 'ScaleTask' not in source and 'ThreadPool' not in source
assert source.count('rCache.insert(') == 1
assert source.index('pReadAccess.reset();') < source.index('rBitmap.AdaptBitCount')
assert source.index('if (!pReadAccess)') < source.index('Bitmap aOutBmp(')
assert source.index('nDstH <= 1') < source.index('const bool cacheable')
assert 'cacheable ? rCache.find(aKey) : rCache.end()' in source
assert 'if (cacheable && aOutBmp.GetSizePixel()' in source
helper = read('include/vcl/bitmap/BitmapFilter.hxx')
dispatch = source[source.index('            static const bool unsplit'):
                  source.index('        }\n        pWriteAccess.reset();')]
cpp = r'''
#include <cassert>
#include <climits>
#include <functional>
#include <cstdlib>
#include <vector>
#include <utility>
using sal_Int32 = int;
namespace tools { using Long = long; }
namespace vcl::bitmap {
''' + helper[helper.index('template <int STRIP_SIZE>'):helper.index('} // end vcl::bitmap')] + '''
}
bool admit(int nDstW, int nDstH, bool bHMirr=false, bool bVMirr=false) {
''' + patch['policy'] + '''
    return cacheable;
}
struct Input { int h,w; int Height(){return h;} int Width(){return w;} };
int main() {
    assert(admit(64,64) && admit(128,32));
    assert(!admit(65,64) && !admit(INT_MAX,INT_MAX));
    assert(!admit(32,32,true) && !admit(32,32,false,true));
    for (int nEndY : {1,31,32,33,63,64,65,127,1023}) {
        for(int w : {511,512}) for(int h : {511,512}) {
            Input input{h,w};
            auto pReadAccess=&input;
            int aContext=0;
            constexpr int constScaleThreadStrip=32;
            std::vector<std::pair<int,int>> expected,actual;
            if (w>=512 && h>=512 && !std::getenv("VCL_NO_THREAD_SCALE"))
                vcl::bitmap::generateStripRanges<32>(0,nEndY,[&](int i,int j,bool){
                    expected.emplace_back(i,j);
                });
            else expected.emplace_back(0,nEndY);
            auto pScaleRangeFn=[&](int,int i,int j){actual.emplace_back(i,j);};
''' + dispatch + '''
            assert(expected==actual);
        }
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',binary],
                   input=cpp, text=True, check=True)
    for env in ({}, {'VCL_NO_THREAD_SCALE':'1'}):
        subprocess.run([binary], env=env, check=True)
print('Scale admission, source lifetime ordering and kernel ranges passed')
