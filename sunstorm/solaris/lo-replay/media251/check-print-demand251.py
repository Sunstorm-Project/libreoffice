# SPDX-License-Identifier: MPL-2.0
"""Exercise extracted print code with counted resources and injected I/O errors."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

units = runpy.run_path(str(Path(__file__).with_name('print-demand251.py')))['units']
source = Path(sys.argv[1])
original = [(source/name).read_text() for name in units]
controller, dialog, spool = [fn(data) for fn,data in zip(units.values(),original,strict=True)]


def section(text, start, end='\n}'):
    pos = text.index(start)
    return text[pos:text.index(end,pos)+len(end)]+'\n'


def extract(cache, printer):
    return (section(cache,'class ImplPageCache','\n};')
            + section(printer,'void SalGenericInstance::updatePrinterUpdate()'))


code = r"""
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <memory>
#include <vector>
using sal_Int32 = int;
using sal_uInt64 = unsigned long long;
namespace tools { using Long = int; }
struct Size {
    int w=0,h=0;
    int Width() const { return w; }
    int Height() const { return h; }
    bool IsEmpty() const {return w<=0 || h<=0;}
    bool operator==(const Size&) const = default;
};
struct PrinterController { using PageSize = Size; };
struct GDIMetaFile {
    static inline int live=0;
    int actions=1,bytes=32;
    GDIMetaFile(){ ++live; }
    GDIMetaFile(const GDIMetaFile& rhs){ ++live; *this=rhs; }
    ~GDIMetaFile(){ --live; }
    void Clear(){ actions=bytes=0; }
    int GetActionSize() const { return actions; }
    int GetSizeBytes() const { return bytes; }
};
bool disabled=false, ready=false;
int requests=0, posts=0;
namespace psp {
struct PrinterInfoManager {
    static PrinterInfoManager& get(){ static PrinterInfoManager m; ++requests; return m; }
    bool checkPrintersChanged(bool) { return true; }
};
}
struct Application {
    static Application GetSettings(){ return {}; }
    Application GetMiscSettings(){ return {}; }
    bool GetDisablePrinting(){ return disabled; }
};
struct SalGenericInstance {
    bool isPrinterInit(){ return ready; }
    void PostPrintersChanged(){ ++posts; }
    void updatePrinterUpdate();
};
namespace before {
struct SalGenericInstance : ::SalGenericInstance { void updatePrinterUpdate(); };
""" + extract(original[0],original[2]) + """
}
""" + extract(controller,spool) + section(dialog,'static Size previewExtent251') + r"""
namespace preview {
enum class MapUnit { Map100thMM, MapPixel };
using MapMode=MapUnit;
using Point=Size;
namespace DrawModeFlags { enum { GrayLine=1,GrayFill=2,GrayText=4,GrayBitmap=8,GrayGradient=16 }; }
constexpr int COL_WHITE=1;
using Wallpaper=int;
enum class BmpScaleFlag {BestQuality};
int draws=0,live=0,maximum=0,scales=0;
bool fail=false;
struct Bitmap {
    Size size{};
    Size GetSizePixel() const {return size;}
    void Scale(Size target,BmpScaleFlag){assert(!live);size=target;++scales;}
};
struct Application {static int* GetDefaultDevice(){static int device;return &device;}};
struct VirtualDevice {
    int dpi=0;
    explicit VirtualDevice(int){assert(!live);++live;}
    ~VirtualDevice(){--live;}
    void SetReferenceDevice(int x,int){dpi=x;}
    Size PixelToLogic(Size size,MapMode) {return {int(2540.*size.w/dpi),int(2540.*size.h/dpi)};}
    bool SetOutputSizePixel(Size s,bool) {
        assert(s.w>0 && s.h>0 && s.w*s.h<=262144);
        maximum=std::max(maximum,s.w*s.h);
        return !fail;
    }
    void EnableOutput(){}
    void SetBackground(int){}
    void Erase(){}
    void SetMapMode(MapMode){}
    int GetDrawMode(){return 0;}
    void SetDrawMode(int){}
    Bitmap GetBitmap(Point,Size s){return {s};}
};
template<class T> struct ScopedVclPtrInstance:std::unique_ptr<T> {
    explicit ScopedVclPtrInstance(int x):std::unique_ptr<T>(new T(x)){}
    void disposeAndClear(){this->reset();}
};
struct GDIMetaFile {
    void WindStart(){}
    void Scale(double x,double y){assert(x>0 && x==y);}
    void Play(VirtualDevice&,Point,Size){++draws;}
};
struct PrintDialog {
    struct PrintPreviewWindow {
        Size maPreviewSize{300,400},maOrigSize{21000,28000};
        int mnDPIX=600,mnDPIY=600;
        Bitmap maPreviewBitmap;
        bool mbGreyscale=true;
        struct {bool empty=true; bool isEmpty() const {return empty;}} maReplacementString;
        GDIMetaFile maMtf;
        void preparePreviewBitmap();
    };
};
""" + section(dialog,'void PrintDialog::PrintPreviewWindow::preparePreviewBitmap()') + r"""
void verify() {
    PrintDialog::PrintPreviewWindow p;
    p.preparePreviewBitmap();
    assert(!live && draws==1 && scales==1 && p.maPreviewBitmap.size==p.maPreviewSize);
    p.preparePreviewBitmap();
    assert(draws==1);
    p.maReplacementString.empty=false;
    p.preparePreviewBitmap();
    assert(draws==1 && p.maPreviewBitmap.size==Size());
    p.maReplacementString.empty=true;
    fail=true;
    p.preparePreviewBitmap();
    assert(draws==1 && !live && p.maPreviewBitmap.size==Size());
    fail=false;
    p.maPreviewSize={900,1200};
    p.preparePreviewBitmap();
    assert(draws==2 && p.maPreviewBitmap.size==previewExtent251(p.maPreviewSize,1.0));
    assert(!live);
    printf("Largest requested offscreen surface %d pixels\n",maximum);
}
}
struct Input { size_t left; bool fail=false; };
using oslFileHandle = Input*;
constexpr int osl_File_E_None=0;
int osl_readFile(Input* f,char* buffer,size_t n,sal_uInt64* count) {
    assert(n==8192);
    if(f->fail) return 1;
    *count=std::min({n,f->left,size_t(4000)});
    std::fill_n(buffer,*count,'x');
    f->left-=*count;
    return 0;
}
bool shortWrite=false,flushError=false;
size_t writeTest(char* buf,size_t n,size_t count,FILE* f) {
    return fwrite(buf,n,count-shortWrite,f);
}
#define fwrite writeTest
#define fflush(f) (flushError ? -1 : std::fflush(f))
""" + section(spool,'static __attribute__((noinline)) bool copyPrint251') + r"""
#undef fwrite
#undef fflush
struct OUString {
    int pData=0;
    int getLength() const {return 0;}
};
struct OUStringBuffer {
    explicit OUStringBuffer(int){}
    template<typename T> void append(T){}
    OUString makeStringAndClear(){return {};}
};
struct PDFPrintFile {
    OUString maTmpURL;
    struct { Size maPageSize; int mnPaperBin; } maParameters{};
};
struct Job {
    void setPaper(int,int){}
    void setPaperBin(int){}
} m_aJobData;
int TenMuToPt(int n){return n;}
struct Printer { int GetName(){return 0;} };
namespace view {
enum State {PrintableState_JOB_ABORTED,PrintableState_JOB_SPOOLED,PrintableState_JOB_SPOOLING_FAILED};
}
struct Controller {
    bool isDirectPrint(){return false;}
    int state=-1;
    void setJobState(int s){state=s;}
};
enum Fault {Ok,NoFile,NoSeek,NoProvider,BadRead,BadWrite,BadFlush,Rejected,Aborted,EmitFailed};
Fault fault;
int opens,closes,starts,ends,removed;
constexpr int osl_Pos_Absolut=0,osl_File_OpenFlag_Read=0;
void osl_openFile(int,Input** out,int) {
    ++opens;
    if(fault!=NoFile) *out=new Input{18000,fault==BadRead};
}
int osl_setFilePos(Input*,int,int){return fault==NoSeek;}
void osl_closeFile(Input* p){delete p; ++closes;}
void osl_removeFile(int){++removed;}
#define SAL_INFO(...)
struct PrinterInfoManager {
    static PrinterInfoManager& get(){static PrinterInfoManager m; return m;}
    FILE* startSpool(int,bool) {
        ++starts;
        return fault==NoProvider ? nullptr : tmpfile();
    }
    bool endSpool(int,OUString,FILE* stream,Job&,bool first,OUString) {
        assert(first==(ends==0));
        ++ends;
        fclose(stream);
        return fault!=Rejected;
    }
};
bool submit(Controller& i_rController) {
    Printer printer;
    auto xPrinter=&printer;
    bool bSuccess=fault!=EmitFailed, bAborted=fault==Aborted;
    const OUString* i_pFileName=nullptr;
    OUString i_rJobName;
    int nOuterJobs=2;
    std::vector<OUString> aFaxNumbers;
    std::vector<PDFPrintFile> aPDFFiles(3);
""" + section(spool,'    // spool files') + r"""
void testSubmit() {
    for(auto f:{Ok,NoFile,NoSeek,NoProvider,BadRead,BadWrite,BadFlush,Rejected,Aborted,EmitFailed,Ok}) {
        fault=f;
        opens=closes=starts=ends=removed=0;
        shortWrite=f==BadWrite;
        flushError=f==BadFlush;
        Controller c;
        assert(submit(c) && removed==3);
        assert(c.state==(f==Ok ? view::PrintableState_JOB_SPOOLED :
                         f==Aborted ? view::PrintableState_JOB_ABORTED : view::PrintableState_JOB_SPOOLING_FAILED));
        assert(opens==(f==Ok ? 6 : f==Aborted || f==EmitFailed ? 0 : 1));
        assert(closes==(f==NoFile ? 0 : opens));
        assert(starts==(f==NoSeek ? 0 : closes));
        assert(ends==(f==NoProvider ? 0 : starts));
    }
}
int main() {
    testSubmit();
    preview::verify();
    {
        before::ImplPageCache cache;
        assert(GDIMetaFile::live==6);
    }
    {
        ImplPageCache cache;
        assert(!GDIMetaFile::live);
        GDIMetaFile page, result;
        Size size;
        for(int i=0;i<100;i++) {
            page.bytes=65536;
            cache.insert(i,page,{i,i+1});
            assert(GDIMetaFile::live==3);
            assert(cache.get(i,result,size) && size.w==i && result.bytes==65536);
            assert(cache.get(i,result,size));
            assert(!cache.get(i+1,result,size) && GDIMetaFile::live==2);
        }
        page.bytes++;
        cache.insert(1,page,{});
        assert(!cache.get(1,result,size));
        page.bytes=32; page.actions=2049;
        cache.insert(2,page,{});
        assert(!cache.get(2,result,size));
        page.actions=1;
        cache.insert(3,page,{});
        cache.invalidate();
        assert(GDIMetaFile::live==2 && !cache.get(3,result,size));
    }
    assert(!GDIMetaFile::live);
    before::SalGenericInstance{}.updatePrinterUpdate();
    assert(requests==1);
    requests=0;
    SalGenericInstance instance;
    for(int i=0;i<100;i++) instance.updatePrinterUpdate();
    ready=disabled=true;
    instance.updatePrinterUpdate();
    assert(requests==0 && !posts);
    disabled=false;
    instance.updatePrinterUpdate();
    assert(requests==1 && posts==1);
    for(int w:{-1,0,1,8,300,512,1024,2000000000})
        for(int h:{0,1,7,8,480,512,1024,2000000000})
            for(double factor:{1.,2.,100000.}) {
                Size s=previewExtent251({w,h},factor);
                if(double(w)*h<64) assert(s==Size());
                else {
                    assert(s.w>0 && s.h>0 && 1LL*s.w*s.h<=262144);
                    if(factor==1 && double(w)*h<=262144) assert(s==Size(w,h));
                }
            }
    for(int mode=0;mode<4;mode++) {
        FILE* fp=tmpfile();
        assert(fp);
        Input input{19000,mode==1};
        shortWrite=mode==2; flushError=mode==3;
        assert(copyPrint251(&input,fp)==(mode==0));
        if(!mode) assert(ftell(fp)==19000);
        fclose(fp);
    }
}
"""
with TemporaryDirectory() as tmp:
    exe = Path(tmp)/'print'
    subprocess.run(['clang++','-std=c++20','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',str(exe)],
                   input=code,text=True,check=True)
    subprocess.run([str(exe)],check=True)
print('Print cache, extent, focus, stream and job checks passed')
