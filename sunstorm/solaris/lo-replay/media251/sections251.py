"""Recompile selected full upstream translation units in an isolated directory."""
import subprocess as sp,sys,shlex,re,concurrent.futures
from pathlib import Path as P
base=P('/out/media251')
work=P('/tmp/check/workdir')
root=P('/tmp/desktop251-local/sections251')
root.mkdir(exist_ok=True)
objects=(base/'text-read251.list').read_text().split()
selected=sorted((P(f) for f in objects if f.startswith(str(work/'CxxObject/vcl/source')+'/')),key=lambda p:-p.stat().st_size)[:int(sys.argv[1])]
mk=root/'flags.mk'
owner='/tmp/check/instdir/program/libvcllo.so'
flags=sp.check_output(['bash','/out/make.sh','-np','-o',str(work/'Headers/Library/libvcllo.so'),str(work/'CxxObject/vcl/source/window/window.o')],text=True).splitlines()
shared=[line.replace(owner,'sect251',1) for line in flags if re.match(re.escape(owner)+r': (DEFS|INCLUDE|T_CXXFLAGS|T_CXXFLAGS_APPEND|T_LTOFLAGS|VISIBILITY) :=',line)]
assert len(shared)>=3
mk.write_text('\n'.join(shared+['sect251: '+' '.join(map(str,selected))])+'\n')
args=['bash','/out/make.sh','-n','-f',str(mk),'-o',str(work/'Headers/Library/libvcllo.so'),'verbose=t','sect251']
for p in selected:args+=['-W',str(P('/src')/p.relative_to(work/'CxxObject').with_suffix('.cxx'))]
log=sp.check_output(args,text=True)
(root/'commands.log').write_text(log)
jobs=[]
for line in log.splitlines():
    if 'sparc-sun-solaris2.7-g++ ' not in line:continue
    argv=shlex.split(line[line.index('sparc-sun-solaris2.7-g++ '):].replace('$S/','/src/').replace('$W/',str(work)+'/').replace('$B/','/tmp/check/').replace('$I/','/tmp/check/instdir/'))
    idx=argv.index('-o')+1
    obj=P(argv[idx])
    assert obj in selected and '-DVCL_DLLIMPLEMENTATION' in argv and '-fPIC' in argv
    out=root/obj.relative_to(work/'CxxObject')
    out.parent.mkdir(parents=True,exist_ok=True)
    argv[idx]=str(out)
    argv+=['-Os','-ffunction-sections','-fdata-sections']
    jobs.append((obj,out,argv))
assert len(jobs)==len(selected),(len(jobs),len(selected))
def compile(job):
    obj,out,argv=job
    if out.exists() and out.stat().st_size and out.stat().st_mtime>obj.stat().st_mtime and out.with_suffix('.args').exists() and out.with_suffix('.args').read_text()==repr(argv):
        return 0
    with out.with_suffix('.log').open('w') as f:
        r=sp.run(argv,cwd='/src',stdout=f,stderr=f)
    if r.returncode==0: out.with_suffix('.args').write_text(repr(argv))
    print(r.returncode,obj.name,flush=True)
    return r.returncode
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    results=list(pool.map(compile,jobs))
    assert not any(results), [job[0].name for job,r in zip(jobs,results) if r]
changes={str(obj):str(out) for obj,out,_ in jobs}
(root/'vcl.list').write_text(' '.join(changes.get(x,x) for x in objects)+'\n')
(root/'order.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in changes.items()))
