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


def mounted(base):
    events = runpy.run_path(str(Path(__file__).with_name('provider-working-set251.py')))['events']
    trace = base.with_suffix('.maps')
    first = ('mounted251 37 /var/tmp/lo251.31\nsnapshot251 37 2 2 /var/tmp/lo251.31\n'
             'list251 4\n/mnt/pipewake/libuno_sal.so.3\n/mnt/libreoffice/program/libsofficeapp.so\n'
             '/mnt/libreoffice/program/../program/libsclo.so\n'
             '/mnt/libreoffice/program/libxmlsecurity.so\nend251 37\n')
    same = 'snapshot251 37 3 3 /var/tmp/lo251.31\nsame251 4\nend251 37\n'
    last = first[first.index('snapshot251'):].replace('2 2 /','4 5 /').replace(
        'libxmlsecurity','libsstgrid')
    done = 'stopped251 37\ndone251 calc-reopen\n'
    good = first+same+last+done
    trace.write_text(good)
    sample = snapshots(base,'calc',complete=True)
    assert len(sample)==3 and sample[0][-1]==sample[1][-1]
    # Keep factory launches distinguishable even with an identical sequence
    # of mounted providers. The actual launch and marker must agree.
    new = base.with_name('calc-new')
    for suffix in ('.maps','.txt','.offsets','.log'):
        new.with_suffix(suffix).write_bytes(base.with_suffix(suffix).read_bytes().replace(
            b'calc-reopen',b'calc-new'))
    log = new.with_suffix('.log')
    raw = log.read_bytes()+b'begin 600 calc-new.vmstat\r\n'
    for target in (b'ods',b'private:factory/sdraw',b'private:factory/scalc?slot=1'):
        log.write_bytes(raw.replace(b' ods ',b' '+target+b' '))
        try:
            snapshots(new,'calc',complete=True)
        except ValueError:
            continue
        raise AssertionError(target)
    log.write_bytes(raw.replace(b' ods ',b' private:factory/scalc '))
    assert [s[2] for s in snapshots(new,'calc',complete=True)] == ['calc-new']*3
    package = dict.fromkeys(sample[0][-1]|sample[2][-1])
    changes = events(sample,package)
    assert changes['libxmlsecurity.so']==[2,1,1,'1-1@calc-reopen','3-4@calc-reopen']
    assert changes['libsstgrid.so']==[1,1,0,'3-4@calc-reopen','-']
    assert events(sample+sample,package)['libxmlsecurity.so'][:3]==[4,2,2]
    for bad in [same+done, first+done.split('\n',1)[1], first+same.replace('31','32')+done,
                first+same.replace('4','5')+done, good.replace('list251 4','list251 3'),
                good.replace('libxmlsecurity','libsclo'),good.replace('mounted251 37','mounted251 73'),
                good.replace('pipewake','old'),good.replace('libuno_sal','libsstgrid'),
                good.replace('stopped251 37','stopped251 38'),good.replace('list251','same251'),
                first.split('list251',1)[0]+'same251 4\nend251 37\n'+done]:
        trace.write_text(bad)
        try:
            snapshots(base,'calc',complete=True)
        except ValueError:
            continue
        raise AssertionError(bad)


def guest_loop(root):
    # Keep the loop, filename handling and serial encoding intact. Replace
    # only Solaris process discovery, timing and pldd with deterministic input.
    import ast
    import subprocess
    script = Path(__file__).with_name('provider-libraries251.ksh').read_text()
    keyboard = ast.parse(Path(__file__).with_name('keys.py').read_text())
    keys, = [ast.literal_eval(n.value) for n in keyboard.body if isinstance(n,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id=='k' for t in n.targets)]
    assert all(c.isalnum() or c in keys for c in script)
    assert max(map(len,script.splitlines()))<255
    body = script[script.index('echo mounted251'):]
    body = body.replace('while kill -0 $id 2>/dev/null','while test "$i" -le 3')
    body = body.replace('/usr/proc/bin/pldd $id','cat fixture$i').replace('sleep 7','i=$((i+1))')
    data = ('37: /mnt/libreoffice/program/soffice.bin\n/usr/lib/libc.so.1\n'
            '/mnt/libreoffice/program/libsofficeapp.so\n/mnt/pipewake/libuno_sal.so.3\n'
            '/mnt/libreoffice/program/../program/libsclo.so\n')
    for i in range(1,4):
        (root/f'fixture{i}').write_text(data+('/mnt/libreoffice/program/libxmlsecurity.so\n' if i==3 else ''))
    (root/'process.log').write_text('header\nsample\n')
    output = subprocess.check_output(['/bin/ksh','-ec',
        'id=37;dir=/var/tmp/lo251.31;i=1\n'+body],cwd=root,text=True)
    assert output.count('list251 ')==2 and output.count('same251 3')==1
    base = root/'calc-reopen'
    base.with_suffix('.maps').write_text(output+'done251 calc-reopen\n')
    samples = snapshots(base,'calc',complete=True)
    assert len(samples)==3 and samples[2][-1]-samples[0][-1]=={'libxmlsecurity.so'}


with TemporaryDirectory() as root:
    base = Path(root)
    test(base/'calc-reopen')
    mounted(base/'calc-reopen')
    guest_loop(base)
print('Host ksh observer loop and compressed mounted lists passed')


def page_windows(base):
    api = runpy.run_path(str(Path(__file__).with_name('page-window251.py')))
    windows = api['windows']
    trace = base.with_suffix('.maps')
    zero = ' 0 0 0 0' * 7
    good = ('pages251 37 4096\n'
            f'window251 0 1 0 10 6 6 6 0 4 4 4 0{zero}\n'
            f'window251 1 3 0 10 6 3 2 0 4 2 1 1{zero}\n'
            'stopped251 37 2\ndone251 calc-reopen\n')
    trace.write_text(good)
    rows = windows(base,'calc')
    assert len(rows)==9 and rows[0][4:]==('desktop',24,12,8,0)
    assert rows[1][4:]==('calc',16,8,4,4)
    distinct = good.replace('0 1 0 10','0 194 0 10').replace('1 3 0 10','1 199 0 10')
    trace.write_text(distinct.replace('6 3 2 0','6 0 2 0').replace('4 2 1 1','4 0 1 1'))
    row = windows(base,'calc')[0]
    assert row[2:] == (0,5000000000,'desktop',24,'NA',8,0)
    aliases = {('p',44):{'/export/home/lo37/libreoffice/program/soffice.bin'},
               ('u',51):{'/usr/lib/libc.so.1'},('p',51):{'/export/home/cde/lib/libXm.so.3'}}
    extended = good.replace('pages251 37 4096','pages-by-file251 37 4096\nanchors251 44 51')
    extended = extended.replace('window251 1 3 0 10','file251 1 6 p 51 1 0\n'
                                'file251 1 6 u 51 2 1\nwindow251 1 3 0 13')
    extended = extended.replace('4 2 1 1'+zero, '4 2 1 1'+' 0 0 0 0'*4+' 3 2 3 1'+' 0 0 0 0'*2)
    trace.write_text(extended)
    detail = []
    assert windows(base,'calc',aliases,detail)[6][7:] == (12,4)
    assert len(detail)==2 and detail[0][-1].endswith('/libXm.so.3')
    assert detail[1][-1].endswith('/libc.so.1')
    aliases['u',51].add('/usr/lib/libc.so')
    mixed = extended.replace('6 u 51 2 1', '6 u 51 1 1\nfile251 1 7 u 51 1 0')
    mixed = mixed.replace(' 3 2 3 1 0 0 0 0', ' 2 2 2 1 1 0 1 0')
    trace.write_text(mixed)
    ranked = list(api['owners'](base,'calc',aliases))
    assert [row[4:8] for row in ranked] == [
        (24,8,'group',0), (24,8,'u',51), (24,4,'group',0), (24,4,'p',51)]
    assert ranked[1][-1] == '/usr/lib/libc.so|/usr/lib/libc.so.1'
    for before,after in [('44 51','45 51'),('6 p 51','6 - 51'),
                         ('file251 1','file251 2'),('6 p 51 1 0','6 p 51 2 0'),
                         ('file251 1 6 u 51 2 1\n','')]:
        trace.write_text(extended.replace(before,after))
        try:
            windows(base,'calc',aliases,[])
        except ValueError:
            continue
        raise AssertionError(before)
    for before,after in [('1 3 0 10','1 13 0 10'),('37 4096','38 4096'),('37 4096','37 0'),('1 3 0 10','1 1 0 10'),
                         ('1 3 0 10','2 3 0 10'),('1 3 0 10','1 3 0 11'),
                         ('6 3 2 0','6 3 7 0'),('4 2 1 1','4 0 0 0'),
                         ('4 2 1 1','4 2 1'),('37 2\n','37 3\n'),('done251','')]:
        trace.write_text(good.replace(before,after))
        try:
            windows(base,'calc')
        except ValueError:
            continue
        raise AssertionError(before)


with TemporaryDirectory() as root:
    base = Path(root)/'calc-reopen'
    test(base)
    page_windows(base)
print('Page interval baseline, PID, time, totals and incomplete trace checks passed')
