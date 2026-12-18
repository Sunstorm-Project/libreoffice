"""Cross-check 65 s census totals and nearest process samples. Diagnostic only."""
from pathlib import Path
root=Path(__file__).resolve().parent.parent/'ss2-ui64'
for app in ('writer','calc','draw'):
    stem=root/('census-'+app)
    lines=stem.with_suffix('.log').read_text().splitlines()
    assert lines[-1]=='end census'
    data=lines[0].split()
    stats=dict(zip(data[2::2],map(int,data[3::2])))
    assert stats['missed']==0
    buckets=[list(map(int,x.split()[1:])) for x in lines if x.startswith('bucket ')]
    assert len(buckets)==18
    assert sum(x[1] for x in buckets)==stats['blocks']
    assert sum(x[2] for x in buckets)==stats['live']
    sites=[x.split() for x in lines if x.startswith('site ')]
    config=[x for x in sites if x[3]=='libconfigmgrlo.so']
    rows=[list(map(int,x.split())) for x in stem.with_suffix('.txt').read_text().splitlines()[1:]]
    near=min(rows,key=lambda row:abs(row[0]-int(data[1])))
    assert abs(near[0]-int(data[1]))<=2
    print(app, 'heapKiB',near[3],'requestedKiB',round(stats['live']/1024),
          'blocks',stats['blocks'],'<=64B',sum(x[1] for x in buckets if x[0]<=6),
          'top60_configKiB',round(sum(int(x[1]) for x in config)/1024))
