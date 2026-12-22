# SPDX-License-Identifier: MPL-2.0
"""Allocate the Unix file cache only on the first operation that fills it."""
from pathlib import Path
import textwrap
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review SAL file input near ' + old[:64])
    return text.replace(old, new)


fill = """// Called with the file mutex held, after flushing any pending writes.
// Mappings, pipes and direct transfers never need this allocation.
oslFileError FileHandle_Impl::fillBuffer(off_t offset)
{
    if (!m_buffer)
    {
        m_buffer = static_cast<sal_uInt8 *>(calloc(1, m_bufsiz));
        if (!m_buffer)
            return osl_File_E_NOMEM;
    }

    sal_uInt64 done = 0;
    oslFileError result = readAt(offset, m_buffer, m_bufsiz, &done);
    if (result == osl_File_E_None)
    {
        m_bufptr = offset;
        m_buflen = done;
    }
    return result;
}

"""


def adapt(text):
    text = once(text, """        if (pagesize != size_t(-1))
        {
            m_bufsiz = pagesize;
            m_buffer = static_cast<sal_uInt8 *>(calloc(1, m_bufsiz));
        }""", """        if (pagesize != size_t(-1))
            m_bufsiz = pagesize;""")
    text = once(text, '    oslFileError syncFile();',
                '    oslFileError fillBuffer(off_t offset);\n    oslFileError syncFile();')
    text = once(text, 'if (m_kind == KIND_MEM || !m_buffer)', 'if (m_kind == KIND_MEM)')
    text = once(text, 'if (!m_buffer)\n    {\n        // not buffered',
                'if (m_kind == KIND_MEM)\n    {\n        // not buffered')
    # A zero page size cannot be used in the alignment arithmetic.
    for marker in ('    sal_uInt8 *buffer = static_cast<sal_uInt8*>(pBuffer);',
                   '    sal_uInt8 const * buffer = static_cast<sal_uInt8 const *>(pBuffer);',
                   '    off_t bufptr = nOffset / m_bufsiz * m_bufsiz;'):
        text = once(text, marker, '    if (!m_bufsiz)\n        return osl_File_E_INVAL;\n\n'+marker)
    # Keep a single refill path for reads, writes and both line-reading sites.
    old = """sal_uInt64 uDone = 0;
result = readAt(bufptr, m_buffer, m_bufsiz, &uDone);
if (result != osl_File_E_None)
    return result;

m_bufptr = bufptr;
m_buflen = uDone;"""
    new = """result = fillBuffer(bufptr);
if (result != osl_File_E_None)
    return result;"""
    for width, count in [(8, 1), (12, 2), (16, 1)]:
        indent = ' '*width
        comment = '// update buffer (pointer)' if width == 12 else '/* update buffer (pointer) */'
        block = textwrap.indent(comment+'\n'+old, indent)
        if text.count(block) != count:
            raise ValueError('review file buffer refill at indentation '+str(width))
        text = text.replace(block, textwrap.indent(new, indent))
    # A CR at the end of the buffer already flushed the current span.
    # Advance its start before looking across the boundary for an LF.
    consume = '                nOffset += curpos - bufpos;\n            }\n            break;'
    text = once(text, consume, consume.replace('\n', '\n                bufpos = curpos;\n', 1))
    text = once(text, '                /* eat current char */\n                curpos++;',
                '                ++*pBytesRead;')
    # A delimiter by itself ends an empty line, including at EOF.
    text = once(text, 'if (dstpos > 0)', 'if (*pBytesRead > 0)')
    marker = 'oslFileError FileHandle_Impl::readFileAt('
    return once(text, marker, fill+marker)


if __name__ == '__main__':
    Path('file.cxx').write_text(adapt(Path(sys.argv[1]).read_text()))
