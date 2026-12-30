# SPDX-License-Identifier: MPL-2.0
"""Keep file identities and raw streams independent of UCB property services."""

# Never hold the task lock over service construction. As with other UNO
# singletons a concurrent first lookup can race, but publication is once
# per manager. A failed lookup publishes neither a partial schema nor a
# negative result. NoConfig must never contact the store.
prepare = '''void TaskManager::prepareProperties251()
{
    if (propertiesReady251.load(std::memory_order_acquire))
        return;

    uno::Reference<XPropertySetRegistry> registry;
    if (withConfig251)
    {
        auto factory = ucb::Store::create(m_xContext);
        registry = factory->createPropertySetRegistry(OUString());
        if (!registry.is())
            throw uno::RuntimeException(u"UCB file property registry unavailable"_ustr);
    }
    std::unique_lock guard(m_aMutex);
    if (propertiesReady251.load(std::memory_order_relaxed))
        return;
    PropertySet schema;
@DEFAULTS@
    m_aDefaultProperties = std::move(schema);
    m_xFileRegistry = std::move(registry);
    propertiesReady251.store(true, std::memory_order_release);
}'''

path_lookup = '''TaskManager::ContentMap::iterator TaskManager::propertiesFor251(
    std::unique_lock<std::mutex>& guard, const OUString& path)
{
    auto it = m_aContent.find(path);
    if (it == m_aContent.end() || it->second.refresh251 || it->second.properties.empty())
        return insertDefaultProperties(guard, path);
    return it;
}'''


def apply(sources, replace):
    h,b,bc = (sources[k] for k in ('filtask.hxx','filtask.cxx','bc.cxx'))
    h = replace(h,'#include <mutex>', '#include <atomic>\n#include <mutex>')
    h = replace(h,'            unsigned savedMask251 = 0;', '''            bool refresh251 = false;
            unsigned savedMask251 = 0;''')
    h = replace(h,'        void insertDefaultProperties( const OUString& aUnqPath );','')
    field = '        css::uno::Reference< css::ucb::XPropertySetRegistry >     m_xFileRegistry;'
    h = replace(h,field,field+'''
        const bool withConfig251;
        std::atomic<bool> propertiesReady251{false};
        void prepareProperties251();
        ContentMap::iterator propertiesFor251(std::unique_lock<std::mutex>& guard, const OUString& path);''')
    first = b.index('      m_xContext( rxContext ),')
    commands = b.index('m_sCommandInfo{',first)
    defaults = b.index('\n{\n    // Title',commands)
    registry = b.index('    if(bWithConfig)',defaults)
    end = b.index('\n}',registry)
    schema = b[defaults+3:registry].rstrip()
    command_list = b[commands+len('m_sCommandInfo'):defaults]
    if (command_list.count('/* Name')!=9 or schema.count('m_aDefaultProperties.insert(')!=15
            or b.count('Store::create(')!=1 or b.count('m_sCommandInfo')!=1
            or b[registry:end].count('createPropertySetRegistry')!=1):
        raise ValueError('review UCB task services')
    b = b[:first]+'''      m_xContext( rxContext ),
      withConfig251(bWithConfig)
{
}

'''+prepare.replace('@DEFAULTS@',schema.replace('m_aDefaultProperties.insert(', 'schema.insert('))+b[end+2:]
    marker = '    return new XCommandInfo_impl( this );'
    b = replace(b,marker,'''    {
        std::unique_lock guard(m_aMutex);
        if (!m_sCommandInfo.hasElements())
            m_sCommandInfo = uno::Sequence<ucb::CommandInfo>'''+command_list+''';
    }
'''+marker)
    # BaseContent always registers, including conversion of a just-created
    # content. A later registration must check for newly persisted values.
    bc = replace(bc,'    m_pMyShell->registerNotifier( m_aUncPath,this );\n    m_pMyShell->insertDefaultProperties( m_aUncPath );',
                 '    m_pMyShell->registerNotifier( m_aUncPath,this );',2)
    b = replace(b,'    nlist.push_back( pNotifier );','''    nlist.push_back( pNotifier );
    it->second.refresh251 = true;''')
    b = replace(b,'                itnew->second.creation251 = old.creation251;', '''                itnew->second.creation251 = old.creation251;
                itnew->second.refresh251 = old.refresh251;''')
    first = b.index('void TaskManager::insertDefaultProperties( const OUString&')
    end = b.index('\n}',first)+2
    b = b[:first]+path_lookup+b[end:]
    # Clear the pending refresh only after a successful merge.
    start = b.index('TaskManager::insertDefaultProperties( std::unique_lock')
    end = b.index('\n}',start)
    merge = b[start:end]
    merge = replace(merge,'        return it;', '        it->second.refresh251 = false;\n        return it;')
    merge = replace(merge,'\n    return it;', '\n    it->second.refresh251 = false;\n    return it;')
    b = b[:start]+merge+b[end:]
    # Resolve before taking the task lock or doing destructive I/O.
    for name in ('info_p','associate','deassociate','setv','getv','copy','move','remove'):
        signature = 'TaskManager::'+name+('(' if name=='copy' else '( ')
        if b.count(signature)!=1:
            raise ValueError(('review UCP entry point',name))
        pos=b.index('\n{',b.index(signature))+2
        b=b[:pos]+'\n    prepareProperties251();'+b[pos:]
    b = replace(b,'    return new XPropertySetInfo_impl( this,aUnqPath );',
                '    propertiesFor251(aGuard, aUnqPath);\n    return new XPropertySetInfo_impl( this,aUnqPath );')
    b = replace(b,'''    TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );
    it->second.restore251(m_aDefaultProperties);''','''    auto it = propertiesFor251(aGuard, aUnqPath);''')
    b = replace(b,'''        TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );
        commit(aGuard, it, aFileStatus, kind251, size251);''','''        auto it = propertiesFor251(aGuard, aUnqPath);
        commit(aGuard, it, aFileStatus, kind251, size251);''')
    for space in ('    ', '        '):
        b = replace(b,'\n'+space+'ContentMap::iterator it = m_aContent.try_emplace( aUnqPath ).first;',
                    '\n'+space+'auto it = propertiesFor251(aGuard, aUnqPath);')
    # For identifier-only scans the observer can disappear during factory
    # creation. Recheck while holding the task lock before inserting a path.
    marker = '        auto it = insertDefaultProperties(aGuard, aUnqPath);'
    b = replace(b,marker,'''        if (!propertiesReady251.load(std::memory_order_acquire))
        {
            aGuard.unlock();
            prepareProperties251();
            aGuard.lock();
            if (!columns251 && m_aContent.find(aUnqPath) == m_aContent.end())
                return true;
        }
'''+marker)
    if (b.count('m_xFileRegistry')!=15 or 'insertDefaultProperties(' in bc
            or b.count('copyPersistentSet( ')!=3 or b.count('erasePersistentSet( ')!=4):
        raise ValueError('review file registry users')
    sources.update({'filtask.hxx':h,'filtask.cxx':b,'bc.cxx':bc})
