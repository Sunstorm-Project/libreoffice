from pathlib import Path
from collections import defaultdict
import sys,re
providers=defaultdict(set)
needs=defaultdict(set)
for line in Path(sys.argv[1]).read_text().splitlines():
    f,k,name=line.split()
    (providers if k=='D' else needs)[name].add(f)
for module in ('i18n','uc'):
    library='libicu'+module+'.so.78'
    candidates={s for s,files in providers.items() if library in files}
    required={s for s in candidates if needs[s] or len(providers[s])>1}
    assert candidates and required and all(re.fullmatch('[a-zA-Z_0-9]+',s) for s in required)
    for variant in ('publicC','private'):
        keep=required|{s for s in candidates if variant=='publicC' and not s.startswith('_Z')}
        dest=Path(variant)
        dest.mkdir(exist_ok=True)
        (dest/(module+'.map')).write_text('{\n global:\n'+''.join('  '+s+';\n' for s in sorted(keep))+' local: *;\n};\n')
        (dest/(module+'.required')).write_text(''.join(s+'\n' for s in sorted(keep)))
        print(variant,library,len(keep),len(candidates))
