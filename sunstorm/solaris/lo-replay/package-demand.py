"""Use a single on-demand block for the SS2 large-entry package stream."""
from pathlib import Path
import sys


def section(text, begin, end, replacement, required):
    if text.count(begin) != 1:
        raise ValueError(begin)
    a = text.index(begin)
    b = text.index(end, a)
    if any(marker not in text[a:b] for marker in required):
        raise ValueError('changed package source between '+begin+' and '+end)
    return text[:a]+replacement+text[b:]


def adapt(root):
    folder = root/'package/source/zipapi'
    header = folder/'XBufferedThreadedStream.hxx'
    source = folder/'XBufferedThreadedStream.cxx'
    h, s = header.read_text(), source.read_text()
    h = section(h, '#include <rtl/ref.hxx>', '#include <exception>',
                '#include <com/sun/star/io/IOException.hpp>\n', ['<salhelper/thread.hxx>','<queue>'])
    h = section(h, '    std::queue < Buffer > maPendingBuffers;', 'public:', '''    std::exception_ptr maSavedException;
    static constexpr sal_Int32 nBufferSize = 8192;

    const Buffer& getNextBlock();
    void advance251(sal_Int32 amount) {
        mnOffset += amount;
        mnPos += amount;
        if (mnPos == mnStreamSize) {
            maInUseBuffer = Buffer();
            mnOffset = 0;
        }
    }
    sal_Int64 remainingSize() const { return mnStreamSize - mnPos; }
    bool hasBytes() const { return mnPos < mnStreamSize; }

''', ['mxUnzippingThread', 'canConsume()', 'canProduce()'])
    h = section(h, '    virtual ~XBufferedThreadedStream()', '    // XInputStream',
                '    virtual ~XBufferedThreadedStream() override = default;\n\n',
                ['void produce();','saveException('])
    s = section(s, 'namespace {', 'XBufferedThreadedStream::XBufferedThreadedStream(',
                '', ['class UnzippingThread', 'mxStream.produce()'])
    s = section(s, ', mxUnzippingThread(', 'sal_Int32 SAL_CALL XBufferedThreadedStream::readBytes(', '''
{
}

// Keep the existing large-entry dispatch. Reads still pass through the
// original package stream with its archive lock and validation.
const Buffer& XBufferedThreadedStream::getNextBlock()
{
    if (maSavedException)
        std::rethrow_exception(maSavedException);
    if (mnOffset >= maInUseBuffer.getLength() && hasBytes())
    {
        const auto wanted = static_cast<sal_Int32>(
            std::min<sal_Int64>(remainingSize(), nBufferSize));
        try
        {
            const auto got = mxSrcStream->readBytes(maInUseBuffer, wanted);
            if (got <= 0 || got > wanted || got != maInUseBuffer.getLength())
                throw css::io::IOException(u"Unexpected package stream length"_ustr);
            mnOffset = 0;
        }
        catch (...)
        {
            // A failed read may have resized or filled the buffer. Never
            // hand out any of its contents, including on subsequent reads.
            maSavedException = std::current_exception();
            maInUseBuffer = Buffer();
            throw;
        }
    }
    return maInUseBuffer;
}

''', ['mxUnzippingThread->launch()', 'maPendingBuffers', 'std::rethrow_exception'])
    s = section(s, '    if( nBytesToSkip )', '\n}', '''    while (nBytesToSkip > 0 && hasBytes())
    {
        const Buffer& block = getNextBlock();
        const auto advance = std::min<sal_Int32>(nBytesToSkip, block.getLength() - mnOffset);
        advance251(advance);
        nBytesToSkip -= advance;
    }''', ['aSequence( nBytesToSkip )'])
    s = section(s, '    setTerminateThread();', '    mxSrcStream->closeInput();',
                '''    maInUseBuffer = Buffer();
    mnOffset = 0;
    mnPos = mnStreamSize;
''', ['mxUnzippingThread->join()'])
    consume = '        mnOffset += limit;\n        mnPos += limit;'
    if s.count(consume) != 2:
        raise ValueError('unexpected package consumers')
    s = s.replace(consume, '        advance251(limit);')
    header.write_text(h)
    source.write_text(s)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
