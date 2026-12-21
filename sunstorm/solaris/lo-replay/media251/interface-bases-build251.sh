#!/bin/bash
# Rebuild both sides of the private reader boundary using the 147 and 338 recipes.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
control=$(cd "$1" && pwd)
commands=$(realpath "$2")
root=$(realpath "$3")
mkdir "$root"
cd /tmp/check
w=$PWD/workdir
o=/out/media251/combined
u=/tmp/lo-sdk251/usr
src=/src/unoidl/source
for variant in control trial; do
    out="$root/$variant"
    mkdir -p "$out/cppuhelper/source"
    python3 "$m/registry-providers251.py" /src "$out"
    cp /src/cppuhelper/source/{compbase.cxx,implbase_ex.cxx,tdmgr.cxx,typemanager.cxx,typemanager.hxx} "$out/cppuhelper/source/"
    python3 "$m/../query-bases.py" "$out"
    if [[ $variant == trial ]]; then
        python3 "$m/interface-bases251.py" "$out" /src
    fi
    # Take the pinned compile and link flags directly from the provider build.
    source <(sed -n '/^flags=(/,/^compile reader /p' "$m/registry-providers251.sh")
    source <(sed -n '/^cc=/,/^build libunoidllo.so /p' "$m/registry-providers251.sh")
    cp "$control/api.o" "$out/api.o"
    helper=$out
    python3 - "$commands" "$control" "$out" "$variant" <<'PY'
from pathlib import Path
import shlex,subprocess,sys
commands,control,out=map(Path,sys.argv[1:4])
stem='cppuhelper/source/typemanager'
line,=[s for s in commands.read_text().splitlines() if ' -c $S/'+stem+'.cxx ' in s]
line=line[line.index('sparc-sun-solaris2.7-g++ '):]
for key,value in [('$S/','/src/'),('$W/','/tmp/check/workdir/'),
                  ('$B/','/tmp/check/'),('$I/','/tmp/check/instdir/')]:
    line=line.replace(key,value)
args=shlex.split(line)
i,j=args.index('-c')+1,args.index('-o')+1
if (args[i]!='/src/'+stem+'.cxx' or args[j]!='/tmp/check/workdir/CxxObject/'+stem+'.o'
    or '-fPIC' not in args or set(args)&{'&&','-MF','-MMD','-MD'}):
    raise ValueError(args)
new=out/'typemanager.o'
args[i]=str(out/(stem+'.cxx'))
args[j]=str(new)
if sys.argv[4]=='trial':
    args.insert(1,'-I'+str(out))
subprocess.run([*args,'-I/src/cppuhelper/source','-ffunction-sections'],cwd='/src',check=True)
inputs=(control/'split').read_text().split()
order=(control/'order.ld').read_text()
prior,=[s for s in inputs if s.endswith('/typemanager.o')]
if sys.argv[4]=='control' and new.read_bytes()!=Path(prior).read_bytes():
    raise ValueError('typemanager control changed')
if prior+'(' not in order:
    raise ValueError(prior)
inputs[inputs.index(prior)]=str(new)
(out/'order.ld').write_text(order.replace(prior+'(',str(new)+'('))
(out/'split').write_text(' '.join(inputs)+'\n')
PY
    source <(sed -n '/^wrap=(/,/^    workdir\/LinkTarget\/StaticLibrary\/libfindsofficepath.a/p' "$m/registry-providers251.sh")
    for lib in libunoidllo.so libuno_cppuhelpergcc3.so.3;do
        if [[ $variant == control ]];then cmp "$out/$lib" "$control/$lib";fi
        sha256sum "$out/$lib"
    done
done
python3 - "$m" "$root" <<'PY'
from pathlib import Path
import runpy,sys
m,root=map(Path,sys.argv[1:])
contract=runpy.run_path(str(m/'module-private251.py'))['contract']
for lib in ('libunoidllo.so','libuno_cppuhelpergcc3.so.3'):
    before,old=contract(root/'control'/lib)
    after,new=contract(root/'trial'/lib)
    print(lib,'dependencies unchanged',before==after,'removed',old-new,'added',new-old)
    method='_ZNK6unoidl7Manager17mandatoryBases251ERKN3rtl8OUStringERSt6vectorIS2_SaIS2_EE'
    expected={(method,'FUNC','GLOBAL','DEFAULT',lib!='libunoidllo.so',''):1}
    if lib=='libunoidllo.so':
        expected['__dynamic_cast','FUNC','GLOBAL','DEFAULT',True,'']=1
    if before!=after or old-new or dict(new-old)!=expected:
        raise ValueError(lib)
PY
