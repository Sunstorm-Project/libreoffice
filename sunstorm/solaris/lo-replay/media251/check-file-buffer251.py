# SPDX-License-Identifier: MPL-2.0
"""Compile both Unix file paths with the same host adapters and real file descriptors."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
adapt = runpy.run_path(str(here/'file-buffer251.py'))['adapt']
source = Path(sys.argv[1]).read_text()
trial = adapt(source)
for marker in ('m_kind == KIND_MEM || !m_buffer', '    oslFileError syncFile();',
               'result = readAt(bufptr, m_buffer, m_bufsiz, &uDone);'):
    try:
        adapt(source.replace(marker, '// changed', 1))
    except ValueError:
        continue
    raise AssertionError(marker)

with TemporaryDirectory() as temp:
    root = Path(temp)
    for label, text in [('control', source), ('demand', trial)]:
        impl = text[text.index('struct FileHandle_Impl\n{'):text.index('oslFileError FileHandle_Impl::setSize(')]
        impl += text[text.index('oslFileError FileHandle_Impl::readAt('):text.index('oslFileHandle osl::detail::createFileHandleFromFD(')]
        (root/'methods.inc').write_text('namespace {\n'+impl)
        subprocess.run(['clang++', '-std=c++20', '-O1', '-g', '-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all', '-I', root, here/'check-file-buffer251.cxx',
                        '-o', root/label], check=True)
        subprocess.run([root/label, label], cwd=root, check=True)
