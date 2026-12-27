# SPDX-License-Identifier: MPL-2.0
"""Keep the last status values of unobserved directory entries without per-path schemas."""


def apply(sources,replace):
    h = sources['filtask.hxx']
    b = sources['filtask.cxx']
    marker = '            Creation creation251 = Creation::Stored;'
    h = replace(h,marker,marker+'''
            unsigned savedMask251 = 0;
            css::uno::Sequence<css::uno::Any> saved251;
            void restore251(const PropertySet& defaults);
            void compact251(const PropertySet& defaults);''')
    marker = 'void TaskManager::insertDefaultProperties( const OUString& aUnqPath )'
    b = replace(b,marker,'''// All calls hold the task lock. The mask follows the immutable sorted
// defaults. Keep the original Anys, including values not requested by
// the cursor, for setv comparisons and future partial status updates.
void TaskManager::UnqPathData::compact251(const PropertySet& defaults)
{
    if (!notifier.empty() || xS.is() || xC.is() || xA.is()
        || properties.size() != defaults.size() || defaults.size() > 32)
        return;
    unsigned mask = 0;
    sal_Int32 count = 0;
    for (std::size_t i = 0; i < defaults.size(); ++i)
    {
        const auto& prop = properties[i];
        if (!prop.sharesDefinition251(defaults[i]) || prop.getState() != defaults[i].getState())
            return;
        if (prop.getValue().hasValue() || defaults[i].getValue().hasValue())
        {
            if (creation251 != Creation::Stored && prop.getPropertyName() == CreatableContentsInfo)
                continue;
            mask |= 1u << i;
            ++count;
        }
    }
    if (!mask)
        return;
    uno::Sequence<uno::Any> copy(count);
    auto* out = copy.getArray();
    for (std::size_t i = 0; i < defaults.size(); ++i)
        if (mask & (1u << i))
            *out++ = properties[i].getValue();
    saved251 = std::move(copy);
    savedMask251 = mask;
    properties = PropertySet();
}

void TaskManager::UnqPathData::restore251(const PropertySet& defaults)
{
    if (!savedMask251)
        return;
    PropertySet restored(defaults);
    const auto* in = saved251.getConstArray();
    for (std::size_t i = 0; i < restored.size(); ++i)
        if (savedMask251 & (1u << i))
            restored[i].setValue(*in++);
    properties = std::move(restored);
    savedMask251 = 0;
    saved251 = uno::Sequence<uno::Any>();
}

'''+marker)
    # Restore before merging persistent data, including the load early exits.
    marker = 'TaskManager::load( const ContentMap::iterator& it, bool create )\n{'
    b = replace(b,marker,marker+'\n    it->second.restore251(m_aDefaultProperties);')
    marker = '''    TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );
    PropertySet& properties = it->second.properties;'''
    b = replace(b,marker,'''    TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );
    it->second.restore251(m_aDefaultProperties);
    PropertySet& properties = it->second.properties;''')
    marker = '    std::vector< Notifier* >& nlist = it->second.notifier;'
    b = replace(b,marker,'    it->second.restore251(m_aDefaultProperties);\n'+marker)
    # Restore before transfer. Destination observers must see a full set.
    marker = '                auto& old = itold->second;'
    b = replace(b,marker,marker+'\n                old.restore251(m_aDefaultProperties);')
    marker = '                itnew->second.properties = std::move(old.properties);'
    b = replace(b,marker,'''                itnew->second.savedMask251 = 0;
                itnew->second.saved251 = uno::Sequence<uno::Any>();
'''+marker)
    marker = '            it->second.properties.clear();'
    b = replace(b,marker,marker+'''
            it->second.savedMask251 = 0;
            it->second.saved251 = uno::Sequence<uno::Any>();''')
    b = replace(b,'''        if (!columns251)
            return true;
        fillRow251(it->second, properties, seq, creatable251_);''','''        if (columns251)
            fillRow251(it->second, properties, seq, creatable251_);
        it->second.compact251(m_aDefaultProperties);
        if (!columns251)
            return true;''')
    # Restore before commit decides whether the set needs a registry load.
    marker = '    if( it->second.properties.empty() )'
    b = replace(b,marker,'    it->second.restore251(m_aDefaultProperties);\n'+marker)
    if 'if( it->second.properties.empty() )' not in b or b.count('m_aDefaultProperties.insert(')!=15:
        raise ValueError('review defaults and direct status refresh')
    marker = '    TaskManager::PropertySet& properties = it->second.properties;'
    sources['filprp.cxx'] = replace(sources['filprp.cxx'],marker,
        '    it->second.restore251(m_pMyShell->m_aDefaultProperties);\n'+marker)
    sources.update({'filtask.hxx':h,'filtask.cxx':b})
