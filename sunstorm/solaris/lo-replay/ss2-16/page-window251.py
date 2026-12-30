# SPDX-License-Identifier: MPL-2.0
"""Report intervals of observed Solaris reference bits on a diagnostic guest."""
from pathlib import Path
import runpy
import sys

launch = runpy.run_path(str(Path(__file__).with_name('provider-libraries251.py')))['launch']
groups = ('desktop','calc','writer','draw','brk','stack','other_exec','other_write','other')


def windows(base, app):
    pid, samples, _, _ = launch(base, app)
    lines = base.with_suffix('.maps').read_text().splitlines()
    if len(lines) < 5 or lines[-1] != 'done251 '+base.name:
        raise ValueError('truncated page capture')
    start, owner, page = lines[0].split()
    if start != 'pages251' or owner != pid or int(page) not in (4096,8192):
        raise ValueError('unexpected page size or PID')
    rows = lines[1:-2]
    if lines[-2] != f'stopped251 {pid} {len(rows)}':
        raise ValueError('page observer did not exit cleanly')
    # On 2.5.1 pr_tstamp is in a different clock domain from time(0).
    # Bound the elapsed span by the independently sampled process lifetime.
    origin = previous = None
    hardware = False
    editor = False
    result = []
    for seq, line in enumerate(rows):
        name, *fields = line.split()
        index, sec, ns, pages, *counts = map(int,fields)
        stamp = sec * 10**9 + ns
        if (name != 'window251' or seq != index or not 0 <= ns < 10**9
                or sec < 0
                or len(counts) != 4*len(groups) or sum(counts[::4]) != pages
                or counts[0] <= 0 or min(counts) < 0):
            raise ValueError(('invalid page window',line))
        if origin is None:
            origin = stamp
        if stamp - origin > (samples[-1][0] - samples[0][0] + 2) * 10**9:
            raise ValueError('page interval exceeds watch lifetime')
        if previous is not None and stamp <= previous:
            raise ValueError('nonmonotonic page timestamps')
        for i, group in enumerate(groups):
            total, mapped, referenced, modified = counts[4*i:4*i+4]
            if max(mapped,referenced,modified) > total:
                raise ValueError(('invalid page counts',group))
            if previous is not None:
                hardware |= mapped > 0
                editor |= group == app and referenced > 0
                result.append((base.name,index,previous-origin,stamp-origin,group,
                               *(n*(int(page)//1024) for n in (total,mapped,referenced,modified))))
        previous = stamp
    if not editor:
        raise ValueError('no editor references after baseline')
    # An entirely clear PG_HWMAPPED stream with positive RSS is not a
    # measurement of zero resident memory. Never synthesize it from RSS.
    if not hardware:
        return [(*row[:6], 'NA', *row[7:]) for row in result]
    return result


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--check':
        windows(Path(sys.argv[2]),sys.argv[3])
    else:
        root, = map(Path,sys.argv[1:])
        print('launch','interval','start_ns','end_ns','group','virtual_KiB','mapped_KiB',
              'referenced_KiB','modified_KiB',sep='\t')
        for app, folder in [('calc','results'),('writer','warm-writer'),('draw','warm-draw')]:
            for mode in ('open','reopen'):
                for row in windows(root/folder/f'{app}-{mode}',app):
                    print(*row,sep='\t')
