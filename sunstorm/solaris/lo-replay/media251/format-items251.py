# SPDX-License-Identifier: MPL-2.0
"""Reuse resolved items within a single formatting operation."""
from pathlib import Path
import re


def change(s, old, new, count=1):
    if s.count(old) != count:
        raise ValueError('review EditEngine attribute access '+old)
    return s.replace(old, new)


def selection(s, name, count):
    call = name+'.GetItemState( nWhich )'
    s = change(s, '\n                if ( '+call+' == SfxItemState::DEFAULT )',
               '''
                const SfxPoolItem* current251 = nullptr;
                const auto state251 = '''+name+'''.GetItemState(nWhich, true, &current251);
                if ( state251 == SfxItemState::DEFAULT )''', count)
    s = change(s, 'else if ( '+call+' == SfxItemState::SET )',
               'else if ( state251 == SfxItemState::SET )', count)
    return change(s, name+'.Get( nWhich )', '*current251', count)


def document(s):
    start = s.index('void CreateFont( SvxFont& rFont,')
    end = s.index('    // Operator == compares', start)
    block = s[start:end]
    # Always resolve defaults for the base font. The overlay accepts only SET,
    # including inherited entries. Avoid retaining any pointers across fields.
    pattern = r'    if \( bSearchInParent \|\| \( rSet.GetItemState\( (\w+) \) == SfxItemState::SET \) \)'
    keys = re.findall(pattern, block)
    if len(set(keys)) != 21 or len(keys) != 21:
        raise ValueError('review script and font fields')
    new = change(block, '    vcl::Font aPrevFont( rFont );', '''    const auto resolve251 = [&](sal_uInt16 id) -> const SfxPoolItem* {
        if (bSearchInParent)
            return &rSet.Get(id);
        const SfxPoolItem* item = nullptr;
        return rSet.HasItem(id, &item) ? item : nullptr;
    };
    vcl::Font aPrevFont( rFont );''')
    for key in keys:
        new = change(new, '    if ( bSearchInParent || ( rSet.GetItemState( '+key+' ) == SfxItemState::SET ) )',
                     '    if (const auto* field251 = resolve251('+key+'))')
        access = 'rSet.Get( '+key+' )'
        value = '*field251' if key.startswith('nWhich_') else 'static_cast<decltype('+access+')>(*field251)'
        new = change(new, access, value)
    s = change(s, block, new)
    s = change(s, '        if ( rSource.GetItemState( nSourceWhich, false ) == SfxItemState::SET )',
               '''        const SfxPoolItem* source251 = nullptr;
        if ( rSource.GetItemState(nSourceWhich, false, &source251) == SfxItemState::SET )''')
    s = change(s, 'rSource.Get( nSourceWhich ).Clone', 'source251->Clone', 2)
    return selection(s, 'rCurSet', 2)


def engine(s):
    s = change(s, '''            if ( rSet.GetItemState( nWhich ) == SfxItemState::SET )
            {
                const SfxPoolItem& rItem = rSet.Get( nWhich );''',
               '''            const SfxPoolItem* item251 = nullptr;
            if ( rSet.HasItem(nWhich, &item251) )
            {
                const SfxPoolItem& rItem = *item251;''')
    for suffix in ('', '_CJK', '_CTL'):
        key = 'EE_CHAR_LANGUAGE'+suffix
        s = change(s, 'rSet.GetItemState( '+key+' ) == SfxItemState::SET',
                   'rSet.HasItem('+key+')', 2)
    return selection(s, 'aCurSet', 1)


def content(s):
    s = change(s, '''    const SfxItemSet* pTakeFrom = &maAttribSet;
    if ( mpStyle && ( maAttribSet.GetItemState( nWhich, false ) != SfxItemState::SET  ) )
        pTakeFrom = &mpStyle->GetItemSet();

    return pTakeFrom->Get( nWhich );''', '''    if (!mpStyle)
        return maAttribSet.Get(nWhich);
    const SfxPoolItem* item = nullptr;
    if (maAttribSet.GetItemState(nWhich, false, &item) == SfxItemState::SET)
        return *item;
    return mpStyle->GetItemSet().Get(nWhich);''')
    for owner in ('rStyleAttribs', 'mpStyle->GetItemSet()'):
        s = change(s, owner+'.GetItemState( nWhich ) == SfxItemState::SET',
                   owner+'.HasItem(nWhich)')
    return s


edits = {'editeng/source/editeng/'+name: edit for name, edit in
         [('editdoc', document), ('impedit5', engine), ('ContentNode', content)]}


def apply(src, changed):
    for stem, edit in edits.items():
        rel = Path(stem+'.cxx')
        text = edit((src/rel).read_text())
        target = changed/rel
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(text)
