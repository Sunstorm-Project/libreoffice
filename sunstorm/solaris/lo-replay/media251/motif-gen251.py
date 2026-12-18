from pathlib import Path
s=Path('gen251/saldisp.cxx').read_text()
def inject(signature,body):
    global s
    marker=signature+'\n{'
    assert s.count(marker)==1
    s=s.replace(marker,marker+'\n'+body)
anchor='SalX11Display::~SalX11Display()'
inject(anchor,'''    if (motifFd251>=0) {
        pXLib_->Remove(motifFd251);
        motifFd251=-1;
        menu251_end();
    }''')
s=s.replace(anchor,'''extern "C" {
int menu251_open();
void menu251_end();
int menu251_pending(int,void*);
int menu251_dispatch(int,void*);
}
static int motifFd251=-1;
'''+anchor,1)
inject('void SalX11Display::Dispatch(XEvent* pEvent)','''    if (pXLib_ && pEvent->type==KeyPress && (pEvent->xkey.state & ControlMask)
        && XLookupKeysym(&pEvent->xkey,0)==XK_F10 && getenv("SST251_MOTIF")) {
        if (motifFd251<0) {
            motifFd251=menu251_open();
            if (motifFd251>=0)
                pXLib_->Insert(motifFd251,this,menu251_pending,menu251_pending,menu251_dispatch);
        }
        if (motifFd251>=0) return;
    }''')
Path('motif-saldisp.cxx').write_text(s)
old=Path('gen251/objects.list').read_text()
base=str(Path.cwd())
assert old.count(base+'/gen251/saldisp.o')==1
Path('motif-gen.list').write_text(old.replace(base+'/gen251/saldisp.o',base+'/motif-saldisp.o')+'\n'+base+'/motif-host251.o\n'+base+'/motif-adapter251.o\n')
