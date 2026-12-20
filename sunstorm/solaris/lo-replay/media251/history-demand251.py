"""Generate the Solaris configuration and recent-items overlays from upstream."""
from pathlib import Path
import sys


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('unexpected source around ' + old[:65])
    return text.replace(old, new)


def configuration(text):
    text = replace(text, 'std::vector< css::uno::Any > lParams;',
                   '''const bool allLocales = bool(eMode & EConfigurationModes::AllLocales);
    css::uno::Sequence<css::uno::Any> lParams(allLocales ? 2 : 1);
    auto* params = lParams.getArray();''')
    text = replace(text, 'if (eMode & EConfigurationModes::AllLocales)', 'if (allLocales)')
    text = replace(text, '    lParams.emplace_back(aParam);\n\n',
                   '    params[0] <<= aParam;\n\n')
    text = replace(text, '        lParams.emplace_back(aParam);', '        params[1] <<= aParam;')
    return replace(text, 'comphelper::containerToSequence(lParams)', 'lParams', 2)


def history(text):
    text = replace(text, '''u"org.openoffice.Office.Common/History"_ustr,
                ::comphelper::EConfigurationModes::Standard''',
                   '''u"org.openoffice.Office.Common/History"_ustr,
                ::comphelper::EConfigurationModes::ReadOnly''')
    # Obtain both nodes once per operation. Recount after a flush because
    # synchronous listeners may have updated the order list.
    declaration = '''static void TruncateList(
        const uno::Reference<container::XNameAccess>& xCfg,
        const uno::Reference<container::XNameAccess>& xList,
        sal_uInt32 nSize)'''
    updated = '''static sal_Int32 TruncateList(
        const uno::Reference<container::XNameAccess>& xCfg,
        const uno::Reference<container::XNameContainer>& xOrderList,
        const uno::Reference<container::XNameContainer>& xItemList,
        sal_uInt32 nSize)'''
    text = replace(text, declaration, updated)
    text = replace(text, declaration.replace('        ', '    '),
                   updated.replace('        ', '    '))
    text = replace(text, '''    uno::Reference<container::XNameContainer> xItemList;
    uno::Reference<container::XNameContainer> xOrderList;
    xList->getByName(s_sOrderList) >>= xOrderList;
    xList->getByName(s_sItemList)  >>= xItemList;

    const sal_uInt32 nLength = xOrderList->getElementNames().getLength();
    if (nSize >= nLength)
        return;

    for (sal_uInt32 i=nLength-1; i>=nSize; --i)
    {''', '''    const sal_Int32 nLength = xOrderList->getElementNames().getLength();
    if (nSize >= static_cast<sal_uInt32>(nLength))
        return nLength;

    for (sal_uInt32 i = nLength; i > nSize;)
    {
        --i;''')
    text = replace(text, '''    ::comphelper::ConfigurationHelper::flush(xCfg);
}

static void PrependItem''', '''    ::comphelper::ConfigurationHelper::flush(xCfg);
    return xOrderList->getElementNames().getLength();
}

static void PrependItem''')
    for reading in (True, False):
        old = '''        TruncateList(xCfg, xListAccess, GetCapacity(xCommonXCU, eHistory));

'''
        if not reading:
            old += '''        sal_Int32 nMaxSize = GetCapacity(xCommonXCU, eHistory);
        if (nMaxSize == 0)
            return;

'''
        interface = 'XNameAccess' if reading else 'XNameContainer'
        old += f'''        uno::Reference<container::{interface}> xItemList;
        uno::Reference<container::{interface}> xOrderList;
        xListAccess->getByName(s_sItemList)  >>= xItemList;
        xListAccess->getByName(s_sOrderList) >>= xOrderList;
'''
        old += ('\n        const ' if reading else '        ')
        old += 'sal_Int32 nLength = xOrderList->getElementNames().getLength();\n'
        if not reading:
            old += '\n'
        block = '''        const sal_uInt32 capacity = GetCapacity(xCommonXCU, eHistory);
        uno::Reference<container::XNameContainer> xItemList;
        uno::Reference<container::XNameContainer> xOrderList;
        xListAccess->getByName(s_sOrderList) >>= xOrderList;
        xListAccess->getByName(s_sItemList)  >>= xItemList;
        sal_Int32 nLength = TruncateList(xCfg, xOrderList, xItemList, capacity);
'''
        if not reading:
            block += '''        const sal_Int32 nMaxSize = static_cast<sal_Int32>(capacity);
        if (nMaxSize == 0)
            return;

'''
        text = replace(text, old, block)
    # A freshly inserted sole item already occupies its correct position.
    at = text.index('            // tdf#38742', text.index('// Append the item to ItemList.'))
    text = text[:at] + '''            if (nLength == 1)
            {
                ::comphelper::ConfigurationHelper::flush(xCfg);
                return;
            }
''' + text[at:]
    # Both append paths already know the post-truncation length. Toggle
    # obtains its own length after reading the current order list.
    for name in ('PrependItem', 'MoveItemToUnpinned'):
        signature = 'static void ' + name + '('
        if text.count(signature) != 2:
            raise ValueError(signature)
        text = replace(text, signature, signature + 'sal_Int32 nLength, ', 2)
        call = name + '(xCfg, xOrderList,'
        text = replace(text, call, name + '(nLength, xCfg, xOrderList,', 3)
    text = replace(text, '            // Shift item to the beginning',
                   '            const sal_Int32 nLength = xOrderList->getElementNames().getLength();\n'
                   '            // Shift item to the beginning')
    cut = text.rindex('static void PrependItem(')
    tail = text[cut:]
    for container in ('xList', 'xOrderList'):
        tail = replace(tail, '    const sal_Int32 nLength = ' + container +
                       '->getElementNames().getLength();\n', '')
    # A moved row becomes the next destination. Retain that reference only
    # for the shift, preserving the original property write sequence.
    tail = replace(tail, '                uno::Reference<beans::XPropertySet> xPrevSet;\n'
                   '                uno::Reference<beans::XPropertySet> xNextSet;',
                   '                uno::Reference<beans::XPropertySet> xNextSet;')
    tail = replace(tail, '                xList->getByName(OUString::number(j + 1)) >>= xPrevSet;\n', '')
    tail = replace(tail, 'xPrevSet->setPropertyValue(s_sHistoryItemRef, uno::Any(sTemp));',
                   'xSet->setPropertyValue(s_sHistoryItemRef, uno::Any(sTemp));\n'
                   '                xSet = xNextSet;')
    tail = replace(tail, '            xList->getByName(OUString::number(0)) >>= xSet;\n', '')
    text = text[:cut] + tail
    text = replace(text, '            for (sal_Int32 j=nLength-1; j>0; --j)',
                   '            xOrderList->getByName(OUString::number(nLength-1)) >>= xPrevSet;\n'
                   '            for (sal_Int32 j=nLength-1; j>0; --j)')
    text = replace(text, '                xOrderList->getByName( OUString::number(j) )   >>= xPrevSet;\n', '')
    return replace(text, '''            }
            xOrderList->getByName( OUString::number(0) ) >>= xSet;
            xSet->setPropertyValue(s_sHistoryItemRef, uno::Any(sURL));''',
                   '''                xPrevSet = xNextSet;
            }
            xPrevSet->setPropertyValue(s_sHistoryItemRef, uno::Any(sURL));''')


if __name__ == '__main__':
    src, out = map(Path, sys.argv[1:])
    for stem, transform in [('comphelper/source/misc/configurationhelper.cxx', configuration),
                            ('unotools/source/config/historyoptions.cxx', history)]:
        (out / Path(stem).name).write_text(transform((src / stem).read_text()))
