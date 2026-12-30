# SPDX-License-Identifier: MPL-2.0
"""Exercise generated Motif lookup against the installed Sfx tab dialog layouts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import subprocess
import sys


def check(generated, ui):
    source = generated.read_text()
    def method(name):
        start = source.index('std::unique_ptr<'+name+'> weld_'+name.lower()+'(const OUString& id) override {')
        return source[start:source.index('\n    }', start)+6].replace(' override', '')

    # Use the actual widget classes, including variants with Apply or User.
    cases = []
    writer = False
    for path in sorted(ui.rglob('*.ui')):
        ids = {node.get('id'):node.get('class') for node in ET.parse(path).iter('object')}
        if ids.get('tabcontrol')!='GtkNotebook' or not all(
                ids.get(key)=='GtkButton' for key in ('ok','cancel','reset')):
            continue
        if path == ui/'modules/swriter/ui/characterproperties.ui':
            assert 'apply' not in ids and 'user' not in ids and ids['standard']=='GtkButton'
            writer = True
        keys = ('apply','user','standard')
        assert all(ids[key]=='GtkButton' for key in keys if key in ids), path
        cases.append('probe('+','.join(str(int(key in ids)) for key in keys)+');')
    assert writer and len(set(cases))>1
    code = r"""
#include <cassert>
#include <map>
#include <memory>
#include <string>
using OUString=std::u16string;
using namespace std::string_literals;
OUString operator""_ustr(const char16_t* p,size_t n){return {p,n};}
struct Part { OUString type; };
struct Model {
    std::map<OUString,Part> parts;
    OUString file;
    Part* find(const OUString& id) {
        auto i=parts.find(id);
        return i==parts.end()?nullptr:&i->second;
    }
};
struct Button { Button(Model*,Part&){} };
using OwnedButton251=Button;
using Widget=Button;
using OwnedWidget251=Widget;
[[noreturn]] void fail251(const OUString&,const OUString& id,const char*){throw id;}
struct Builder {
    Model* model;
""" + method('Button') + '\n' + method('Widget') + r"""
};
void probe(bool apply,bool user,bool standard) {
    Model model;
    Builder b{&model};
    model.parts[u"tabcontrol"]={u"GtkNotebook"};
    for(auto id:{u"ok",u"cancel",u"reset"}) model.parts[id]={u"GtkButton"};
    if(apply) model.parts[u"apply"]={u"GtkButton"};
    if(user) model.parts[u"user"]={u"GtkButton"};
    if(standard) model.parts[u"standard"]={u"GtkButton"};
    assert(b.weld_button(u"ok"));
    assert(bool(b.weld_button(u"apply"))==apply);
    assert(bool(b.weld_button(u"user"))==user);
    assert(b.weld_button(u"cancel") && b.weld_button(u"reset"));
    assert(bool(b.weld_button(u"standard"))==standard);
    assert(!b.weld_widget(u"maingrid"));
    model.parts[u"maingrid"]={u"GtkGrid"};
    assert(b.weld_widget(u"maingrid"));
    auto reject=[&](OUString id){
        try {b.weld_button(id);assert(false);}catch(const OUString& x){assert(x==id);}
    };
    model.parts[u"apply"]={u"GtkLabel"};
    reject(u"apply");
    model.parts.erase(u"ok");
    reject(u"ok");
    model.parts.erase(u"apply");
    model.parts.erase(u"tabcontrol");
    reject(u"apply");
}
int main(){
    try {
""" + '\n'.join(cases) + r"""
    } catch(const OUString& id){return id==u"apply"?41:42;}
}
"""
    with TemporaryDirectory() as folder:
        test = Path(folder)/'buttons'
        subprocess.run(['c++','-std=c++17','-x','c++','-','-o',test],input=code,text=True,check=True)
        subprocess.run([test],check=True)
    print(len(cases),'tabbed layouts, optional controls and required lookup failures passed')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
