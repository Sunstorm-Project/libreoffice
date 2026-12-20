"""Defer final Calc spelling when EnterHandler discards the result."""


def edit(text):
    begin = text.index('    mpEditEngine->CompleteOnlineSpelling();')
    end = text.index('    //  After RemoveAdjust,', begin)
    original = text[begin:end]
    if (text.count('mpEditEngine->CompleteOnlineSpelling();') != 1 or
            original.count('bool bSpellErrors = !bFormulaMode && mpEditEngine->HasOnlineSpellErrors();') != 1 or
            original.count('bSpellErrors = false;') != 1 or
            original.count('pFormatter->IsNumberFormat( aString, nFormat, nVal )') != 1):
        raise ValueError('review Calc spelling policy')
    numeric = original[original.index('        //  #i3820#'):].rstrip()
    if not numeric.endswith('    }'):
        raise ValueError('review Calc numeric test')
    numeric = numeric[:-5].replace('bSpellErrors = false;       // ignore the spelling errors',
                                   'return true;')
    if 'bSpellErrors' in numeric:
        raise ValueError('review numeric spelling exclusion')
    # Retain the original cell format test including any user-defined
    # formats. Never assume that a digit-only string is a number.
    replacement = '''    auto numeric251 = [&]() -> bool {
''' + numeric + '''
        return false;
    };
    const auto control251 = mpEditEngine->GetControlWord();
    bool bSpellErrors = false;
    if (control251 & EEControlBits::ONLINESPELLING)
    {
        const bool digits251 = !bFormulaMode && !aString.isEmpty() && lcl_IsNumber(aString);
        if (!bModified || bForget || bFormulaMode || (digits251 && numeric251()))
        {
            // Stop the pending online timer and clear old misspelling
            // ranges. StartTable applies the current preference next edit.
            mpEditEngine->SetControlWord(control251 & ~EEControlBits::ONLINESPELLING);
        }
        else
        {
            mpEditEngine->CompleteOnlineSpelling();
            bSpellErrors = !bFormulaMode && mpEditEngine->HasOnlineSpellErrors()
                && (digits251 || !numeric251());
        }
    }

'''
    return text[:begin] + replacement + text[end:]
