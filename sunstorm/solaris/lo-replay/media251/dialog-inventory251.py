"""Inventory definitions only. Runtime construction and VCL callbacks can change coverage."""
import collections
from pathlib import Path
import sys
from xml.etree import ElementTree
root=Path(sys.argv[1] if len(sys.argv)>1 else '/src')
counts=collections.Counter()
print('file\tid\tkind\tother_widget_classes')
for module in 'sw sc sd svx cui sfx2 vcl svtools filter framework'.split():
    for path in sorted((root/module).glob('uiconfig/**/*.ui')):
        for obj in ElementTree.parse(path).findall('./object'):
            kind=obj.get('class','')
            if 'Dialog' not in kind: continue
            counts[kind]+=1
            extra={node.get('class','') for node in obj.iter('object')}
            extra.difference_update([kind,'GtkBox','GtkGrid','GtkFrame','GtkButtonBox','GtkLabel','GtkButton','AtkObject'])
            if kind=='GtkDialog': extra.difference_update(['GtkEntry','GtkCheckButton'])
            print(path.relative_to(root),obj.get('id'),kind,','.join(sorted(extra)),sep='\t')
assert counts
print(dict(counts),file=sys.stderr)
