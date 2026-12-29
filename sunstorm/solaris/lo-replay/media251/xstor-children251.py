# SPDX-License-Identifier: MPL-2.0
"""Generate a consistent private storage header for every xstor unit."""
from pathlib import Path
import shutil
import runpy


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(('review package storage', before))
    return text.replace(before, after)


def overlay(src, dest, units):
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.glob('*.hxx'):
        shutil.copyfile(path, dest/path.name)
    helper = Path(__file__).with_suffix('.hxx')
    shutil.copyfile(helper, dest/helper.name)
    header = dest/'xstorage.hxx'
    header.write_text(once(once(header.read_text(), '#include <vector>',
                                '#include <vector>\n#include "xstor-children251.hxx"'),
                           'std::vector<SotElement_Impl*>> m_aChildrenMap;',
                           'StorageChildren251> m_aChildrenMap;\n    sal_Int32 m_nVisible251 = 0;'))
    for name, path in units.items():
        if path.name != name or path.suffix != '.cxx':
            raise ValueError(path)
        shutil.copyfile(path, dest/name)
    source = dest/'xstorage.cxx'
    text = once(source.read_text(),
                'std::unordered_map<OUString, std::vector<SotElement_Impl*>> oldMap;',
                'decltype(m_aChildrenMap) oldMap;')
    text = once(text, 'std::erase(rVec, pDeletedElm);', 'rVec.remove(pDeletedElm);')
    text = once(text, 'm_aChildrenMap[aName].push_back(xNewElement.release());',
                '''m_aChildrenMap[aName].push_back(xNewElement.get());
                xNewElement.release();''')
    lookup = '''    auto mapIt = m_aChildrenMap.find(rName);
    if (mapIt == m_aChildrenMap.end() && m_bRepairPackage)
        mapIt = std::find_if(m_aChildrenMap.begin(), m_aChildrenMap.end(),
                             [&rName](const auto& pair)
                             { return rName.equalsIgnoreAsciiCase(pair.first); });'''
    text = once(text, lookup,
                '    auto mapIt = childName251(m_aChildrenMap, rName, m_bRepairPackage);')
    marker = 'SotElement_Impl* OStorage_Impl::FindElement('
    text = once(text, marker, '''template<typename Map>
static auto childName251(Map& m_aChildrenMap, const OUString& rName, bool m_bRepairPackage)
{
''' + lookup + '''
    return mapIt;
}

''' + marker)
    # Resolve the same spelling as FindElement for repaired packages.
    # A rehash preserves references, but invalidates map iterators.
    text = once(text, '''            auto mapIt = m_pImpl->m_aChildrenMap.find(aElementName);
            auto rVec = mapIt->second;
            for (auto it = rVec.begin(); it != rVec.end(); ++it)
                if (pElement == *it)
                {
                    std::erase(rVec, pElement);
                    if (rVec.empty())
                        m_pImpl->m_aChildrenMap.erase(mapIt);
                    break;
                }
            m_pImpl->m_aChildrenMap[aNewName].push_back(pElement);''',
                '''            auto& children = m_pImpl->m_aChildrenMap;
            auto source = childName251(children, aElementName, m_pImpl->m_bRepairPackage);
            if (source == children.end())
                throw container::NoSuchElementException();
            const auto& key = source->first;
            auto& entries = source->second;
            children[aNewName].push_back(pElement);
            entries.remove(pElement);
            if (entries.empty())
                children.erase(key);''')
    source.write_text(element_kind(header, guarded_directory(header, directory(text))))
    stream_init(dest)
    runpy.run_path(str(Path(__file__).with_name('xstor-stream251.py')))['apply'](dest)


def directory(text):
    # These callers already hold the storage mutex. Avoid a second lock
    # and function call per lookup once the package has been enumerated.
    for method in ('HasChildren(', 'FindElement(', 'GetElementNames(', 'Commit('):
        pos = text.index('OStorage_Impl::'+method)
        end = text.index('\n}',pos)
        body = text[pos:end]
        if body.index('MutexGuard') > body.index('ReadContents();'):
            raise ValueError(method)
        text = text[:pos]+once(body,'    ReadContents();',
                               '    if (!m_bListCreated)\n        ReadContents();')+text[end:]
    text = once(text,'    return !m_aChildrenMap.empty();','    return m_nVisible251 != 0;')
    text = once(text, '                xNewElement.release();',
                '''                if (!xNewElement->m_bIsRemoved)
                    ++m_nVisible251;
                xNewElement.release();''')
    # Acquire ownership before constructing a stream or child storage. If
    # construction or map insertion throws the unpublished child is freed.
    start = text.index('SotElement_Impl* OStorage_Impl::InsertStream(')
    end = text.index('SotElement_Impl* OStorage_Impl::InsertElement(',start)
    body = text[start:end]
    for old,new,count in (
            ('SotElement_Impl* pNewElement = InsertElement( aName, false );',
             'std::unique_ptr<SotElement_Impl> pNewElement(InsertElement(aName, false));',2),
            ('SotElement_Impl* pNewElement = InsertElement( aName, true );',
             'std::unique_ptr<SotElement_Impl> pNewElement(InsertElement(aName, true));',1),
            ('m_aChildrenMap[aName].push_back( pNewElement );',
             'm_aChildrenMap[aName].push_back(pNewElement.get());\n    ++m_nVisible251;',3),
            ('return pNewElement;', 'return pNewElement.release();',2)):
        if body.count(old)!=count:
            raise ValueError(('review storage ownership',old))
        body = body.replace(old,new)
    body = once(body,'''    ++m_nVisible251;
    m_bIsModified = true;
    m_bBroadcastModified = true;
}''','''    ++m_nVisible251;
    pNewElement.release();
    m_bIsModified = true;
    m_bBroadcastModified = true;
}''')
    text = text[:start]+body+text[end:]
    text = once(text,'        m_aDeletedVector.push_back( pDeletedElm );\n','')
    text = once(text,'        rVec.remove(pDeletedElm);',
                '        m_aDeletedVector.push_back(pDeletedElm);\n        rVec.remove(pDeletedElm);')
    text = once(text,'    std::swap(oldMap, m_aChildrenMap);',
                '    std::swap(oldMap, m_aChildrenMap);\n    m_nVisible251 = 0;')
    for name,indent in (('pElement',16),('pDeleted',8)):
        insert = f'm_aChildrenMap[{name}->m_aOriginalName].push_back({name});'
        text = once(text,insert,insert+'\n'+' '*indent+'++m_nVisible251;')
    start = text.index('    sal_Int32 nCnt = 0;',text.index('OStorage_Impl::GetElementNames('))
    end = text.index('    return aElementNames;',start)
    text = text[:start]+'''    // Count each live entry, including duplicate names in repaired files.
    uno::Sequence<OUString> aElementNames(m_nVisible251);
    OUString* pArray = aElementNames.getArray();
    sal_Int32 used = 0;
    for (const auto& pair : m_aChildrenMap)
        for (auto pElement : pair.second)
            if (!pElement->m_bIsRemoved)
            {
                if (used >= m_nVisible251)
                    throw uno::RuntimeException();
                pArray[used++] = pair.first;
            }
    if (used != m_nVisible251)
        throw uno::RuntimeException();
''' + text[end:]
    return removals(text)


def removals(text):
    start = text.index('void OStorage_Impl::RemoveElement(')
    guard = text.index('    assert(pElement);',start)
    lookup = text.index('    auto mapIt = m_aChildrenMap.find(rName);',guard)
    end = text.index('void OStorage_Impl::ClearElement(',lookup)
    access = text[guard:lookup]
    if access.count('throw io::IOException()')!=1 or 'm_aInputStreamsVector' not in access:
        raise ValueError('review child access checks')
    text = text[:start]+'''static void checkRemoval251(SotElement_Impl* pElement)
{
''' + access.rstrip()+'''
}

static auto eraseChild251(OStorage_Impl& owner, StorageChildren251& entries,
                          StorageChildren251::iterator it)
{
    auto element = *it;
    assert(!element->m_bIsRemoved && owner.m_nVisible251 > 0);
    --owner.m_nVisible251;
    if (element->m_bIsInserted)
    {
        it = entries.erase(it);
        delete element;
        return it;
    }
    element->m_bIsRemoved = true;
    owner.ClearElement(element);
    return it + 1;
}

// Validate the whole child before changing its mode. Parent and child
// may have identically named entries but have separate ownership.
static void truncateChildren251(OStorage_Impl& owner)
{
    for (const auto& pair : owner.m_aChildrenMap)
        for (auto element : pair.second)
            if (!element->m_bIsRemoved)
                checkRemoval251(element);
    for (auto pos = owner.m_aChildrenMap.begin(); pos != owner.m_aChildrenMap.end();)
    {
        auto& entries = pos->second;
        for (auto it = entries.begin(); it != entries.end();)
            if ((*it)->m_bIsRemoved)
                ++it;
            else
                it = eraseChild251(owner, entries, it);
        if (entries.empty())
            pos = owner.m_aChildrenMap.erase(pos);
        else
            ++pos;
    }
    owner.m_bIsModified = true;
    owner.m_bBroadcastModified = true;
}

''' + text[start:guard]+'''    checkRemoval251(pElement);
    auto pos = childName251(m_aChildrenMap, rName, m_bRepairPackage);
    if (pos != m_aChildrenMap.end())
    {
        auto& entries = pos->second;
        auto it = std::find(entries.begin(), entries.end(), pElement);
        if (it != entries.end() && !pElement->m_bIsRemoved)
        {
            eraseChild251(*this, entries, it);
            if (entries.empty())
                m_aChildrenMap.erase(pos);
            return;
        }
    }
    throw container::NoSuchElementException();
}

''' + text[end:]
    text = once(text,'''                pElement->m_xStorage->m_nStorageMode = nStorageMode | embed::ElementModes::READ;

                if ( nStorageMode & embed::ElementModes::TRUNCATE )
                {
                    for (const auto & rPair : pElement->m_xStorage->m_aChildrenMap)
                        for (auto pElementToDel : rPair.second)
                            m_pImpl->RemoveElement( /*aName*/rPair.first, pElementToDel );
                }''','''                if (nStorageMode & embed::ElementModes::TRUNCATE)
                    truncateChildren251(*pElement->m_xStorage);
                pElement->m_xStorage->m_nStorageMode = nStorageMode | embed::ElementModes::READ;''')
    return text


def guarded_directory(header, text):
    # Public OStorage wrappers share their implementation's mutex. Keep
    # standalone reads (including reads on a child storage) self-locking.
    if text.count('m_xSharedMutex( m_pImpl->m_xMutex )') != 3:
        raise ValueError('review storage wrapper mutex ownership')
    guard = '    ::osl::MutexGuard aGuard( m_xMutex->GetMutex() );'
    shared = 'osl::MutexGuard aGuard(m_xSharedMutex->GetMutex());'
    h = once(header.read_text(), '#include <vector>', '#include <vector>\n#include <osl/mutex.hxx>')
    for method, count in [('FindElement',18), ('HasChildren',1), ('GetElementNames',1),
                          ('ReadContents',7)]:
        prefix = 'm_pImpl->'+method+'('
        if text.count(prefix) != count:
            raise ValueError(('review storage directory callers',method))
        for _ in range(count):
            start = text.index(prefix)
            caller = text[text.rindex('\n}',0,start):start]
            if ('OStorage::' not in caller or shared not in
                    caller.replace('( m_xSharedMutex->GetMutex() )','(m_xSharedMutex->GetMutex())')):
                raise ValueError(('missing storage guard',caller[-240:]))
            text = text[:start]+prefix[:-1]+'Locked251(aGuard'+(
                ', ' if method=='FindElement' else '')+text[start+len(prefix):].lstrip()
        args = ' const OUString& rName ' if method=='FindElement' else ''
        old = method+'('+args+')'
        new = method+'Locked251(const ::osl::MutexGuard&'+(
            '' if method=='ReadContents' else ' aGuard')+(
            ', const OUString& rName' if args else '')+')'
        line = next(l for l in h.splitlines() if l.endswith(' '+old+';'))
        locked = line.replace(old,new)
        standalone = method in ('FindElement','ReadContents')
        h = once(h,line,(line+'\n' if standalone else '')+locked)
        a = text.index('OStorage_Impl::'+old)
        a = text.rindex('\n',0,a)+1
        b = text.index('\n}',a)
        opening = text[a:text.index('\n{',a)]
        body = once(text[a:b],opening+'\n{\n'+guard+'\n',opening.replace(old,new)+'\n{\n')
        if method!='ReadContents':
            body = once(body,'ReadContents();','ReadContentsLocked251(aGuard);')
        if standalone:
            call = ('return FindElementLocked251(aGuard, rName);' if args else
                    'ReadContentsLocked251(aGuard);')
            body = opening+'\n{\n'+guard+'\n    '+call+'\n}\n\n'+body
        text = text[:a]+body+text[b:]
    for method in ('CopyToStorage','Commit'):
        start = text.index('OStorage_Impl::'+method+'(')
        end = text.index('\n}',start)
        body = text[start:end]
        if body.index(guard)>body.index('ReadContents();'):
            raise ValueError(method)
        text = text[:start]+once(body,'ReadContents();','ReadContentsLocked251(aGuard);')+text[end:]
    header.write_text(h)
    return text


def element_kind(header, text):
    # The UNO methods retain distinct diagnostics even on wrapped failures.
    prefix = 'sal_Bool SAL_CALL OStorage::is'
    suffix = 'Element( const OUString& aElementName )'
    stream = prefix+'Stream'+suffix
    storage = prefix+'Storage'+suffix
    first = text.index(stream)
    second = text.index(storage)
    end = text.index('\n}',second)+2
    a = text[first:second].rstrip()
    b = text[second:end]
    msg1 = '''u"Can't detect whether it is a stream!"_ustr'''
    msg2 = '''u"can't detect whether it is a storage"_ustr'''
    if (a.replace(stream,storage).replace(' // unacceptable name','').replace(msg1,msg2)
            .replace('!pElement->','pElement->') != b):
        raise ValueError('review element kind semantics')
    field = '    bool m_bReadOnlyWrap;'
    header.write_text(once(header.read_text(),field,field+
        '\n    bool elementKind251(const OUString& aElementName, bool storage);'))
    body = once(b,storage,'bool OStorage::elementKind251(const OUString& aElementName, bool storage)')
    body = once(body,msg2,'storage ? '+msg2+' : '+msg1)
    body = once(body,'return pElement->m_bIsStorage;', 'return storage == pElement->m_bIsStorage;')
    for name,kind in [(stream,'false'),(storage,'true')]:
        body += '\n\n'+name+'\n{\n    return elementKind251(aElementName, '+kind+');\n}'
    return text[:first]+body+text[end:]


def stream_init(dest):
    header = dest/'owriteablestream.hxx'
    source = dest/'owriteablestream.cxx'
    text = source.read_text()
    start = text.index('    uno::Reference< io::XStream > xStream = m_pImpl->GetTempFileAsStream();',
                       text.index('void OWriteStream::CheckInitOnDemand()'))
    body = text[start:text.index('\n}',start)]
    other = '\n'.join('    '+line if line else '' for line in body.splitlines())
    if text.index(other) < text.index('void OWriteStream::CheckInitOnWriteDemand('):
        raise ValueError('review stream initialization')
    text = once(text,other,'        bindStreams251();')
    text = once(text,body,'    bindStreams251();\n}\n\nvoid OWriteStream::bindStreams251()\n{\n'+body)
    header.write_text(once(header.read_text(),'    void CheckInitOnDemand();',
                           '    void bindStreams251();\n    void CheckInitOnDemand();'))
    source.write_text(text)
