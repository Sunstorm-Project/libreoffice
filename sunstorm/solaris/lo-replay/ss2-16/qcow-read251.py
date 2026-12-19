"""Read a stopped local SS2 image through qemu-img's uncompressed extent map."""
from bisect import bisect_right
from contextlib import ExitStack, contextmanager
import json
import mmap
from pathlib import Path
import subprocess


def query(*args):
    return json.loads(subprocess.check_output(['qemu-img',*args]))


class Disk:
    def __init__(self, paths, ranges, size):
        self.size = size
        self.starts = []
        self.ranges = []
        end = 0
        for r in ranges:
            start = r['start']
            if start != end or r['length'] <= 0 or r['compressed']:
                raise ValueError('noncontiguous or compressed mapping')
            end += r['length']
            self.starts.append(start)
            if r['zero'] and not r['data']:
                self.ranges.append((end,None,0))
            elif r['data'] and not r['zero'] and r['present']:
                data = paths[r['depth']]
                offset = r['offset']
                if offset < 0 or offset+r['length'] > len(data):
                    raise ValueError('invalid host file offset')
                self.ranges.append((end,data,offset-start))
            else:
                raise ValueError(r)
        if end != size:
            raise ValueError('incomplete virtual disk')

    def __getitem__(self, span):
        start,stop = span.start,span.stop
        if span.step or not 0 <= start <= stop <= self.size:
            raise ValueError(span)
        parts = []
        while start < stop:
            end,data,offset = self.ranges[bisect_right(self.starts,start)-1]
            end = min(end,stop)
            parts.append(bytes(end-start) if data is None else data[start+offset:end+offset])
            start = end
        return b''.join(parts)


@contextmanager
def open_disk(image):
    path = Path(image).resolve(strict=True)
    chain = query('info','--backing-chain','--output=json',path)
    size = chain[0]['virtual-size']
    with ExitStack() as stack:
        files = []
        snapshots = {}
        for item in chain:
            if (item['format']!='qcow2' or item['virtual-size']!=size or
                    item.get('encrypted') or item.get('dirty-flag') or
                    item['format-specific']['data'].get('data-file')):
                raise ValueError(item['filename'])
            p = Path(item['filename'])
            if not p.is_absolute() or not p.is_file():
                raise ValueError(p)
            snapshots[p] = p.stat()
            f = stack.enter_context(p.open('rb'))
            files.append(stack.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)))
        yield Disk(files,query('map','--output=json',path),size)
        for p,st in snapshots.items():
            now = p.stat()
            if (now.st_ino,now.st_size,now.st_mtime_ns)!=(st.st_ino,st.st_size,st.st_mtime_ns):
                raise ValueError('image changed during read: '+str(p))
