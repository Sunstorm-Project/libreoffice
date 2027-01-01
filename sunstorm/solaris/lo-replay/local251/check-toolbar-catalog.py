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
code = r"""
#include <cassert>
#include <cstdio>
#include <cstring>
#include <iterator>
#include "toolbar251.hxx"
#include "extra-tools251.hxx"

static const char *text(unsigned offset) {
    assert(offset<sizeof(extraText251)-1);
    assert(!offset || !extraText251[offset-1]);
    assert(extraText251[offset]);
    assert(std::memchr(extraText251+offset,0,sizeof(extraText251)-offset-1));
    return extraText251+offset;
}
int main() {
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
for line in controls.read_text().splitlines():
    row = json.loads(line)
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
    for line in subprocess.check_output([exe],text=True).splitlines():
        path,command,icon = line.split('\t')
        if int(icon)==-1 and '"'+command+'"' not in handlers:
            raise ValueError(('no named control route',path,command))
        actual[path].append(command)
    if not expected or actual!=expected:
        raise ValueError(('missing or reordered bars',
                          sorted(k for k in set(actual)|set(expected) if actual.get(k)!=expected.get(k))))
    print(len(actual),'native toolbar arrays,',sum(map(len,actual.values())),'ordered entries. Host only.')
