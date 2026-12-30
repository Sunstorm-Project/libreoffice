# SPDX-License-Identifier: MPL-2.0
"""Separate locale discovery, system settings and currency formatting."""
from hashlib import sha256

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


def data(text):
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
