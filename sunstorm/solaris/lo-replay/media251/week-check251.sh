#!/bin/bash
# Native cross-build host check using the same ICU source and patched file.
set -eu
cd /tmp/check/workdir_for_build/UnpackedTarball/icu/source
cmp i18n/calendar.cpp /tmp/check/workdir/UnpackedTarball/icu/source/i18n/calendar.cpp
out=$(mktemp -d)
export LD_LIBRARY_PATH="$PWD/lib"
cat >"$out/test.cpp" <<'CPP'
#include <unicode/ucal.h>
#include <cstdio>
#include <cstdlib>
static void test(const char* loc) {
    UErrorCode e=U_ZERO_ERROR;
    UChar zone[]={'G','M','T',0};
    UCalendar* c=ucal_open(zone,-1,loc,UCAL_DEFAULT,&e);
    if(U_FAILURE(e)) std::abort();
    printf("%s %s %s %d %d",loc,ucal_getType(c,&e),ucal_getLocaleByType(c,ULOC_VALID_LOCALE,&e),
        ucal_getAttribute(c,UCAL_FIRST_DAY_OF_WEEK),ucal_getAttribute(c,UCAL_MINIMAL_DAYS_IN_FIRST_WEEK));
    for(int i=1;i<=7;++i) {
        auto day=static_cast<UCalendarDaysOfWeek>(i);
        auto kind=ucal_getDayOfWeekType(c,day,&e);
        printf(" %d",kind);
        if(kind==UCAL_WEEKEND_ONSET || kind==UCAL_WEEKEND_CEASE)
            printf("/%d",ucal_getWeekendTransition(c,day,&e));
    }
    for(int d=-7;d<=7;d++) {
        ucal_setMillis(c,1609459200000.0+86400000.0*d,&e);
        printf(" %d",ucal_get(c,UCAL_WEEK_OF_YEAR,&e));
    }
    if(U_FAILURE(e)) std::abort();
    puts("");
    ucal_close(c);
}
int main() {
    for(int i=0;i<ucal_countAvailable();++i) test(ucal_getAvailable(i));
    const char* extra[]={"root","en","en_US","de_DE","en_Latn_US","sr_Cyrl_RS","zh_Hant_TW","zh_TW","ar_SA@calendar=islamic","en_US@fw=mon","en_US@rg=gbzzzz"};
    for(auto loc:extra) test(loc);
}
CPP
g++ -std=c++20 -Ii18n -Icommon -DU_I18N_IMPLEMENTATION -fPIC -O2 -c /tmp/week251/calendar.cpp -o "$out/calendar.o"
objs=()
for obj in i18n/*.o; do [[ "$obj" == i18n/calendar.o ]] || objs+=("$obj"); done
for mode in original changed; do
    cal=i18n/calendar.o
    if [[ $mode == changed ]]; then cal=$out/calendar.o; fi
    g++ -std=c++20 -Ii18n -Icommon "$out/test.cpp" "$cal" "${objs[@]}" -Llib -licuuc -licudata -pthread -o "$out/$mode"
    "$out/$mode" >"$out/$mode.txt"
done
diff -u "$out/original.txt" "$out/changed.txt"
wc -l "$out/changed.txt"
