"""Relink the SPARC Draw library twice against the matched module inputs."""
from pathlib import Path
import os
import runpy
import sys

base = Path(sys.argv[1]).resolve(strict=True)
work = Path.cwd()
source = base/'modules.py'
ns = {'__file__': str(source)}
exec(source.read_text().split('for name, source, script, order, omit in')[0], ns)
name = 'libsdlo.so'
omit = {'libxmlsecurity.so', 'libicglo.so', 'libtextconversiondlgslo.so',
        'libmsfilterlo.so', 'libooxlo.so'}
ns['d'].start = [*ns['start'], ns['d'].root/'preview-demand/hint.o']
os.environ['SST251_RELATIVE_OBJECT'] = str(base/'runs.o')
contract = runpy.run_path(str(base/'module-private251.py'))['contract']
slides = ns['slides']
items = (slides/(name+'.list')).read_text().split()
index, = [i for i,s in enumerate(items) if s.endswith('/SlsBitmapCache251.o')]
old = Path(items[index])
if old.read_bytes() != (work/'control'/old.name).read_bytes():
    raise ValueError('SPARC preview control differs')
new = work/old.name
items[index] = str(new)
(work/(name+'.list')).write_text(' '.join(items)+'\n')
order = (base/(name+'.ld')).read_text()
if not order.count(str(old)+'('):
    raise ValueError('missing preview order')
(work/(name+'.ld')).write_text(order.replace(str(old)+'(',str(new)+'('))
(work/'maps').mkdir(exist_ok=True)
if not (work/'maps/libsdlo.so.map').exists():
    (work/'maps/libsdlo.so.map').symlink_to(slides/'draw.map')
for prefix, scope in [('pre',work), ('private',base)]:
    ns['work'] = scope
    for label, src, script in [('ctrl',slides,base), ('trial',work,work)]:
        target = work/(prefix+label)
        target.mkdir(exist_ok=True)
        ns['link'](name,src,None,script/(name+'.ld'),omit,target)
        print(prefix,label,(target/name).stat().st_size,flush=True)
    a,x = contract(work/(prefix+'ctrl')/name)
    b,y = contract(work/(prefix+'trial')/name)
    print('needed',a==b,'removed',(x-y).most_common(6),'added',(y-x).most_common(6),flush=True)
    if a!=b or x!=y:
        raise ValueError('changed Draw linkage')
