# SPDX-License-Identifier: MPL-2.0
"""Share configuration metadata within one batch, and defer linguistic options."""
from pathlib import Path
import re
from textwrap import indent


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review configuration access', old))
    return text.replace(old, new)


def permissions(text):
    start = text.index('Sequence< sal_Bool > ConfigItem::GetReadOnlyStates(')
    end = text.index('\n}', start)
    body = text[start:end]
    loop = '    for (i=0; i<nCount; ++i)'
    body = change(body, loop, '''    // Configmgr returns the parent Access itself as property information.
    // Keep it only for adjacent siblings. Each property still observes the
    // current attributes and has its own exception boundary.
    Reference< XPropertySetInfo > xInfo;
    OUString previous;
'''+loop)
    begin = body.index('            Reference< XInterface >')
    finish = body.index('            Property aProp')
    block = change(body[begin:finish], '            Reference< XPropertySetInfo > xInfo;\n', '')
    body = body[:begin]+'''            if (!xInfo.is() || previous != sPath)
            {
                xInfo.clear();
'''+indent(block.rstrip(), '    ')+'''
                previous = sPath;
            }

'''+body[finish:]
    body = change(body, '                OSL_FAIL("ConfigItem::IsReadonly() split failed");',
                  '                xInfo.clear();\n                OSL_FAIL("ConfigItem::IsReadonly() split failed");')
    body = change(body, '''        catch (const Exception&)
        {
        }''','''        catch (const Exception&)
        {
            xInfo.clear();
        }''')
    return text[:start]+body+text[end:]


def options(text):
    table = text.split('NamesToHdl constexpr aNamesToHdl[] =', 1)[1].split('};', 1)[0]
    names = re.findall(r'^\{[^"\n]*u"([^"]*)"_ustr,', table, flags=re.M)
    if len(names) != 32 or names[-2:] != ['', ''] or len(set(names[:-2])) != 30 or '' in names[:-2]:
        raise ValueError('Review linguistic property order, locale alias and sentinel')
    # Raw GetNodeNames/GetProperties/ReplaceSetProperties clients use only the
    # tree. Install the option snapshot and listener on the first actual read
    # or edit. All four entry points already hold the same mutex as construction.
    text = change(text, '    SvtLinguOptions     aOpt;', '''    SvtLinguOptions     aOpt;
    bool optionsReady251 = false;
    void ensureOptions251();''')
    text = change(text, '''    const uno::Sequence< OUString > aPropertyNames = GetPropertyNames();
    LoadOptions( aPropertyNames );''', '''}

void SvtLinguConfigItem::ensureOptions251()
{
    if (optionsReady251)
        return;
    const uno::Sequence< OUString > aPropertyNames = GetPropertyNames();
    LoadOptions( aPropertyNames );''')
    text = change(text, '    EnableNotification( aPropertyNames );',
                  '    EnableNotification( aPropertyNames );\n    optionsReady251 = true;')
    for entry in ('GetProperty( sal_Int32', 'SetProperty( sal_Int32', 'IsReadOnly( sal_Int32', 'GetOptions('):
        pos = text.index('SvtLinguConfigItem::'+entry)
        end = text.index('\n}', pos)
        body = text[pos:end]
        guard = '    std::unique_lock aGuard(theSvtLinguConfigItemMutex());'
        call = '' if entry.startswith('SetProperty') else 'const_cast<SvtLinguConfigItem*>(this)->'
        text = text[:pos]+change(body, guard, guard+'\n    '+call+'ensureOptions251();')+text[end:]
    i = text.index('    uno::Sequence< OUString > aNames;', text.index('SvtLinguConfigItem::GetPropertyNames()'))
    j = text.index('    return aNames;', i)
    text = text[:i]+'''    // The default-language alias and sentinel have no config paths.
    constexpr sal_Int32 count = std::size(aNamesToHdl) - 2;
    uno::Sequence< OUString > aNames(count);
    OUString *pNames = aNames.getArray();
    for (sal_Int32 i = 0; i < count; ++i)
        pNames[i] = aNamesToHdl[i].aFullPropName;
'''+text[j:]
    text = change(text, '            GetHdlByName( nPropertyHandle, pProperyNames[i], true );',
                  '''            // Initial reads follow the table. Notifications can be any subset or order.
            if (i < static_cast<sal_Int32>(std::size(aNamesToHdl) - 2)
                && pProperyNames[i] == aNamesToHdl[i].aFullPropName)
                nPropertyHandle = aNamesToHdl[i].nHdl;
            else
                GetHdlByName( nPropertyHandle, pProperyNames[i], true );''')
    return text


def apply(src, out):
    rel = Path('unotools/source/config/lingucfg.cxx')
    target = out/rel
    target.parent.mkdir(exist_ok=True, parents=True)
    with target.open('x') as f:
        f.write(options((src/rel).read_text()))
