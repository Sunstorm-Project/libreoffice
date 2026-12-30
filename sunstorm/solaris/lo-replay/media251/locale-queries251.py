# SPDX-License-Identifier: MPL-2.0
"""Reduce repeated provider work inside the existing i18npool component."""
from pathlib import Path
import re

classification = 'i18npool/source/characterclassification/characterclassificationImpl'
numbering = 'i18npool/source/defaultnumberingprovider/defaultnumberingprovider'
iterator = 'i18npool/source/breakiterator/breakiteratorImpl'


def once(text, old, new):
    if text.count(old)!=1:
        raise ValueError(old)
    return text.replace(old,new)


def classify(text):
    # The returned reference belongs to cachedItem, not a vector element.
    # Never keep a vector reference across growth or a UNO call.
    text = once(text,'''    for (size_t l = 0; l < lookupTable.size(); l++) {
        cachedItem = lookupTable[l];
        if (serviceName == cachedItem->aName) {
            lookupTable.emplace_back( rLocale, serviceName, cachedItem->xCI );''',
'''    for (const auto& entry : lookupTable) {
        if (serviceName == entry.aName) {
            auto service = entry.xCI;
            lookupTable.emplace_back( rLocale, serviceName, std::move(service) );''')
    text = once(text,'''            cachedItem = i;
            if (cachedItem->equals(rLocale))
                return cachedItem->xCI;''',
'''            if (i.equals(rLocale)) {
                cachedItem = i;
                return cachedItem->xCI;
            }''')
    return text


def breaks(text):
    # A failed service discovery must not identify the last working
    # iterator with the new locale on the next request.
    text = once(text,'''        aLocale = rLocale;

        for (const lookupTableItem& listItem''','''        for (const lookupTableItem& listItem''')
    text = once(text,'''                xBI = listItem.xBI;
                return xBI;''','''                xBI = listItem.xBI;
                aLocale = rLocale;
                return xBI;''')
    return once(text,'            lookupTable.emplace_back( aLocale, xBI );',
        '''            aLocale = rLocale;
            lookupTable.emplace_back( aLocale, xBI );''')


def numbers(text):
    # Use the original UTF-8 literals (including concatenated macros).
    # All string positions are fixed at compile time with no dynamic
    # constructor and no per-entry SPARC pointer relocations.
    start = text.index('struct Supported_NumberingType\n{')
    end = text.index('const sal_Int32 nSupported_NumberingTypes',start)
    table = text[text.index('const Supported_NumberingType aSupportedTypes[]',start):end]
    fields,values,rows = [],[],[]
    for line in table.splitlines()[2:-1]:
        if line.lstrip().startswith('//'):
            continue
        match = re.fullmatch(r'\s*\{(style::NumberingType::\w+),\s*(.+),\s*(LANG_[A-Z_|]+)\},',line)
        if not match:
            raise ValueError(line)
        kind,literal,flags = match.groups()
        offset = '0'
        if literal!='nullptr':
            key = 's'+str(len(fields))
            fields.append(f'    char {key}[sizeof({literal})];')
            values.append('    '+literal+',')
            offset = f'offsetof(NumberingSymbols251, {key})'
        rows.append(f'    {{ {offset}, {kind}, {flags} }},')
    if len(rows)!=75 or not fields:
        raise ValueError(('numbering vocabulary',len(rows)))
    code = ['struct NumberingSymbols251 {','    char empty;',*fields,'};',
            'static_assert(sizeof(NumberingSymbols251) <= 65535);',
            'constexpr NumberingSymbols251 symbols251 = { 0,',*values,'};',
            'struct Supported_NumberingType {','    sal_uInt16 offset;',
            '    sal_Int16 nType;', '    sal_Int16 langOption;', '};',
            'constexpr Supported_NumberingType aSupportedTypes[] = {',*rows,'};','']
    text = text[:start]+'\n'.join(code)+text[end:]
    return once(text,'''    if (aSupportedTypes[index].cSymbol)
        return OUString(aSupportedTypes[index].cSymbol, strlen(aSupportedTypes[index].cSymbol), RTL_TEXTENCODING_UTF8);''',
'''    if (auto offset = aSupportedTypes[index].offset)
    {
        const char* symbol = reinterpret_cast<const char*>(&symbols251) + offset;
        return OUString(symbol, strlen(symbol), RTL_TEXTENCODING_UTF8);
    }''')


units = {classification:classify,iterator:breaks,numbering:numbers}


def getters(text):
    # The lookup key borrows program literals. Reject a future call site
    # passing a dynamically owned spelling before generating this code.
    uses = re.findall(r'\bgetFunctionSymbol\( rLocale, "(\w+)"',text)
    formats = re.findall(r'\.getFunc\( \*this, rLocale, "(\w+)"',text)
    keys = set(uses+formats)
    if (len(keys)!=19 or len(uses)!=20 or min(map(len,keys))<7 or
            len({(len(k)*21 + ord(k[6]) + ord(k[-1])) & 31 for k in keys})!=19 or
            text.count('getFunctionSymbolByName( name, "getLocaleItem", oCachedItem )')!=1 or
            text.count('getFunctionSymbol( rL, pName)')!=1 or text.count('.getFunc(')!=2 or
            formats!=['getAllFormats0','getAllFormats1'] or
            text.count('getFunctionSymbol(')!=25 or
            text.count('getFunctionSymbolByName(')!=6):
        raise ValueError(('review locale symbol calls',uses,formats))
    text = once(text, '        delete item.module;', '''        // Generated OUStrings borrow static buffers in the data library.
        // Other static destructors (e.g. LocaleDataWrapper) still read their
        // reference counts after this table is gone. Leave the mapped data
        // to process teardown, but free the wrapper. Only published modules
        // reach this table. Failed and redundant loads still use RAII.
        item.module->release();
        delete item.module;''')
    marker = '    ::std::vector< LocaleDataLookupTableItem >  maLookupTable;'
    text = once(text,marker,marker+'\n'+Path(__file__).with_name('locale-symbols251.inc').read_text())
    text = once(text,'''                        OString sSymbolName = OString::Concat(pFunction) + "_" +
                                rOutCachedItem->localeName;
                        return rOutCachedItem->module->getFunctionSymbol(
                                sSymbolName.getStr());''',
        '''                        return resolve251(*rOutCachedItem, pFunction, aGuard);''')
    text = once(text,'''                auto pTmpModule = module.get();
                maLookupTable.emplace_back(i.library(), module.release(), i.name());''',
        '''                // A concurrent request may have loaded this provider
                // while the mutex was released for loadRelative.
                for (const auto& entry : maLookupTable)
                    if (entry.dllName == i.library() && part251(entry.localeName) == part)
                    {
                        rOutCachedItem.emplace(entry);
                        rOutCachedItem->localeName = i.name();
                        return resolve251(*rOutCachedItem, pFunction, aGuard);
                    }
                maLookupTable.emplace_back(i.library(), module.get(), i.name());
                module.release();''')
    text = once(text,'''                OString sSymbolName = OString::Concat(pFunction) + "_" + rOutCachedItem->localeName;
                return pTmpModule->getFunctionSymbol(sSymbolName.getStr());''',
        '''                return resolve251(*rOutCachedItem, pFunction, aGuard);''')
    return once(text,'''    if (moCachedItem && moCachedItem->equals(rLocale))
    {
        OString sSymbolName = OString::Concat(pFunction) + "_" +
                moCachedItem->localeName;
        return moCachedItem->module->getFunctionSymbol(sSymbolName.getStr());
    }''',
        '''    if (moCachedItem && moCachedItem->equals(rLocale))
        return rLookupTable.cached251(*moCachedItem, pFunction);''')
