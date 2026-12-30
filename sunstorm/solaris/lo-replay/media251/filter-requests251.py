# SPDX-License-Identifier: MPL-2.0
"""Keep document filter matching and save prompts local to each operation."""


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(('review filter request',old[:80]))
    return s.replace(old,new)


def matcher(s):
    begin = s.index('SfxFilterMatcher::GetFilter4FilterName(')
    end = s.index('\n}',begin)
    body = s[begin:end]
    start = body.index('    SfxFilterList_Impl* pList = m_rImpl.pList;')
    loop = body[body.index('    for (',start):]
    if ('pList = pFilterArr;' not in body[start:] or
            body.count('pFilter->GetFilterName().equalsIgnoreAsciiCase(aName)') != 2 or
            not loop.endswith('    return nullptr;')):
        raise ValueError('review matcher cache and flag ordering')
    cached = '''    const auto find251 = [&](const SfxFilterList_Impl& list)
        -> std::shared_ptr<const SfxFilter> {
''' + '\n'.join('    '+line if line else '' for line in loop.replace('*pList','list').splitlines()) + '''
    };

    // During incremental loading the global list is already authoritative
    // for a matching name and flags. Create neither container on a hit.
    if (bFirstRead && pFilterArr)
        if (auto hit = find251(*pFilterArr))
            return hit;

'''
    body = body[:start]+'''    auto* list = m_rImpl.pList ? m_rImpl.pList : pFilterArr;
    if (!list)
        throw uno::RuntimeException(u"Filter registry unavailable"_ustr);
    return find251(*list);'''
    body = once(body,'    if ( bFirstRead )',cached+'    if ( bFirstRead )')
    # A service implementation can populate the list during createInstance.
    first = body.index('            else\n            {',body.index('CreateFilterArr();'))
    stop = body.index('            SfxFilterContainer::ReadSingleFilter_Impl',first)
    body = body[:first]+'''            else if (auto hit = find251(*pFilterArr))
                return hit;

'''+body[stop:]
    return s[:begin]+body+s[end:]


def save(s):
    # Keep XNameAccess operation-local. In particular never share a mutable
    # BaseContainer or its uncommitted changes between save operations.
    ref = 'uno::Reference< container::XNameAccess >'
    signature = 'GetRecommendedExtension( const OUString& aTypeName )'
    if s.count(signature)!=2 or s.count('GetRecommendedExtension(')!=5:
        raise ValueError('review extension lookup callers')
    s = s.replace(signature, 'GetRecommendedExtension( const OUString& aTypeName, const '+ref+'& xTypeDetection )')
    start = s.index('    '+ref+' xTypeDetection(',s.index('OUString ModelData_Impl::GetRecommendedExtension('))
    stop = s.index('    if ( xTypeDetection.is() )',start)
    factory = s[start:stop]
    if factory.count('createInstance(u"com.sun.star.document.TypeDetection"_ustr)') != 1:
        raise ValueError('review type provider')
    s = s[:start]+s[stop:]
    s = once(s,'GetRecommendedExtension( aTypeName );','GetRecommendedExtension( aTypeName, xTypeDetection );')
    for line in ['        const OUString aExtension = GetRecommendedExtension(aType);',
                 '        const OUString aDefExtension = GetRecommendedExtension( aDefType );']:
        s = once(s,line+'\n','')
    marker = '        if ( aPreusedFilterName != aFilterName && aUIName != aDefUIName )\n        {'
    return once(s,marker,marker+'''
            // Only a visible format warning needs the extension pair.
            uno::Reference< container::XNameAccess > xTypes;
            if (!aType.isEmpty() || !aDefType.isEmpty())
                xTypes.set(comphelper::getProcessServiceFactory()->createInstance(
                    u"com.sun.star.document.TypeDetection"_ustr), uno::UNO_QUERY);
            const OUString aExtension = GetRecommendedExtension(aType, xTypes);
            const OUString aDefExtension = aType == aDefType
                ? aExtension : GetRecommendedExtension(aDefType, xTypes);''')


units = {'sfx2/source/bastyp/fltfnc.cxx':matcher, 'sfx2/source/doc/guisaveas.cxx':save}


def apply(src, changed, control=False):
    for name,edit in units.items():
        target = changed/name
        target.parent.mkdir(parents=True, exist_ok=True)
        text = (src/name).read_text()
        with target.open('x') as out:
            out.write(text if control else edit(text))


def detector(header, source):
    # Keep the original cancellation window (including a termination veto).
    # The exact same desktop must remove the listener, even after override.
    header = once(header,'#include <com/sun/star/frame/XTerminateListener.hpp>',
                  '''#include <com/sun/star/frame/XTerminateListener.hpp>
#include <com/sun/star/frame/XDesktop2.hpp>
#include <atomic>''')
    header = once(header,'''    rtl::Reference<TerminateDetection> m_xTerminateListener;
    bool m_bCancel;''','''    css::uno::Reference<css::frame::XDesktop2> const m_xDesktop251;
    rtl::Reference<TerminateDetection> const m_xTerminateListener;''')
    header = once(header,'''    void cancel()
    {
        m_bCancel = true;
    }
''','')
    header = once(header,'    TypeDetection* m_pTypeDetection;', '''    // A pending notification can outlive the detector.
    std::atomic<bool> m_bCancelled251{false};''')
    header = once(header,'        m_pTypeDetection->cancel();',
                  '        m_bCancelled251.store(true, std::memory_order_relaxed);')
    header = once(header,'''    TerminateDetection(TypeDetection* pTypeDetection)
        : m_pTypeDetection(pTypeDetection)
    {
    }''','''    bool cancelled251() const
    {
        return m_bCancelled251.load(std::memory_order_relaxed);
    }''')
    source = once(source,'''   , m_xTerminateListener(new TerminateDetection(this))
   , m_bCancel(false)''','''   , m_xDesktop251(css::frame::Desktop::create(m_xContext))
   , m_xTerminateListener(new TerminateDetection)''')
    source = once(source,'    css::frame::Desktop::create(m_xContext)->addTerminateListener(m_xTerminateListener);\n','')
    anchor = '                        FilterCache::E_TYPE                           );'
    source = once(source,anchor,anchor+'\n    m_xDesktop251->addTerminateListener(m_xTerminateListener);')
    source = once(source,'    css::frame::Desktop::create(m_xContext)->removeTerminateListener(m_xTerminateListener);',
                  '    m_xDesktop251->removeTerminateListener(m_xTerminateListener);')
    if source.count('m_bCancel') != 4 or 'm_pTypeDetection' in header:
        raise ValueError('review detector cancellation')
    return header,source.replace('m_bCancel','m_xTerminateListener->cancelled251()')
