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
for path in sorted(cfg.rglob('*.ui')):
    for tree in ET.parse(path).iter('object'):
        for child in tree.findall('child'):
            node = child.find("object[@class='GtkTreeSelection']")
            if node is None:
                continue
            if (tree.get('class') != 'GtkTreeView' or child.get('internal-child') != 'selection'
                    or node.findall('property')):
                raise ValueError(('review selection policy', path, tree.get('id')))
            rows.append(str(path.relative_to(cfg)) + ':' + (tree.get('id') or ''))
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
using namespace std::string_literals;
struct Node {
    Node* parent;
    std::u16string type;
    std::string internal;
    std::map<std::u16string,std::u16string> props;
};
enum {LIST251};
struct Part {int kind;};
bool parse(Node& n,Part* parentPart){
    do {
''' + source[start:end] + r'''
        return false;
    } while(false);
    return true;
}
int main(){
    Node tree{nullptr,u"GtkTreeView"};
    Part list{LIST251};
    std::string row;
    int rejected=0,count=0;
    while(std::getline(std::cin,row)){
        Node selection{&tree,u"GtkTreeSelection","selection"};
        selection.props[u"visible"]=u"True";
        ++count;
        if(!parse(selection,&list)) ++rejected;
        assert(!parse(selection,nullptr));
        selection.props[u"mode"]=u"multiple";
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
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe], input='\n'.join(rows)+'\n',text=True,check=True)
