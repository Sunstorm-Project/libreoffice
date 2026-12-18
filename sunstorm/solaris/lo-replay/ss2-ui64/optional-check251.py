"""Validate the component load sequence for an isolated guest Writer launch."""
from pathlib import Path
import re,sys
targets={'TableWizard':('org.openoffice.Office.TableWizard','TableWizard',2),
         'PresenterScreen':('org.openoffice.Office.PresenterScreen','Presenter/Views',6),
         'Effects':('org.openoffice.Office.UI.Effects','UserInterface/Effects',210)}
if sys.argv[1]=='path':
    t,k,_=targets[sys.argv[2]]
    print('/'+t+'/'+k)
    sys.exit()
mode=sys.argv[1]
lines=Path(sys.argv[2]).read_bytes().splitlines()
first=int(sys.argv[3])
logs=[x.decode() for x in lines[first:] if x.startswith((b'pending251 ',b'ui251 ',b'tree251 '))]
print(*logs,sep='\n')
expected={v[0] for v in targets.values()}
assert sorted(x.split()[1] for x in logs if x.startswith('pending251 '))==sorted(expected)
parsed=[x.split()[1] for x in logs if x.startswith('ui251 ') and x.split()[1] in expected]
queries=[x for x in logs if x.startswith('tree251 ')]
if mode=='unused':
    assert not parsed and not queries
else:
    tree,k,n=targets[mode]
    assert parsed==[tree] and len(queries)==2
    for i,q in enumerate(queries,1):
        assert re.fullmatch(re.escape(f'tree251 /{tree}/{k} attempt={i} children={n} ms=')+r'\d+',q),q
Path('optional-'+mode+'.log').write_text('\n'.join(logs)+'\n')
