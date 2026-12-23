# SPDX-License-Identifier: MPL-2.0
"""Avoid unused event and saved-view conversions in the merged desktop."""
from pathlib import Path
from textwrap import indent


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('review document lifecycle: '+old[:80])
    return s.replace(old, new)


def section(s, start, end):
    a = s.index(start)
    return s[a:s.index(end, a)]


def jobs(s):
    # Leave both synthetic aliases, the configured event, timestamps and
    # listener updates alone. Identification must run outside m_aMutex.
    lookup = section(s, '    // retrieve event context from event source', '    /* SAFE */')
    if lookup.count('ModuleManager::create') != 1 or lookup.count('catch(') != 1:
        raise ValueError('review module identification')
    s = once(s, lookup, '')
    s = once(s, '    OUString aModuleIdentifier;\n', '')
    anchor = '    // step over all enabled jobs and execute it\n    for (auto const& lJob : lJobs)'
    return once(s, anchor, '''    if (lJobs.empty())
        return;

    OUString aModuleIdentifier;
'''+lookup+anchor)


def global_events(s):
    # hasElements tests the actual binding hash, unlike hasByName, which
    # also accepts all supported names with no assignment.
    s = once(s, 'if ( events->hasByName( aEvent.EventName ) )',
             'if ( events->hasElements() && events->hasByName( aEvent.EventName ) )')
    old = section(s, '    document::EventObject aLegacyEvent(', '    m_aDocumentListeners.notifyEach(')
    # The legacy callbacks can mutate the modern list. Test it afterwards.
    s = once(s, old, '''    if (m_aLegacyListeners.getLength(g))
    {
'''+indent(old, '    ')+'''    }
    if (!m_aDocumentListeners.getLength(g))
        return;
''')
    return s


def event_names(s):
    # Constant names do not depend on the lifetime of the user's bindings.
    s = once(s, '    SupportedEventsVector m_supportedEvents;\n', '')
    s = once(s, '''    // the supported event names
    for (const GlobalEventId id : o3tl::enumrange<GlobalEventId>())
        m_supportedEvents[id] = pEventAsciiNames[id];

''', '')
    s = once(s, '    OUString const & GetEventName( GlobalEventId nID ) const;\n', '')
    s = once(s, '''OUString const & GlobalEventConfig_Impl::GetEventName( GlobalEventId nIndex ) const
{
    return m_supportedEvents[nIndex];
}

''', '')
    if s.count('SupportedEventsVector::iterator pos') != 2 or s.count('m_supportedEvents') != 7:
        raise ValueError('review global event table')
    s = s.replace('SupportedEventsVector::iterator pos', 'auto pos')
    s = s.replace('m_supportedEvents', 'pEventAsciiNames')
    # enumarray exposes data() only for mutable arrays in this source.
    s = once(s, 'pEventAsciiNames.data()', '&*pEventAsciiNames.begin()')
    s = once(s, '''    static rtl::Reference<GlobalEventConfig> createImpl(new GlobalEventConfig);
    return GlobalEventConfig::m_pImpl->GetEventName( nIndex );''',
             '    return pEventAsciiNames[nIndex];')
    return once(s, '    // Expand all keys\n', '''    if (!lEventNames.hasElements())
        return;

    // Expand all keys
''')


def document_events(s):
    if s.count('maEventData') != 5:
        raise ValueError('review event storage access')
    s = once(s, '    maEventData.resize( maEventNames.getLength() );\n\n', '')
    s = once(s, '''        maEventData[nIndex] = aNormalizedDescriptor.getPropertyValues();
    }
    else
''', '''        if (maEventData.empty())
            maEventData.resize(maEventNames.getLength());
        maEventData[nIndex] = aNormalizedDescriptor.getPropertyValues();
    }
    else if (!maEventData.empty())
''')
    s = once(s, '''    if (nIndex != -1)
        return uno::Any(maEventData[nIndex]);''', '''    if (nIndex != -1)
    {
        if (maEventData.empty())
            return uno::Any(uno::Sequence<beans::PropertyValue>());
        return uno::Any(maEventData[nIndex]);
    }''')
    return once(s, '''    // get the event name, find the corresponding data, execute the data

    auto nIndex = comphelper::findValue(maEventNames, aEvent.EventName);
    if ( nIndex == -1 )''', '''    if (maEventData.empty())
        return;
    auto nIndex = comphelper::findValue(maEventNames, aEvent.EventName);
    if (nIndex == -1 || !maEventData[nIndex].hasElements())''')


def loader(s):
    # The only users of this pair are createViewController and the view
    # shell. Use the same handle and state as NamedValueCollection::operator>>=.
    s = once(s, '    static ::comphelper::NamedValueCollection\n                        impl_extractViewCreationArgs(',
             '    static Sequence<PropertyValue>\n                        impl_extractViewCreationArgs(')
    old = section(s, '::comphelper::NamedValueCollection SfxFrameLoader_Impl::impl_extractViewCreationArgs(',
                  'SfxInterfaceId SfxFrameLoader_Impl::impl_determineEffectiveViewId_nothrow(')
    if 'sKnownViewArgs[] = { u"JumpMark", u"PickListEntry" };' not in old:
        raise ValueError('review view argument names')
    s = once(s, old, '''Sequence<PropertyValue> SfxFrameLoader_Impl::impl_extractViewCreationArgs(
    ::comphelper::NamedValueCollection& io_rDescriptor)
{
    static constexpr OUString pick = u"PickListEntry"_ustr;
    static constexpr OUString jump = u"JumpMark"_ustr;
    const bool hasPick = io_rDescriptor.has(pick);
    const bool hasJump = io_rDescriptor.has(jump);
    if (!hasPick && !hasJump)
        return {};

    Sequence<PropertyValue> result(hasPick + hasJump);
    auto out = result.getArray();
    const auto take = [&](const OUString& key) {
        *out++ = PropertyValue(key, 0, io_rDescriptor.get(key), beans::PropertyState_DIRECT_VALUE);
        io_rDescriptor.remove(key);
    };
    if (hasPick)
        take(pick);
    if (hasJump)
        take(jump);
    return result;
}


''')
    arg = 'const ::comphelper::NamedValueCollection& i_rViewFactoryArgs'
    if s.count(arg) != 2:
        raise ValueError('review view construction')
    s = s.replace(arg, 'const Sequence<PropertyValue>& i_rViewFactoryArgs')
    s = once(s, 'i_rViewFactoryArgs.getPropertyValues(),', 'i_rViewFactoryArgs,')
    return once(s, '::comphelper::NamedValueCollection aViewCreationArgs( impl_extractViewCreationArgs( aDescriptor ) );',
                'auto aViewCreationArgs = impl_extractViewCreationArgs(aDescriptor);')


def controller(s):
    anchor = 'void SfxBaseController::ConnectSfxFrame_Impl( const ConnectSfxFrame i_eConnect )'
    s = once(s, anchor, '''// A NamedValueCollection keeps the last occurrence of a key. The
// sequence overload reads the first, so isolate the final row on duplicates.
template<typename T>
static T viewValue251(const Sequence<PropertyValue>& rows, std::u16string_view key, const T& def)
{
    const PropertyValue* last = nullptr;
    bool duplicate = false;
    for (const auto& row : rows)
        if (row.Name == key)
        {
            duplicate = last != nullptr;
            last = &row;
        }
    if (!last)
        return def;
    using Values = ::comphelper::NamedValueCollection;
    if (duplicate)
        return Values::getOrDefault(Sequence<PropertyValue>{ *last }, key, def);
    return Values::getOrDefault(rows, key, def);
}

'''+anchor)
    s = once(s, '::comphelper::NamedValueCollection aViewArgs(getCreationArguments());',
             'const auto aViewArgs = getCreationArguments();')
    s = once(s, 'aViewArgs.getOrDefault(u"PickListEntry"_ustr, true)',
             'viewValue251(aViewArgs, u"PickListEntry", true)')
    s = once(s, 'aViewArgs.getOrDefault( u"JumpMark"_ustr, OUString() )',
             'viewValue251(aViewArgs, u"JumpMark", OUString())')
    return once(s, '''                        const ::comphelper::NamedValueCollection aViewData( xViewData->getByIndex(i) );
                        OUString sViewId( aViewData.getOrDefault( u"ViewId"_ustr, OUString() ) );''',
                '''                        const auto record = xViewData->getByIndex(i);
                        Sequence<PropertyValue> props;
                        // Other supported Any forms include NamedValue records.
                        const OUString sViewId = (record >>= props)
                            ? viewValue251(props, u"ViewId", OUString())
                            : ::comphelper::NamedValueCollection(record).getOrDefault(u"ViewId"_ustr, OUString());''')


edits = {'framework/source/jobs/jobexecutor': jobs,
         'unotools/source/config/eventcfg': event_names,
         'sfx2/source/notify/globalevents': global_events,
         'sfx2/source/notify/eventsupplier': document_events,
         'sfx2/source/view/frmload': loader,
         'sfx2/source/view/sfxbasecontroller': controller}


def apply(src, out):
    for stem, edit in edits.items():
        unit = Path(stem+'.cxx')
        result = edit((src/unit).read_text())
        dest = out/unit
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('x') as f:
            f.write(result)
