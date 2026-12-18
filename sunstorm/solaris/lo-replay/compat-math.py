"""Supplement only the private SDK copy of libsolcompat's cmath overlay."""
from pathlib import Path
import subprocess
cc='sparc-sun-solaris2.7-g++'
def trace(flags):
 return subprocess.run([cc,'-std=c++20','-E','-x','c++',*flags,'-'],input='#include <cmath>\n',capture_output=True,text=True,check=True)
p=Path(trace(['-H']).stderr.splitlines()[0].removeprefix('. ')).resolve()
assert p.is_relative_to('/opt/cross') and p.name=='cmath'
s=p.read_text()
end='#endif /* _SOLCOMPAT_OVERRIDE_CMATH */'
assert s.count(end)==1
if '#define math_errhandling ' not in trace(['-dM']).stdout:
 addition='''/* Sunstorm Solaris 7 provides errno and libsolcompat FSR checks. */
#ifndef MATH_ERRNO
#define MATH_ERRNO 1
#endif
#ifndef MATH_ERREXCEPT
#define MATH_ERREXCEPT 2
#endif
#ifndef math_errhandling
#define math_errhandling (MATH_ERRNO | MATH_ERREXCEPT)
#endif

'''
 tmp=p.with_name('cmath.sst-new')
 with tmp.open('x') as f:f.write(s.replace(end,addition+end))
 tmp.replace(p)
assert '#define math_errhandling ' in trace(['-dM']).stdout
print('Verified math_errhandling via',p)
