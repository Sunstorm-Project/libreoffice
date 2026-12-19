"""Solaris replay: sparse Calc listener pages and deferred Writer index types."""
from pathlib import Path
import re
import sys


def sub(s, old, new, count=1):
    if s.count(old) != count:
        raise ValueError((old, s.count(old), count))
    return s.replace(old, new)


def calc(h, c):
    a = h.index('        ScBroadcastAreaSlot**    getSlots()')
    b = h.index('        TableSlots( const TableSlots&', a)
    h = h[:a] + '''        ScBroadcastAreaSlot* lookup(SCSIZE i) const
        {
            const auto& page = pages[i / PageSize];
            return page ? page[i % PageSize] : nullptr;
        }

        ScBroadcastAreaSlot*& writable(SCSIZE i)
        {
            auto& page = pages[i / PageSize];
            if (!page)
                page.reset(new ScBroadcastAreaSlot*[PageSize]());
            return page[i % PageSize];
        }

        SCSIZE nextPage(SCSIZE i) const
        {
            while (i < mnBcaSlots && !pages[i / PageSize])
                i += PageSize;
            return i;
        }

    private:
        static constexpr SCSIZE PageSize = 128;
        SCSIZE mnBcaSlots;
        using Page = std::unique_ptr<ScBroadcastAreaSlot*[]>;
        std::unique_ptr<Page[]> pages;

''' + h[b:]
    a = c.index('    : mnBcaSlots(nBcaSlots)')
    b = c.index('ScBroadcastAreaSlotMachine::ScBroadcastAreaSlotMachine(', a)
    c = c[:a] + '''    : mnBcaSlots(nBcaSlots)
    , pages(new Page[(nBcaSlots + PageSize - 1) / PageSize])
{
}

ScBroadcastAreaSlotMachine::TableSlots::TableSlots(TableSlots&&) noexcept = default;

ScBroadcastAreaSlotMachine::TableSlots::~TableSlots()
{
    // Keep reverse destruction order, including any partial last page.
    if (pages)
        for (SCSIZE n = (mnBcaSlots + PageSize - 1) / PageSize; n; --n)
            if (auto* page = pages[n - 1].get())
                for (SCSIZE j = PageSize; j; --j)
                    delete page[j - 1];
}

''' + c[b:]
    c = sub(c, 'ScBroadcastAreaSlot** & pp,', '')
    c = sub(c, 'nBreak, \n', 'nBreak,\n')
    c = sub(c, 'ScBroadcastAreaSlot** const & ppSlots, ', '')
    c = sub(c, '        ++pp;\n', '')
    c = sub(c, '        pp = ppSlots + nOff;\n', '')
    a = c.index('    std::unique_ptr<ScBroadcastAreaSlot*[]> slots(')
    c = c[:a] + c[c.index('    while ( nOff <= nEnd )', a):]
    c = sub(c, '    ppSlots = slots.get();\n    pp = ppSlots;\n', '')
    c = sub(c, 'nBreak, pp, nStart, ppSlots, nRowBreak', 'nBreak, nStart, nRowBreak', 11)
    c = sub(c, 'ScBroadcastAreaSlot** ppSlots = (*iTab).second.getSlots();',
            'auto& table = (*iTab).second;', 9)
    c, n = re.subn(r'^ +ScBroadcastAreaSlot\*\* pp = ppSlots \+ nOff;\n', '', c, flags=re.M)
    if n != 9:
        raise ValueError(n)
    for cond in (' !*pp ', '!*pp'):
        c = sub(c, 'if (' + cond + ')\n                    *pp = new ScBroadcastAreaSlot( rDoc, this );',
                '''auto& slot = table.writable(nOff);
                if (!slot)
                    slot = new ScBroadcastAreaSlot( rDoc, this );''')
    # Whole-sheet loops start at zero. Keep the original exclusive stop.
    c, n = re.subn(r'^( +)ScBroadcastAreaSlot\*\* const pStop = ppSlots \+ nEnd;\n +do$',
                   r'\1for (nOff = table.nextPage(0); nOff < nEnd; nOff = table.nextPage(nOff + 1))',
                   c, flags=re.M)
    if n != 3:
        raise ValueError(n)
    c = sub(c, '} while (++pp < pStop);', '}', 3)
    c = sub(c, 'if ( *pp )', 'if (auto* slot = table.lookup(nOff))', 8)
    c = sub(c, 'if (*pp)', 'if (auto* slot = table.lookup(nOff))')
    c = sub(c, '(*pp)->', 'slot->', 12)
    c = sub(c, 'ScBroadcastAreaSlot* p = *pp;', 'ScBroadcastAreaSlot* p = table.lookup(nOff);')
    c = sub(c, '''        ScBroadcastAreaSlot** pp = rTabSlots.getSlots();
        for (SCSIZE i = 0; i < mnBcaSlots; ++i)''',
            '''        for (SCSIZE i = rTabSlots.nextPage(0); i < mnBcaSlots; i = rTabSlots.nextPage(i + 1))''')
    c = sub(c, 'pSlot = pp[i];', 'pSlot = rTabSlots.lookup(i);')
    return h, c


def writer(h, c, t):
    h = sub(h, 'const SwTOXTypes& GetTOXTypes() const { return *mpTOXTypes; }',
            'const SwTOXTypes& GetTOXTypes() const;')
    c = sub(c, '    // create TOXTypes\n    InitTOXTypes();\n\n', '')
    c = sub(c, 'void SwDoc::InitTOXTypes()\n{', '''const SwTOXTypes& SwDoc::GetTOXTypes() const
{
    if (mpTOXTypes->empty())
        const_cast<SwDoc*>(this)->InitTOXTypes();
    return *mpTOXTypes;
}

void SwDoc::InitTOXTypes()
{''')
    # ClearDoc appends another default set upstream. Preserve that sequence.
    c = sub(c, '    mpMarkManager->clearAllMarks();\n    InitTOXTypes();',
            '    mpMarkManager->clearAllMarks();\n    GetTOXTypes();\n    InitTOXTypes();')
    t = sub(t, 'pTOXType : *mpTOXTypes', 'pTOXType : GetTOXTypes()', 2)
    t = sub(t, '    SwTOXType * pNew = new SwTOXType(rTyp);',
            '    GetTOXTypes();\n    SwTOXType * pNew = new SwTOXType(rTyp);')
    return h, c, t


paths = ('sc/source/core/inc/bcaslot.hxx', 'sc/source/core/data/bcaslot.cxx',
         'sw/inc/doc.hxx', 'sw/source/core/doc/docnew.cxx', 'sw/source/core/doc/doctxm.cxx')
if __name__ == '__main__':
    files = [Path(sys.argv[1]) / name for name in paths]
    source = [p.read_text() for p in files]
    for p, data in zip(files, calc(*source[:2]) + writer(*source[2:])):
        p.write_text(data)
