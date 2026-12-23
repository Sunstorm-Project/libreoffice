# SPDX-License-Identifier: MPL-2.0
"""Exercise the two actual PACK entry implementations against the replay zlib."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


def fixture(s, name):
    constants = s[s.index('const sal_uInt32 BACKUP_FILE_HELPER_BLOCK_SIZE'):s.index('\nnamespace\n{', s.index('const sal_uInt32 BACKUP_FILE_HELPER_BLOCK_SIZE'))]
    start = s.index('    class PackedFileEntry\n')
    stop = s.index('\n    };', start)
    item = s[start:stop]
    # Skip only outer PACK header serialization. Set the header lengths in
    # the fixture. Instrument zlib allocations without shipping a test hook.
    item = item[:item.index('        bool read_header(')]+item[item.index('        bool copy_content('):]
    item = item.replace('    private:', '    public:').replace(
        'memset(&zstream, 0, sizeof(zstream));',
        'memset(&zstream, 0, sizeof(zstream)); zstream.zalloc=allocate; zstream.zfree=release;')
    if 'zstream.zalloc' not in item:
        raise ValueError('missing stream instrumentation')
    return 'namespace '+name+' {\n'+constants+'\n'+item+'\n    };\n}'


def check(src, z):
    here = Path(__file__).resolve().parent
    text = (src/'comphelper/source/misc/backupfilehelper.cxx').read_text()
    old = text.replace('deflateInit(&zstream, Z_BEST_COMPRESSION)',
                       'deflateInit2(&zstream, Z_BEST_COMPRESSION, Z_DEFLATED, 15, 5, Z_DEFAULT_STRATEGY)')
    new = runpy.run_path(str(here/'backup-memory251.py'))['edit'](text)
    test = (here/'check-backup-memory251.cxx').read_text()
    test = test.replace('@BEFORE@', fixture(old, 'before')).replace('@AFTER@', fixture(new, 'after'))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        units = 'adler32 crc32 deflate inflate inffast inftrees trees zutil'.split()
        subprocess.run(['cc','-O2','-c',*[z/(s+'.c') for s in units]], cwd=path, check=True)
        subprocess.run(['c++','-std=c++17','-I',z,'-o',path/'check',*path.glob('*.o'),
                        '-x','c++','-'],input=test,text=True,check=True)
        subprocess.run([path/'check'],check=True)


if __name__ == '__main__':
    check(*[Path(a).resolve() for a in sys.argv[1:]])
