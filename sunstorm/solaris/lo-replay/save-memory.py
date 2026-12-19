"""Bound single-CPU save buffers and PNG encoder workspace in the SPARC replay."""
from pathlib import Path
import sys


def once(s, before, after):
    if s.count(before) != 1:
        raise ValueError(before)
    return s.replace(before, after)


def serial(s):
    start = s.index('                // tdf#89236 Encrypting')
    end = s.index('                    rZipOut.writeLOC', s.index('pZipEntry->createTask', start))
    if s[start:end].count('ZipOutputEntryParallel ') != 1:
        raise ValueError('unexpected ZIP dispatch')
    s = s[:start] + '''                // Stream one entry at a time on single-CPU Solaris.
                {
''' + s[end:]
    s = once(s, '    bool bBackgroundThreadDeflate = false;\n', '')
    s = once(s, 'if (bSuccess && !bBackgroundThreadDeflate)', 'if (bSuccess)')
    if 'bBackgroundThreadDeflate' in s:
        raise ValueError('new background entry path')
    return s


def stream(s):
    # The task tag is still available to explicit callers of the scheduling API.
    wait = '    comphelper::ThreadPool::getSharedOptimalPool().waitUntilDone(mpThreadTaskTag);'
    return once(s, wait, '    if (!m_aEntries.empty())\n    ' + wait)


def entry(s):
    s = once(s, 'm_aDeflateBuffer(n_ConstBufferSize)', 'm_aDeflateBuffer(8192)')
    a = s.index('void ZipOutputEntry::writeStream(')
    b = s.index('\n}', a)
    body = s[a:b]
    if body.count('n_ConstBufferSize') != 4:
        raise ValueError('entry stream loop')
    body = body.replace('n_ConstBufferSize', 'chunkSize')
    body = once(body, '    sal_Int32 nLength = 0;', '''    constexpr sal_Int32 chunkSize = 8192;
    sal_Int32 nLength = 0;''')
    return s[:a] + body + s[b:]


def deflater(s):
    # Retain all 32 KiB of match history for XML and other package entries.
    return once(s, 'DEF_MEM_LEVEL, DEFAULT_STRATEGY', '5, DEFAULT_STRATEGY')


def png(s):
    s = once(s, '        png_set_compression_level(pPng, nCompressionLevel);', '''
        png_set_compression_mem_level(pPng, 5);
        png_set_compression_window_bits(pPng, 13);
        png_set_compression_level(pPng, nCompressionLevel);''')
    s = once(s, 'png_destroy_read_struct(&pPng, &pInfo, nullptr);',
             'png_destroy_write_struct(&pPng, &pInfo);')
    s = once(s, '            // Reserve enough space for 3 channels for each palette entry\n', '')
    s = once(s, 'new png_color[nEntryCount * 3]', 'new png_color[nEntryCount]')
    # The owner is established before setjmp and remains unchanged across libpng calls.
    row = 'std::vector<std::remove_pointer_t<Scanline>>'
    s = once(s, '                ' + row + ' aCombinedChannels;\n', '')
    s = once(s, '    if (setjmp(png_jmpbuf(pPng)))',
             '    const auto row251 = std::make_unique<' + row + '>();\n'
             '    if (setjmp(png_jmpbuf(pPng)))')
    s = once(s, '        auto nChannels = png_get_channels(pPng, pInfo);',
             '''        auto nChannels = png_get_channels(pPng, pInfo);
        auto& aCombinedChannels = *row251;
        if (bCombineChannels)
            aCombinedChannels.resize(size_t(pAccess->Width()) * nChannels);''')
    s = once(s, '''                    // Allocate enough size to fit all channels
                    aCombinedChannels.resize(nBitmapWidth * nChannels);
''', '')
    return s


edits = {'package/source/zippackage/ZipPackageStream.cxx': serial,
         'package/source/zipapi/ZipOutputStream.cxx': stream,
         'package/source/zipapi/ZipOutputEntry.cxx': entry,
         'package/source/zipapi/Deflater.cxx': deflater,
         'vcl/source/filter/png/PngImageWriter.cxx': png}

if __name__ == '__main__':
    files = {Path(sys.argv[1])/p: f for p, f in edits.items()}
    result = {p: f(p.read_text()) for p, f in files.items()}
    for p, text in result.items():
        p.write_text(text)
