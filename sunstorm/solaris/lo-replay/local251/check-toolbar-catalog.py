# SPDX-License-Identifier: MPL-2.0
"""Read the native arrays as compiled, compare each item to the staged XML."""
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile

catalog, controls = map(Path,sys.argv[1:])
media = Path(__file__).resolve().parents[1]/'media251'
source = (media/'toolbar-source251.inc').read_text()
interface = (media/'toolbar-source251.hxx').read_text()
panel=(media/'native-panel.cxx').read_text()
start=panel.index('std::string_view url(action);',panel.index('auto split=[&]'))
mapping=panel[start:panel.index('if(!menu) return true;',start)]
code = r"""
#include <cassert>
#include <cstdio>
#include <cstring>
#include <iterator>
#include <initializer_list>
#include <string>
#include <string_view>
#include <iostream>
#include <vector>
#include "toolbar251.hxx"
#include "extra-tools251.hxx"

struct OString {
    std::string value;
    OString(const char* s=""):value(s){}
    bool operator==(const OString&) const=default;
    const char *getStr() const {return value.c_str();}
};
""" + interface[interface.index('using FieldState251'):interface.index('using PaintState251')] + source[
    source.index('class FieldSnapshot251'):source.index('class FieldListener251')] + r"""
struct Field {
    int paints=0,enabled=-1;
    std::string text;
    static void update(void* ptr,int enabled,const char *value) {
        auto& field=*static_cast<Field*>(ptr);
        ++field.paints;
        field.enabled=enabled;
        field.text=value;
    }
};
static void checkFields() {
    Field a,b;
    FieldSnapshot251 first({".uno:AbsoluteRecord",&a,Field::update});
    FieldSnapshot251 second({".uno:AbsoluteRecord",&b,Field::update});
    first.publish(false,"");
    assert(a.paints==1 && !a.enabled);
    first.publish(true,"42");
    a.text="123";
    first.publish(true,"42");
    second.publish(true,"42");
    assert(a.paints==2 && a.text=="123" && b.paints==1 && b.text=="42");
    first.publish(true,"43");
    assert(a.text=="43" && a.enabled);
    first.publish(false,"43");
    assert(a.paints==4 && !a.enabled && b.enabled);
}
static const char *text(unsigned offset) {
    assert(offset<sizeof(extraText251)-1);
    assert(!offset || !extraText251[offset-1]);
    assert(extraText251[offset]);
    assert(std::memchr(extraText251+offset,0,sizeof(extraText251)-offset-1));
    return extraText251+offset;
}
// Run the real command selection for every installed occurrence. This
// checks the association, not whether the guest can post or use a menu.
static const char* arrowFor(const auto* buttons,const char* action) {
""" + mapping + r"""
    return menu;
}
int main() {
    std::string request;
    while(std::getline(std::cin,request)) {
        auto tab=request.find('\t');
        assert(tab!=std::string::npos);
        auto module=request.substr(0,tab);
        assert(module=="swriter" || module=="scalc" || module=="sdraw");
        auto buttons=module=="swriter"?swriterTools:module=="scalc"?scalcTools:sdrawTools;
        auto menu=arrowFor(buttons,request.c_str()+tab+1);
        std::printf("%s\n",menu?menu:"");
    }
    checkFields();
    unsigned next=0;
    const char *modules[]={"swriter","scalc","sdraw"};
    bool used[std::size(extraBits251)]={};
    for(const auto& bar:extraBars251) {
        assert(bar.module<std::size(modules));
        assert(bar.first==next && bar.count && next+bar.count<=std::size(extraItems251));
        assert(extraItems251[next].boundary==2);
        for(unsigned i=0;i<bar.count;i++) {
            const auto& item=extraItems251[next++];
            const char *cmd=text(item.command);
            text(item.label);
            assert(item.boundary>=0 && item.boundary<=2);
            if(item.icon>=0) {
                assert(unsigned(item.icon)<std::size(extraBits251));
                used[item.icon]=true;
            } else if(item.icon<-1) {
                bool found=false;
                for(auto* tools:{swriterTools,scalcTools,sdrawTools})
                    for(auto* b=tools;b->command;++b)
                        if(!std::strcmp(b->command,cmd) && b->icon==-2-item.icon) found=true;
                assert(found);
            }
            std::printf("modules/%s/toolbar/%s.xml\t%s\t%d\n",
                modules[bar.module],text(bar.name),cmd,item.icon);
        }
    }
    assert(next==std::size(extraItems251));
    for(auto flag:used) assert(flag);
}
"""
expected = defaultdict(list)
requests=[]
arrows=defaultdict(list)
for line in controls.read_text().splitlines():
    row = json.loads(line)
    path = row['control'].rsplit('#',1)[0]
    if row['area']=='toolbar' and row['detail'] in ('native','other'):
        module=path.split('/')[1]
        requests.append((module,Path(path).stem,row['command']))
    if row['kind']=='XmArrowButtonGadget' and row['detail']=='split':
        arrows[path].append((row['parents'],row['command']))
    if row['area']=='toolbar' and row['detail']=='other':
        expected[row['control'].split('#')[0]].append(row['command'])
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder)/'inventory'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-Wall','-Werror',
                    '-I'+str(catalog.parent),'-I'+str(media),'-x','c++','-','-o',exe],
                   check=True,text=True,input=code)
    actual = defaultdict(list)
    native = (media/'native-panel.c').read_text()
    handlers = native[native.index('void *native_named_tool251'):native.index('void native_rebind_find251')]
    inputs=''.join(f'{module}\t{cmd}\n' for module,_,cmd in requests)
    output=subprocess.check_output([exe],text=True,input=inputs).splitlines()
    routes=defaultdict(list)
    for (module,bar,command),menu in zip(requests,output[:len(requests)],strict=True):
        if not menu:
            continue
        if menu.startswith('@')!=(command in ('.uno:Underline','.uno:DefaultBullet','.uno:DefaultNumbering')):
            raise ValueError(('incorrect split command mode',module,bar,command,menu))
        routes[f'native/{module}/{bar}/arrows'].append(([command],menu.removeprefix('@')))
    if not routes or routes!=arrows:
        raise ValueError(('split arrow inventory mismatch',
            sorted(k for k in routes.keys()|arrows.keys() if routes.get(k)!=arrows.get(k))))
    print(sum(map(len,routes.values())),'native split routes in',len(routes),'bars. Host only.')
    for line in output[len(requests):]:
        path,command,icon = line.split('\t')
        if command in ('.uno:AbsoluteRecord','.uno:ScalingFactor','.uno:RecTotal',
                        '.uno:JumpToSpecificPage','.uno:MailMergeCurrentEntry','.uno:MailMergeExcludeEntry') and int(icon)!=-1:
            raise ValueError(('field incorrectly mapped to icon',path,command))
        if int(icon)==-1 and '"'+command+'"' not in handlers:
            raise ValueError(('no named control route',path,command))
        actual[path].append(command)
    if not expected or actual!=expected:
        raise ValueError(('missing or reordered bars',
                          sorted(k for k in set(actual)|set(expected) if actual.get(k)!=expected.get(k))))
    print(len(actual),'native toolbar arrays,',sum(map(len,actual.values())),'ordered entries. Host only.')
