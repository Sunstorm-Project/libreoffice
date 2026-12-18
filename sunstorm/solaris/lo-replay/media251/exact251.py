"""Rebuild just the Xlib upload path in a private Solaris overlay."""
from pathlib import Path
import subprocess as sp,shlex,os
m=Path('/out/media251')
b=Path('/tmp/check/workdir/UnpackedTarball/cairo/builddir')
os.chdir(b)
src='../src/cairo-xlib-surface.c'
s=Path(src).read_text()
marker='out_pixel = _pseudocolor_from_rgb888_dither (visual_info, r, g, b, dither_adjustment);'
assert s.count(marker)==1
# Reuse a displayable pixel on readback. Retain ordered dithering on misses.
s=s.replace(marker,'''uint32_t rgb = (r << 16) | (g << 8) | b;
                    if (rgb != last_rgb) {
                        last_rgb = rgb;
                        flat = _pseudocolor_from_rgb888_dither (visual_info, r, g, b, 0);
                        exact = _pseudocolor_to_rgb888 (visual_info, flat) == rgb;
                    }
                    out_pixel = exact ? flat :
                        _pseudocolor_from_rgb888_dither (visual_info, r, g, b, dither_adjustment);''')
marker='x0 = dst_x + surface->base.device_transform.x0;'
assert s.count(marker)==1
s=s.replace(marker,'''uint32_t last_rgb = 0xffffffffu, flat = 0;
        int exact = 0;
        '''+marker)
tmp=Path('/tmp/exact251')
tmp.mkdir(exist_ok=True)
p=tmp/'surface.c'
p.write_text(s)
cmd,=[shlex.split(l) for l in sp.check_output(['ninja','-t','commands'],text=True).splitlines() if l.endswith(' -c '+src)]
obj=cmd[cmd.index('-o')+1]
sp.run(cmd[:cmd.index('-MD')]+['-o',tmp/'surface.o','-c',p],check=True)
recipe=(m/'cairo251/build.sh').read_text().splitlines()
lines=[]
for line in recipe:
    if line.startswith('for f in '):break
    if '-soname,libXrender' in line or line=='. ./deps.inc':continue
    if '-soname,libcairo' in line:
        lines+=['for i in "${!objs[@]}"; do if [[ ${objs[i]} == '+obj+' ]]; then objs[i]='+os.path.relpath(tmp/'surface.o',b)+'; fi; done']
        line=line.replace('-o libcairo-lo.so.2','-o ../exact251.so')
    lines.append(line)
sp.run(['bash','-ec','\n'.join(lines)],check=True)
lib=m/'exact251.so'
sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',lib],check=True)
def abi(file):
    symbols=sp.check_output(['sparc-sun-solaris2.7-nm','-D','--defined-only',file],text=True)
    tags=sp.check_output(['readelf','-d',file],text=True)
    assert 'TEXTREL' not in tags
    return sorted(l.split()[1:] for l in symbols.splitlines()),[l for l in tags.splitlines() if 'NEEDED' in l or 'SONAME' in l]
assert abi(lib)==abi(m/'cairo251/libcairo-lo.so.2')
print('Verified Cairo exports and dependencies')
