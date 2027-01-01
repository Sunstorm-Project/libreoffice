# SPDX-License-Identifier: MPL-2.0
"""Check generated button routes, staged packed records and the real Xt callback adapter."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
media = here.parent/'media251'
package,source,bars = map(Path,sys.argv[1:])
cfg = package/'share/config/soffice.cfg'
table = runpy.run_path(str(here/'palette251.py'))
mapping = json.loads(bars.read_text())
data = table['generate'](cfg,source,mapping)
if (media/'toolbar-choice251.inc').read_text().count(data)!=1:
    raise ValueError('native popup records do not match the current resources')
binary = (package/'program/libvclplug_genlo.so').read_bytes()
panel = (media/'native-panel.c').read_text()
callbacks = panel[panel.index('struct palette_pick251 {'):panel.index('int native_focus(')]
code = r'''
#include <cassert>
#include <cstring>
#include <string>
#include <vector>
using OUString=std::u16string;
struct Tool251 {};
static Tool251 swriterTools[1],scalcTools[1],sdrawTools[1];
using XtPointer=void*;
using XmString=char*;
using Position=short;
using Dimension=unsigned short;
struct Node;
using Widget=Node*;
using WidgetList=Widget*;
using Cardinal=unsigned;
#define HeightOfScreen(s) 410
#define XmNnumChildren 0
struct Node {
    std::string caption;
    const char *value;
    void (*callback)(Widget,XtPointer,XtPointer);
    void *closure;
};
static std::vector<Node> nodes;
static int postedColumns, choice, count;
static Node anchor;
#define XtParent(w) (w)
#define XtWindow(w) (w)
#define XmStringCreateLocalized(s) (s)
#define XmStringFree(s) ((void)0)
#define XtCreateWidget(...) nodes.push_back({"",nullptr,nullptr,nullptr})
#define XtVaCreateWidget(n,c,p,a,t,b,v,end) (nodes.push_back({t,(const char*)v,nullptr,nullptr}),&nodes.back())
#define XtAddCallback(w,k,fn,ptr) do { (w)->callback=fn; (w)->closure=ptr; } while(0)
#define XtVaSetValues(w,k,p,k2,num,end) (postedColumns=(num))
#define XtVaGetValues(w,key,...) get(w,__VA_ARGS__)
static void get(Widget,WidgetList* children,int,Cardinal* n,...) {
    static std::vector<Widget> widgets;
    widgets.clear();
    for(auto& node:nodes) widgets.push_back(&node);
    *children=widgets.data();*n=widgets.size();
}
static void get(Widget,Dimension* out,...) { *out=21; }
static void get(Widget w,const char** out,...) { *out=w->value; }
static void get(Widget w,Position* x,int,Position* y,int,Dimension* h,...) {
    assert(w==&anchor); *x=42; *y=53; *h=14;
}
#define False 0
#define XtSetSensitive(w,b) assert(!(b))
#define XmNy 0
#define XmNheight 0
static int native_context251(Widget w,int x,int y,void *pick,void (*fill)(void*,void*)) {
    assert(w==&anchor && x==42 && y==67);
    nodes.clear(); postedColumns=1;
    fill(pick,w);
    // Each mock row is 21 pixels. The 32-pixel CDE margin leaves 378.
    assert(!nodes.empty() && postedColumns==(int(nodes.size())+17)/18);
    if(choice<0) return choice==-1 ? 0 : -1;
    Node& n=nodes.at(choice);
    assert(n.callback && n.value && !n.caption.empty());
    n.callback(&n,n.closure,nullptr);
    return 0;
}
''' + callbacks + '\n' + data + r'''
static void exercise(const Tool251 *tools,const OUString& command) {
    const char *rows=palette251(tools,command), *selected=rows;
    assert(rows);
    choice=-2;
    assert(native_palette251(&anchor,rows,&selected)<0 && !selected);
    choice=-1;
    assert(native_palette251(&anchor,rows,&selected)==0 && !selected);
    for(choice=0;choice<int(nodes.size());++choice) {
        if(*rows=='|') { ++rows; assert(!nodes.at(choice).callback); continue; }
        const char* label=rows+strlen(rows)+1;
        assert(native_palette251(&anchor,palette251(tools,command),&selected)==0);
        assert(selected==rows && nodes.at(choice).caption==label);
        rows=label+strlen(label)+1;
        ++count;
    }
    assert(!*rows);
}
int main() {
    // A disabled action keeps its title but must never get an activation callback.
    const char* inactive=nullptr;
    choice=-1;
    assert(native_palette251(&anchor,"!save\000Save\000|copy\000Copy\000",&inactive)==0);
    assert(!inactive && nodes.size()==3 && !nodes[0].callback && !nodes[1].callback && nodes[2].callback);
    assert(!palette251(swriterTools,u".uno:RowOperations"));
    assert(!palette251(scalcTools,u".uno:OptimizeTable"));
    assert(!palette251(sdrawTools,u".uno:BasicShapes.rectangle"));
'''
# Every nested command must terminate. Selecting its own parent is a
# deliberate dispatch (for example Insert Table opens the full dialog).
routes = {}
for module,parent,path,entries,packed in table['packed_records'](data):
    if (module,parent) in routes:
        raise ValueError(('duplicate route',module,parent))
    routes[module,parent] = [row.split('\0')[0].removeprefix('|') for row in entries]
def walk(module,parent,ancestors):
    if parent in ancestors or len(ancestors)>=8:
        raise ValueError(('invalid toolbar menu path',module,ancestors,parent))
    for child in routes[module,parent]:
        if child!=parent and (module,child) in routes:
            walk(module,child,ancestors+(parent,))
for module,parent in routes:
    walk(module,parent,())

total = 0
for module,(_,buttons) in table['FAMILIES'].items():
    for name in buttons.split()+list(table['PRESETS'][module]):
        code += '    exercise('+module+'Tools,u".uno:'+name+'");\n'
for module,parent,path,entries,packed in table['packed_records'](data):
    if not entries or packed not in binary:
        raise ValueError(('missing staged popup',path))
    total += len(entries)
code += '    assert(count=='+str(total)+');\n}\n'
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'probe'
    subprocess.run(['c++','-std=c++17','-fsanitize=address,undefined','-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print(total,'popup rows matched staged data and host callback selection, cancellation and posting failures')
