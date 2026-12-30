#!/bin/bash
# Rebuild the complete private configuration library from a 128 source tree.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
base=$(cd "$1" && pwd)
mkdir "$2"
out=$(cd "$2" && pwd)
cd "$out"
mkdir -p configmgr/source control candidate
cp "$base"/configmgr/source/*.{cxx,hxx} configmgr/source/
case ${3:-standard} in
    standard|compact|font-groups|shared-text|filter-leaves)
        python3 "$recipes/config-node-flags251.py" configmgr/source ;;
esac
case ${3:-standard} in
    # Records build on the exact existing filter-leaves control.
    filter-records|native-panels|demand-trees)
        python3 "$recipes/filter-config251.py" configmgr/source /src/include
        if [[ $3 != filter-records ]]; then
            python3 "$recipes/panel-state251.py" configmgr/source
            if [[ $3 == demand-trees ]]; then
                python3 "$recipes/demand-trees251.py" configmgr/source
            fi
        fi ;;
    registry-text|member-directory|schema-groups|discovery|fields|branches|defaults|group-storage|sequences|discovery-keys|branch-data|registry-words|config-access|config-pages|schema-scalars|config-listeners|config-paths|config-names|config-slots|config-reuse|factory-records|toolbar-records|service-trees|xml-storage|schema-members|config-leaves)
        mkdir configmgr/source/xmlreader
        cp "$base/configmgr/source/xmlreader/xmlreader.hxx" configmgr/source/xmlreader/
        if [[ -f "$base/configmgr/source/xmlreader/pad.hxx" ]]; then
            cp "$base/configmgr/source/xmlreader/pad.hxx" configmgr/source/xmlreader/
        fi
        if [[ $3 == config-leaves ]]; then
            grep -q 'resolve251' configmgr/source/access.hxx
            python3 "$recipes/config-leaves251.py" configmgr/source
            python3 -IB "$recipes/config-reader251.py" configmgr/source
            python3 -IB "$recipes/config-records251.py" configmgr/source
            python3 -IB "$recipes/config-children251.py" configmgr/source
            python3 -IB "$recipes/config-query251.py" configmgr/source
            python3 -IB "$recipes/config-templates251.py" configmgr/source
            python3 -IB "$recipes/config-spans251.py" configmgr/source
            python3 -IB "$recipes/config-files251.py" configmgr/source
            python3 -IB "$recipes/filter-pack251.py" configmgr/source
            python3 -IB "$recipes/controller-records251.py" configmgr/source
            python3 -IB "$recipes/schema-sets251.py" configmgr/source
            if [[ $# == 4 ]]; then
                [[ $4 = /* ]] && test -f "$4" || exit 2
                python3 -IB "$recipes/registry-common251.py" configmgr/source "$4"
            else
                test "$#" = 3 || exit 2
            fi
        elif [[ $3 == xml-storage ]]; then
            python3 "$recipes/xml-storage251.py" /src configmgr/source
        elif [[ $3 == schema-members ]]; then
            python3 "$recipes/schema-members251.py" configmgr/source
        elif [[ $3 == registry-text ]]; then
            python3 "$recipes/registry-text251.py" configmgr/source
        elif [[ $3 == member-directory ]]; then
            python3 "$recipes/member-directory251.py" configmgr/source
        elif [[ $3 == service-trees ]]; then
            python3 "$recipes/demand-trees251.py" --services configmgr/source
        elif [[ $3 == toolbar-records ]]; then
            python3 "$recipes/toolbar-records251.py" configmgr/source
        elif [[ $3 == factory-records ]]; then
            python3 "$recipes/filter-records251.py" configmgr/source
        elif [[ $3 == config-reuse ]]; then
            test -s configmgr/source/member-slots251.hxx
            python3 "$recipes/config-reuse251.py" configmgr/source
        elif [[ $3 == config-slots ]]; then
            grep -q 'static OUString name251' configmgr/source/data.hxx
            python3 "$recipes/config-slots251.py" configmgr/source
        elif [[ $3 == config-names ]]; then
            test "$#" = 4 && [[ $4 = /* ]] && test -d "$4/res" || exit 2
            grep -q 'resolve251' configmgr/source/access.hxx
            python3 "$recipes/config-names251.py" configmgr/source "$4"
        elif [[ $3 == config-paths ]]; then
            grep -q 'struct Listeners251' configmgr/source/access.hxx
            python3 "$recipes/config-paths251.py" configmgr/source
        elif [[ $3 == config-listeners ]]; then
            grep -q 'sst-scalars251' configmgr/source/xcsparser.cxx
            python3 "$recipes/config-listeners251.py" configmgr/source
        elif [[ $3 == schema-scalars ]]; then
            grep -q 'WideMandatory251' configmgr/source/node.hxx
            python3 "$recipes/schema-scalars251.py" configmgr/source
        elif [[ $3 == config-pages ]]; then
            grep -q 'keys251' configmgr/source/nodemap.hxx
            python3 "$recipes/config-pages251.py" configmgr/source
        elif [[ $3 == config-access ]]; then
            test -s configmgr/source/registry-words251.hxx || exit 2
            python3 "$recipes/config-access251.py" configmgr/source
        elif [[ $3 == registry-words ]]; then
            test "$#" = 4 && [[ $4 = /* ]] && test -d "$4/res" || exit 2
            python3 "$recipes/registry-words251.py" configmgr/source "$4"
        elif [[ $3 == branch-data ]]; then
            python3 "$recipes/branch-data251.py" configmgr/source
        elif [[ $3 == discovery-keys ]]; then
            python3 "$recipes/discovery-keys251.py" configmgr/source
        elif [[ $3 == sequences ]]; then
            python3 "$recipes/config-sequences251.py" configmgr/source
        elif [[ $3 == group-storage ]]; then
            python3 "$recipes/group-storage251.py" configmgr/source
        elif [[ $3 == defaults ]]; then
            python3 "$recipes/schema-defaults251.py" configmgr/source
        elif [[ $3 == branches ]]; then
            python3 "$recipes/schema-branches251.py" configmgr/source
        elif [[ $3 == fields ]]; then
            python3 "$recipes/filter-fields-build251.py" configmgr/source
        elif [[ $3 == discovery ]]; then
            python3 "$recipes/filter-discovery251.py" configmgr/source
        else
            python3 "$recipes/schema-parser251.py" configmgr/source
        fi ;;
    standard) ;;
    compact) python3 "$recipes/config-tree251.py" configmgr/source ;;
    font-groups|shared-text|filter-leaves)
        python3 "$recipes/config-tree251.py" configmgr/source
        python3 "$recipes/font-groups251.py" configmgr/source
        if [[ $3 != font-groups ]]; then
            python3 "$recipes/config-text251.py" configmgr/source
        fi
        if [[ $3 == filter-leaves ]]; then
            python3 "$recipes/filter-leaves251.py" configmgr/source
        fi ;;
    *) echo 'expected standard, compact, font-groups, shared-text, filter-leaves, filter-records native-panels demand-trees registry-text member-directory schema-groups discovery, fields, branches, defaults, group-storage, sequences, discovery-keys, branch-data, registry-words, config-access, config-pages, schema-scalars, config-listeners, config-paths, config-names config-slots config-reuse factory-records toolbar-records service-trees, xml-storage, schema-members or config-leaves tree' >&2; exit 2 ;;
esac
export PYTHONPATH="$recipes" SST251_LOCAL_CALLS=1 STRICT=1
python3 - "$base" "$recipes" <<'PY'
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import subprocess
import sys
out=Path.cwd()
import desktop251 as d
base, recipes=map(Path,sys.argv[1:])
name='libconfigmgrlo.so'
contract=runpy.run_path(str(recipes/'module-private251.py'))['contract']
objects=[Path(p) for p in (base/'objects.list').read_text().split()]
if len(objects)!=31 or len(set(objects))!=31 or any(
        p.parent!=base/'configmgr/source' or p.suffix!='.o' for p in objects):
    raise ValueError('review configuration inputs')
targets=[out/'configmgr/source'/p.name for p in objects]
def compile_unit(obj):
    subprocess.run(['bash','-ec',"""
source "$1/ui-flags251.sh"
sparc-sun-solaris2.7-g++ -I"$(dirname "$2")" -I"$t/boost" "${flags[@]}" -UVCL_DLLIMPLEMENTATION \
    -I/src/configmgr/inc -I/src/configmgr/source -c "${2%.o}.cxx" -o "$2"
""",'compile-config',recipes,obj],check=True)
with ThreadPoolExecutor(4) as pool:
    list(pool.map(compile_unit,targets))
(out/'objects.list').write_text(' '.join(map(str,targets))+'\n')
d.logs=out
for mode,root in [('control',base),('candidate',out)]:
    d.liblists[name]=root/'objects.list'
    dest=out/mode
    if d.link(name,dest):
        raise RuntimeError((out/name).read_text()[-1200:])
    subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',dest/name],check=True)
    original=base/'candidate'/name
    if mode=='control' and (dest/name).read_bytes()!=original.read_bytes():
        raise ValueError('control mismatch')
    if contract(dest/name)!=contract(original):
        raise ValueError('configuration ABI changed')
    print(mode,(dest/name).stat().st_size)
PY
