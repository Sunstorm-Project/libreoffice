"""Limit scratch space in Solaris package copies, recovery and stream skips."""
from pathlib import Path
import sys


def change(text, before, after, count=1):
    if text.count(before) != count:
        raise ValueError((before, text.count(before)))
    return text.replace(before, after)


def skip(text):
    return change(text, """    if ( nBytesToSkip )
    {
        Sequence < sal_Int8 > aSequence ( nBytesToSkip );
        readBytes ( aSequence, nBytesToSkip );
    }""", """    if (nBytesToSkip < 0)
        throw ZipIOException(u"Negative package skip"_ustr);
    // Consume through readBytes so CRC and stream finalization still run.
    Sequence<sal_Int8> scratch;
    while (nBytesToSkip > 0)
    {
        const sal_Int32 count = readBytes(scratch, std::min<sal_Int32>(8192, nBytesToSkip));
        if (!count)
            break;
        nBytesToSkip -= count;
    }""")


def recovery(text):
    # Keep the signature scanner's overlap and block size unchanged.
    text = change(text, 'std::min(nSize, static_cast< sal_Int64 >(32000))',
                  'std::min(nSize, static_cast< sal_Int64 >(8192))')
    return change(text, 'std::min( nCompressedSize, static_cast< sal_Int64 >( 32000 ) )',
                  'std::min( nCompressedSize, static_cast< sal_Int64 >( 8192 ) )')


def storage(text):
    # Preserve the spill threshold. Solaris temporary files may use swap.
    return change(text, 'static const sal_Int32 nConstBufferSize = 32000;',
                  'static constexpr sal_Int32 nConstBufferSize = 8192;')


edits = {
    'zipapi/CRC32': lambda s: change(s, 'n_ConstBufferSize', '8192', 3),
    'zipapi/ZipOutputStream': lambda s: change(s, 'n_ConstBufferSize', '8192', 4),
    'zippackage/ZipPackageStream': lambda s: change(s, 'n_ConstBufferSize', '8192', 8),
    'zippackage/ZipPackageBuffer': lambda s: change(s, 'm_nBufferSize (n_ConstBufferSize)',
                                                   'm_nBufferSize (4096)'),
    'zipapi/XUnbufferedStream': skip,
    'zipapi/ZipFile': recovery,
    'xstor/owriteablestream': storage,
}


def adapt(root):
    files = {root/'package/source'/(stem + '.cxx'): edit for stem, edit in edits.items()}
    updated = {path: edit(path.read_text()) for path, edit in files.items()}
    for path, text in updated.items():
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
