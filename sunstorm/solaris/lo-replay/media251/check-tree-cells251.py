# SPDX-License-Identifier: MPL-2.0
"""Check native column hit positions with proportional widths and hidden cells."""
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
code = (here/'native-columns251.inc').read_text()
body = code[code.index('struct row_batch251 {'):code.index('static int measure_columns251')]
body += code[code.index('static int cell_pad251'):code.index('static int fill_rows251')]
test = r"""
#include "form251.h"
#include <assert.h>
#include <stdlib.h>
#include <locale.h>
typedef unsigned short Dimension;
typedef char *XmString;
#define XtRealloc realloc
#define XmStringCreateLtoR(s,t) (s)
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
struct paint251 { int count,x[3],size[3],tag[3]; };
static void record_marker(void *data,int x,int width,int tag) {
    struct paint251 *p=data;
    int index=p->count++;
    assert(index<3);
    p->x[index]=x;p->size[index]=width;p->tag[index]=tag;
}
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
    /* The real marker occupies three spaces and a fourth spacer. Exercise
       the high radio bit even when char is signed and columns are hidden. */
    const char marks[]="      " "\0" "\0iiii\0" "\060    \0" "\120    \0" "\263    \0";
    struct paint251 paint={0};
    c[1].visible=c[2].visible=c[3].visible=1;
    visit_toggles251(&l,&l,marks,0,record_marker,&paint);
    assert(paint.count==3);
    assert(paint.tag[0]==(MARK_CELL251|MARK_ON251));
    assert(paint.tag[1]==(MARK_CELL251|MARK_MIXED251));
    assert(paint.tag[2]==(MARK_CELL251|MARK_RADIO251|MARK_ON251|3));
    for(int k=0;k<3;k++) {
        assert(paint.size[k]==9);
        assert(toggle_at251(&l,&l,marks,paint.x[k])==k+1);
        assert(toggle_at251(&l,&l,marks,paint.x[k]+8)==k+1);
        assert(toggle_at251(&l,&l,marks,paint.x[k]+9)==-1);
    }
    c[1].visible=0;paint.count=0;
    visit_toggles251(&l,&l,marks,0,record_marker,&paint);
    assert(paint.count==2 && toggle_at251(&l,&l,marks,paint.x[0])==2);
    struct row_batch251 batch={.font=&l,.space=3};
    const char packed[]="\0" "\0OSL_PIPE_very_long_name.odt\0" "\0hidden\0"
                        "\020    \0" "\0unshortened final column\0" "next";
    const char *next=packed;
    c[0].width=39;
    char *shown=column_row251(&batch,&l,&next);
    assert(!strcmp(next,"next"));
    assert(!strcmp(packed+2,"OSL_PIPE_very_long_name.odt"));
    assert(!strncmp(shown,"OSL... ",7));
    assert(!strstr(shown,"hidden") && strstr(shown,"unshortened final column"));
    assert(toggle_at251(&l,&l,packed,38)==-1);
    assert(toggle_at251(&l,&l,packed,39)==2);
    assert(toggle_at251(&l,&l,packed,48)==-1);
    assert(prefix_width251(&l,shown,strstr(shown,"unshortened")-shown)==78);
    c[0].width=c[0].measured=12;
    next=packed;
    shown=column_row251(&batch,&l,&next);
    assert(!strstr(shown,"OSL") && toggle_at251(&l,&l,packed,12)==2);
    c[2].visible=c[3].visible=0;
    next=packed;
    assert(!strcmp(column_row251(&batch,&l,&next),packed+2));
    c[2].visible=1;
    if(setlocale(LC_CTYPE,"en_US.UTF-8") && MB_CUR_MAX>1) {
        const char utf[]="\0" "\0a\303\251longname\0" "\0hidden\0" "\020    \0" "\0end\0";
        next=utf;
        c[0].width=c[0].measured=33;
        assert(!strncmp(column_row251(&batch,&l,&next),"a... ",5));
        next=utf;
        c[0].width=c[0].measured=39;
        assert(!strncmp(column_row251(&batch,&l,&next),"a\303\251... ",7));
    }
    free(batch.line);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'cells'
    subprocess.run(['cc','-std=c99','-fsanitize=address,undefined','-I',str(here),
                    '-x','c','-','-o',str(exe)],input=test,text=True,check=True)
    subprocess.run([exe],check=True)
