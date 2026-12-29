# SPDX-License-Identifier: MPL-2.0
"""Run extracted rename code and storage operations with host sanitizers."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])
overlay = runpy.run_path(str(here/'xstor-children251.py'))['overlay']
with TemporaryDirectory() as scratch:
    out = Path(scratch)/'active'
    overlay(src, out, {p.name:p for p in src.glob('*.cxx')})
    for folder in (src, out):
        trial = folder == out
        text = (folder/'xstorage.cxx').read_text()
        a = text.index('            auto& children =' if trial else
                       '            auto mapIt = m_pImpl->m_aChildrenMap.find(aElementName);')
        b = text.index('            m_pImpl->m_bIsModified', a)
        helper = ''
        if trial:
            i = text.index('template<typename Map>\nstatic auto childName251')
            helper = text[i:text.index('\n}',i)+2]
        (out/'rename.inc').write_text(text[a:b])
        (out/'lookup.inc').write_text(helper)
        flags = ['-DTRIAL'] if trial else []
        subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        *flags,'-I'+str(out), here/'check-xstor-children251.cxx',
                        '-o',out/'check'], check=True)
        subprocess.run([out/'check'],check=True)

    def method(signature):
        start = text.index(signature)
        return text[start:text.index('\n}', start)+2]

    def part(start, end):
        i = text.index(start)
        return text[i:text.index(end,i)]

    code = [method('bool OStorage_Impl::HasChildrenLocked251('),
            method('SotElement_Impl* OStorage_Impl::FindElement('),
            method('SotElement_Impl* OStorage_Impl::FindElementLocked251('),
            method('void OStorage_Impl::ReadContents('),
            method('uno::Sequence< OUString > OStorage_Impl::GetElementNamesLocked251('),
            part('static void checkRemoval251(', 'void OStorage_Impl::ClearElement(')]
    (out/'methods.inc').write_text('\n'.join(code))
    (out/'revert.inc').write_text(part('    decltype(m_aChildrenMap) oldMap;',
                                       '    m_bControlMediaType = false;'))
    (out/'read.inc').write_text(part('                m_aChildrenMap[aName].push_back(xNewElement.get());',
                                     '\n            }'))
    (out/'purge.inc').write_text(part('    // remove removed elements',
                                      '    // there should be no more deleted elements'))
    subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-I'+str(out),here/'check-xstor-directory251.cxx','-o',out/'directory'],check=True)
    subprocess.run([out/'directory'],check=True)

    for folder in (src,out):
        generated = []
        for filename, signatures in [
                ('xstorage.cxx', ['sal_Bool SAL_CALL OStorage::isStreamElement(',
                                  'sal_Bool SAL_CALL OStorage::isStorageElement(',
                                  'bool OStorage::elementKind251(']),
                ('owriteablestream.cxx',['void OWriteStream::CheckInitOnDemand(',
                                         'void OWriteStream::CheckInitOnWriteDemand(',
                                         'void OWriteStream::bindStreams251('])]:
            text = (folder/filename).read_text()
            generated.extend(method(sig) for sig in (signatures if folder==out else signatures[:-1]))
        (out/'access.inc').write_text('\n'.join(generated))
        subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        *(['-DTRIAL'] if folder==out else []),
                        '-I'+str(out),here/'check-xstor-access251.cxx','-o',out/'access'],check=True)
        subprocess.run([out/'access'],check=True)

    for folder in (src,out):
        text = (folder/'owriteablestream.cxx').read_text()
        start = 'static void writeBlock251(' if folder==out else 'static void CopyInputToOutput('
        copy = part(start, 'bool PackageEncryptionDataLessOrEqual')
        fill = part('void OWriteStream_Impl::GetFilledTempFileIfNo(',
                    'uno::Reference< io::XStream > OWriteStream_Impl::GetTempFileAsStream()')
        a = text.index('    {',text.index('== embed::ElementModes::SEEKABLEREAD )'))
        probe = text[a:text.index('        uno::Reference< io::XInputStream > xInStream = GetTempFileAsInputStream();',a)]
        start = text.index('            if ( !m_oTempFile.has_value()', text.index('else if ( !m_bHasInsertedStreamOptimization )'))
        write = text[start:text.index('            // if the stream exists', start)]
        (out/'streams.inc').write_text('namespace package {\n'+copy+'}\n'+fill+
            'void OWriteStream_Impl::seekable()\n'+probe+'''
        if (!m_xCacheStream.is() && !m_oTempFile.has_value())
            FillTempGetFileName();
    }
    void OWriteStream_Impl::openWrite(){
        uno::Reference<io::Memory> xStream;
''' + write + '''
        assert(xStream.is()==m_xCacheStream.is());
    }
''')
        subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        *(['-DTRIAL'] if folder==out else []),
                        '-I'+str(out),here/'check-xstor-stream251.cxx','-o',out/'streams'],check=True)
        subprocess.run([out/'streams'],check=True)
