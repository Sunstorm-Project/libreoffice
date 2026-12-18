"""Remove LO theme widgets from a newly staged Solaris appearance page."""
import sys,re
from pathlib import Path
from xml.etree import ElementTree as ET
path=Path(sys.argv[1])
root=ET.parse(path)
grid=root.find("./object[@id='AppearanceTabPage']")
assert grid is not None
children=grid.findall('child')
assert [c.find('object').get('id') for c in children]==[None,'libreofficethemes','items','dialogs']
for node in children[:2]: grid.remove(node)
for row,node in enumerate(children[2:]):
    for key,num in [('left-attach',0),('top-attach',row)]:
        node.find(f"./packing/property[@name='{key}']").text=str(num)
for key in ['moreicons_image','morethemes_image']:
    root.getroot().remove(root.find(f"./object[@id='{key}']"))
for key,label in [('customizationslb','Document Colors'),('resetallbtn','Reset Document Colors')]:
    prop=root.find(f".//object[@id='{key}']/property[@name='label']")
    prop.attrib.clear()
    prop.set('name','label')
    prop.text=label
ids={e.get('id') for e in root.iter('object')}
cpp=Path(__file__).with_name('appearance251.cxx').read_text()
used=set(re.findall(r'weld_\w+\(u"(\w+)"_ustr',cpp))
assert used<=ids,used-ids
assert {'registrydropdown','resetallbtn','colorsdropdownbtn','showindocumentchkbtn'}<=used
assert not {'libreofficethemes','scheme','iconsdropdown','morethemesbtn','bitmapdropdown','enableapptheming'}&ids
root.write(path,encoding='UTF-8',xml_declaration=True)
print('Document color page checked:',len(used),'widget bindings')
