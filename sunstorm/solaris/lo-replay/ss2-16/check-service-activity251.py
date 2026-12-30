# SPDX-License-Identifier: MPL-2.0
"""Exercise service reporting with diagnostic and invalid launch records."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
activity = runpy.run_path(str(here/'service-activity251.py'))
report = activity['report']
edits = activity['providers']['phase']['edits']


def test(base, app, mode):
    tags = [mode]
    if mode == 'open':
        tags.extend([*edits[app],'home','down','back','save'])
    elif mode == 'reopen' and app=='writer':
        tags.append('end')
    header = 'epoch rssKiB virtKiB brkKiB userMs sysMs minor major\n'
    rows = ''
    log = ''
    offsets = ''
    n = 0
    for tag in tags + ['exit']:
        for _ in range(3):
            n += 1
            rows += f'{n} 1 1 1 1 1 1 1\n'
            log += f'watch251 {n}\r\n'
        if tag != 'exit':
            offsets += f'{app}-{tag} {len(log)}\n'
    suffix = {'calc':'ods','writer':'odt','draw':'odg'}[app]
    route = 'private:factory/s'+app if mode=='new' else suffix
    log += f'launch251 --norestore fresh {route} 123 private\r\nbegin 600 test.vmstat\r\n'
    base.with_suffix('.offsets').write_text(offsets)
    base.with_suffix('.txt').write_text(header+rows)
    events = ('uno251 1 plain test.Service\nuno251 2 returned test.Service\n'
              'uno251 tick 1\nuno251 tick 2\nuno251 tick 3\n'
              'uno251 3 reuse test.Service\nuno251 4 returned test.Service\n'
              + ''.join(f'uno251 tick {k}\n' for k in range(4,n)) +
              'uno251 5 args animcore::Test (service)\nuno251 6 empty animcore::Test (service)\n'
              f'uno251 end 6\nuno251 tick {n}\n')
    path = base.with_suffix('.log')
    path.write_text(log+events)
    _, first, boundary, last = list(report(base))
    assert first == f'{app}\t{mode}\t{mode}\ttest.Service\t1\t0\t0\t1\t0'
    assert boundary.endswith('\tboundary\ttest.Service\t0\t0\t1\t1\t0')
    assert last.endswith('\texit\tanimcore::Test (service)\t0\t1\t0\t0\t1')
    for wrong in ('', events[:-10], events+events, events.replace('end 6','end 5'),
                  events.replace('1 plain','1 returned'),events.replace('2 returned','3 returned'),
                  events.replace('tick 3','tick 6'),events.replace('plain','invalid'),
                  events.replace('2 returned test.Service\nuno251 tick', '2 returneduno251 tick'),
                  events.replace('test.Service','file:///tmp/path'),events+'uno251 invalid\n'):
        path.write_text(log+wrong)
        try:
            list(report(base))
        except ValueError:
            continue
        raise AssertionError(wrong)


with tempfile.TemporaryDirectory() as folder:
    vm = Path(folder)
    # Simulate an independent sampler appending immediately after every
    # write. Even the longest label must remain one complete record.
    exe = vm/'emit'
    subprocess.run(['c++','-std=c++17','-x','c++','-','-I',here.parent/'media251','-o',exe],
                   check=True, text=True, input=r'''
#include <mutex>
#include <string>
#include <unistd.h>
#include <cerrno>
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const { return empty(); }
    int getLength() const { return size(); }
};
static std::string output;
static int calls;
static ssize_t append251(int fd, const void* data, size_t size) {
    if (fd != STDERR_FILENO) return -1;
    if (!calls++) { errno = EINTR; return -1; }
    output.append(static_cast<const char*>(data),size);
    output += "uno251 tick " + std::to_string(calls-1) + "\n";
    return size;
}
#define write append251
#include <service-activity251.inc>
#undef write
int main() {
    setenv("SST251_UNO","1",1);
    OUString name(255,u'A');
    serviceActivity251("reuse",&name);
    serviceActivity251("returned",&name);
    serviceActivity251("end");
    std::string label(255,'A');
    return output != "uno251 1 reuse " + label + "\nuno251 tick 1\nuno251 2 returned "
        + label + "\nuno251 tick 2\nuno251 end 2\nuno251 tick 3\n";
}
''')
    subprocess.run([exe], check=True)
    (vm/'test-mode.txt').write_text('ram_MiB=64\n')
    cost = runpy.run_path(str(here/'compare-cost251.py'))['require_uninstrumented']
    cost(vm)
    for app in edits:
        where = vm/('results' if app=='calc' else 'warm-'+app)
        where.mkdir()
        for suffix in ('open.log','reopen.uno.tsv','new.log'):
            evidence = where/(app+'-'+suffix)
            evidence.write_text('uno251 tick 1\r\n' if suffix.endswith('.log') else '')
            try:
                cost(vm)
            except ValueError as exc:
                assert 'service tracing' in str(exc)
            else:
                raise AssertionError(evidence)
            evidence.unlink()
        cost(vm)
        for mode in ('new','open','reopen'):
            test(Path(folder)/(app+'-'+mode),app,mode)
print('Service intervals, result accounting and malformed traces checked for nine launches')
