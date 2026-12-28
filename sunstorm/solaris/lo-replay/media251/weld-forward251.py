# Derive required method signatures from the exact upstream interfaces. Missing overrides fail compilation.
from pathlib import Path as P
import re
import os
root=P(os.environ.get('SST251_UI_SOURCE','/src'))/'include/vcl/weld'
def emit(classes, skip, target):
    for cls in classes:
        s=(root/(cls+'.hxx')).read_text()
        s=re.sub(r'/\*.*?\*/|//[^\n]*','',s,flags=re.S)
        for m in re.finditer(r'virtual\s+([^;{}]+?\w+)\s*\(([^;]*?)\)\s*(const)?\s*=\s*0;',s):
            sig,args,cv=m.groups()
            sig=' '.join(sig.split())
            name=sig.split()[-1]
            if name in skip: continue
            args=re.sub(r'\s*=\s*(?:false|true|nullptr|\{\}|-?\d+)','',args)
            names=re.findall(r'(\w+)\s*(?:,|$)',re.sub(r'<[^<>]*>','',args))
            if target=='host':
                code=f'return host->{name}({", ".join(names)});'
            else:
                code=f'fail251({target},__func__);'
            yield f'{sig}({args}) {cv or ""} override {{ {code} }}'
