"""Count registry declarations, without inflating them into memory estimates."""
import csv
import tarfile
from xml.etree import ElementTree as ET
from collections import Counter

ns='{http://openoffice.org/2001/registry}'
rows=[]
with tarfile.open('../desktop.tar.gz') as archive:
    for item in archive:
        if not item.name.startswith('libreoffice/share/registry/') or not item.name.endswith('.xcd'):
            continue
        for component in ET.parse(archive.extractfile(item)).getroot():
            if component.tag!=ns+'component-data':
                continue
            path=component.get(ns+'package')+'.'+component.get(ns+'name')
            tags=Counter(x.tag for x in component.iter())
            operations=Counter(x.get(ns+'op','implicit') for x in component.iter('node'))
            rows.append((path,item.name.split('registry/')[-1],tags['node'],tags['prop'],tags['value'],
                         operations['replace'],operations['fuse']))
with open('registry-inventory.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['component','file','nodes','properties','values','replace_nodes','fuse_nodes'])
    w.writerows(sorted(rows,key=lambda r: -r[2]))
