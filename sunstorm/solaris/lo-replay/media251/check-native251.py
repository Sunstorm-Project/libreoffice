"""Enforce the Sunstorm GUI boundary in generated sources before linking."""
from pathlib import Path as P
import re
paths=['owned251.hxx','owned-adapters251.inc','motif-message251.hxx']
for path in paths:
    source=P(path).read_text()
    if re.search(r'\bSalInstance\w*|\bensure\s*\(|\battach251\s*\(',source):
        raise SystemExit(f'{path} contains a legacy widget path')
s=P('motif-builder251.cxx').read_text()
for method in ('CreateBuilder','CreateInterimBuilder','CreateMessageDialog','CreateColorChooserDialog'):
    start=s.index('SalInstance::'+method+'(')
    body=s[start:s.index('\n}',start)]
    marker='!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive()'
    if marker not in body or 'getenv(' in body:
        raise SystemExit(f'{method} lacks mandatory graphical routing')
    gui=body.split(marker,1)[1].split('\n    }',1)[0]
    if f'"{method}");' not in gui or 'weld::fail251(' not in gui or 'SalInstance' in gui:
        raise SystemExit(f'{method} can bypass Motif')
if 'delegated' in P('weld-inventory251.tsv').read_text():
    raise SystemExit('Missing native Weld factory')
objects=P("motif-builder251.list").read_text().split()
if "/out/media251/strict-dialog251.o" not in objects or any(
        x.endswith(('/message-layout251.o','/message-weld251.o','/dialog251.o')) for x in objects):
    raise SystemExit("Unexpected legacy dialog bridge in the Motif build")
if 'weld::fail251(GetHelpId(),get_id(),"legacy Dialog::ImplStartExecute")' not in P('strict-dialog251.cxx').read_text():
    raise SystemExit("Missing direct VCL dialog guard")
# Record unimplemented methods separately from conditional rejections. No
# source inventory is a claim of usability or runtime coverage.
rows=[]
signatures=[]
for path in ['owned-adapters251.inc']:
    source=P(path).read_text()
    cls=''
    for m in re.finditer(r'^class (\w+)(?: final)?\s*:\s*public\b|\b(\w+)\([^;{}]*?\)\s*(?:const\s*)?override\s*\{\s*fail251\(',source,re.M):
        if m[1]: cls=m[1]
        else:
            rows.append((cls,m[2]))
            signatures.append((cls,' '.join(m[0].split('override')[0].split())))
P('weld-missing251.tsv').write_text('adapter\tmethod\n'+''.join(f'{cls}\t{method}\n' for cls,method in sorted(set(rows))))

P('weld-missing-signatures251.tsv').write_text('adapter\tsignature\n'+''.join(f'{cls}\t{sig}\n' for cls,sig in sorted(set(signatures))))

if ('"sst251_embedded_canvas_v3"' not in P('embedded-canvas251.inc').read_text()
        or 'int sst251_embedded_canvas_v3(' not in P('native-canvas251.inc').read_text()):
    raise SystemExit('Inconsistent embedded canvas interface')
for symbol in ('sst251_form_v32','sst251_begin_form_v32'):
    if f'dlsym(plugin(),"{symbol}")' not in P('owned251.hxx').read_text() or not re.search(
            r'^(?:int|drop251) '+symbol+r'\(',P('native-form251.inc').read_text(),re.M):
        raise SystemExit(f'Missing window-aware Motif interface {symbol}')
if ('dlsym(model->plugin(),"sst251_popup_v6")' not in P('commands-owned251.py').read_text()
        or 'int sst251_popup_v6(' not in P('native-command251.inc').read_text()):
    raise SystemExit('Incompatible Motif popup command layout')
