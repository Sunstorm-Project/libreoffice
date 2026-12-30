# SPDX-License-Identifier: MPL-2.0
"""Check periodic Solaris pldd snapshots against launch and sampler records."""
from pathlib import Path
import posixpath
import re
import runpy
import sys

here = Path(__file__).resolve().parent
plan = runpy.run_path(str(here.parent/'media251/provider-split251.py'))
phase = runpy.run_path(str(here/'phase-cost251.py'))
editors = {'calc':'libsclo.so','writer':'libswlo.so','draw':'libsdlo.so'}


def mounted(lines, pid):
    # Expand only complete samples. Each full list is an independent
    # observation. A repeat refers to the preceding list in this PID.
    header = re.fullmatch(r'mounted251 (\d+) (/var/tmp/lo251\.\d+)',lines[0])
    if not header or header[1]!=pid or lines[-1]!='stopped251 '+pid:
        raise ValueError('incomplete mounted library observation')
    folder = header[2]
    result = []
    previous = None
    i = 1
    while i<len(lines)-1:
        start = lines[i]
        if not start.startswith('snapshot251 '+pid+' ') or not start.endswith(' '+folder):
            raise ValueError('observer directory or PID changed')
        record = re.fullmatch(r'(list|same)251 ([1-9]\d*)',lines[i+1])
        if not record:
            raise ValueError('missing library count')
        count = int(record[2])
        i += 2
        if record[1]=='list':
            previous = lines[i:i+count]
            i += count
            for raw in previous:
                path = Path(posixpath.normpath(raw.strip()))
                if not raw.strip().startswith('/mnt/') or not (
                    path==Path('/mnt/pipewake/libuno_sal.so.3') or
                    (path.parent==Path('/mnt/libreoffice/program') and '.so' in path.name
                     and path.name!='libuno_sal.so.3')):
                    raise ValueError(('unexpected mounted library',raw))
        if (not previous or len(previous)!=count or i>=len(lines)-1
                or lines[i]!='end251 '+pid):
            raise ValueError('incomplete library list')
        result.extend([start,*previous,lines[i]])
        i += 1
    return result


def launch(base, app):
    log = base.with_suffix('.log').read_bytes()
    pids = re.findall(rb'(?m)^launch251 \S+ \S+ \S+ (\d+) (?:system|private)\r*$',log)
    if len(pids)!=1:
        raise ValueError((base,'missing launch PID'))
    pid = pids[0].decode()
    samples = phase['counts'](base.with_suffix('.txt').read_text())
    if base.name==app+'-open':
        steps = ['open',*phase['edits'][app],'home','down','back','save']
    elif base.name==app+'-reopen':
        steps = ['reopen','end'] if app=='writer' else ['reopen']
    elif base.name==app+'-new':
        policy = runpy.run_path(str(here/'launch-policy251.py'))
        if policy['read'](base.with_suffix('.log'))[2]!='private:factory/s'+app:
            raise ValueError((base,'wrong factory request'))
        steps = ['new']
    else:
        raise ValueError((base,'unknown provider workload'))
    tags = [app+'-'+step for step in steps]
    points = phase['marked_points'](base,tags,len(samples))
    return pid, samples, tags, points


def snapshots(base, app, *, complete=False):
    pid, samples, tags, points = launch(base, app)
    trace = base.with_suffix('.maps').read_text().splitlines()
    if not trace or trace.pop()!='done251 '+base.name:
        raise ValueError((base,'missing end of mapping trace'))
    full = complete or (trace and trace[0].startswith('mounted251 '))
    if full:
        if not trace:
            raise ValueError('empty mounted trace')
        trace = mounted(trace,pid)
    result = []
    last = 0
    current = None
    for line in trace:
        if not line:
            continue
        if current is None:
            record = re.fullmatch(r'snapshot251 (\d+) (\d+) (\d+) /var/tmp/lo251\.\d+',line)
            if not record or record[1]!=pid:
                raise ValueError((base,'invalid snapshot',line))
            # The first line of process.log is the column header.
            start,stop = int(record[2])-1,int(record[3])-1
            if not last <= start <= stop <= len(samples) or start<1:
                raise ValueError((base,'invalid sample range',start,stop))
            current = set()
        elif line=='end251 '+pid:
            if 'libsofficeapp.so' not in current:
                raise ValueError((base,'no desktop adapter'))
            if full and 'libuno_sal.so.3' not in current:
                raise ValueError((base,'missing mounted SAL'))
            tag = next((key for key,(i,_) in zip(tags,points,strict=True) if i+1>=start),
                       base.name+'-exit')
            result.append((start,stop,tag,current))
            last = stop
            current = None
        else:
            path = Path(line.strip())
            if not path.is_absolute() or path.name in current:
                raise ValueError((base,'invalid library',line))
            current.add(path.name)
    if current is not None or not any(editors[app] in names for *_,names in result):
        raise ValueError((base,'no complete editor snapshot'))
    return result


def report(vm):
    if (vm/'test-mode.txt').read_text().splitlines()!=[
            'ram_MiB=64','role=ui-development','disk_bytes_per_second=4194304']:
        raise ValueError('requires 64 MiB SS2 development run at 4 MiB/s')
    providers = plan['inventory']()
    print('launch','first','last','next_checkpoint','editor','split_libraries',sep='\t')
    for app,editor in editors.items():
        folder = vm/('results' if app=='calc' else 'warm-'+app)
        for mode in ('open','reopen'):
            base = folder/(app+'-'+mode)
            for first,last,tag,names in snapshots(base,app):
                print(base.name,first,last,tag,editor in names,
                      ','.join(sorted(names & providers.keys())) or '-',sep='\t')


if __name__=='__main__':
    if sys.argv[1]=='--check':
        snapshots(Path(sys.argv[2]),sys.argv[3],complete=True)
    else:
        report(Path(sys.argv[1]))
