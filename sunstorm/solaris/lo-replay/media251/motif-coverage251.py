# SPDX-License-Identifier: MPL-2.0
"""Inventory installed UI resources and generated Weld methods, without awarding live credit."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET


def scan(root, adapters):
    files = sorted(root.rglob('*.ui'))
    if not files:
        raise ValueError('empty installed UI tree')
    classes = Counter()
    findings = []
    layout_properties = Counter()
    layout_files = Counter()
    for path in files:
        doc = ET.parse(path)
        used=set()
        for obj in doc.iter('object'):
            kind = obj.attrib['class']
            classes[kind] += 1
            props = {p.get('name').replace('_','-'):p.text for p in obj.findall('property')}
            for key in ('halign','valign','hexpand','vexpand','row-spacing','column-spacing',
                        'row-homogeneous','column-homogeneous','homogeneous','wrap-mode',
                        'wrap','truncate-multiline','search-column','enable-search','ellipsize'):
                if key in props:
                    layout_properties[(kind,key,props[key] or '')]+=1
                    used.add(key)
            def note(feature, detail):
                findings.append([str(path.relative_to(root)), kind, obj.get('id'), feature, detail])
            if kind == 'GtkScrolledWindow':
                children=[o.get('class') for o in obj.findall('./child/object')]
                if len(children)==1 and children[0] in ('GtkTextView','GtkTreeView','GtkIconView'):
                    note('child-owned scrollbar',children[0])
            if kind == 'GtkScale':
                ref=props.get('adjustment')
                adj=next((a for a in doc.iter('object') if ref and a.get('id')==ref),None)
                if adj is not None:
                    step=adj.findtext("property[@name='step-increment']",default='1')
                    if float(step)!=1:
                        note('slider step',step)
            if kind == 'GtkMenu':
                for child in obj.findall('./child/object'):
                    for menu in child.findall('./child/object[@class="GtkMenu"]'):
                        note('cascade', [child.get('id'), menu.get('id')])
                    for acc in child.findall('accelerator'):
                        note('accelerator', acc.attrib)
            if kind == 'GtkEntry' and props.get('input-purpose','password') not in ('password','pin'):
                note('input purpose', props['input-purpose'])
            if kind in ('GtkProgressBar','GtkLevelBar','GtkToggleButton'):
                for key in ('text','min-value','max-value'):
                    if key in props:
                        note('indicator property', [key,props[key]])
                if props.get('orientation') == 'vertical':
                    note('vertical indicator', True)
            if kind == 'GtkImage' and ('stock' in props or 'pixbuf' in props):
                note('image source', props.get('stock') or props['pixbuf'])
            for key in ('use-markup','use-stock','inconsistent'):
                if props.get(key,'').lower() == 'true':
                    note(key, True)
            if kind=='GtkCalendar' and any(k in props for k in ('year','month','day')):
                note('calendar date', props)
        layout_files.update(used)
    source = adapters.read_text()
    classes_found = re.findall(r'class (Owned\w+251)(?: final)?\s*:\s*public\b',source)
    if 'OwnedBuilder251' not in classes_found:
        raise ValueError('expected generated Motif adapter source')
    methods = Counter()
    for match in re.finditer(r'(\w+)\([^{};]*?\)\s*(?:const\s*)?override\s*\{([^{}]*)\}',source):
        body = ' '.join(match[2].split())
        if (not body or body.startswith('fail251(') or
                body in ('return false;', 'return nullptr;', 'return 0;') or 'fail251(' in body):
            methods[match[1],body] += 1
    return dict(files=len(files), classes=classes, adapters=classes_found,
                layout_files=layout_files,
                layout_properties=[[*key,n] for key,n in sorted(layout_properties.items())],
                properties=findings, methods=[[name,body,n] for (name,body),n in sorted(methods.items())])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ui',type=Path)
    parser.add_argument('adapters',type=Path)
    args = parser.parse_args()
    print(json.dumps(scan(args.ui,args.adapters),indent=2))
