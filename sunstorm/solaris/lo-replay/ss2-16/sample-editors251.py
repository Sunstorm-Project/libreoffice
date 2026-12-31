# SPDX-License-Identifier: MPL-2.0
"""Measure initial open, edit, toolbar save and close on a clean disposable guest.

By default sample only the initial process, verify the returned archive,
reopen and require the same bytes. The separate --calc-reopen mode
samples only the second process alongside the grid observation.
"""
import argparse
import json
from pathlib import Path
import re
import runpy
import time

here=Path(__file__).resolve().parent
large=runpy.run_path(str(here/'exercise-large-writer251.py'))
docs=large['docs']
header=b'epoch rssKiB virtKiB brkKiB userMs sysMs minor major\n'


def launch_record(raw,app,expected):
    lines=[line for line in raw.splitlines() if line.startswith(b'launch251')]
    if len(lines)!=1:
        raise ValueError(('expected one launcher record',lines))
    ext=docs['exts'][app].encode()
    match=re.fullmatch(rb'launch251 --norestore fresh '+ext+rb' ([1-9][0-9]*) (private|system)',lines[0])
    if not match or match[2].decode()!=expected:
        raise ValueError(('unexpected launch policy',lines,app,expected))
    return dict(pid=int(match[1]),egd_mode=expected)


class Measured(docs['Documents']):
    sample_reopen=False
    egd_mode='private'

    def disk(self):
        self.monitor.sendall(b'info blockstats\n')
        return large['counters'](large['receive'](self.monitor))

    def open_file(self,step,command,*,timeout=120):
        if step=='initial':
            # The Solaris terminal split the combined setup and launch at
            # the trailing uuencode argument once service policy was added.
            prepare,launch=command.rsplit(' && /bin/ksh ',1)
            offset=(self.vm/'serial.log').stat().st_size
            self.shell(prepare+' && echo prepared251 >/dev/cua/a','prepare')
            deadline=time.monotonic()+12
            while b'prepared251' not in (self.vm/'serial.log').read_bytes()[offset:].splitlines():
                if time.monotonic()>=deadline:
                    raise ValueError('document preparation not acknowledged')
                time.sleep(.2)
            command='/bin/ksh '+launch
        if step==('reopen' if self.sample_reopen else 'initial'):
            # A fast reopen can close before the launcher's foreground
            # vmstat finishes. Solaris ksh then loses the completed child
            # and wait returns 127. Use the same direct wait as the large
            # Writer sampler. Keep the original first-open run comparable.
            mode='SST251_PARENT_VMSTAT=1 ' if self.sample_reopen else ''
            command='env SST251_SAMPLE_1S=1 SST251_PHASE_MARKS=1 '+mode+command
        # Pass the same explicit policy on both launches. In a measured
        # command this assignment is part of env's argument list.
        launcher='/bin/ksh /mnt/office-run.sh '
        if command.count(launcher)!=1:
            raise ValueError('expected one editor launcher')
        command=command.replace(launcher,'SST251_EGD_MODE='+self.egd_mode+' '+launcher)
        if len(command)>=256:
            raise ValueError('launch exceeds Solaris terminal input limit')
        if not self.sample_reopen and step=='initial':
            self.before=self.disk()
            self.start=time.monotonic()
        return super().open_file(step,command,timeout=timeout)

    def before_submit(self,step):
        if self.sample_reopen and step=='reopen':
            self.before=self.disk()
            self.start=time.monotonic()

    def grid_counters(self):
        # Watch marks are guest sample numbers, not host elapsed seconds.
        # Anchor the screen to the latest complete line we actually saw.
        with (self.vm/'serial.log').open('rb') as stream:
            stream.seek(self.offset)
            numbers=re.findall(rb'(?m)^watch251 (\d+)\r?\n',stream.read())
        return dict(sample=int(numbers[-1]) if numbers else 0,
                    elapsed=time.monotonic()-self.start,
                    disk={k:v-self.before[k] for k,v in self.disk().items()})

    def close_file(self,name,*,timeout=70):
        data=super().close_file(name,timeout=timeout)
        if name==('returned' if self.sample_reopen else 'saved'):
            self.elapsed=time.monotonic()-self.start
            self.delta={k:v-self.before[k] for k,v in self.disk().items()}
            raw=(self.vm/'serial.log').read_bytes()[self.offset:]
            self.launch=launch_record(raw,self.app,self.egd_mode)
            (self.folder/'launch.log').write_bytes(raw)
            self.marks=list(map(int,re.findall(rb'(?m)^watch251 (\d+)\r?$',raw)))
            self.collect(self.seen)
        return data

    def collect(self,seen):
        if not docs['terminal'](self.shot('collect')):
            raise ValueError('expected terminal')
        log=self.vm/'serial.log'
        offset=log.stat().st_size
        # Use the same monitor as the editor driver. The SS2 accepts
        # a single active connection for both keyboard and disk counters.
        self.shell('cat /var/tmp/lo251.*/process.log >/dev/cua/a','read-samples')
        self.shell('echo sampledone >/dev/cua/a','end-samples')
        time.sleep(3)
        raw=log.read_bytes()[offset:].replace(b'\r',b'')
        if not raw.endswith(b'sampledone\n'):
            raise ValueError('missing end of sampling tables')
        prefix,*tables=raw[:-len(b'sampledone\n')].split(header)
        fresh=set(tables)-seen
        if prefix.strip() or len(fresh)!=1 or len(tables)!=len(seen)+1 or not seen.issubset(tables):
            raise ValueError('expected one new sample table')
        table,=fresh
        (self.folder/'process.log').write_bytes(header+table)
        rows=[tuple(map(int,line.split())) for line in table.strip().splitlines()]
        if len(rows)<2 or any(len(row)!=8 for row in rows) or self.marks!=list(range(1,len(rows)+1)):
            raise ValueError('incomplete sampling')
        if any(a[0]>=b[0] or any(x>y for x,y in zip(a[4:],b[4:])) for a,b in zip(rows,rows[1:])):
            raise ValueError('nonmonotonic counters')
        result=dict(app=self.app,package=self.evidence.package,samples=len(rows),launch=self.launch,
                    through_last_user_ms=rows[-1][4],through_last_sys_ms=rows[-1][5],
                    peak_rss_KiB=max(r[1] for r in rows),major=rows[-1][7],
                    elapsed_including_input_and_waits=self.elapsed,guest_disk=self.delta)
        if self.sample_reopen:
            result['phase']='reopen'
            result['elapsed_from_submit']=result.pop('elapsed_including_input_and_waits')
            result['checkpoints']=grid_checkpoints(self.folder,rows)
        (self.folder/'sample.json').write_text(json.dumps(result)+'\n')
        print(result,flush=True)
        seen.add(table)


def grid_checkpoints(folder,rows):
    frames=[json.loads(s) for s in (folder/'grid.jsonl').read_text().splitlines()]
    if not frames or any(not 0<=f['sample']<=len(rows) for f in frames):
        raise ValueError('invalid grid sample index')
    for a,b in zip(frames,frames[1:]):
        if (b['sample']<a['sample'] or b['elapsed']<=a['elapsed'] or
                any(b['disk'][k]<v for k,v in a['disk'].items())):
            raise ValueError('unordered grid counters')
    result={}
    for name,match in [('observation_start',lambda f:True),
                       ('window',lambda f:f.get('maximized',False)),
                       ('blank_client',lambda f:f.get('blank',False)),
                       ('grid',lambda f:f['cols'] or f['rows']),
                       ('lines',lambda f:f['rows']==41 and f['other_cols']==12 and
                        (f['cols']==13 or f['guide']==317)),
                       ('cells',lambda f:f['rows']==41 and f['ink']==117 and f['cols']>=12),
                       ('guide',lambda f:f['guide']==317 and f['cols']==12)]:
        frame=next((f for f in frames if match(f)),None)
        if frame is None:
            continue
        point=dict(frame)
        n=point['sample']
        if n:
            point['process']=dict(zip(header.decode().split(),rows[n-1],strict=True))
        result[name]=point
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calc-reopen',action='store_true')
    parser.add_argument('--egd-mode',choices=('private','system'),default='private',
                        help='require the selected entropy service in the launcher record')
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    args.output.mkdir()
    seen=set()
    for app in (('calc',) if args.calc_reopen else ('calc','draw','writer')):
        desk=Measured(args.vm,app,args.output/app)
        desk.egd_mode=args.egd_mode
        desk.grid_trace=desk.sample_reopen=args.calc_reopen
        with desk.monitor:
            desk.evidence=docs['tools']['Evidence'](desk.folder,args.inventory,args.vm,app,args.receipt)
            desk.icons=args.icons
            desk.seen=seen
            desk.run_document()
