# SPDX-License-Identifier: MPL-2.0
"""Exercise evidence checks with synthetic process intervals, without a guest."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

snapshots = runpy.run_path(str(Path(__file__).with_name('provider-libraries251.py')))['snapshots']


def test(base):
    lines = ['watch251 1','watch251 2','watch251 3','watch251 4']
    log = ''.join(line+'\r\n' for line in lines)
    offset = len(log)
    base.with_suffix('.log').write_bytes(
        (log+'watch251 5\r\nlaunch251 --norestore fresh ods 37 private\r\n').encode())
    base.with_suffix('.offsets').write_text(f'calc-reopen {offset}\n')
    base.with_suffix('.txt').write_text('epoch rssKiB virtKiB brkKiB userMs sysMs minor major\n'
        + ''.join(f'{i} 100 1000 50 40 50 10 5\n' for i in range(5)))
    first = ('snapshot251 37 2 3 /var/tmp/lo251.31\n/mnt/libreoffice/program/libsofficeapp.so\n'
             '/mnt/libreoffice/program/libsclo.so\nend251 37\n')
    second = first.replace('2 3 /','4 5 /').replace('end251','/mnt/libreoffice/program/libsstgrid.so\nend251')
    done = 'done251 calc-reopen\n'
    trace = base.with_suffix('.maps')
    trace.write_text(first+second+done)
    a,b = snapshots(base,'calc')
    assert a[:3]==(1,2,'calc-reopen') and b[:3]==(3,4,'calc-reopen')
    assert b[-1]-a[-1]=={'libsstgrid.so'}
    for bad in [first,done,first+first+done,second+first+done,first.replace('37','78')+done,
                first.replace('libsclo','libsdlo')+done,first.replace(' 2 3 ',' 2 7 ')+done,
                first.replace('libsofficeapp','wrong')+done,first.replace('end251 37','')+done,
                first.replace('libsclo','libsofficeapp')+done]:
        trace.write_text(bad)
        try:
            snapshots(base,'calc')
        except ValueError:
            continue
        raise AssertionError(bad)


with TemporaryDirectory() as root:
    test(Path(root)/'calc-reopen')
print('Matched guest PID, sample intervals, completion and library identity checks passed')
