# SPDX-License-Identifier: MPL-2.0
"""Generate read-only words from the upstream en-US AutoCorrect source."""
from pathlib import Path
from textwrap import indent
import json
import xml.etree.ElementTree as ET

namespace = 'http://openoffice.org/2001/block-list'


def once(source, marker, replacement):
    if source.count(marker)!=1:
        raise ValueError('review AutoCorrect source near '+marker[:64])
    return source.replace(marker, replacement)


def lists(src):
    parent = src/'extras/source/autocorr/lang/en-US'
    tag = '{'+namespace+'}'
    for name in ('DocumentList','SentenceExceptList','WordExceptList'):
        columns = [tag+'abbreviated-name']
        if name=='DocumentList':
            columns.append(tag+'name')
        doc = ET.parse(parent/(name+'.xml')).getroot()
        if doc.tag!=tag+'block-list' or doc.attrib or (doc.text or '').strip():
            raise ValueError(name)
        rows = []
        for e in doc:
            if (e.tag!=tag+'block' or list(e.attrib)!=columns or len(e)
                    or e.text or (e.tail or '').strip()):
                raise ValueError(name)
            row = tuple(e.attrib.values())
            if len(row)==2 and row[0]==row[1] and row[0]:
                raise ValueError('formatted AutoCorrect entry requires GetLongText')
            rows.append(row)
        if not rows:
            raise ValueError(name)
        yield name,rows


def escape(s):
    return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')


def search_index(rows):
    groups = [[] for _ in range(32)]
    seen = set()
    for index,(key,value) in enumerate(rows):
        if not key or not value:
            continue
        if key in seen or index >= 32768:
            raise ValueError('review stock shortcut order or width')
        seen.add(key)
        pattern = key.startswith('.*') or key.endswith('.*')
        length = 0 if pattern else len(key.encode('utf-16-le'))//2
        if length >= len(groups):
            raise ValueError('review stock shortcut length')
        groups[length].append(index | (32768 if key.startswith(':') and key.endswith(':') else 0))
    if not seen:
        raise ValueError('empty stock shortcuts')
    entries, bounds = [], [0]
    for group in groups:
        group.sort(key=lambda tag: rows[tag & 32767][0].encode('utf-16-be'))
        entries.extend(group)
        bounds.append(len(entries))
    def table(name,values):
        lines = [','.join(map(str,values[i:i+16])) for i in range(0,len(values),16)]
        return 'static constexpr sal_uInt16 '+name+'[] = {\n'+',\n'.join(lines)+'};'
    return [table('boundaries',bounds),table('candidates',entries)]


def generate(src):
    # Store the variable parts of the packed XML once for byte comparison.
    # Static OUStringLiteral arrays use no per-word pointer relocations.
    pools = {}
    def number(s):
        length = len(s.encode('utf-16-le'))//2
        pool = pools.setdefault(length,{})
        index = pool.setdefault(s,len(pool))
        if not 0<length<32 or index>=2048:
            raise ValueError('review literal directory dimensions')
        return (length<<11)+index
    out = ['namespace { namespace StockCorrections251 {']
    for name,rows in lists(src):
        if name=='DocumentList':
            out.extend(search_index(rows))
        # One byte gives the wire length. Plain ASCII already exists in
        # the literal pool. Keep UTF-8 and entity spelling only for the rest.
        raw = bytearray()
        for row in rows:
            for value in row:
                encoded = escape(value).encode()
                if len(encoded)>=128 or any(ord(ch)<32 for ch in value):
                    raise ValueError('review stock attribute encoding')
                if value.isascii() and escape(value)==value:
                    raw.append(len(value))
                else:
                    raw.append(128+len(encoded))
                    raw.extend(encoded)
        out.append('static constexpr char '+name+'Xml[] =')
        for pos in range(0,len(raw),80):
            out.append('"'+''.join('\\%03o'%x for x in raw[pos:pos+80])+'"')
        out.append(';')
        out.append('static constexpr sal_uInt16 '+name+'Ids[] = {')
        for row in rows:
            out.append('    '+','.join(str(number(x) if x else 0) for x in row)+',')
        out.append('};')
    out.append('static OUString word(sal_uInt16 id) { switch (id >> 11) {')
    for length, pool in sorted(pools.items()):
        out.append('case %d: { static constexpr OUStringLiteral<%d> values[] = {'%(length,length+1))
        for value in pool:
            out.append('    u'+json.dumps(value,ensure_ascii=False)+',')
        out.append('}; return OUString(values[id & 2047]); }')
    out.append('default: std::abort(); } }')
    out.append(Path(__file__).with_name('stock-corrections251.inc').read_text())
    out.append('} }')
    return '\n'.join(out)+'\n'


def apply(src, source):
    importer = (src/'editeng/source/misc/SvXMLAutoCorrectImport.cxx').read_text()
    for marker in ('rLocalRef.rAutoCorrect.refreshBlockList( rLocalRef.xStorage );',
                   'if ( sWrong.isEmpty() || sRight.isEmpty())',
                   'bool bOnlyTxt = sRight != sWrong;',
                   'rImport.pAutocorr_List->LoadEntry( sWrong, sRight, bOnlyTxt );',
                   'rImport.rList.insert( sWord );'):
        if importer.count(marker)!=1:
            raise ValueError('review import semantics '+marker)
    marker = 'void SvxAutoCorrectLanguageLists::LoadXMLExceptList_Imp('
    source = once(source,marker,generate(src)+'\n'+marker)
    source = once(source,'#include <unotools/streamwrap.hxx>',
                  '#include <unotools/streamwrap.hxx>\n#include <cstdio>\n#include <cstdlib>\n#include <cstring>')
    begin = source.index('SvxAutocorrWordList* SvxAutoCorrectLanguageLists::LoadAutocorrWordList()')
    parser = source.index('        // get parser',begin)
    last = source.index('        xParser->parseStream( aParserInput );',parser)
    last = source.index('\n',last)
    pre = source[begin:parser]
    if pre.count('aParserInput.aInputStream = xStrm->getInputStream();')!=1:
        raise ValueError('review AutoCorrect input')
    source = source[:parser]+'''        const bool shared251 = sShareAutoCorrFile != sUserAutoCorrFile
            && sShareAutoCorrFile.endsWith(u"_en-US.dat");
        const bool stock251 = shared251 && aParserInput.aInputStream.is()
            && StockCorrections251::matches(*aParserInput.aInputStream.get(),
                                            StockCorrections251::DocumentListXml,
                                            StockCorrections251::DocumentListIds, true);
        if (stock251)
        {
            rAutoCorrect.refreshBlockList(xStg);
            bindStock251(*pAutocorr_List);
            if (std::getenv("SST251_UI_TRACE"))
                std::fprintf(stderr, "stockCorrections251 %u\\n", unsigned(std::size(StockCorrections251::DocumentListIds)/2));
        }
        else
        {
            // A read-only XStorage READ stream is not seekable. A changed
            // shared list needs a fresh cursor on the same open storage.
            if (shared251 && aParserInput.aInputStream.is())
            {
                aParserInput.aInputStream.clear();
                xStrm.clear();
                xStrm = xStg->openStreamElement(pXMLImplAutocorr_ListStr, embed::ElementModes::READ);
                aParserInput.aInputStream = xStrm->getInputStream();
            }
'''+indent(source[parser:last],'    ')+'''
        }'''+source[last:]
    begin = source.index('                // get filter',source.index(marker))
    last = source.index('                catch( const io::IOException& )',begin)
    last = source.index('\n                }',last)+len('\n                }')
    source = source[:begin]+'''                bool parseXml251 = true;
                if (sShareAutoCorrFile != sUserAutoCorrFile && sShareAutoCorrFile.endsWith(u"_en-US.dat"))
                {
                    try
                    {
                        using namespace StockCorrections251;
                        if (sStrmName == pXMLImplCplStt_ExcptLstStr)
                            parseXml251 = !exceptions(*aParserInput.aInputStream.get(), *rpLst,
                                                  SentenceExceptListXml, SentenceExceptListIds);
                        else if (sStrmName == pXMLImplWordStart_ExcptLstStr)
                            parseXml251 = !exceptions(*aParserInput.aInputStream.get(), *rpLst,
                                                  WordExceptListXml, WordExceptListIds);
                        if (parseXml251)
                            xStrm->Seek(0);
                        else if (std::getenv("SST251_UI_TRACE"))
                            std::fprintf(stderr, "stockCorrections251 %u\\n", unsigned(
                                sStrmName == pXMLImplCplStt_ExcptLstStr
                                    ? std::size(SentenceExceptListIds) : std::size(WordExceptListIds)));
                    }
                    catch (const io::IOException&)
                    {
                        // Match the exception-list parser's read error handling.
                        parseXml251 = false;
                    }
                }
                if (parseXml251)
                {
'''+indent(source[begin:last],'    ')+'''
                }'''+source[last:]

    return deferred(source)


def deferred(s):
    # The list's existing nested comparator is defined only in this unit.
    # Use its private access without exposing any new header or ABI surface.
    marker = 'struct SvxAutocorrWordList::CompareSvxAutocorrWordList\n{'
    s = once(s, marker, marker+'''
    __attribute__((visibility("hidden"))) static void bind251(SvxAutocorrWordList& list);''')
    s = once(s, '    mutable WordPages251 pages;', '''    bool stock251 = false;
    mutable WordPages251 pages;''')
    s = once(s, '        releaseHash251();', '''        stock251 = false;
        releaseHash251();''')
    s = once(s, '    void releaseHash251() const', '''    void materialize251()
    {
        if (!stock251)
            return;
        assert(maHash.empty() && maSortedVector.empty());
        // Build out of line so allocation failure leaves the stock list
        // available. Both sets have the same per-list allocator.
        struct Builder {
            AutocorrWordHashType pending;
            void LoadEntry(const OUString& key, const OUString& value, bool text)
            {
                pending.emplace(SvxAutocorrWord(key,value,text));
            }
        } b{AutocorrWordHashType(maHash.get_allocator())};
        StockCorrections251::words(b);
        maHash.swap(b.pending);
        stock251 = false;
    }

    void releaseHash251() const''')
    marker = 'SvxAutocorrWordList::SvxAutocorrWordList()'
    s = once(s, marker, '''void SvxAutocorrWordList::CompareSvxAutocorrWordList::bind251(SvxAutocorrWordList& list)
{
    assert(list.empty());
    list.mpImpl->stock251 = true;
}

static void bindStock251(SvxAutocorrWordList& list)
{
    SvxAutocorrWordList::CompareSvxAutocorrWordList::bind251(list);
}

'''+marker)
    marker = 'SvxAutocorrWordList* SvxAutoCorrectLanguageLists::LoadAutocorrWordList()'
    s = once(s,marker,'static void bindStock251(SvxAutocorrWordList&);\n\n'+marker)
    s = once(s, '    return mpImpl->maHash.empty() && mpImpl->maSortedVector.empty();',
                '    return !mpImpl->stock251 && mpImpl->maHash.empty() && mpImpl->maSortedVector.empty();')
    s = once(s, '    if (mpImpl->maHash.contains(aShort)) {',
             """    if (mpImpl->stock251)
        return StockCorrections251::contains251(aShort);
    if (mpImpl->maHash.contains(aShort)) {""")
    for method in ('Insert','LoadEntry','FindAndRemove','getSortedContent'):
        at = s.index('\n{',s.index('SvxAutocorrWordList::'+method+'('))+2
        s = s[:at]+'\n    mpImpl->materialize251();'+s[at:]
    marker = 'std::optional<SvxAutocorrWordList::WordSearchStatus>\nSvxAutocorrWordList::SearchWordsInList('
    s = once(s,marker,Path(__file__).with_name('stock-search251.inc').read_text()+'\n'+marker)
    return once(s, '    MatchText251 cache;\n    for (auto it = mpImpl->maHash.begin();',
                '''    MatchText251 cache;
    if (mpImpl->stock251)
    {
        if (!stockCandidate251(*this,cache,rTxt,rStt,nEndPos))
            return std::nullopt;
        mpImpl->materialize251();
    }
    for (auto it = mpImpl->maHash.begin();''')
