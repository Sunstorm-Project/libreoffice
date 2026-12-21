#!/bin/bash
# Compare actual native LanguageTag results, with the same generated public-tag
# optimization in both builds. No user profile or system locale is required.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export BRAND_BASE_DIR=file:///tmp/check/instdir
export LD_LIBRARY_PATH="$lib"
export LC_ALL=C
test -s /tmp/check/instdir/share/liblangtag/language-subtag-registry.xml
bash "$recipe/known-tags251.sh"
python3 "$recipe/tag251.py"
cp tag251.cxx baseline.cxx
python3 "$recipe/known-tags251.py"
cat >probe.cxx <<'CPP'
#include <i18nlangtag/languagetag.hxx>
#include <i18nlangtag/mslangid.hxx>
#include <iostream>
#include <cstdlib>
#include <string>
#include <rtl/ustring.hxx>
static void emit(const OUString& s)
{
    std::cout << OUStringToOString(s,RTL_TEXTENCODING_UTF8).getStr() << '|';
}
extern void reportMaps251();
int main() {
    std::string line;
    while (std::getline(std::cin,line))
    {
        LanguageTag tag(OUString::fromUtf8(line),true);
        std::cout << line << '|';
        emit(tag.getBcp47());
        const auto& loc = tag.getLocale();
        emit(loc.Language); emit(loc.Country); emit(loc.Variant);
        std::cout << static_cast<unsigned short>(tag.getLanguageType()) << '|';
        for (auto& s : tag.getFallbackStrings(true)) emit(s);
        std::cout << '\n';
        if (std::getenv("MEASURE251")) reportMaps251();
    }
}
CPP
python3 - <<'PY'
from pathlib import Path
import random
t=Path('known-tags251.txt').read_text().splitlines()
cases = ['en','sr-Latn-RS','ca-ES-valencia','de-CH','fr','qaa','x-private','zh-Hant-TW','de-DE-1996','es-419','en-US-u-ca-gregory','abc-def-ghi','sh','iw-IL','in-ID','und','zz-ZZ']
cases+=t+[s.upper() for s in t]+[s.lower() for s in t]
randomized = cases[:]
random.Random(251).shuffle(randomized)
for k, seq in [('forward',cases),('reverse',list(reversed(cases))),
               ('randomized',randomized),('sparse',['en','es-419','no','nb','nn','fr-029','de','en','no','es-419'])]:
    Path(k).write_text('\n'.join(seq)+'\n')
PY
read -ra files < <(tr '\n' ' ' <"$w/LinkTarget/Library/libi18nlangtag.so.objectlist";echo)
objects=()
for f in "${files[@]}"; do
    if [[ $f != */languagetag/languagetag.o ]]; then objects+=("$f"); fi
done
test "${#objects[@]}" -eq 4
for n in baseline tag251;do
    cat >>"$n.cxx" <<'CPP'

#include <cstdio>
void reportMaps251()
{
    std::fprintf(stderr,"maps251 %zu %zu\n",theMapLangID().size(),theMapBcp47().size());
}
CPP
    c++ -std=c++20 -O2 -DNDEBUG -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY -DI18NLANGTAG_DLLIMPLEMENTATION \
       -I/src/include -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/udkapi/normal" \
       -I"$w/UnoApiHeadersTarget/offapi/normal" -I"$w/UnpackedTarball/boost" \
       -I"$w/UnpackedTarball/icu/source/common" -I"$w/UnpackedTarball/icu/source/i18n" -I"$w/UnpackedTarball/liblangtag" \
       "$n.cxx" probe.cxx "${objects[@]}" \
       -L"$lib" -l:liblangtag-lo.so.1 -l:libicuuc.so.78 -l:libicui18n.so.78 -l:libuno_sal.so.3 -o "$n"
    MEASURE251=1 "./$n" <sparse >"$n.cold" 2>"$n.maps"
    for order in forward reverse randomized sparse;do
        "./$n" <"$order" >"$n.$order" 2>"$n.$order.err"
        test "$(wc -l <"$order")" = "$(wc -l <"$n.$order")"
    done
done
for order in forward reverse randomized sparse;do
    cmp "baseline.$order" "tag251.$order"
    cmp "baseline.$order.err" "tag251.$order.err"
    wc -l "tag251.$order" "tag251.$order.err"
done
cmp baseline.cold tag251.cold
python3 - <<'PY'
from pathlib import Path
def counts(name):
    rows=[list(map(int,row.split()[1:])) for row in Path(name+'.maps').read_text().splitlines() if row.startswith('maps251 ')]
    if len(rows)!=10: raise ValueError(rows)
    print(name,rows)
    return rows
base,trial=map(counts,['baseline','tag251'])
if max(x[0] for x in base)<500 or max(x[0] for x in trial)>15 or trial[-1]!=trial[-3]:
    raise ValueError('review sparse language lifetime')
PY
