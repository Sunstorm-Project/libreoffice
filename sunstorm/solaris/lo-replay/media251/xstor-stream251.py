# SPDX-License-Identifier: MPL-2.0
"""Manage a single input and a single backing store for each package entry."""
from hashlib import sha256


def replace(text, before, after, count=1):
    if text.count(before) != count:
        raise ValueError(('review package stream', before))
    return text.replace(before, after)


def region(text, start, end, digest, body):
    old = text[text.index(start):text.index(end, text.index(start))]
    if sha256(old.encode()).hexdigest() != digest:
        raise ValueError(('review package stream region', start))
    return replace(text, old, body + '\n\n')


def apply(folder):
    header = folder/'owriteablestream.hxx'
    source = folder/'owriteablestream.cxx'
    h = replace(header.read_text(), '    css::uno::Reference< css::io::XSeekable > m_xCacheSeek;\n', '')
    h = replace(h, '    void FillTempGetFileName();',
                '    void FillTempGetFileName(bool requireExisting = false);')
    h = replace(h, '    void GetFilledTempFileIfNo( const css::uno::Reference< css::io::XInputStream >& xStream );',
                '''    void GetFilledTempFileIfNo(const css::uno::Reference<css::io::XInputStream>& xStream,
                               css::uno::Sequence<sal_Int8>* prefix = nullptr);''')
    # The archived overlay already has package-buffers.py applied.
    s = source.read_text().replace('static const sal_Int32 nConstBufferSize = 32000;',
                                   'static constexpr sal_Int32 nConstBufferSize = 8192;')
    s = region(s, 'static void CopyInputToOutput(', 'bool PackageEncryptionDataLessOrEqual',
               '78f73d847bdde671f1ff17b96d20ba34d011194b1fde1faf47685580cd8b511c',
               '''static void writeBlock251(SvStream& output, const sal_Int8* bytes, sal_Int32 size)
{
    if (output.WriteBytes(bytes, size) != static_cast<std::size_t>(size) || output.bad())
        throw io::IOException();
}

static void CopyInputToOutput(
    const css::uno::Reference< css::io::XInputStream >& xInput,
    SvStream& rOutput )
{
    constexpr sal_Int32 block = 8192;
    if (auto reader = dynamic_cast<comphelper::ByteReader*>(xInput.get()))
    {
        sal_Int8 data[block];
        // A short readSomeBytes result does not imply end of input.
        while (sal_Int32 count = reader->readSomeBytes(data, block))
        {
            if (count < 0 || count > block)
                throw io::IOException();
            writeBlock251(rOutput, data, count);
        }
    }
    else
    {
        uno::Sequence<sal_Int8> data;
        while (sal_Int32 count = xInput->readBytes(data, block))
        {
            if (count < 0 || count > block || count > data.getLength())
                throw io::IOException();
            writeBlock251(rOutput, data.getConstArray(), count);
            if (count < block)
                break;
        }
    }
}''')
    s = region(s, 'void OWriteStream_Impl::GetFilledTempFileIfNo(',
               'uno::Reference< io::XStream > OWriteStream_Impl::GetTempFileAsStream()',
               '40fd5516be3227d40335a7e341b4401351ca3642679464337f07cd4e61d4b7ec',
               '''void OWriteStream_Impl::GetFilledTempFileIfNo(
    const uno::Reference<io::XInputStream>& xStream, uno::Sequence<sal_Int8>* prefix)
{
    if (m_oTempFile.has_value())
        return;
    m_oTempFile.emplace();
    try
    {
        if (xStream.is())
        {
            SvStream* output = m_oTempFile->GetStream(StreamMode::READWRITE);
            if (!output || output->bad())
                throw io::IOException();
            if (prefix)
            {
                package::writeBlock251(*output, prefix->getConstArray(), prefix->getLength());
                prefix->realloc(0);
            }
            package::CopyInputToOutput(xStream, *output);
        }
    }
    catch (...)
    {
        m_oTempFile.reset();
        throw;
    }
    CleanCacheStream();
}

void OWriteStream_Impl::FillTempGetFileName(bool requireExisting)
{
    if (m_xCacheStream.is() || m_oTempFile.has_value())
        return;
    auto input = m_xPackageStream->getDataStream();
    uno::Sequence<sal_Int8> data;
    if (input.is())
    {
        // ZIP readers size their out parameter to the actual remaining bytes.
        const sal_Int32 count = input->readBytes(data, MAX_STORCACHE_SIZE + 1);
        if (count < 0 || count > MAX_STORCACHE_SIZE + 1 || count > data.getLength())
            throw io::IOException();
        if (count < data.getLength())
            data.realloc(count);
        if (count > MAX_STORCACHE_SIZE)
        {
            GetFilledTempFileIfNo(input, &data);
            return;
        }
    }
    else if (requireExisting)
        throw io::IOException();

    rtl::Reference<comphelper::UNOMemoryStream> cache = new comphelper::UNOMemoryStream();
    if (data.getLength())
    {
        uno::Reference<io::XOutputStream> output(cache->getOutputStream(), uno::UNO_SET_THROW);
        output->writeBytes(data);
        uno::Reference<io::XSeekable> seek(cache);
        seek->seek(0);
    }
    m_xCacheStream = std::move(cache);
}''')
    s = replace(s, '''        if ( !m_xCacheStream.is() && !m_oTempFile.has_value() && !( m_xPackageStream->getDataStream().is() ) )
        {
            // The stream does not exist in the storage
            throw io::IOException();
        }''', '''        // Open the source exactly once. Missing entries cannot create an empty read cache.
        FillTempGetFileName(true);''')
    s = replace(s, '            m_xCacheSeek = xMemStream;\n', '')
    s = replace(s, '        m_xCacheSeek.clear();\n', '', 2)
    s = replace(s, '    m_xCacheSeek.clear();\n', '')
    s = replace(s, '                xStream = GetTempFileAsStream();',
                '''                // The source was absent. Do not reopen it to rediscover that.
                rtl::Reference<comphelper::UNOMemoryStream> empty = new comphelper::UNOMemoryStream();
                m_xCacheStream = std::move(empty);
                xStream = m_xCacheStream;''')
    if 'm_xCacheSeek' in s or 'm_xCacheSeek' in h:
        raise ValueError('unexpected persistent seek owner')
    # The original checks the limit only when already bound. A large
    # first write to a lazily opened entry must follow the same path.
    pos = s.index('void OWriteStream::CheckInitOnWriteDemand(')
    old = s[pos:s.index('\n}',pos)+2]
    for marker in ('if (nPos + dataSize > MAX_STORCACHE_SIZE)', 'bindStreams251();',
                   'GetFilledTempFileIfNo( m_xInStream )', 'm_nInitPosition = nPos;',
                   'throw io::NotConnectedException();', 'throw lang::DisposedException();'):
        if old.count(marker) != 1:
            raise ValueError(('review write cache', marker))
    s = replace(s, old, '''void OWriteStream::CheckInitOnWriteDemand(sal_Int32 dataSize)
{
    CheckInitOnDemand();
    if (m_bInitOnDemand)
        return;
    if (!m_xOutStream.is() || !m_xSeekable.is())
        throw io::NotConnectedException();
    if (!m_pImpl->m_xCacheStream.is())
        return;
    const sal_Int64 pos = m_xSeekable->getPosition();
    if (pos <= MAX_STORCACHE_SIZE - sal_Int64(dataSize))
        return;

    m_xSeekable->seek(0);
    try
    {
        m_pImpl->GetFilledTempFileIfNo(m_xInStream);
    }
    catch (...)
    {
        // The failed copy leaves the memory cache in use.
        m_xSeekable->seek(pos);
        throw;
    }
    DeInit();
    m_nInitPosition = pos;
    bindStreams251();
}''')
    header.write_text(h)
    source.write_text(s)
