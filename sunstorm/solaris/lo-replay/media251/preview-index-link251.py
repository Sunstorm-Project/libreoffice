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
if len(sys.argv) == 2:
    slides, order_dir, visible, reference = ns['slides'], base, work, None
elif len(sys.argv) == 5:
    slides, visible, reference = [Path(arg).resolve(strict=True) for arg in sys.argv[2:]]
    order_dir = slides
else:
    raise SystemExit('Expected TABLES [EDITOR_INPUTS VISIBLE_SCOPE CONTROL_LINKS]')
items = (slides/(name+'.list')).read_text().split()
index, = [i for i,s in enumerate(items) if s.endswith('/SlsBitmapCache251.o')]
old = Path(items[index])
if old.read_bytes() != (work/'control'/old.name).read_bytes():
    raise ValueError('SPARC preview control differs')
new = work/old.name
items[index] = str(new)
(work/(name+'.list')).write_text(' '.join(items)+'\n')
order = (order_dir/(name+'.ld')).read_text()
if not order.count(str(old)+'('):
    raise ValueError('missing preview order')
(work/(name+'.ld')).write_text(order.replace(str(old)+'(',str(new)+'('))
(work/'maps').mkdir(exist_ok=True)
if reference is None and not (work/'maps/libsdlo.so.map').exists():
    (work/'maps/libsdlo.so.map').symlink_to(slides/'draw.map')
for prefix, scope in [('pre',visible), ('private',base)]:
    ns['work'] = scope
    for label, src, script in [('ctrl',slides,order_dir), ('trial',work,work)]:
        target = work/(prefix+label)
        target.mkdir(exist_ok=True)
        ns['link'](name,src,None,script/(name+'.ld'),omit,target)
        print(prefix,label,(target/name).stat().st_size,flush=True)
    if reference is not None:
        tag = 'visible' if prefix == 'pre' else 'raw'
        expected = reference/tag/'sd'/(name+'.stripped')
        if (work/(prefix+'ctrl')/expected.name).read_bytes() != expected.read_bytes():
            raise ValueError('Draw control link differs from '+str(expected))
    a,x = contract(work/(prefix+'ctrl')/name)
    b,y = contract(work/(prefix+'trial')/name)
    print('needed',a==b,'removed',(x-y).most_common(6),'added',(y-x).most_common(6),flush=True)
    if a!=b or x!=y:
        raise ValueError('changed Draw linkage')
