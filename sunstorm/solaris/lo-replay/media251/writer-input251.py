# SPDX-License-Identifier: MPL-2.0
"""Acquire Writer input and AutoText services at the first real consumer."""

keyboard = 'sw/source/uibase/docvw/edtwin'
glossaries = {
    'sw/source/uibase/utlui/gloslst': '682add6c30281181ddbd41c899b6b40fb261ef9037a55a0050a5dffd86f7a952',
    'sw/source/uibase/misc/glosdoc': '028f0c62eba8743dd3588a4d53a1f6d9ce8c9c3b6a3a269a1a5135b511964c1e',
    'sw/source/uibase/dochdl/gloshdl': '39b2c6afca8e2bc31e163fc5e7cc1ede5e77ec89bfbfe83b2a000c2b6e48030c',
}
controls = {keyboard: '5dbe484cf08e6ee2510d4e397a93d8e10ded3c514418214fa05c1fd5f86f0feb',
            **glossaries}

before = """    // generate new sequence input checker if not already done
    if ( !pCheckIt )
        pCheckIt = new SwCheckIt;

    uno::Reference < i18n::XExtendedInputSequenceChecker > xISC = pCheckIt->xCheck;
    if ( xISC.is() && IsInputSequenceCheckingRequired( m_aInBuffer, *rSh.GetCursor() ) )"""

after = """    uno::Reference < i18n::XExtendedInputSequenceChecker > xISC;
    if ( IsInputSequenceCheckingRequired( m_aInBuffer, *rSh.GetCursor() ) )
    {
        if ( !pCheckIt )
            pCheckIt = new SwCheckIt;
        xISC = pCheckIt->xCheck;
    }
    if ( xISC.is() )"""

lookup = 'const ::utl::TransliterationWrapper& rSCmp = GetAppCmpStrIgnore();'


def transform(stem, text):
    if stem == keyboard:
        if text.count(before) != 1 or text.index(before) < text.index('void SwEditWin::FlushInBuffer()'):
            raise ValueError('review Writer input sequence policy')
        return text.replace(before, after)
    if (stem not in glossaries or text.count(lookup) != 1 or text.count('rSCmp') != 2
            or text.index(lookup) > text.index('rSCmp.isEqual(')):
        raise ValueError(('review Writer AutoText comparison', stem))
    # Preserve short circuiting on length, case-sensitive filesystems and
    # skipped groups. Keep one lookup per operation even for many matches.
    indent = ' ' * (8 if stem.endswith('/gloshdl') else 4)
    getter = """const ::utl::TransliterationWrapper* pCompare251 = nullptr;
auto compare251 = [&]() -> const ::utl::TransliterationWrapper& {
    if (!pCompare251)
        pCompare251 = &GetAppCmpStrIgnore();
    return *pCompare251;
};"""
    return text.replace(lookup, getter.replace('\n', '\n'+indent)).replace(
        'rSCmp.isEqual(', 'compare251().isEqual(')
