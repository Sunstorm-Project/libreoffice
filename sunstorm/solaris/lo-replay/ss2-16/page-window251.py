# SPDX-License-Identifier: MPL-2.0
"""Report intervals of observed Solaris reference bits on a diagnostic guest."""
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

launch = runpy.run_path(str(Path(__file__).with_name('provider-libraries251.py')))['launch']
groups = ('desktop','calc','writer','draw','brk','stack','other_exec','other_write','other')


def inventory(path):
    files = {}
    for line in path.read_text().splitlines():
        device, inode, name = line.split('\t')
        if device not in ('p','u') or int(inode) <= 0 or not name.startswith(
            '/usr/' if device=='u' else ('/export/home/lo37/','/export/home/cde/lib/')):
            raise ValueError(('invalid file identity',line))
        files.setdefault((device,int(inode)),set()).add(name)
    return files


def windows(base, app, files=None, detail=None):
    pid, samples, _, _ = launch(base, app)
    lines = base.with_suffix('.maps').read_text().splitlines()
    if len(lines) < 5 or lines[-1] != 'done251 '+base.name:
        raise ValueError('truncated page capture')
    start, owner, page = lines[0].split()
    by_file = start == 'pages-by-file251'
    if not (by_file or start == 'pages251') or owner != pid or int(page) not in (4096,8192):
        raise ValueError('unexpected page size or PID')
    if by_file:
        anchor, core, libc = lines[1].split()
        if anchor != 'anchors251' or min(int(core),int(libc)) <= 0:
            raise ValueError('missing anchor inodes')
        if files is not None:
            for key, path in [(('p',int(core)),'/export/home/lo37/libreoffice/program/soffice.bin'),
                              (('u',int(libc)),'/usr/lib/libc.so.1')]:
                if path not in files.get(key,()):
                    raise ValueError(('wrong backing disk',path))
    elif files is not None:
        raise ValueError('capture predates file attribution')
    rows = []
    pending = []
    for line in lines[2 if by_file else 1:-2]:
        if by_file and line.startswith('file251 '):
            _, index, group, mount, inode, refs, mods = line.split()
            index, group, inode, refs, mods = map(int,(index,group,inode,refs,mods))
            if (index != len(rows) or not index or not 6 <= group <= 8
                    or min(inode,refs,mods) < 0 or not (refs or mods)
                    or mount not in ('p','u','-') or (mount == '-') != (inode == 0)):
                raise ValueError(('invalid page owner',line))
            pending.append((group,mount,inode,refs,mods))
        else:
            rows.append((line,pending))
            pending = []
    if pending:
        raise ValueError('orphan file samples')
    if lines[-2] != f'stopped251 {pid} {len(rows)}':
        raise ValueError('page observer did not exit cleanly')
    # On 2.5.1 pr_tstamp is in a different clock domain from time(0).
    # Bound the elapsed span by the independently sampled process lifetime.
    origin = previous = None
    hardware = False
    editor = False
    result = []
    for seq, (line, owners) in enumerate(rows):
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
        if by_file and seq:
            totals = [[0,0] for _ in groups]
            for group, mount, inode, refs, mods in owners:
                totals[group][0] += refs
                totals[group][1] += mods
                if detail is not None:
                    names = files.get((mount,inode),())
                    label = '|'.join(sorted(names)) if names else 'unidentified'
                    detail.append((base.name,index,groups[group],mount,inode,
                                   refs*(int(page)//1024),mods*(int(page)//1024),label))
            for i in range(6,9):
                if totals[i] != counts[4*i+2:4*i+4]:
                    raise ValueError(('missing or duplicate mapping counts',seq,groups[i]))
        previous = stamp
    if not editor:
        raise ValueError('no editor references after baseline')
    # An entirely clear PG_HWMAPPED stream with positive RSS is not a
    # measurement of zero resident memory. Never synthesize it from RSS.
    if not hardware:
        return [(*row[:6], 'NA', *row[7:]) for row in result]
    return result


def owners(base, app, files):
    """Rank contributors within each interval. Never sum windows as unique pages."""
    detail = []
    summary = windows(base, app, files, detail)
    by_window = defaultdict(Counter)
    expected = Counter()
    times = {}
    for _, index, start, end, group, _, _, refs, _ in summary:
        times[index] = (start, end)
        expected[index] += refs
        if group in groups[:6]:
            by_window[index][('group', 0, group)] += refs
    for _, index, _, mount, inode, refs, _, paths in detail:
        # Fold executable and writable spans of the same file. Hard links
        # share one inventory entry, even when more than one name is known.
        by_window[index][(mount, inode, paths)] += refs
    for index, total in expected.items():
        counts = by_window[index]
        if sum(counts.values()) != total:
            raise ValueError(('unbalanced reference attribution', index))
        if not total:
            yield base.name, index, *times[index], 0, 0, '-', 0, 'no references'
        for (mount, inode, name), refs in counts.most_common():
            if refs:
                yield base.name, index, *times[index], total, refs, mount, inode, name


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--check':
        windows(Path(sys.argv[2]),sys.argv[3])
    else:
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument('root', type=Path)
        parser.add_argument('--inodes', type=Path)
        parser.add_argument('--owners', action='store_true')
        parser.add_argument('--launch', choices=[app+'-'+mode for app in
                            ('calc','writer','draw') for mode in ('open','reopen')])
        args = parser.parse_args()
        root = args.root
        files = inventory(args.inodes) if args.inodes else None
        if args.owners:
            if not files:
                parser.error('--owners requires --inodes')
            print('launch','interval','start_ns','end_ns','interval_referenced_KiB',
                  'owner_referenced_KiB','slice','inode','owner',sep='\t')
        elif files is not None:
            print('launch','interval','group','slice','inode','referenced_KiB',
                  'modified_KiB','paths',sep='\t')
        else:
            print('launch','interval','start_ns','end_ns','group','virtual_KiB','mapped_KiB',
                  'referenced_KiB','modified_KiB',sep='\t')
        for app, folder in [('calc','results'),('writer','warm-writer'),('draw','warm-draw')]:
            for mode in ('open','reopen'):
                base = root/folder/f'{app}-{mode}'
                if args.launch and base.name != args.launch:
                    continue
                if args.owners:
                    for row in owners(base,app,files):
                        print(*row,sep='\t')
                    continue
                detail = [] if files is not None else None
                summary = windows(base,app,files,detail)
                for row in detail if files is not None else summary:
                    print(*row,sep='\t')
