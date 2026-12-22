"""Avoid service activation for input that cannot need it."""
from pathlib import Path
import sys
import runpy

ordinal = '''
        // The suffix must be nonempty and entirely letters. ASCII digits
        // are classified identically by CharClass in every locale.
        if (nSttPos >= nEndPos || rtl::isAsciiDigit(rTxt[nEndPos - 1]))
            return false;
        sal_Int32 candidate = nEndPos;
        while (candidate > nSttPos)
        {
            sal_Unicode c = rTxt[--candidate];
            if (c >= 128 || rtl::isAsciiDigit(c))
                break;
            if (candidate == nSttPos)
                return false;
        }
        CharClass& rCC = GetCharClass(eLang);
'''

numeric = '''
        // ASCII numeric punctuation has no case or native digits.
        bool plain = true;
        for (sal_Int32 pos = 0; pos < rString.getLength(); ++pos)
        {
            const sal_Unicode c = rString[pos];
            if (!rtl::isAsciiDigit(c) && c != '.' && c != ',' && c != ' '
                && c != '+' && c != '-' && c != '/' && c != ':' && c != '%')
            {
                plain = false;
                break;
            }
        }
        if (plain)
            res = IsNumberFormatMain(rString, pFormat);
        else
        {
            OUString aString = mrCurrentLanguageData.GetCharClass()->uppercase(rString);
            TransformInput(rNatNum, mrCurrentLanguageData, aString);
            res = IsNumberFormatMain(aString, pFormat);
        }'''

month = '''
                        if (c == 'M' && nNum >= 1)
                        {
                            if (nMonthsInYear < 0)
                            {
                                const auto* names = scanNames251(mrCurrentLanguageData.GetLocaleData());
                                nMonthsInYear = names ? static_cast<sal_Int16>(names->Months.getLength())
                                    : mrCurrentLanguageData.GetCalendar()->getNumberOfMonthsInYear();
                            }
                            nMaxVal = nMonthsInYear;
                        }
'''


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def autocorrect(s):
    start = s.index('bool SvxAutoCorrect::FnChgOrdinalNumber(')
    end = s.index('bool SvxAutoCorrect::FnChgToEnEmDash(', start)
    part = once(s[start:end], '        CharClass& rCC = GetCharClass(eLang);\n', '')
    part = once(part, '        // Get the last number in the string to check', ordinal)
    adapt = runpy.run_path(str(Path(__file__).with_name("autocorrect251.py")))["adapt"]
    return adapt(s[:start] + part + s[end:])


def scanner(s):
    s = once(s, '    const sal_Int32 nMonthsInYear = mrCurrentLanguageData.GetCalendar()->getNumberOfMonthsInYear();',
             '    sal_Int32 nMonthsInYear = -1;')
    s = once(s, '                            nMaxVal = nMonthsInYear;',
             '                            nMaxVal = 0; // resolved after length and sign checks')
    s = once(s, '                        bOk = (1 <= nNum && nNum <= nMaxVal);',
             month+'                        bOk = (1 <= nNum && nNum <= nMaxVal);')
    return once(s, '''        // NoMoreUpperNeeded, all comparisons on UpperCase
        OUString aString = mrCurrentLanguageData.GetCharClass()->uppercase( rString );
        // convert native number to ASCII if necessary
        TransformInput(rNatNum, mrCurrentLanguageData, aString);
        res = IsNumberFormatMain( aString, pFormat );''', numeric)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    Path('svxacorr.cxx').write_text(autocorrect((root/'editeng/source/misc/svxacorr.cxx').read_text()))
    Path('zforfind.cxx').write_text(scanner(Path('month251.cxx').read_text()))
