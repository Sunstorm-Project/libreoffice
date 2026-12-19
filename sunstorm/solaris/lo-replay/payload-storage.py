"""Right-size transient Writer, Calc and shared document payloads for SS2."""
from pathlib import Path
import sys

memory = 'comphelper/source/streaming/memorystream.cxx'
fonts = 'vcl/source/gdi/embeddedfontsmanager.cxx'
binary = 'sw/source/writerfilter/ooxml/OOXMLBinaryObjectReference.cxx'
sort = 'sc/source/core/data/table3.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def stream(text):
    return once(once(text, '    maData.reserve(1 * 1024 * 1024);\n', ''),
                '    maData.clear();', '''    // Retain at most one small reusable buffer after explicit truncation.
    if (maData.capacity() > 8192)
        decltype(maData)().swap(maData);
    else
        maData.clear();''')


def font(text):
    text = once(text, '''    fontData.reserve( 1000000 );
    for(;;)
    {
        uno::Sequence< sal_Int8 > buffer;
        sal_uInt64 read = stream->readBytes( buffer, 1024 );''',
                '''    uno::Sequence< sal_Int8 > buffer;
    for(;;)
    {
        const sal_Int32 bytes = stream->readBytes(buffer, 4096);
        if (bytes == 0)
            break;
        if (bytes < 0 || bytes > buffer.getLength() || bytes > 4096)
            return false;
        const sal_uInt64 read = bytes;''')
    text = once(text, '''        if( read <= 0 )
            break;
    }
    bool sufficientFontRights(false);''','''    }
    buffer = {};
    bool sufficientFontRights(false);''')
    # Move the file registration after the destruction of the font reader
    # and source vector. Preserve the original rights and subset checks.
    text = once(text, '    size_t keyPos = 0;\n    std::vector< char > fontData;',
                '''    OUString fileUrl;
    bool sufficientFontRights(false);
    {
    size_t keyPos = 0;
    std::vector< char > fontData;''')
    text = once(text, '    buffer = {};\n    bool sufficientFontRights(false);',
                '    buffer = uno::Sequence<sal_Int8>();')
    text = once(text, '    OUString fileUrl = writeFontBytesToFile(fontData, Concat2View(fontName + extra));',
                '    fileUrl = writeFontBytesToFile(fontData, Concat2View(fontName + extra));\n    }')
    a = text.index('    size_t keyPos = 0;\n    std::vector< char > fontData;')
    b = text.index('    }\n    if (fileUrl.isEmpty())', a)
    return text[:a]+''.join('    '+line if line.strip() and not line.startswith('#') else line
                            for line in text[a:b].splitlines(True))+text[b:]


def object_read(text):
    text = once(text, '#include <string.h>', '#include <com/sun/star/io/IOException.hpp>')
    a = text.index('    sal_uInt32 nMaxReadBytes = 1024*1024;')
    b = text.index('    mbRead = true;', a)
    if 'memcpy(&mSequence[nOldSize]' not in text[a:b]:
        raise ValueError('unexpected binary reference loop')
    return text[:a]+'''    constexpr sal_Int32 chunk = 8192;
    uno::Sequence<sal_Int8> buffer;
    auto input = mpStream->getDocumentStream();
    mSequence.clear();
    for (;;)
    {
        const sal_Int32 bytes = input->readSomeBytes(buffer, chunk);
        if (bytes == 0)
            break;
        if (bytes < 0 || bytes > chunk || bytes > buffer.getLength())
            throw io::IOException(u"Invalid embedded object read length"_ustr);
        const auto* begin = buffer.getConstArray();
        mSequence.insert(mSequence.end(), begin, begin + bytes);
    }

'''+text[b:]


def sort_limit(text):
    start = text.index('// Assume that we can handle 512MB')
    end = text.index(' / sizeof(ScSortInfoArray::Cell);', start)
    return once(text, text[start:end], '''// Limit temporary cells outside the sorted data. The existing loops
// still process at least one complete row or column per pass.
constexpr sal_Int32 kSortCellsChunk = 256 * 1024''')


if __name__ == '__main__':
    root = Path(sys.argv[1])
    actions = {memory: stream, fonts: font, binary: object_read, sort: sort_limit}
    changed = {p: fn((root/p).read_text()) for p, fn in actions.items()}
    for p, text in changed.items():
        (root/p).write_text(text)
