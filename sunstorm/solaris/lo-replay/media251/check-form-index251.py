# SPDX-License-Identifier: MPL-2.0
"""Replay installed UI identifiers and generated callbacks without mounting Xt."""
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def check(folder, ui):
    source=(folder/'owned251.hxx').read_text()
    adapters=(folder/'owned-adapters251.inc').read_text()
    def section(s,a,b):
        i=s.index(a)
        return s[i:s.index(b,i)]
    code=r'''
#include <cassert>
#include <iostream>
#include <string>
#include <deque>
#include <cstdint>
#include <type_traits>
static size_t comparisons;
struct OUString:std::string {
    bool isEmpty() const {return empty();}
    unsigned hashCode() const {
        unsigned h=size();
        for(unsigned char c:*this) h=h*37+c;
        return h;
    }
    bool operator==(const OUString& x) const {++comparisons;return compare(x)==0;}
};
''' + section(source,'template<typename... Args> struct PartSignal251','struct Part251 {') + r'''
static_assert(std::is_trivially_copyable_v<PartSignal251<>>);
static_assert(sizeof(PartSignal251<>)==2*sizeof(void*));
struct Part251 {
    Part251* earlierId=nullptr;
    OUString id;
    PartSignal251<> click,notifyScroll;
    PartSignal251<int,int,int,int,int> stripEvent;
};
struct Form {
    std::deque<Part251> parts;
''' + section(source,'    Part251* idHeads','    void materialize251') + r'''
};
struct OwnedButton251 {
    Part251& part;
    int sent=0;
    struct Link {
        void Call(OwnedButton251& b) {++b.sent; b.part.click.disconnect(&b);}
    } m_aClickHdl;
    void stripInput251(int a,int b,int c,int d,int e) {
        assert(a==1 && b==2 && c==3 && d==4 && e==5);++sent;
    }
    void connect() {
''' + section(adapters,'            part.click={this,','        } else part.click.disconnect') + section(
        adapters,'    part.stripEvent={this,','    syncStrip251(true);\n}\nvoid stripInput251') + r'''
    }
};
struct OwnedScrolledWindow251 {
    Part251& part;
    int sent=0;
    void signal_vadjustment_value_changed(){++sent;}
    void connect(){
''' + section(adapters,'part.notifyScroll={this,',';}\n    ~OwnedScrolledWindow251') + r''';}
};
int main(){
    Part251 p;
    OwnedButton251 a{p},b{p};
    a.connect();
    auto old=p.click;
    b.connect();
    old();
    assert(a.sent==1 && p.click && !p.stripEvent.disconnect(&a));
    auto event=p.stripEvent;
    event(1,2,3,4,5);
    auto click=p.click;
    click();
    assert(b.sent==2 && !p.click && p.stripEvent.disconnect(&b));
    OwnedScrolledWindow251 x{p},y{p};
    x.connect(); y.connect();
    assert(!p.notifyScroll.disconnect(&x));
    auto scroll=p.notifyScroll;
    scroll();
    assert(!x.sent && y.sent==1 && p.notifyScroll.disconnect(&y));
    size_t forms=0,queries=0,linear=0,indexed=0,count;
    OUString id;
    while(std::cin>>count){
        ++forms;
        Form f;
        auto compare=[&](const OUString& key){
            ++queries;
            comparisons=0;
            Part251* first=nullptr;
            for(auto& part:f.parts)if(part.id==key){first=&part;break;}
            linear+=comparisons;
            comparisons=0;
            assert(f.find(key)==first);
            indexed+=comparisons;
        };
        for(size_t i=0;i<count;++i){
            assert(std::getline(std::cin>>std::ws,id));
            f.indexParsed251();
            compare(id);
            f.parts.emplace_back().id=id;
        }
        f.indexParsed251();
        for(auto& part:f.parts)compare(part.id);
        if(!count) continue;
        auto& front=f.parts.front();
        id=front.id;
        f.parts.emplace_back().id=id;
        assert(f.find(id)==&front);
        front.id.clear();
        assert(f.find({})==&front && f.find(id)!=&front);
        f.parts.pop_back();
        compare(id);
    }
    assert(forms && indexed<linear);
    std::cout<<forms<<" UI files, "<<queries<<" ID queries, comparisons "<<linear<<" -> "<<indexed<<"\n";
}
'''
    rows=[]
    for f in sorted(ui.rglob('*.ui')):
        ids=[e.get('id') for e in ET.parse(f).iter('object') if e.get('id')]
        # Exercise synthetic first-match and dynamic page cases separately
        # from the nonempty ASCII IDs read from the installed UI resources.
        ids=[key for key in ids if key.isascii() and key.strip() and key==key.strip()]
        rows.extend([str(len(ids)),*ids])
    with tempfile.TemporaryDirectory() as scratch:
        exe=Path(scratch)/'parts'
        subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=code,text=True,check=True)
        subprocess.run([exe],input='\n'.join(rows)+'\n',text=True,check=True)


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
