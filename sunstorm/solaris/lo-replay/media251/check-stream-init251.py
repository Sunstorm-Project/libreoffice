# SPDX-License-Identifier: MPL-2.0
"""Exercise both SPARC schedules against real split and unsplit inputs."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

ops = runpy.run_path(str(Path(__file__).with_name('stream-init251.py')))


def check(directory, path):
    data, headers, names = ops['sections'](path)
    fn, section = ops['standalone'](path)
    assert fn == '_GLOBAL__sub_I_'+path.stem+'.cxx'
    candidate = directory/'changed.o'
    rejected = 0

    def reject(pos):
        nonlocal rejected
        b = bytearray(data)
        b[pos] ^= 1
        candidate.write_bytes(b)
        assert ops['standalone'](candidate) is None, pos
        rejected += 1

    for label in (section, '.ctors', '.rela.ctors', '.rela'+section):
        start, length = headers[names.index(label)][4:6]
        for offset in range(0,length,4):
            # Change each instruction, relocation address, type and addend.
            reject(start+offset+3)
    for label in ('__cxa_atexit',ops['destroy'],ops['instance'],'__dso_handle'):
        reject(data.index(label.encode()+b'\0'))
    print(path,rejected,'changed objects excluded')
    return section


def main(a, b):
    with TemporaryDirectory() as d:
        directory = Path(d).resolve()
        assert check(directory,a) != check(directory,b)
        first = directory/'first.o'
        last = directory/'last.o'
        first.write_bytes(a.read_bytes())
        last.write_bytes(b.read_bytes())
        layout = directory/'layout'
        def simulate(owners):
            files = ['crtbegin.o',*owners,'crtend.o']
            layout.write_text('.ctors 0x0 '+hex(4*len(files))+'\n'+''.join(
                f' .ctors {hex(i*4)} 0x4 {f}\n' for i,f in enumerate(files)))
            return list(ops['plan'](layout)[1])
        assert simulate([first]) == []
        assert simulate([first,last]) == [str(first)]
        assert simulate([last,first]) == [str(last)]
        assert simulate([last,directory/'changed.o']) == []
        try:
            simulate([first,first])
        except ValueError:
            pass
        else:
            raise AssertionError('ambiguous input')
        print('Reverse order, mixed inputs, unique owners and single initializer passed')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
