"""Generate the builder inventory from the actual upstream checkout before guest tests."""
import re
from pathlib import Path
root=Path('/src/include/vcl/weld')
builder=(root/'Builder.hxx').read_text()
methods=set(re.findall(r'\b(weld_\w+)\s*\(',re.sub(r'/\*.*?\*/|//[^\n]*','',builder,flags=re.S)))
owned=Path('owned-adapters251.inc').read_text().split('class OwnedBuilder251 final')[1]
routes=set(re.findall(r'\b(weld_\w+)\([^{};]+\)\s*override\s*\{[^{}]*make_unique<Owned',owned))
if 'weld_spin_button' in routes and 'make_unique<MetricSpinButton>(weld_spin_button(id),unit)' in owned:
    routes.add('weld_metric_spin_button')
lines=['factory\timplementation']
for name in sorted(methods):
    lines.append(name+'\t'+('partial' if name in routes else 'delegated'))
Path('weld-inventory251.tsv').write_text('\n'.join(lines)+'\n')
