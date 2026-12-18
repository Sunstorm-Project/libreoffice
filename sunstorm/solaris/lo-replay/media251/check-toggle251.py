"""Exercise model dispatch with the Check -> SetState -> Toggle contract in button.cxx."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
src=Path(__file__).with_name('form251.inc').read_text()
dispatch=src.split('auto* c=static_cast<CheckBox*>(w);')[-1].split('        }')[0]
code='''
#include <cassert>
struct Box {
    int toggled=0,clicked=0;
    bool disposed=false;
    bool isDisposed(){return disposed;}
    void Toggle(){++toggled;}
    void Check(bool state){assert(state); Toggle();}
    void Click(){++clicked;}
};
int dispatch(Box* c, Box* owner,bool state) {
''' + dispatch + '''
    return 1;
}
int main() {
    Box b;
    dispatch(&b,&b,true);
    assert(b.toggled==1 && b.clicked==1);
}
'''
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'check'
    run(['c++','-std=c++17','-x','c++','-','-o',str(exe)],input=code,text=True,check=True)
    run([exe],check=True,cwd=tmp)
