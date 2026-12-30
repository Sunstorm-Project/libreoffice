"""Compare two complete marked SS2 runs, with UFS file attribution per operation."""
import argparse
from collections import Counter
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
traffic = runpy.run_path(str(here/'suite-traffic251.py'))
cost = runpy.run_path(str(here/'phase-cost251.py'))
suite = runpy.run_path(str(here/'compare-suite251.py'))
apps = tuple(suite['apps'])
MiB = 1048576


def require_uninstrumented(vm):
    # The archive may omit large execution traces. Older captures lack the label.
    mode = (vm/'test-mode.txt').read_text().splitlines()
    traces = ('text-profile251.json', 'phase52', 'tags52', 'blocks52', 'visits327', 'reads329')
    # A capture can be archived without the derived tables. Refuse the
    # raw service trace too, including an interrupted diagnostic run.
    for app,(folder,_,_) in suite['apps'].items():
        for launch in ('open','reopen','new'):
            base = vm/folder/(app+'-'+launch)
            log = base.with_suffix('.log')
            if base.with_suffix('.uno.tsv').exists() or (log.is_file() and
                    any(line.startswith(b'uno251 ') for line in log.read_bytes().splitlines())):
                raise ValueError((vm,'service tracing cannot be used for cost comparisons'))
    # The separate Solaris pldd sampler starts after boot and has its
    # own per-launch records. Never price its process stops as UI work.
    if any((vm/folder/(app+'-'+mode_name+'.maps')).exists()
           for app,(folder,_,_) in suite['apps'].items() for mode_name in ('open','reopen')):
        raise ValueError((vm,'provider sampling cannot be used for cost comparisons'))
    if any(line.startswith('instrumentation=') for line in mode) or any(
            (vm/name).exists() for name in traces):
        raise ValueError((vm, 'instrumented execution cannot be used for cost comparisons'))


def measure(vm, blockmap, *, exit_samples=None, curve_ram=16, requests=None):
    require_uninstrumented(vm)
    suite['policy']['batch'](vm,suite['apps'])
    counters = suite['counters'](vm, curve_ram=curve_ram)
    extents = traffic['extents'](blockmap, False)
    names = {}
    for row in blockmap.read_text().splitlines():
        start, _, _, name = row.split('\t', 3)
        names[int(start)] = name
    files = [(a, b, names[a]) for a, b, _ in extents]
    def request(tag, offset, size):
        # Omit boot and gaps between editors, as for the byte totals.
        if not tag.endswith('-open-start'):
            requests[size] += 1

    reads = {}
    traffic['report'](vm, files, apps, False, emit=False,
                      on_checkpoint=reads.__setitem__, on_request=request if requests is not None else None)
    result = {}

    def add(tag, first, last, rss, brk, cpu, minor, major, read, written):
        if tag in result or sum(reads[tag].values()) != read:
            raise ValueError((vm, tag, 'inconsistent disk counts'))
        result[tag] = (reads[tag], written, cpu, major, rss, brk)

    for app in apps:
        for mode in ('open', 'reopen'):
            cost['report'](vm, app, mode, marked=True, emit=add, exit_samples=exit_samples)
        start = counters[app+'-open-exit']
        tag = app+'-reopen-start'
        delta = [b-a for a,b in zip(start,counters[tag])]
        add(tag, 0, 0, 0, 0, 0, 0, 0, *delta[:2])
    if set(result) != set(counters)-{app+'-open-start' for app in apps}:
        raise ValueError('missing operation')
    return {tag: result[tag] for tag in counters if tag in result}


def combine(rows):
    files = Counter()
    for row in rows:
        files.update(row[0])
    return (files, *(sum(row[i] for row in rows) for i in (1,2,3)),
            *(max(row[i] for row in rows) for i in (4,5)))


def delta(a,b):
    diff = b[0].copy()
    diff.subtract(a[0])
    return diff


def metrics(row):
    files, writes, cpu, major, rss, brk = row
    return (sum(files.values())/MiB, files['[swap]']/MiB, writes/MiB, cpu/1000, major, rss, brk)


def summary(key, a, b):
    before, after = metrics(a), metrics(b)
    changes = [y-x for x,y in zip(before,after)]
    print(key, *(f'{v:+.3f}' for v in changes[:4]), *(f'{v:+d}' for v in changes[4:]), sep='\t')


def rank(label, diff):
    for direction, sign in [('increased',1), ('decreased',-1)]:
        selected = sorted((k for k in diff if sign*diff[k]>0), key=lambda k:(-sign*diff[k], k))
        for name in selected[:5]:
            print(label, direction, f'{diff[name]/MiB:+.3f}', name, sep='\t')


def breakdown(run):
    groups = {key: [] for key in ('startup', 'interaction', 'save', 'shutdown', 'between')}
    for tag, row in run.items():
        operation = tag.split('-', 1)[1]
        if operation == 'reopen-start':
            key = 'between'
        elif operation.endswith('-exit'):
            key = 'shutdown'
        elif operation in ('open', 'reopen'):
            key = 'startup'
        elif operation == 'save':
            key = 'save'
        else:
            key = 'interaction'
        groups[key].append(row)
    totals = {key: combine(rows) for key, rows in groups.items()}
    if combine(list(totals.values())) != combine(list(run.values())):
        raise ValueError('phase totals disagree')
    totals['active'] = combine([totals[k] for k in ('startup', 'interaction', 'save')])
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('reference','reference_map','candidate','candidate_map'):
        parser.add_argument(key, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--maximized', action='store_true',
                      help='check both qualification runs against maximized probes')
    mode.add_argument('--maximized-ui-reference', type=Path,
                      help='compare a legacy reference with a maximized candidate using a 64 MiB frame control')
    parser.add_argument('--historical-package',type=Path,
                        help='verify a pre-policy fixed-switch reference against the installed package')
    args = parser.parse_args()
    ui = args.maximized_ui_reference
    maximized = args.maximized or ui is not None
    suite['compare'](args.reference, args.candidate, ui, maximized, args.historical_package)
    suite['check_render'](args.reference, args.maximized)
    if ui is not None:
        suite['check_render'](ui, True)
    suite['check_render'](args.candidate, maximized)
    coverage = []
    for role, vm, blockmap in (('reference', args.reference, args.reference_map),
                               ('candidate', args.candidate, args.candidate_map)):
        samples = []
        requests = Counter()
        result = measure(vm, blockmap, exit_samples=lambda *row: samples.append(row), requests=requests)
        if sum(size * count for size, count in requests.items()) != sum(sum(r[0].values()) for r in result.values()):
            raise ValueError((vm, 'request sizes differ from measured traffic'))
        span = suite['policy']['advice_batch'](vm, suite['apps'])
        modules = suite['policy']['module_batch'](vm, suite['apps'])
        print(role, 'EGD service', suite['policy']['records'](vm,suite['apps'])[1])
        print(role, 'module_advice_bytes', sorted(modules.items()))
        print(role, 'execAdvice251_bytes', span, 'read_requests', sum(requests.values()),
              'bytes:count', *(f'{k}:{v}' for k,v in sorted(requests.items())))
        coverage.append((role, result, samples))
    a, b = (entry[1] for entry in coverage)
    if list(a) != list(b):
        raise ValueError('different operation sequences')
    print('candidate minus reference. Reads and writes cover the guest. CPU and peaks cover the application.')
    print('operation\tread_MiB\tswap_read_MiB\twrite_MiB\tCPU_s\tmajor\tRSS_KiB\tbrk_KiB')
    for key in a:
        summary(key,a[key],b[key])
    for app in apps:
        rows = [[run[k] for k in run if k.startswith(app+'-')] for run in (a,b)]
        summary(app, *(combine(r) for r in rows))
    totals = [combine(list(run.values())) for run in (a,b)]
    summary('suite', *totals)
    before, after = breakdown(a), breakdown(b)
    for key in before:
        summary(key, before[key], after[key])
    print('candidate\tread_MiB\tswap_read_MiB\twrite_MiB\tCPU_s\tmajor\tRSS_KiB\tbrk_KiB')
    for key, row in after.items():
        values = metrics(row)
        print(key, *(f'{v:.3f}' for v in values[:4]), *values[4:], sep='\t')
    print('scope\tdirection\tread_MiB\tfile')
    rank('suite', delta(*totals))
    for key in before:
        rank(key, delta(before[key], after[key]))
    for key in sorted(a, key=lambda k:metrics(b[k])[0]-metrics(a[k])[0], reverse=True)[:3]:
        if metrics(b[key])[0] > metrics(a[key])[0]:
            rank(key,delta(a[key],b[key]))
    print('Exit process counters end at last poll. Host intervals include automation waits.')
    print('run\texit\tsamples\thost_interval_s\tguest_span_s\tvirt_delta_KiB\tlast_interval_major')
    for role, _, samples in coverage:
        for tag, count, host, guest, virt, faults in samples:
            print(role, tag, count, f'{host:.3f}', guest, virt, faults, sep='\t')


if __name__ == '__main__':
    main()
