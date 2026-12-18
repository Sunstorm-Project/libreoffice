"""Build a private number-scanner overlay. Leave date calculations alone."""
from pathlib import Path
s=Path('/src/svl/source/numbers/zforfind.cxx').read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
key='short ImpSvNumberInputScan::GetMonth('
start=s.rindex('/**',0,s.index(key))
s=s[:start]+'''// LocaleDataWrapper already owns the name sequences. Keep the existing
// service path for non-Gregorian defaults and all date arithmetic.
static const css::i18n::Calendar2* scanNames251(const LocaleDataWrapper* data)
{
    const auto& cal = data->getDefaultCalendar();
    return cal && cal->Name == u"gregorian" ? cal.get() : nullptr;
}

'''+s[start:]
for count,field,method in [('Months','Months','getNumberOfMonthsInYear'),('Days','Days','getNumberOfDaysInWeek')]:
    change(f'sal_Int16 n{count} = mrCurrentLanguageData.GetCalendar()->{method}();',
           f'''const auto* names = scanNames251(mrCurrentLanguageData.GetLocaleData());
        sal_Int16 n{count} = names ? static_cast<sal_Int16>(names->{field}.getLength())
                                    : mrCurrentLanguageData.GetCalendar()->{method}();''')
change('const CalendarWrapper* pCal = mrCurrentLanguageData.GetCalendar();',
       '''const auto* names = scanNames251(mrCurrentLanguageData.GetLocaleData());
    const CalendarWrapper* pCal = names ? nullptr : mrCurrentLanguageData.GetCalendar();''')
for field in ('Months','GenitiveMonths','PartitiveMonths','Days'):
    change(f'= pCal->get{field}();',f'= names ? names->{field} : pCal->get{field}();')
Path('month251.cxx').write_text(s)
