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


def live(text):
    """Gate timer activation on the current edit, including mode changes."""
    def replace(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(('review Calc input hook', old))
        text = text.replace(old, new)

    start = text.index('        //  #i3820#')
    stop = text.index('        return false;\n    };', start)
    numeric = text[start:stop]
    replace(numeric+'        return false;', '''        return numericCell251(pActiveViewSh, aCursorPos, aString);''')
    anchor = 'void ScInputHandler::UpdateSpellSettings( bool bFromStartTab )'
    helper = '''static bool lcl_IsNumber(std::u16string_view aString);

static bool numericCell251(ScTabViewShell* pActiveViewSh, const ScAddress& aCursorPos,
                           const OUString& aString)
{
''' + numeric + '''        return false;
}

static void syncCellSpell251(EditEngine& engine, ScTabViewShell* view, const ScAddress& pos,
                             const OUString& text, bool formula)
{
    const auto control = engine.GetControlWord();
    const bool active = bool(control & EEControlBits::ONLINESPELLING);
    const bool wanted = view->IsAutoSpell() && !formula &&
        (engine.GetParagraphCount() > 1 ||
         (!text.isEmpty() && !(lcl_IsNumber(text) && numericCell251(view, pos, text))));
    if (active == wanted)
        return;
    if (wanted)
    {
        engine.SetSpeller(LinguMgr::GetSpellChecker());
        engine.SetControlWord(control | EEControlBits::ONLINESPELLING);
    }
    else
        engine.SetControlWord(control & ~EEControlBits::ONLINESPELLING);
}

'''
    replace(anchor, helper+anchor)
    replace('    bool bOnlineSpell = pActiveViewSh->IsAutoSpell();\n', '')
    replace('''        if( bOnlineSpell )
            nCntrl |= EEControlBits::ONLINESPELLING;
        else
            nCntrl &= ~EEControlBits::ONLINESPELLING;''',
            '''        // StartTable fills the editor below before deciding on spelling.
        if (bFromStartTab)
            nCntrl &= ~EEControlBits::ONLINESPELLING;''')
    a = text.index('    //  Language is set separately, so the speller')
    b = text.index('    bool bHyphen =', a)
    replace(text[a:b], '''    if (!bFromStartTab && eMode != SC_INPUT_NONE)
        syncCellSpell251(*mpEditEngine, pActiveViewSh, aCursorPos,
                         mpEditEngine->GetText(0), bFormulaMode);

''')
    replace('            UpdateAdjust( cTyped );', '''            if (!cTyped)
                syncCellSpell251(*mpEditEngine, pActiveViewSh, aCursorPos,
                                 aStr, StartsLikeFormula(aStr));
            UpdateAdjust( cTyped );''')
    replace('        bIsFormula = StartsLikeFormula(aText);', '''        bIsFormula = StartsLikeFormula(aText);
        if (eMode != SC_INPUT_NONE)
            syncCellSpell251(*mpEditEngine, pActiveViewSh, aCursorPos, aText, bIsFormula);''')
    # AutoCorrect and validation can change a string before commit.
    replace('    const auto control251 = mpEditEngine->GetControlWord();', '''    if (bModified && !bForget && !bFormulaMode &&
        !(mpEditEngine->GetControlWord() & EEControlBits::ONLINESPELLING))
        syncCellSpell251(*mpEditEngine, pActiveViewSh, aCursorPos, aString, false);
    const auto control251 = mpEditEngine->GetControlWord();''')
    return text
