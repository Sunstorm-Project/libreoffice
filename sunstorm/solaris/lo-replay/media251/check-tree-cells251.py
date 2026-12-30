# SPDX-License-Identifier: MPL-2.0
"""Check native column hit positions with proportional widths and hidden cells."""
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
code = (here/'native-columns251.inc').read_text()
body = code[code.index('static int cell_pad251'):code.index('static XmString column_row251')]
test = r"""
#include "form251.h"
#include <assert.h>
#include <string.h>
typedef void *XmFontList;
static int prefix_width251(XmFontList font,const char *text,int n) {
    int w=0;
    assert(font);
    for(int i=0;i<n;++i) {
        assert(text[i]);
        w+=text[i]==' '?3:text[i]=='i'?2:6;
    }
    return w;
}
static int cell_width251(XmFontList font,const char *text) {
    return prefix_width251(font,text,strlen(text));
}
""" + body + r"""
int main(void) {
    struct column251 c[4]={{0}};
    struct layout251 l={0};
    l.columns=c;l.ncols=4;
    for(int i=0;i<4;++i) {c[i].visible=1;c[i].measured=39;}
    const char row[]="  [+] " "\0" "\0iiii\0" "\020[x] \0" "\020[ ] \0" "\023(*) \0";
    assert(toggle_at251(&l,NULL,row,0)==1);
    assert(toggle_at251(&l,&l,row,37)==-1);
    assert(toggle_at251(&l,&l,row,38)==1);
    assert(toggle_at251(&l,&l,row,55)==1);
    assert(toggle_at251(&l,&l,row,56)==-1);
    assert(toggle_at251(&l,&l,row,77)==2);
    c[1].visible=0;
    assert(toggle_at251(&l,&l,row,39)==2);
    assert(toggle_at251(&l,NULL,row,0)==2);
    assert(toggle_at251(&l,&l,row,91)==-1);
    assert(toggle_at251(&l,&l,row,92)==3);
    c[2].visible=c[3].visible=0;
    assert(toggle_at251(&l,NULL,row,0)==-1);
    assert(toggle_at251(&l,&l,row,39)==-1);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'cells'
    subprocess.run(['cc','-std=c99','-fsanitize=address,undefined','-I',str(here),
                    '-x','c','-','-o',str(exe)],input=test,text=True,check=True)
    subprocess.run([exe],check=True)
