# SPDX-License-Identifier: MPL-2.0
"""Exercise installed tree selections with WidgetBuilder's internal defaults."""
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

upstream, cfg, recipe = map(Path, sys.argv[1:])
builder = (upstream/'include/vcl/widgetbuilder.hxx').read_text()
default = 'if (!sInternalChild.empty())\n            aProperties[u"visible"_ustr] = "True";'
if default not in builder:
    raise ValueError('review internal widget defaults')
rows = []
files = set()
policies=[]
for path in sorted(cfg.rglob('*.ui')):
    for tree in ET.parse(path).iter('object'):
        for child in tree.findall('child'):
            node = child.find("object[@class='GtkTreeSelection']")
            if node is None:
                continue
            props=node.findall('property')
            if (tree.get('class') != 'GtkTreeView' or child.get('internal-child') != 'selection'
                    or len(props)>1 or any(p.get('name')!='mode' or
                        p.text not in ('none','single','browse','multiple') for p in props)):
                raise ValueError(('review selection policy', path, tree.get('id')))
            rows.append(str(path.relative_to(cfg)) + ':' + (tree.get('id') or ''))
            policies.append(props[0].text if props else 'default')
            files.add(path)
if sum(row.startswith('cui/ui/charnamepage.ui:') for row in rows) != 3:
    raise ValueError('missing Writer font lists')

source = (recipe/'owned251.hxx').read_text()
start = source.index('            if(n.parent && n.parent->type==u"GtkTreeView" && n.type==u"GtkTreeSelection")')
end = source.index('            if(n.parent && (n.parent->type==u"GtkComboBox"', start)
code = r'''
#include <algorithm>
#include <cassert>
#include <iostream>
#include <map>
#include <string>
#include <memory>
#include <vector>
#include <cctype>
#include "form251.h"
#include "entry-tree-choice251.hxx"
struct Hierarchy251 {
    struct Row {bool disabled=false;};
    std::vector<int> visible;
    std::vector<Row> nodes;
};
#include "selection251.hxx"
struct Text:std::string {
    using std::string::string;
    Text()=default;
    Text(std::string s):std::string(std::move(s)) {}
    bool isEmpty() const {return empty();}
    int getLength() const {return size();}
    bool equalsIgnoreAsciiCase(const Text& t) const {
        return t.size()==size() && startsWithIgnoreAsciiCase(t);
    }
    bool startsWith(const Text& t) const {return starts_with(t);}
    bool startsWithIgnoreAsciiCase(const Text& t) const {
        return t.size()<=size() && std::equal(t.begin(),t.end(),begin(),
            [](unsigned char a,unsigned char b){return std::tolower(a)==std::tolower(b);});
    }
};
struct Row {Text m_sItem;};
using OUString=Text;
using OString=Text;
using sal_uInt32=unsigned;
int osl_getThreadTextEncoding() {return 0;}
Text OStringToOUString(Text text,int) {return text;}
struct SearchTree {
    struct Cell {Text text;};
    struct Node {
        bool disabled=false,separator=false;
        std::unique_ptr<std::vector<Cell>> cells;
    };
    std::vector<Node> nodes;
    std::vector<int> visible;
};
struct Part251 {
    int kind=LIST251;
    bool optionsChanged=false;
    layout251 layout{};
    SearchTree* tree=nullptr;
    std::vector<Row> options;
};
struct SearchForm {
#include "list-search251.inc"
};
void pickers(){
    SearchForm form;
    Part251 p;
    SearchTree hierarchy;
    p.tree=&hierarchy;
    p.options={{"Amber"},{"Aqua"},{"Aster"},{"Ash"},{"Auburn"},{"Blue"},{"Azure"}};
    hierarchy.nodes.resize(7);
    hierarchy.visible={0,2,3,4,5,6};
    hierarchy.nodes[2].disabled=true;
    hierarchy.nodes[3].separator=true;
    auto press=[&](int pos,unsigned time,char key) {
        listkey251 e={time,pos,1,{key}};
        return form.findPrefix251(p,e);
    };
    assert(press(0,1,'a')==1);
    assert(press(1,30,'A')==4);
    assert(press(4,90,'z')==6);
    assert(press(6,100,'u')==6);
    assert(press(6,130,'x')==-1);
    assert(press(6,1200,'b')==5);
    assert(press(5,2200,'a')==6);
    assert(press(6,2300,'a')==1);
    assert(press(1,2400,'q')==-1);
    p.layout.hidden=1;
    assert(press(1,2500,'b')==0);
    p.layout.hidden=0;
    column251 columns[2]={};
    columns[1].visible=1;
    p.layout.columns=columns;p.layout.ncols=2;
    hierarchy.nodes[5].cells=std::make_unique<std::vector<SearchTree::Cell>>(2);
    (*hierarchy.nodes[5].cells)[1].text="Copper";
    assert(press(1,3500,'c')==5);
    assert(press(5,4800,'b')==-1);
    p.optionsChanged=true;
    assert(press(5,5000,'c')==0);
    std::vector<Row> fonts={{"Courier New"},{"Courier"},{"Disabled"},{"Helvetica"},{"Times"}};
    auto enabled=[](int i){return i!=2;};
    assert(entryMatch251(fonts,Text("Courier"),true,false,enabled)==1);
    assert(entryMatch251(fonts,Text("cou"),true,false,enabled)==0);
    assert(entryMatch251(fonts,Text("cou"),true,true,enabled)==-1);
    assert(entryMatch251(fonts,Text("Cou"),false,false,enabled)==-1);
    assert(entryMatch251(fonts,Text("Disabled"),true,false,enabled)==-1);
    assert(entryMove251(5,-1,-1,enabled)==0);
    assert(entryMove251(5,1,1,enabled)==3);
    assert(entryMove251(5,3,-1,enabled)==1);
    assert(entryMove251(5,3,8,enabled)==4);
    assert(entryMove251(5,3,-8,enabled)==0);
    assert(entryMove251(5,0,8,[](int i){return i<3;})==2);
    assert(entryMove251(0,-1,1,enabled)==-1);
    Selection251 s;
    Hierarchy251 tree{{0,2,3,4},{{},{},{true},{},{}}};
    int positions[]={1,4};
    s.flags={0,1,0,0,0};
    s.wire.mode=RANGE251_SEL;s.wire.count=2;s.wire.positions=positions;
    s.receive(&tree);
    assert((s.flags==std::vector<unsigned char>{1,1,0,1,1}));
    assert(!s.wire.positions && !s.wire.count);
}
using namespace std::string_literals;
struct Node {
    Node* parent;
    std::u16string type;
    std::string internal;
    std::map<std::u16string,std::u16string> props;
};
struct Part {int kind;std::unique_ptr<Selection251> selection;};
bool parse(Node& n,Part* parentPart){
    do {
''' + source[start:end] + r'''
        return false;
    } while(false);
    return true;
}
int main(){
    pickers();
    Node tree{nullptr,u"GtkTreeView"};
    Part list{LIST251};
    std::string row;
    int rejected=0,count=0;
    while(std::getline(std::cin,row)){
        Node selection{&tree,u"GtkTreeSelection","selection"};
        selection.props[u"visible"]=u"True";
        ++count;
        list.selection.reset();
        if(row!="default") selection.props[u"mode"]=std::u16string(row.begin(),row.end());
        if(!parse(selection,&list)) ++rejected;
        if(row=="multiple" || row=="none")
            assert(list.selection && list.selection->wire.mode==(row=="multiple"?MULTI251:NOSEL251));
        else assert(!list.selection);
        assert(!parse(selection,nullptr));
        selection.props[u"mode"]=u"multiple";
        assert(parse(selection,&list) && list.selection && list.selection->wire.mode==MULTI251);
        selection.props[u"mode"]=u"none";
        assert(parse(selection,&list) && list.selection && list.selection->wire.mode==NOSEL251);
        selection.props[u"mode"]=u"browse";
        assert(parse(selection,&list) && !list.selection);
        selection.props[u"mode"]=u"unknown";
        assert(!parse(selection,&list));
        selection.props.erase(u"mode");
        selection.props[u"visible"]=u"False";
        assert(!parse(selection,&list));
        selection.props.clear();
        Part wrong{LIST251+1};
        assert(!parse(selection,&wrong));
        selection.internal="other";
        assert(!parse(selection,&list));
        selection.internal="selection";
        selection.parent=nullptr;
        assert(!parse(selection,&list));
        selection.parent=&tree;
        assert(parse(selection,&list));
    }
    std::cout << rejected << " rejected of " << count << " internal selections\n";
    return rejected!=0;
}
'''
print(len(files),'installed layouts',flush=True)
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'selection'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-I',recipe,'-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe], input='\n'.join(policies)+'\n',text=True,check=True)
