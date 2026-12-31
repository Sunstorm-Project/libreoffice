# SPDX-License-Identifier: MPL-2.0
"""Measure initial open, edit, toolbar save and close on a clean disposable guest.

Only the initial process is sampled. Verify the returned archive, reopen
without a sampler and require the same bytes. Use the same editor order
and the same 64 MiB machine profile on both runs.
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


class Measured(docs['Documents']):
    def disk(self):
        self.monitor.sendall(b'info blockstats\n')
        return large['counters'](large['receive'](self.monitor))

    def open_file(self,step,command,*,timeout=120):
        if step=='initial':
            prepare,launch=command.rsplit(' && /bin/ksh ',1)
            self.shell(prepare,'prepare')
            command='env SST251_SAMPLE_1S=1 SST251_PHASE_MARKS=1 /bin/ksh '+launch
            self.before=self.disk()
            self.start=time.monotonic()
        return super().open_file(step,command,timeout=timeout)

    def close_file(self,name,*,timeout=70):
        data=super().close_file(name,timeout=timeout)
        if name=='saved':
            self.elapsed=time.monotonic()-self.start
            self.delta={k:v-self.before[k] for k,v in self.disk().items()}
            raw=(self.vm/'serial.log').read_bytes()[self.offset:]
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
        result=dict(app=self.app,package=self.evidence.package,samples=len(rows),
                    through_last_user_ms=rows[-1][4],through_last_sys_ms=rows[-1][5],
                    peak_rss_KiB=max(r[1] for r in rows),major=rows[-1][7],
                    elapsed_including_input_and_waits=self.elapsed,guest_disk=self.delta)
        (self.folder/'sample.json').write_text(json.dumps(result)+'\n')
        print(result,flush=True)
        seen.add(table)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    args.output.mkdir()
    seen=set()
    for app in ('calc','draw','writer'):
        desk=Measured(args.vm,app,args.output/app)
        with desk.monitor:
            desk.evidence=docs['tools']['Evidence'](desk.folder,args.inventory,args.vm,app,args.receipt)
            desk.icons=args.icons
            desk.seen=seen
            desk.run_document()
