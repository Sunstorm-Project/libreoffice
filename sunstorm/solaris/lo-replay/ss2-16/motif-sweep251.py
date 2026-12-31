# SPDX-License-Identifier: MPL-2.0
"""Static review inventory. No method or resource receives runtime pass credit."""
import argparse
from bisect import bisect_left
from collections import Counter
from pathlib import Path
import json
import re
import runpy
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent.parent / "media251"
# Generated adapter source uses ordinary C++ strings. Keep offsets and newlines.
MASK = re.compile(r'''//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''',
                  re.S | re.X)
DECL = re.compile(r'\bclass\s+(\w+)\s+(?:final\s*)?:\s*public\b')
METHOD = re.compile(r'(~?\w+)\s*\([^{};]*?\)\s*(?:const\s*)?override\s*\{')


def methods(source):
    code = MASK.sub(lambda m: re.sub('[^\n]', ' ', m[0]), source)
    stack = []
    ends = {}
    for m in re.finditer('[{}]', code):
        if m[0] == '{':
            stack.append(m.start())
        else:
            ends[stack.pop()] = m.start()
    if stack:
        raise ValueError('unbalanced generated source')
    classes = []
    for decl in DECL.finditer(code):
        start = code.index('{', decl.end())
        classes.append((start, ends[start], decl[1]))
    newlines = [m.start() for m in re.finditer('\n', source)]
    seen = set()
    for m in METHOD.finditer(code):
        start = m.end()-1
        owner = next(name for a,b,name in reversed(classes) if a < start < b)
        body = code[start+1:ends[start]].strip()
        flags = []
        if not body:
            flags.append('empty')
        if re.fullmatch(r'return\s+(?:true|false|nullptr|[-+]?\d+|\{\})\s*;', body):
            flags.append('constant')
        if re.search(r'\bfail251\s*\(', body):
            flags.append('direct-failure' if body.startswith('fail251(') else 'failure-path')
        if 'SalInstance' in body:
            flags.append('SalInstance-reference')
        seen.add(start)
        yield dict(owner=owner, name=m[1], line=bisect_left(newlines,start)+1, flags=flags)
    if len(seen) != len(re.findall(r'\boverride\b',code)):
        raise ValueError('unparsed override in generated source')


def toolbar_review(rows):
    # Same command elsewhere does not prove the contextual control works.
    surfaces = {}
    for row in rows:
        area = row['area']
        if area == 'toolbar' and row['detail'] == 'native':
            area = 'compiled-toolbar'
        elif area not in ('menubar','popupmenu') or row['kind'] != 'item':
            continue
        surfaces.setdefault((row['app'],row['command']),set()).add(area)
    for row in rows:
        if row['area'] == 'toolbar' and row['detail'] == 'other':
            row['also_listed'] = sorted(surfaces.get((row['app'],row['command']),()))


def inventory(cfg, generated, bars, source):
    controls = runpy.run_path(str(HERE.parent/'ss2-16/control_inventory251.py'))
    coverage = runpy.run_path(str(HERE/'motif-coverage251.py'))
    adapters = generated/'owned-adapters251.inc'
    report = coverage['scan'](cfg, adapters)
    report.pop('methods')
    report['overrides'] = list(methods(adapters.read_text()))
    report['factories'] = dict(line.split('\t') for line in
        (generated/'weld-inventory251.tsv').read_text().splitlines()[1:])
    actual = {m['name'] for m in report['overrides']
              if m['owner']=='OwnedBuilder251' and m['name'].startswith('weld_')}
    if not actual or actual != set(report['factories']):
        raise ValueError('missing or mismatched builder inventory')
    report['controls'] = list(controls['controls'](cfg,json.loads(bars.read_text())))
    palettes = runpy.run_path(str(HERE.parent/'ss2-16/palette251.py'))
    data = palettes['generate'](cfg,source,json.loads(bars.read_text()))
    if (HERE/'toolbar-choice251.inc').read_text().count(data)!=1:
        raise ValueError('palette definitions out of date')
    palettes['link_controls'](report['controls'],data,
        (cfg.parents[2]/'program/libvclplug_genlo.so').read_bytes())
    toolbar_review(report['controls'])
    report['resources'] = {}
    files = ('owned251.hxx','commands-owned251.hxx','motif-builder251.hxx')
    literals = set(re.findall(r'u"([\w-]+)"','\n'.join((HERE/f).read_text() for f in files)))
    for file in sorted(cfg.rglob('*.ui')):
        root = ET.parse(file).getroot()
        objects = list(root.iter('object'))
        kinds = Counter(obj.attrib['class'] for obj in objects)
        # Upstream BuilderBase also consumes properties and non-widget objects.
        # Absence of a literal identifies review candidates, never an unsupported verdict.
        review = Counter()
        for obj in objects:
            for prop in obj.findall('property'):
                key = prop.attrib['name'].replace('_','-')
                if key not in literals:
                    review[obj.attrib['class']+'.'+key] += 1
        report['resources'][file.relative_to(cfg).as_posix()] = dict(
            roots=[[o.attrib['class'],o.get('id')] for o in root.findall('object')],
            classes=kinds, review_properties=review)
    report['classes_without_model_literal'] = sorted(set(report['classes'])-literals)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cfg',type=Path)
    parser.add_argument('generated',type=Path,help='fresh adapter and factory inventory directory')
    parser.add_argument('bars',type=Path,help='matching toolbar251.json')
    parser.add_argument('source',type=Path,help='matching upstream checkout')
    args = parser.parse_args()
    print(json.dumps(inventory(args.cfg,args.generated,args.bars,args.source),ensure_ascii=False))
