"""Use synchronous SAX callbacks and one worksheet parser at a time on SS2."""
from pathlib import Path
import sys

parser = 'sax/source/fastparser/fastparser.cxx'
workbook = 'sc/source/filter/oox/workbookfragment.cxx'


def once(s, old, new=''):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def span(s, first, last, replacement=''):
    start = s.index(first)
    end = s.index(last, start+len(first))
    return once(s, s[start:end], replacement)


attributes = 'sax/source/tools/fastattribs.cxx'


def compact_attributes(s):
    # Offset zero is the sentinel, including for an empty clone. All other
    # offsets include the preceding value's NUL terminator.
    s = span(s, '    // random initial size of buffer', '    maAttributeValues.push_back( 0 );',
             '''    mnChunkLength = 0;
    mpChunk = nullptr;
''')
    s = span(s, '    mpChunk = static_cast<char *>(malloc( rOther.mnChunkLength ));',
             '    maAttributeValues = rOther.maAttributeValues;')
    s = once(s, '    maUnknownAttributes = rOther.maUnknownAttributes;', '''    maUnknownAttributes = rOther.maUnknownAttributes;
    // Copy only live bytes, after all potentially throwing vector copies.
    mnChunkLength = maAttributeValues.back();
    mpChunk = nullptr;
    if (mnChunkLength)
    {
        mpChunk = static_cast<char*>(malloc(mnChunkLength));
        if (!mpChunk)
            throw std::bad_alloc();
        memcpy(mpChunk, rOther.mpChunk, mnChunkLength);
    }''')
    s = once(s, '    maAttributeTokens.clear();', '''    // Keep capacity for consecutive large elements. Trim after one
    // small element so a single outlier cannot pin storage for a document.
    if (mnChunkLength > 8192 && maAttributeValues.back() <= 1024)
    {
        free(mpChunk);
        mpChunk = nullptr;
        mnChunkLength = 0;
    }
    if (maAttributeTokens.size() <= 32 &&
        (maAttributeTokens.capacity() > 512 || maAttributeValues.capacity() > 513))
    {
        decltype(maAttributeValues)(1, 0).swap(maAttributeValues);
        decltype(maAttributeTokens)().swap(maAttributeTokens);
    }
    if (maUnknownAttributes.size() <= 16 && maUnknownAttributes.capacity() > 256)
        decltype(maUnknownAttributes)().swap(maUnknownAttributes);
    maAttributeTokens.clear();''')
    s = once(s, 'std::max(mnChunkLength * 2, nEnd)',
             'std::max(std::max<sal_Int32>(58, mnChunkLength * 2), nEnd)')
    return once(s, '''    maAttributeValues.push_back( nEnd );
    memcpy(mpChunk + nWritePosition, value.data(), value.length());''', '''    try
    {
        maAttributeValues.push_back(nEnd);
    }
    catch (...)
    {
        maAttributeTokens.pop_back();
        throw;
    }
    if (!value.empty())
        memcpy(mpChunk + nWritePosition, value.data(), value.length());''')


def scoped_namespaces(s):
    s = span(s, '    sal_uInt32 nOffset = rEntity.maNamespaceCount.top()++;',
             '\n}\n\nsal_Int32 FastSaxParserImpl::GetToken(', '''    auto& defs = rEntity.maNamespaceDefines;
    assert(defs.size() == rEntity.maNamespaceCount.top());
    defs.emplace_back(rPrefix, GetNamespaceToken(namespaceURL), namespaceURL);
    ++rEntity.maNamespaceCount.top();''')
    return once(s, '        rEntity.maNamespaceCount.pop();', '''    {
        rEntity.maNamespaceCount.pop();
        // Drop expired declarations but reuse the vector on sibling elements.
        const auto keep = rEntity.maNamespaceCount.empty() ? 0 : rEntity.maNamespaceCount.top();
        assert(keep <= rEntity.maNamespaceDefines.size());
        while (rEntity.maNamespaceDefines.size() > keep)
            rEntity.maNamespaceDefines.pop_back();
    }''')


def synchronous(s):
    for line in ('#include <salhelper/thread.hxx>', '#include <queue>',
                 '    CallbackType maType;', '    OUString msChars;',
                 '    void produce( bool bForceFlush = false );',
                 '    bool m_bDisableThreadedParser;',
                 '    bool consume(EventList&);', '    void deleteUsedEvents();',
                 '    , mnProducedEventsSize(0)', '    , mbEnableThreads(false)',
                 '    m_bDisableThreadedParser(false),',
                 '        rtl::Reference<ParserThread> m_xParser;',
                 '            joinThread();'):
        s = once(s, line+'\n')
    s = span(s, 'struct EventList\n', 'struct Event\n')
    s = span(s, '    // Amount of work producer', '    Event maSharedEvent;')
    s = span(s, '    // Allow to disable threading', '    css::xml::sax::InputSource')
    s = span(s, '    void transferUsedEvents();', '\n};')
    s = span(s, 'class ParserThread:', 'extern "C" {')
    s = span(s, 'void Entity::transferUsedEvents()', 'OUString lclGetErrorMessage(')
    s = span(s, '// throw an exception, but avoid callback', 'void Entity::throwException(')
    s = once(s, '                             bool mbDuringParse )', '                             bool /*duringParse*/ )')
    s = span(s, '    if( !mbDuringParse || !mbEnableThreads )', '    // error handler has not thrown',
             '    if (mxErrorHandler.is())\n        mxErrorHandler->fatalError(Any(aExcept));\n\n')
    s = span(s, '// If multi-threaded, we need to push', 'void Entity::saveException(')
    s = span(s, '        void setThread(', '    };\n}')
    s = span(s, '#ifdef __EMSCRIPTEN__\n    rEntity.mbEnableThreads', '    // finish document',
             '    parse();\n\n')
    s = span(s, 'void FastSaxParserImpl::deleteUsedEvents()', 'void FastSaxParserImpl::pushEntity(')
    s = once(s, 'const int BUFFER_SIZE = 16 * 1024;', 'const int BUFFER_SIZE = 8 * 1024;')
    s = span(s, '    rEntity.getEvent( CallbackType::DONE );', '\n}')
    s = span(s, '    Event& rEvent = rEntity.getEvent( CallbackType::START_ELEMENT );',
             '    if (rEvent.mxAttributes.is())', '    Event& rEvent = rEntity.maSharedEvent;\n')
    for name, spaces in [('mxAttributes', 8), ('mxDeclAttributes', 12)]:
        s = once(s, ' '*spaces+'if( !bIsAttributesEmpty )\n'+' '*(spaces+4)+'rEvent.'+name,
                 ' '*spaces+'rEvent.'+name)
    s = once(s, '        if (rEntity.mbEnableThreads)\n            produce();\n        else\n')
    s = span(s, '    rEntity.getEvent( CallbackType::END_ELEMENT );', '\n}', '    rEntity.endElement();')
    s = span(s, '    if (rEntity.mbEnableThreads)\n    {\n        Event& rEvent',
             '    pendingCharacters.resize(0);', '    rEntity.characters( sChars );\n')
    # The entity is popped by ParserCleanup even after failed parses.
    s = once(s, '    std::vector<char> pendingCharacters;    /// Data from characters() callback that needs to be sent.\n')
    s = once(s, '    Event maSharedEvent;', '    Event maSharedEvent;\n    std::vector<char> pendingCharacters;')
    if s.count('if (!pendingCharacters.empty())') != 3:
        raise ValueError('character flush sites changed')
    s = s.replace('if (!pendingCharacters.empty())', 'if (!getEntity().pendingCharacters.empty())')
    s = once(s, '    int nOriginalLen = pendingCharacters.size();',
             '    auto& pendingCharacters = getEntity().pendingCharacters;\n    size_t nOriginalLen = pendingCharacters.size();')
    s = once(s, '    OUString sChars( pendingCharacters.data()', '''    auto& pendingCharacters = rEntity.pendingCharacters;
    OUString sChars( pendingCharacters.data()''')
    s = once(s, '    pendingCharacters.resize(0);\n')
    s = once(s, "    if (sChars[0] == '_' && mxMap)", '''    // Release oversized UTF-8 storage before the handler allocates its model.
    if (pendingCharacters.capacity() > 32768)
        std::vector<char>().swap(pendingCharacters);
    else
        pendingCharacters.clear();
    if (sChars[0] == '_' && mxMap)''')
    s = once(s, 'rEntity.getEvent( CallbackType::PROCESSING_INSTRUCTION )', 'rEntity.maSharedEvent')
    s = once(s, '    if (rEntity.mbEnableThreads)\n        produce();\n    else\n        rEntity.processingInstruction',
             '    rEntity.processingInstruction')
    s = once(s, 'mpImpl->m_bDisableThreadedParser = true;', '{} // Synchronous for every document on SS2.')
    for token in ('EventList', 'ParserThread', 'CallbackType', 'mbEnableThreads', 'produce(',
                  'm_bDisableThreadedParser', 'bIsAttributesEmpty', 'maPendingEvents'):
        if token in s:
            raise ValueError(token)
    return scoped_namespaces(s)


sequential = '''void importSheetFragments( WorkbookFragment& rWorkbookHandler, SheetFragmentVector& rSheets )
{
    rWorkbookHandler.getDocImport().initForSheets();
    // Run on the calling thread with the original progress objects. Each
    // fragment owns its parser only until its import is complete. Keep the
    // worksheet globals alive for the workbook-wide finalization below.
    for (auto& sheet : rSheets)
    {
        SolarMutexGuard guard;
        std::unique_ptr<oox::core::FastParser> parser(oox::core::XmlFilterBase::createParser());
        rWorkbookHandler.importOoxFragment(sheet.second, *parser);
    }
}

}

'''


def sheets(s):
    s = once(s, '#include <comphelper/threadpool.hxx>\n')
    return span(s, 'class WorkerThread : public comphelper::ThreadTask',
                'void WorkbookFragment::finalizeImport()', sequential)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    sources = {name: transform((root/name).read_text())
               for name, transform in ((parser, synchronous), (workbook, sheets),
                                       (attributes, compact_attributes))}
    for name, text in sources.items():
        (root/name).write_text(text)
