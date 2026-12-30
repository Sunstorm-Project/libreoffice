# SPDX-License-Identifier: MPL-2.0
"""Separate locale discovery, system settings and currency formatting."""
from hashlib import sha256
from textwrap import indent

system = 'unotools/source/misc/syslocale.cxx'
wrapper = 'unotools/source/i18n/localedatawrapper.cxx'
numbers = 'svl/source/numbers/zforlist.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review locale initialization', old))
    return text.replace(old, new)


def settings(text):
    # A provider may acquire another SvtSysLocale during construction.
    # Keep the process lifetime mutex out of service calls.
    text = once(text, '        std::optional<LocaleDataWrapper>       moLocaleData;',
                '''        std::mutex                            maDataMutex;
        std::optional<LocaleDataWrapper>       moLocaleData;''')
    text = once(text, '''    std::unique_lock aGuard( GetMutex() );

    const LanguageTag& rLanguageTag''', '''    std::unique_lock aGuard(maDataMutex);

    const LanguageTag& rLanguageTag''')
    # Match the lifetime of the optional CharClass. Once materialized,
    # keep the original in-place refresh for existing references.
    text = once(text, '''    moLocaleData.emplace(
        aSysLocaleOptions.GetRealLanguageTag(),
        getDateAcceptancePatternsConfig() );

''', '')
    text = once(text, '    CharClass&                  GetCharClass();',
                '''    const LocaleDataWrapper& GetLocaleData();
    CharClass&                  GetCharClass();''')
    text = once(text, 'CharClass& SvtSysLocale_Impl::GetCharClass()', '''const LocaleDataWrapper& SvtSysLocale_Impl::GetLocaleData()
{
    std::unique_lock aGuard(maDataMutex);
    if (!moLocaleData)
        moLocaleData.emplace(aSysLocaleOptions.GetRealLanguageTag(),
                             getDateAcceptancePatternsConfig());
    return *moLocaleData;
}

CharClass& SvtSysLocale_Impl::GetCharClass()''')
    text = once(text, '    if ( !moCharClass )', '''    std::unique_lock aGuard(maDataMutex);
    if ( !moCharClass )''')
    text = once(text, '    return *(pImpl->moLocaleData);', '    return pImpl->GetLocaleData();')
    text = once(text, '    if ( nHint & ConfigurationHints::Locale )',
                '    if ( moCharClass && (nHint & ConfigurationHints::Locale) )')
    return once(text, '    moLocaleData.emplace(rLanguageTag, getDateAcceptancePatternsConfig());',
                '''    if (moLocaleData)
        moLocaleData.emplace(rLanguageTag, getDateAcceptancePatternsConfig());''')


def format_pass(text):
    # Keep the immutable wrapper layout and its lock-free getters. Move the
    # two private scans into loadData so they share one operation-local UNO
    # mapper and its format table. Separate scopes release each result and
    # preserve early returns from either scan.
    factory = '    css::uno::Reference< css::i18n::XNumberFormatCode > xNFC = i18n::NumberFormatMapper::create( m_xContext );\n'
    if text.count(factory) != 2:
        raise ValueError('review locale mapper construction')
    for method, usage in [('loadCurrencyFormats','CURRENCY'), ('loadDateOrders','DATE')]:
        start = text.index('void LocaleDataWrapper::'+method+'()\n{\n')
        end = text.index('\n}',start)+2
        body = text[text.index('{\n',start)+2:end-2]
        if (not body.startswith(factory) or body.count('xNFC')!=2
                or 'xNFC->getAllFormatCode( KNumberFormatUsage::'+usage+',' not in body):
            raise ValueError(('review locale format scan',method))
        text = text[:start]+text[end:]
        scan = '    [this, &xNFC]() {\n'+indent(body[len(factory):],'    ')+'\n    }();'
        if usage=='CURRENCY':
            scan = factory+scan
        else:
            scan += '\n    xNFC.clear();'
        text = once(text, '    '+method+'();', scan)
    # The date parser calls a file-local helper defined below loadData.
    decl = 'static DateOrder getDateOrderFromLongDateOrder( LongDateOrder eLong )'
    if text.count(decl)!=1:
        raise ValueError('review locale date conversion helper')
    entry = 'void LocaleDataWrapper::loadData()'
    return once(text, entry, decl+';\n\n'+entry)


def data(text):
    text = format_pass(text)
    # Locale enumeration needs the service, never a fully populated wrapper.
    # Keep service construction outside the catch, just like the constructor.
    start = text.index('const css::uno::Sequence< css::lang::Locale > & LocaleDataWrapper::getAllInstalledLocaleNames()')
    end = text.index('// static\nconst std::vector< LanguageType >& LocaleDataWrapper::getInstalledLanguageTypes()', start)
    text = text[:start] + '''namespace
{
const Sequence<lang::Locale>& installedLocales251(const Reference<XLocaleData5>* existing)
{
    static std::mutex mutex;
    static const Sequence<lang::Locale> empty;
    std::unique_lock guard(mutex);
    if (gInstalledLocales.hasElements())
        return gInstalledLocales;
    guard.unlock();

    auto provider = existing ? *existing : LocaleData2::create(comphelper::getProcessComponentContext());
    Sequence<lang::Locale> names;
    try
    {
        names = provider->getAllInstalledLocaleNames();
    }
    catch (const Exception&)
    {
        TOOLS_WARN_EXCEPTION( "unotools.i18n", "getAllInstalledLocaleNames" );
    }

    guard.lock();
    if (!gInstalledLocales.hasElements() && names.hasElements())
        gInstalledLocales = std::move(names);
    return gInstalledLocales.hasElements() ? gInstalledLocales : empty;
}
}

const css::uno::Sequence< css::lang::Locale > & LocaleDataWrapper::getAllInstalledLocaleNames() const
{
    return installedLocales251(&xLD);
}

// static
const css::uno::Sequence< css::lang::Locale >& LocaleDataWrapper::getInstalledLocaleNames()
{
    return installedLocales251(nullptr);
}

''' + text[end:]
    # loadData and both constructors used to request the same patterns.
    # Explicit overrides are authoritative (tdf#150288). Preserve the second
    # opportunity to obtain defaults when the first service request throws.
    start = text.index('    try\n    {\n        aDateAcceptancePatterns = xLD->getDateAcceptancePatterns( rMyLocale );')
    end = text.index('    loadDigitGrouping();', start)
    text = text[:start] + text[end:]
    start = text.index('    if (!aDateAcceptancePatterns.hasElements() || rPatterns.empty())')
    end = text.index('    // Earlier versions checked', start)
    return text[:start] + '''    if (rPatterns.empty())
    {
        for (unsigned attempt = 0; attempt < 2; ++attempt)
        {
            try
            {
                aDateAcceptancePatterns = xLD->getDateAcceptancePatterns(maLanguageTag.getLocale());
                return;
            }
            catch (const Exception&)
            {
                TOOLS_WARN_EXCEPTION( "unotools.i18n", "getDateAcceptancePatterns" );
            }
        }
        return;
    }

''' + text[end:]


def membership(text):
    # getInstalledLanguageTypes deliberately filters some valid raw IDs.
    # Use exactly the currency loop's mapping, without currency side effects.
    text = once(text, '    /** THE set of installed locales. */\n    std::set< LanguageType > theInstalledLocales;\n', '')
    text = once(text, '        theInstalledLocales.insert( eLang);\n', '')
    start = text.index('    // The set is initialized as a side effect of the currency table')
    end = text.index('\n}', start)
    return text[:start] + '''    const auto& names = LocaleDataWrapper::getInstalledLocaleNames();
    if (!names.hasElements())
        return false;
    static const auto installed = [&names] {
        std::set<LanguageType> result;
        for (const auto& name : names)
            result.insert(LanguageTag::convertToLanguageType(name, false));
        return result;
    }();
    return installed.find(eLang) != installed.end();''' + text[end:]


units = {
    system: (settings, '49ff4a7011d55456b28479cd7f61ce44842d0f6b60d7d42047162f74b1224e3b'),
    wrapper: (data, 'e43d00a1f273d0c471e41b6e44380cd7af08d843c86a1c8914fe8cabf6448195'),
    numbers: (membership, '7965a5a3671750cd436733a5cbac7bbc9e7d263ebaa6d62672aa0980c164d273'),
}


def apply(src, out, control):
    for path, (transform, expected) in units.items():
        raw = (src/path).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(('review locale source', path))
        target = out/path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(raw.decode() if control else transform(raw.decode()))
