"""Generate the builder inventory from the actual upstream checkout before guest tests."""
import re
import os
from pathlib import Path
root=Path(os.environ.get('SST251_UI_SOURCE','/src'))/'include/vcl/weld'
builder=(root/'Builder.hxx').read_text()
methods=set(re.findall(r'\b(weld_\w+)\s*\(',re.sub(r'/\*.*?\*/|//[^\n]*','',builder,flags=re.S)))
owned=Path('owned-adapters251.inc').read_text().split('class OwnedBuilder251 final',1)[1]
owned, end, _ = owned.partition('\n};')
if not end:
    raise ValueError('unterminated OwnedBuilder251')
# Generated methods can contain nested popover and dialog guards. Stop at
# the matching brace so a neighbouring factory cannot supply the return.
bodies={}
for match in re.finditer(r'\b(weld_\w+)\([^{};]*\)\s*override\s*\{',owned):
    name=match[1]
    depth=1
    for i in range(match.end(),len(owned)):
        if owned[i]=='{': depth+=1
        if owned[i]=='}': depth-=1
        if not depth: break
    if depth or name in bodies:
        raise ValueError('invalid generated factory '+name)
    body=owned[match.end():i]
    if 'SalInstance' not in body:
        bodies[name]=body
routes={name for name,body in bodies.items() if re.search(r'\breturn\s+std::make_unique<Owned',body)}
if 'weld_spin_button' in routes and 'return std::make_unique<MetricSpinButton>(weld_spin_button(id),unit)' in bodies.get('weld_metric_spin_button',''):
    routes.add('weld_metric_spin_button')
lines=['factory\timplementation']
for name in sorted(methods):
    lines.append(name+'\t'+('partial' if name in routes else 'delegated'))
Path('weld-inventory251.tsv').write_text('\n'.join(lines)+'\n')
